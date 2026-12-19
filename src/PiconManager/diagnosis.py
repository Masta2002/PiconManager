"""Why the image shows no picon for a channel, and file names the picon renderers can never find.

The picon renderer of the image (Components/Renderer/Picon.py) looks for the service reference names and the
service name names of a channel (in that order) in its search folders and stays with the folder it found the first
picon in: a picon that is only in another folder is never shown. File names are compared exactly: the service name
names are lower case and NFKD (sanitizeFilename), the service reference names upper case hex.

Pure logic on files and folders (no enigma2): the plugin gives the names a renderer tries (rendererNames there)."""
from os import listdir, readlink, remove, rename, symlink
from os.path import basename, dirname, exists, isdir, isfile, islink, join, normpath
from re import match
from unicodedata import normalize

from .archives import pngFileProblem

OK = "ok"
BROKEN_FILE = "broken file"  # the renderer finds the file, it is no picture
BROKEN_LINK = "broken link"  # a symlink to a file that is gone
OTHER_FOLDER = "other folder"  # in a search folder after the one the renderer stays with
NOT_SEARCHED = "not searched"  # in a picon folder the renderer does not look into
BAD_NAME = "bad name"  # a file name the renderer can never find (case, NFC, characters, .PNG)
OTHER_FORMAT = "other format"  # a name of another name format (VTi)
MOVED = "moved"  # a service reference picon of the same channel (service id, network) under an old reference
REMOVED = "removed"  # in the subfolder "removed" (the removal of unused picons)
NO_NAME = "no name"  # no service reference picon possible and no name to look for
MISSING = "missing"

REMOVED_FOLDER = "removed"  # the subfolder of a picon folder for removed picons ("move instead of delete")
BLACKLIST = '\\/:*?"<>|'
REF_NAME = r"^[0-9A-Fa-f]+(_[0-9A-Fa-f]+){9}$"


def isRefName(stem):
	return bool(match(REF_NAME, stem))


def fixedName(fileName):
	"""The name a picon file needs for the renderers to find it, None when it is right (or no picon file):
	".PNG" and ".png.png" become ".png", a service reference name gets upper case hex, a service name name loses the
	characters sanitizeFilename removes and the dots and spaces at its end and becomes lower case NFKD."""
	if fileName.startswith(".") or not fileName.lower().endswith(".png"):
		return None
	stem = fileName[:-4]
	while stem.lower().endswith(".png"):
		stem = stem[:-4]
	if isRefName(stem):
		stem = stem.upper()
	else:
		stem = normalize("NFKD", "".join(c for c in stem if c not in BLACKLIST and ord(c) > 31)).strip().rstrip(". ").lower()
	if not stem:
		return None
	name = f"{stem}.png"
	return None if name == fileName else name


def scanBadNames(folder, skip=()):
	"""(renames [(old, new)], conflicts [(old, new)]) of the picon files of a folder with a name the renderers can
	never find (fixedName); skip: names that stay (VTi names of channels). A new name another file already has, or
	two files would get, is a conflict: nothing is overwritten."""
	try:
		names = listdir(folder)
	except OSError:
		return [], []
	present = set(names)
	wanted = {}
	for name in sorted(names):
		new = None if name in skip else fixedName(name)
		if new and isfile(join(folder, name)):  # a file or a symlink to one (not a broken link)
			wanted.setdefault(new, []).append(name)
	renames, conflicts = [], []
	for new, olds in sorted(wanted.items()):
		if len(olds) > 1 or new in present:
			conflicts += [(old, new) for old in olds]
		else:
			renames.append((olds[0], new))
	return renames, conflicts


def applyRenames(folder, renames, protected=None):
	"""Rename the files (scanBadNames); symlinks of the folder to an old name point to the new one, own picons
	(protected: a set of names) keep their mark. Returns (done [(old, new)], problems [name])."""
	done, problems = [], []
	for old, new in renames:
		try:
			if exists(join(folder, new)) and new.lower() != old.lower():
				raise OSError("exists")
			rename(join(folder, old), join(folder, new))
			done.append((old, new))
		except OSError:
			problems.append(old)
	moved = dict(done)
	if moved:
		home = normpath(folder)
		for name in listdir(folder):
			path = join(folder, name)
			try:
				if not islink(path):
					continue
				link = readlink(path)  # "old.png", "./old.png" or the whole path: the same form for the new name
				full = normpath(join(folder, link))
				if dirname(full) == home and basename(full) in moved:
					remove(path)
					symlink(join(dirname(link), moved[basename(full)]), path)
			except OSError:
				problems.append(name)
		if protected is not None:
			for old, new in done:
				if old in protected:
					protected.discard(old)
					protected.add(new)
	return done, problems


class FolderIndex:
	"""The picon files of a folder for the lookups of the diagnosis."""

	def __init__(self, folder):
		self.folder = folder
		self.files = set()
		self.broken = set()  # symlinks to files that are gone
		self.fixed = {}  # fixedName: [names] of the files with a bad name
		self.refs = {}  # (service id, network id): [service reference picon names]
		self.problems = {}  # file name: pngFileProblem() (fileProblem())
		names = []
		if isdir(folder):
			try:
				names = listdir(folder)
			except OSError:
				names = []
		for name in names:
			if not name.lower().endswith(".png") or name.startswith("."):
				continue
			path = join(folder, name)
			if islink(path) and not exists(path):
				self.broken.add(name)
				continue
			self.files.add(name)
			new = fixedName(name)
			if new:
				self.fixed.setdefault(new, []).append(name)
			stem = name[:-4]
			if isRefName(stem):
				fields = stem.upper().split("_")
				self.refs.setdefault((fields[3], fields[5]), []).append(name)
		self.removed = FolderIndex(join(folder, REMOVED_FOLDER)) if basename(folder.rstrip("/")) != REMOVED_FOLDER and isdir(join(folder, REMOVED_FOLDER)) else None
		# a file by a service name: only then the lookups need the name picon names of the channels (slow to build)
		self.byName = any(not isRefName(x[:-4]) for x in self.files | self.broken | set(self.fixed)) or bool(self.removed and self.removed.byName)

	def has(self, name):
		return name in self.files

	def fileProblem(self, name):
		"""archives.pngFileProblem() of a file of the folder, read once (channels can share a picon file)."""
		if name not in self.problems:
			self.problems[name] = pngFileProblem(join(self.folder, name))
		return self.problems[name]


def sharedFields(refFields):
	"""True without service id, transport stream, network and namespace (IPTV channels of m3u lists): no service
	reference picon of its own."""
	return not refFields or all(x in ("0", "") for x in refFields[3:7])


def nameProblem(names, vtiName, indexes):
	"""(reason, folder, file) of a broken link, a VTi name or a file name the image can not find in the folders, else None."""
	for index in indexes:
		for name in names:
			if name in index.broken:
				return BROKEN_LINK, index.folder, name
	if vtiName:  # before the bad names: the name repair leaves VTi names as they are (the name format of an image)
		for index in indexes:
			if index.has(vtiName):
				return OTHER_FORMAT, index.folder, vtiName
	for index in indexes:
		for name in names:
			if name in index.fixed:
				return BAD_NAME, index.folder, index.fixed[name][0]
	return None


def diagnoseChannel(names, refFields, vtiName, shown, searched, others, hasName=True, checkPicture=True, taken=frozenset()):
	"""Why the picon of a channel is not shown: (reason, folder, file name).
	names: the file names (with .png) the renderer tries, in its order; refFields: the 10 fields of the service
	reference (None for none); vtiName: the VTi name of the channel or ""; shown: the FolderIndex the renderer looks
	in (the one it stays with, or every search folder in order when it has not found a picon yet); searched: the other
	search folders; others: picon folders the renderer does not look into; hasName: the channel has a name to look
	for; taken: the service reference picon names (upper case) of the channels of the bouquets - such a file is the
	picon of another channel, never the old one of a moved channel."""
	for index in shown:
		for name in names:
			if index.has(name):
				problem = index.fileProblem(name) if checkPicture else None
				return (BROKEN_FILE, index.folder, name) if problem else (OK, index.folder, name)
	for index in searched:
		for name in names:
			if index.has(name):
				return OTHER_FOLDER, index.folder, name
	# the picon under another name in a folder the image looks into comes before one in a folder it does not look
	# into: the repair of the name shows it, without tidying up the folders
	result = nameProblem(names, vtiName, list(shown) + list(searched))
	if result:
		return result
	for index in others:
		for name in names:
			if index.has(name):
				return NOT_SEARCHED, index.folder, name
	result = nameProblem(names, vtiName, others)
	if result:
		return result
	allIndexes = list(shown) + list(searched) + list(others)
	if not sharedFields(refFields) and refFields[0] == "1":  # DVB only: IPTV lists make up transport streams
		key = (refFields[3].upper(), refFields[5].upper())
		for index in allIndexes:
			candidates = sorted(x for x in index.refs.get(key, ()) if x.upper() not in taken)
			if candidates:
				return MOVED, index.folder, candidates[0]
	for index in allIndexes:
		if index.removed:
			for name in names:
				if index.removed.has(name):
					return REMOVED, index.removed.folder, name
	if not hasName and sharedFields(refFields):
		return NO_NAME, "", ""
	return MISSING, "", ""
