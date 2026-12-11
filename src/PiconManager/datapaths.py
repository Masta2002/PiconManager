"""Where the plugin keeps what it knows about a picon folder: not in the picon folder (it holds picons only), but in
DATA_ROOT/<folder key>/ (the manifest, the sets, the set marker, the own picons, the known channels without picon,
the list of the channels without picon) and the copies of the undo in UNDO_ROOT/<folder key>/ (picon copies: not in
/etc/enigma2, which the backups of the settings save).

The key of a folder is its real path (a symlinked folder and its target share the data). The files of earlier
versions in the picon folder are moved over the first time a folder is used (migrate)."""
from contextlib import suppress
from os import listdir, makedirs, remove, rmdir
from os.path import exists, isdir, join, realpath
from shutil import move, rmtree

DATA_ROOT = "/etc/enigma2/PiconManager/folders"
UNDO_ROOT = "/var/lib/PiconManager/undo"
# the files of earlier versions in the picon folder, moved into the data folder
OLD_FILES = (".piconmanager_files", ".piconmanager_set", ".piconmanager_sets", ".piconmanager_own",
	".piconmanager_missing_known", "missing_picons.txt")
OLD_TRASH = ".piconmanager_trash"

_migrated = set()


def folderKey(folder):
	"""The name of the data folder of a picon folder: its real path, "/" as "_" ("_" doubled)."""
	real = realpath(folder.rstrip("/") or "/")
	real = real.replace("\\", "/").replace(":", "")  # a Windows path in the PC tests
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
