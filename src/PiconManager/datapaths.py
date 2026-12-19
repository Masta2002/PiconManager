"""Where the plugin keeps what it knows about a picon folder: not in the picon folder (it holds picons only), but in
DATA_ROOT/<folder key>/ (the manifest, the sets, the set marker, the own picons, the known channels without picon,
the list of the channels without picon) and the copies of the undo in UNDO_ROOT/<folder key>/ (picon copies: not in
/etc/enigma2, which the backups of the settings save).

The key of a folder is its real path (a symlinked folder and its target share the data). The files of earlier
versions in the picon folder are moved over the first time a folder is used (migrate)."""
from contextlib import suppress
from os import listdir, makedirs, remove, replace, rmdir
from os.path import exists, isdir, join, realpath
from shutil import move, rmtree
from zlib import crc32

DATA_ROOT = "/etc/enigma2/PiconManager/folders"
UNDO_ROOT = "/var/lib/PiconManager/undo"
# the files of earlier versions in the picon folder, moved into the data folder
OLD_FILES = (".piconmanager_files", ".piconmanager_set", ".piconmanager_sets", ".piconmanager_own",
	".piconmanager_missing_known", "missing_picons.txt")
OLD_TRASH = ".piconmanager_trash"

_migrated = set()


def atomicWrite(path, text):
	"""Write text (UTF-8) to path through path.part: a crash or a full drive leaves the old file, no half one (the
	.part goes again); raises OSError."""
	tmp = f"{path}.part"
	try:
		with open(tmp, "w", encoding="utf-8") as f:
			f.write(text)
		replace(tmp, path)
	except OSError:
		with suppress(OSError):
			remove(tmp)
		raise


def folderKey(folder):
	"""The name of the data folder of a picon folder: its real path, "/" as "_" ("_" doubled). A folder name that
	starts or ends with "_" makes the key ambiguous (/a_/b and /a/_b give a___b): such a path gets a checksum of it."""
	real = _realPath(folder)
	key = _plainKey(real)
	return f"{key}-{crc32(real.encode('utf-8')):08x}" if "/_" in real or "_/" in real else key


def _realPath(folder):
	real = realpath(folder.rstrip("/") or "/")
	return real.replace("\\", "/").replace(":", "")  # a Windows path in the PC tests


def _plainKey(real):
	"""The key of versions before 2.8.0 (folderKey() without the checksum)."""
	return real.strip("/").replace("_", "__").replace("/", "_") or "_"


def dataFolder(folder, create=False):
	migrate(folder)
	path = join(DATA_ROOT, folderKey(folder))
	if create:
		with suppress(OSError):  # not writable: the write of the file fails and says so
			makedirs(path, exist_ok=True)
	return path


def dataPath(folder, name, create=False):
	"""The path of the helper file name of a picon folder; create: the data folder is made (to write the file)."""
	return join(dataFolder(folder, create), name)


def undoFolder(folder):
	migrate(folder)
	return join(UNDO_ROOT, folderKey(folder))


def removeData(folder):
	"""Remove the helper files and the undo copies of a picon folder (all its picons were deleted)."""
	migrate(folder)
	for path in (join(DATA_ROOT, folderKey(folder)), join(UNDO_ROOT, folderKey(folder))):
		with suppress(OSError):
			rmtree(path)


def moveData(old, new):
	"""The picon folder old was renamed to new: its helper files and undo copies go with it (the key is the path)."""
	oldKey, newKey = folderKey(old), folderKey(new)
	if oldKey == newKey:
		return
	for root in (DATA_ROOT, UNDO_ROOT):
		source, target = join(root, oldKey), join(root, newKey)
		if isdir(source) and not exists(target):
			with suppress(OSError):
				move(source, target)


def migrate(folder):
	"""Move the helper files of earlier versions out of the picon folder (once a folder and start; a file the data
	folder has already wins, the old one goes)."""
	real = realpath(folder.rstrip("/") or "/")
	if real in _migrated:
		return
	_migrated.add(real)
	if not isdir(real):
		return
	key = folderKey(folder)
	plain = _plainKey(_realPath(folder))
	if plain != key:  # the data of an ambiguous path under its key of an earlier version
		for root in (DATA_ROOT, UNDO_ROOT):
			if isdir(join(root, plain)) and not exists(join(root, key)):
				with suppress(OSError):
					move(join(root, plain), join(root, key))
	for name in OLD_FILES:
		old = join(real, name)
		if not exists(old):
			continue
		target = join(DATA_ROOT, key, name)
		try:
			if exists(target):
				remove(old)
			else:
				makedirs(join(DATA_ROOT, key), exist_ok=True)
				move(old, target)
		except OSError:
			pass
	oldTrash = join(real, OLD_TRASH)
	if isdir(oldTrash):
		target = join(UNDO_ROOT, key)
		try:
			if exists(target) and listdir(target):
				rmtree(oldTrash)
			else:
				with suppress(OSError):
					rmdir(target)
				makedirs(UNDO_ROOT, exist_ok=True)
				move(oldTrash, target)
		except OSError:
			pass
