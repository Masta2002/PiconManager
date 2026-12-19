"""Tools of the bouquet picon editor: own picons the downloads keep, the undo of its changes and the check for odd
picons.

Own picons (PROTECTED_FILE in the data folder of the picon folder, datapaths, one file name a line): picons inserted, chosen, styled or loaded in
the bouquet picon editor. The downloads and the update of the picon folders do not overwrite or remove them (nor the
file an own symlink points to), nor the picons of the same channel in the other name formats (they would hide or
replace them).

Undo (the undo folder of the picon folder, datapaths): before the editor inserts, saves or deletes a picon file, the file (a
copy), a symlink (its target) or that there was none is noted in the journal; "undo" puts back the state before the
last change. The copies are kept apart from the picons, at most UNDO_MAX changes and about UNDO_MAX_BYTES."""
from collections import Counter
from contextlib import suppress
from io import BytesIO
from json import dumps, loads
from os import listdir, lstat, makedirs, readlink, remove, replace, symlink
from os.path import basename, dirname, exists, getsize, isfile, islink, join, realpath
from shutil import copy2
from time import time

try:
	from PIL import Image
	LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
except ImportError:  # the bouquet picon editor works without Pillow, odd picons are found by their header alone
	Image = None

try:
	from .datapaths import atomicWrite, dataFolder, dataPath, undoFolder
	from .iptvlogos import MAX_LOGO_PIXELS, hasTransparency, logoPicon
	from .piconstyle import imageTransparent, resizeImage, PNG_MAGIC
except ImportError:  # the tests load the module on its own
	from datapaths import atomicWrite, dataFolder, dataPath, undoFolder
	from iptvlogos import MAX_LOGO_PIXELS, hasTransparency, logoPicon
	from piconstyle import imageTransparent, resizeImage, PNG_MAGIC

PROTECTED_FILE = ".piconmanager_own"
JOURNAL_FILE = "journal.json"
UNDO_MAX = 30  # changes the journal keeps (older ones and their copies go)
UNDO_MAX_BYTES = 20 * 1024 ** 2  # and the copies about at most (the oldest changes go, never the last one)
# the interim files of a write (plugin, piconstyle, setindex, this module): replaced by the file when it is complete
LEFTOVER_SUFFIXES = (".part", ".style", ".reduce", ".undo", ".link", ".iptv", ".text")
LEFTOVER_AGE = 600  # seconds: older interim files and trash copies were left by a crash (a running write is younger)
SMALL_BYTES = 300  # a picon file smaller than this is hardly a logo (an empty or a broken picon)
SMALL_WIDTH = 50


# own picons

def loadProtected(folder):
	"""The file names of the own picons of a folder (a set, empty without the file)."""
	try:
		with open(dataPath(folder, PROTECTED_FILE), encoding="utf-8", errors="replace") as f:
			return {x.strip() for x in f if x.strip() and "/" not in x}
	except OSError:
		return set()


def saveProtected(folder, names):
	"""Write the own picons of a folder (the file goes when there are none); True when written."""
	path = dataPath(folder, PROTECTED_FILE)
	try:
		if not names:
			if isfile(path):
				remove(path)
			return True
		makedirs(dataFolder(folder), exist_ok=True)
		atomicWrite(path, "".join(f"{x}\n" for x in sorted(names)))
		return True
	except OSError:
		return False


def setProtected(folder, name, protected=True):
	"""Mark the picon file name of a folder as own picon (or not any more)."""
	names = loadProtected(folder)
	if protected == (name in names):
		return True
	if protected:
		names.add(name)
	else:
		names.discard(name)
	return saveProtected(folder, names)


def pruneProtected(folder, names=None):
	"""The own picons without a file any more are no own picons any more (deleted outside the bouquet picon editor)."""
	names = loadProtected(folder) if names is None else names
	kept = {x for x in names if exists(join(folder, x)) or islink(join(folder, x))}
	if kept != names:
		saveProtected(folder, kept)
	return kept


def downloadProtected(folder):
	"""The names the downloads of a folder must not write or remove, lower case (FAT is case-insensitive): the own
	picons and the files of the folder their symlinks point to (a download would change the own picon through it)."""
	names = set()
	for name in pruneProtected(folder):
		names.add(name.lower())
		path = join(folder, name)
		if islink(path):
			target = realpath(path)
			if dirname(target) == realpath(folder):
				names.add(basename(target).lower())
	return frozenset(names)


# undo

def _journalPath(folder):
	return join(undoFolder(folder), JOURNAL_FILE)


def readJournal(folder):
	"""The changes of the bouquet picon editor, oldest first: {"label", "time", "files": [{"name", "kind", "data", "own"}]}."""
	try:
		with open(_journalPath(folder), encoding="utf-8") as f:
			journal = loads(f.read())
		return journal if isinstance(journal, list) else []
	except (OSError, ValueError):
		return []


def _writeJournal(folder, journal):
	atomicWrite(_journalPath(folder), dumps(journal, ensure_ascii=False))


def _dropCopies(folder, change):
	for entry in change.get("files", []):
		if entry.get("kind") == "file":
			with suppress(OSError):
				remove(join(undoFolder(folder), entry["data"]))


def _changeBytes(folder, change):
	total = 0
	for entry in change.get("files", []):
		if entry.get("kind") == "file":
			with suppress(OSError):
				total += getsize(join(undoFolder(folder), entry["data"]))
	return total


def _copyTime(name):
	"""time() of a trash copy from its name ("<time>_<index>_<picon>"; copy2 keeps the time of the picon file)."""
	try:
		return float(name.partition("_")[0])
	except ValueError:
		return 0.0


def _cleanTrash(folder, journal, before=None):
	"""Remove the copies in the trash folder no change of the journal refers to (left by a crash between the copy
	and the journal); before: only copies made before this time(). The number removed."""
	trash = undoFolder(folder)
	used = {x.get("data") for change in journal for x in change.get("files", []) if x.get("kind") == "file"}
	removed = 0
	with suppress(OSError):
		for name in listdir(trash):
			if name == JOURNAL_FILE or name.endswith(LEFTOVER_SUFFIXES) or name in used:
				continue
			if before is None or _copyTime(name) < before:
				with suppress(OSError):
					remove(join(trash, name))
					removed += 1
	return removed


def cleanLeftovers(folder):
	"""Remove what a crash (or a full drive) left in the picon folder: interim files of a write older than
	LEFTOVER_AGE in the folder, its data folder and its undo folder, trash copies no change of the journal refers to (not while the
	journal can not be read: its copies stay). The number of files removed."""
	limit = time() - LEFTOVER_AGE
	removed = 0
	for path in (folder, dataFolder(folder), undoFolder(folder)):
		try:
			names = listdir(path)
		except OSError:
			continue
		for name in names:
			if name.endswith(LEFTOVER_SUFFIXES):
				full = join(path, name)
				with suppress(OSError):
					if lstat(full).st_mtime < limit:
						remove(full)
						removed += 1
	journal = readJournal(folder)
	if journal or not isfile(_journalPath(folder)):
		removed += _cleanTrash(folder, journal, limit)
	return removed


def recordChange(folder, label, names):
	"""Note the state of the picon files names of folder before the editor changes them (label: what it does,
	for the menu). A copy of every file goes into the trash folder. False when that did not work (no space ...):
	the change can not be undone then."""
	trash = undoFolder(folder)
	own = loadProtected(folder)
	stamp = f"{time():.3f}"
	files = []
	try:
		makedirs(trash, exist_ok=True)
		for index, name in enumerate(dict.fromkeys(names)):
			path = join(folder, name)
			if islink(path):
				files.append({"name": name, "kind": "link", "data": readlink(path), "own": name in own})
			elif isfile(path):
				copyName = f"{stamp}_{index}_{name}"
				copy2(path, join(trash, copyName))
				files.append({"name": name, "kind": "file", "data": copyName, "own": name in own})
			else:
				files.append({"name": name, "kind": "none", "data": "", "own": False})
		journal = readJournal(folder)
		journal.append({"label": label, "time": int(time()), "files": files})
		dropped = []
		while len(journal) > UNDO_MAX:
			dropped.append(journal.pop(0))
		sizes = [_changeBytes(folder, x) for x in journal]
		while len(journal) > 1 and sum(sizes) > UNDO_MAX_BYTES:
			dropped.append(journal.pop(0))
			sizes.pop(0)
		_writeJournal(folder, journal)  # first the journal, then its old copies go (it never names a missing copy)
		for change in dropped:
			_dropCopies(folder, change)
		if len(journal) == 1:  # a new journal: copies of an old one or of a crash are of no use
			_cleanTrash(folder, journal)
		return True
	except OSError:
		for entry in files:
			if entry["kind"] == "file":
				with suppress(OSError):
					remove(join(trash, entry["data"]))
		return False


def lastChange(folder):
	"""The label of the change undo would take back, None when there is none."""
	journal = readJournal(folder)
	return journal[-1].get("label", "") if journal else None


def relabelLast(folder, label):
	"""Another label for the last change (a job that was stopped changed fewer picons than its label says)."""
	journal = readJournal(folder)
	if journal and journal[-1].get("label") != label:
		journal[-1]["label"] = label
		with suppress(OSError):
			_writeJournal(folder, journal)


def undoLast(folder):
	"""Put the picon files of the last change back as they were (also own picon or not). Returns (label, errors),
	(None, 0) when there is nothing to undo."""
	journal = readJournal(folder)
	if not journal:
		return None, 0
	change = journal.pop()
	trash = undoFolder(folder)
	own = loadProtected(folder)
	errors = 0
	for entry in change.get("files", []):
		name = entry.get("name", "")
		if not name or "/" in name:
			continue
		path = join(folder, name)
		try:
			kind = entry.get("kind")
			if kind == "file":
				tmp = f"{path}.undo"
				copy2(join(trash, entry["data"]), tmp)
				replace(tmp, path)  # a symlink at path is replaced, not its target
			elif kind == "link":
				tmp = f"{path}.undo"
				with suppress(OSError):
					remove(tmp)
				symlink(entry["data"], tmp)
				replace(tmp, path)
			elif islink(path) or exists(path):
				remove(path)
			if entry.get("own"):
				own.add(name)
			else:
				own.discard(name)
		except OSError:
			errors += 1
	saveProtected(folder, own)
	try:
		_writeJournal(folder, journal)
	except OSError:  # the change stays in the journal with its copies (undo can be tried again)
		return change.get("label", ""), errors + 1
	_dropCopies(folder, change)
	return change.get("label", ""), errors


# odd picons

def pngHeader(path):
	"""(width, height) of a PNG file from its header, None for anything else."""
	info = pngInfo(path)
	return info[:2] if info else None


def pngInfo(path):
	"""(width, height, bit depth, colour type) of a PNG file from its header, None for anything else."""
	try:
		with open(path, "rb") as f:
			header = f.read(26)
	except OSError:
		return None
	if len(header) < 26 or header[:8] != PNG_MAGIC or header[12:16] != b"IHDR":
		return None
	return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big"), header[24], header[25]


def piconChecks(folder, names, cancelled=None):
	"""{file name: (width, height) or None, transparent or None, file size} of the picon files (runs in a thread)."""
	result = {}
	for name in names:
		if cancelled and cancelled():
			break
		path = join(folder, name)
		size = pngHeader(path)
		transparent = None
		try:
			fileSize = getsize(path)
		except OSError:
			fileSize = 0
		if size and Image is not None:
			try:
				with Image.open(path) as image:
					image.load()  # a broken file fails here, not at the header
					transparent = imageTransparent(image)  # reads the alpha of four pixels in any mode
			except Exception:
				size = None
		result[name] = (size, transparent, fileSize)
	return result


def oddPicons(checks):
	"""{file name: why} of the picons that stand out: broken (no PNG or not readable), very small, another size than
	most picons, not transparent among transparent picons (or the other way round)."""
	sizes = Counter(x[0] for x in checks.values() if x[0])
	kinds = Counter(x[1] for x in checks.values() if x[1] is not None)
	mainSize = sizes.most_common(1)[0][0] if sizes else None
	mainKind = kinds.most_common(1)[0][0] if kinds and kinds.most_common(1)[0][1] >= 0.6 * sum(kinds.values()) else None
	odd = {}
	for name, (size, transparent, fileSize) in checks.items():
		if not size:
			odd[name] = "broken"
		elif fileSize < SMALL_BYTES or size[0] < SMALL_WIDTH:
			odd[name] = "small"
		elif mainSize and size != mainSize:
			odd[name] = "size"
		elif mainKind is not None and transparent is not None and transparent != mainKind:
			odd[name] = "opaque" if mainKind else "transparent"
	return odd, mainSize, mainKind


# picons of your own

def ownPicon(data, size, nowhite=False):
	"""(picon image, transparent) of an image file of your own (PNG, JPG ...) as a picon of size (width, height): a
	picon with a background of its own (and nearly the aspect of the picon) fills the picon, a logo is cropped to
	what it shows and centered like the logos of the sets (iptvlogos.logoPicon); (None, None) for no image."""
	width, height = size
	try:
		image = Image.open(BytesIO(data))
		image.draft("RGB", (width * 2, height * 2))  # a JPG of a camera is decoded smaller (memory of the box)
		if image.size[0] * image.size[1] > MAX_LOGO_PIXELS:  # a PNG of that size: hundreds of MB
			return None, None
		image.load()
		image = image.convert("RGBA")
	except Exception:
		return None, None
	if not hasTransparency(image) and abs(image.size[0] / image.size[1] - width / height) < 0.08:
		return image.resize(size, LANCZOS), False
	if image.size[0] > width * 4 or image.size[1] > height * 4:  # logoPicon reads the data again: a smaller copy
		image.thumbnail((width * 4, height * 4), LANCZOS)
		buffer = BytesIO()
		image.save(buffer, "PNG")
		data = buffer.getvalue()
	return logoPicon(data, size, nowhite)


def fitPicon(path, size):
	"""Scale the picon file path to size (width, height) when it has another size (aspect kept, centered on a
	transparent picon like the picon style does); the original size (width, height) when it was scaled, else None."""
	if Image is None or not size:
		return None
	try:
		with Image.open(path) as image:
			original = image.size
			if original == tuple(size):
				return None
			resized, _note = resizeImage(image.convert("RGBA"), f"{size[0]}x{size[1]}")
		resized.save(path, "PNG")
		return original
	except Exception:
		return None


def protectedTargets(protected, otherPaths):
	"""True when one of the paths (picon files of a download job) is an own picon (protected: downloadProtected())."""
	return any(basename(x).lower() in protected for x in otherPaths if x)
