"""The picon folders of the receiver: find them (the picons of the channels and those of the front display) and merge
several folders of a kind into one.

Kinds: "picon" (infobar, channel list ...) and "display" (openATV's front display renderer looks for "piconlcd" on a
drive before "picon"; "picon_lcd" is a name the image does not know). The two kinds are never merged into each other.

Merge: the picons of the other folders are copied into the target folder (a picon the target has keeps it unless the
user chose the other one; the same file twice is no question), then the other folders are renamed to
<folder>.merged-<time> (the renderers do not find them any more, nothing is lost). A picon of the target the merge
replaced goes to <target>.merged-<time>. Undo puts everything back as it was; "delete the backups" removes the renamed
folders. The record of a merge is a JSON file in MERGE_ROOT."""
from collections import namedtuple
from contextlib import suppress
from json import dumps, loads
from os import listdir, lstat, makedirs, readlink, remove, rename, replace, rmdir, scandir, stat, symlink
from os.path import basename, dirname, exists, isdir, islink, ismount, join, realpath
from shutil import copy2, rmtree
from time import localtime, strftime

try:
	from .datapaths import atomicWrite
except ImportError:  # the tests load the module on its own
	from datapaths import atomicWrite

MERGE_ROOT = "/etc/enigma2/PiconManager/merges"
BACKUP_MARK = ".merged-"  # <folder>.merged-<stamp>: a folder a merge renamed (or the replaced picons of the target)
KIND_PICON, KIND_DISPLAY = "picon", "display"
DISPLAY_NAMES = ("piconlcd", "picon_lcd")
DISPLAY_NAME = "piconlcd"  # the name openATV's front display renderer (LcdPicon) looks for
MISNAMED_DISPLAY = "picon_lcd"
# the folders below a mount point the renderers (picon, piconlcd, usr/share/enigma2/...) and the picon packages use
SUBFOLDERS = ("picon", "piconlcd", "picon_lcd", "XPicons/picon", "ZZPicons/picon", "usr/share/enigma2/picon",
	"usr/share/enigma2/piconlcd")
# network shares and media servers: slow or hanging (an UPnP mount blocked the start of enigma2), the renderers skip
# network shares too
NETWORK_PREFIXES = ("/media/net", "/media/autofs", "/media/upnp", "/media/nfs", "/media/smb", "/media/cifs")
NETWORK_TYPES = ("nfs", "nfs4", "cifs", "smb3", "smbfs", "fuse.sshfs", "fuse.djmount", "fuse", "davfs", "autofs")
CHUNK = 64 * 1024

Folder = namedtuple("Folder", "path kind count links misnamed")
Version = namedtuple("Version", "folder path size mtime")  # path: the real file (a symlink resolved)


class Conflict:
	"""A picon name with different files: versions[0] is the one of the target when it has the name."""

	def __init__(self, name, versions, inTarget):
		self.name = name
		self.versions = versions
		self.inTarget = inTarget
		self.choice = None  # index of the version to keep (None: the rule decides)


class Plan:
	def __init__(self, target, sources):
		self.target = target
		self.sources = sources
		self.copies = []  # (name, Version): names the target does not have
		self.links = []  # (name, Version, link name in the target): a symlink of a source to a picon of the same source
		self.conflicts = []  # Conflict
		self.same = 0  # names with the same file in the target and the other folders
		self.files = 0  # picon files of the other folders

	def newBytes(self, rule):
		"""About the bytes the merge writes into the target folder (a replaced picon stays in the backup folder on the
		same drive)."""
		total = sum(version.size for _name, version in self.copies) + sum(version.size for _name, version, _sibling in self.links)
		for conflict in self.conflicts:
			index = decide(conflict, rule)
			if index or not conflict.inTarget:
				total += conflict.versions[index].size
		return total


# finding the folders

def isNetwork(path):
	return any(path == x or path.startswith(x + "/") for x in NETWORK_PREFIXES)


def mountPoints(mountsFile="/proc/mounts"):
	"""The mount points of the drives (no network shares, no system mounts)."""
	points = []
	with suppress(OSError):
		with open(mountsFile) as f:
			for line in f:
				parts = line.split()
				if len(parts) < 3:
					continue
				point = parts[1].replace("\\040", " ")
				if parts[2] in NETWORK_TYPES or parts[2].startswith("fuse.") or isNetwork(point):
					continue
				if point.startswith("/media/") or point in ("/", "/data"):
					points.append(point)
	return points


def piconCount(path):
	"""(picon files, symlinks among them) of a folder; a symlink to a file that is gone is no picon."""
	count = links = 0
	with suppress(OSError):
		with scandir(path) as entries:
			for entry in entries:
				if entry.name.startswith(".") or not entry.name.lower().endswith(".png"):
					continue
				if entry.is_symlink():
					if not exists(entry.path):
						continue
					links += 1
				count += 1
	return count, links


def folderKind(path, displayPaths=()):
	name = basename(path.rstrip("/")).lower()
	if name in DISPLAY_NAMES:
		return KIND_DISPLAY
	real = realpath(path)
	return KIND_DISPLAY if any(real == realpath(x) for x in displayPaths if x) else KIND_PICON


def isBackup(path):
	return BACKUP_MARK in basename(path.rstrip("/"))


def findFolders(candidates, roots, displayPaths=(), keep=()):
	"""The picon folders: the candidates (the folders of the image and of the renderers, the usual folders, the
	folders with a set) and the usual subfolders of the roots (mount points), each once (real path), on no network
	share, only with picons; the folders in keep also without picons. Sorted: kind, more picons first."""
	paths = []
	for path in list(candidates) + [join(root, sub) for root in roots for sub in SUBFOLDERS] + list(keep):
		path = (path or "").rstrip("/")
		if path and not isNetwork(path) and not isBackup(path) and path not in paths:
			paths.append(path)
	keepReal = {realpath(x.rstrip("/")) for x in keep if x}
	result, seen = [], set()
	for path in paths:
		if not isdir(path):
			continue
		real = realpath(path)
		if real in seen:
			continue
		count, links = piconCount(path)
		if not count and real not in keepReal:
			continue
		seen.add(real)
		kind = folderKind(path, displayPaths)
		result.append(Folder(path, kind, count, links, basename(path).lower() == MISNAMED_DISPLAY))
	result.sort(key=lambda x: (x.kind != KIND_PICON, -x.count))
	return result


def misnamedRenames(folders):
	"""(picon_lcd folder, piconlcd folder) for the picon_lcd folders whose drive has no piconlcd folder yet."""
	result = []
	for folder in folders:
		if folder.misnamed:
			target = join(dirname(folder.path), DISPLAY_NAME)
			if not exists(target):
				result.append((folder.path, target))
	return result


# the merge plan

def sameFile(a, b):
	"""True if the two files have the same bytes."""
	try:
		if stat(a).st_size != stat(b).st_size:
			return False
		with open(a, "rb") as fa, open(b, "rb") as fb:
			while True:
				x, y = fa.read(CHUNK), fb.read(CHUNK)
				if x != y:
					return False
				if not x:
					return True
	except OSError:
		return False


def _version(folder, path):
	real = realpath(path)
	st = stat(real)
	return Version(folder, real, st.st_size, st.st_mtime)


def _pictures(folder):
	"""{lower name: (name, path, is symlink)} of the picon files of a folder (dangling symlinks left out)."""
	files = {}
	with scandir(folder) as entries:
		for entry in entries:
			if entry.name.startswith(".") or not entry.name.lower().endswith(".png"):
				continue
			link = entry.is_symlink()
			if link and not exists(entry.path):
				continue
			if link or entry.is_file():
				files[entry.name.lower()] = (entry.name, entry.path, link)
	return files


def planMerge(target, sources, cancelled=None, progress=None):
	"""What a merge of the sources into target does (names compared without case: FAT drives do too)."""
	plan = Plan(target, list(sources))
	inTarget = _pictures(target) if isdir(target) else {}
	found = {}  # lower name: [(name, Version, link name in the same source or "")]
	for source in plan.sources:
		pictures = _pictures(source)
		sourceReal = realpath(source)
		for key, (name, path, link) in pictures.items():
			if cancelled and cancelled():
				return None
			plan.files += 1
			try:
				version = _version(source, path)
			except OSError:
				continue
			sibling = ""
			if link and dirname(version.path) == sourceReal and basename(version.path).lower() in pictures:
				sibling = pictures[basename(version.path).lower()][0]
			found.setdefault(key, []).append((name, version, sibling))
		if progress:
			progress(plan.files)
	for key, entries in found.items():
		if cancelled and cancelled():
			return None
		name = entries[0][0]
		versions = []
		own = None
		if key in inTarget:
			try:
				own = _version(target, inTarget[key][1])
			except OSError:
				own = None
			if own:
				name = inTarget[key][0]
				versions.append(own)
		for _name, version, _sibling in entries:
			if not any(sameFile(version.path, x.path) for x in versions):
				versions.append(version)
		if own and len(versions) == 1:
			plan.same += 1
			continue
		if len(versions) == 1:
			entryName, version, sibling = entries[0]
			if sibling and sibling.lower() != key:
				plan.links.append((entryName, version, sibling))
			else:
				plan.copies.append((entryName, version))
			continue
		plan.conflicts.append(Conflict(name, versions, own is not None))
	plan.copies.sort()
	plan.links.sort()
	plan.conflicts.sort(key=lambda x: x.name.lower())
	return plan


RULE_TARGET, RULE_NEWER = "target", "newer"


def decide(conflict, rule):
	"""Index of the version to keep: the user's choice, else the rule (target: the one of the target or the first
	other folder; newer: the newest file)."""
	if conflict.choice is not None:
		return conflict.choice
	if rule == RULE_NEWER:
		return max(range(len(conflict.versions)), key=lambda i: (conflict.versions[i].mtime, -i))
	return 0


# the merge

def backupPath(folder, stamp):
	return f"{folder.rstrip('/')}{BACKUP_MARK}{stamp}"


def newStamp(now=None):
	return strftime("%Y%m%d-%H%M%S", localtime(now))


def _copy(src, dst):
	"""Copy the file src (a symlink: its file) to dst through a temporary file."""
	tmp = f"{dst}.part"
	try:
		copy2(src, tmp)
		replace(tmp, dst)
	except OSError:
		with suppress(OSError):
			remove(tmp)
		raise


def recordPath(stamp):
	return join(MERGE_ROOT, f"{stamp}.json")


def writeRecord(record):
	makedirs(MERGE_ROOT, exist_ok=True)
	atomicWrite(recordPath(record["stamp"]), dumps(record, ensure_ascii=False, indent=1))


def readRecords():
	"""The records of the merges that can be undone, newest first."""
	records = []
	with suppress(OSError):
		for name in listdir(MERGE_ROOT):
			if not name.endswith(".json"):
				continue
			with suppress(OSError, ValueError):
				with open(join(MERGE_ROOT, name), encoding="utf-8") as f:
					record = loads(f.read())
				if isinstance(record, dict) and record.get("stamp") and record.get("target"):
					records.append(record)
	records.sort(key=lambda x: x["stamp"], reverse=True)
	return records


def removeRecord(record):
	with suppress(OSError):
		remove(recordPath(record["stamp"]))


def runMerge(plan, rule, stamp, cancelled=None, progress=None, onRename=None, extra=None):
	"""Merge as the plan says; returns the record (also written to MERGE_ROOT), None when cancelled (everything put
	back). onRename(old, new): a folder was renamed (its data folder moves with it); extra: more fields of the record.
	Raises OSError after putting back what was done."""
	target = plan.target.rstrip("/")
	record = {"stamp": stamp, "target": target, "kind": "", "sources": [], "copied": [], "replaced": [],
		"links": [], "fixed": [], "targetBackup": "", "complete": False, "config": []}
	record.update(extra or {})
	makedirs(target, exist_ok=True)
	targetBackup = backupPath(target, stamp)
	total = len(plan.copies) + len(plan.links) + len(plan.conflicts)
	done = 0

	def step():
		nonlocal done
		done += 1
		if progress and (done % 25 == 0 or done == total):
			progress(done, total)
		if done % 200 == 0:  # a crash half way: undo knows the files copied so far
			writeRecord(record)
		if cancelled and cancelled():
			raise _Cancelled()

	try:
		writeRecord(record)
		for name, version in plan.copies:
			_copy(version.path, join(target, name))
			record["copied"].append(name)
			step()
		for conflict in plan.conflicts:
			index = decide(conflict, rule)
			if index == 0 and conflict.inTarget:
				step()
				continue
			version = conflict.versions[index]
			dst = join(target, conflict.name)
			if conflict.inTarget:
				makedirs(targetBackup, exist_ok=True)
				record["targetBackup"] = targetBackup
				_keepOld(dst, join(targetBackup, conflict.name))
				record["replaced"].append(conflict.name)
			_copy(version.path, dst)
			if not conflict.inTarget:
				record["copied"].append(conflict.name)
			step()
		for name, version, sibling in plan.links:
			dst = join(target, name)
			linked = False
			if exists(join(target, sibling)) and sameFile(join(target, sibling), version.path):
				with suppress(OSError):  # FAT has no symlinks: a copy
					symlink(sibling, dst)
					linked = True
			if linked:
				record["links"].append(name)
			else:
				_copy(version.path, dst)
				record["copied"].append(name)
			step()
		# symlinks of the target into a folder that is renamed: a copy of the file instead
		sourceReals = [realpath(x) for x in plan.sources]
		for name in sorted(listdir(target)):
			path = join(target, name)
			if islink(path) and any(realpath(path).startswith(x + "/") for x in sourceReals):
				link = readlink(path)
				_copy(path, path)  # the file of the link to a temporary file, that replaces the link
				record["fixed"].append([name, link])
		writeRecord(record)
		for source in plan.sources:
			backup = backupPath(source, stamp)
			rename(source, backup)
			record["sources"].append([source.rstrip("/"), backup])
			writeRecord(record)
			if onRename:
				with suppress(Exception):
					onRename(source, backup)
	except _Cancelled:
		if not _putBack(record, onRename):
			removeRecord(record)
		return None
	except OSError:
		if not _putBack(record, onRename):
			removeRecord(record)
		raise
	record["complete"] = True
	writeRecord(record)
	return record


class _Cancelled(Exception):
	pass


def _keepOld(path, backup):
	"""Move the picon file (a symlink as it is) out of the way into the backup folder."""
	with suppress(OSError):
		if islink(backup) or exists(backup):
			remove(backup)
	rename(path, backup)


def _putBack(record, onRename=None):
	"""Undo a merge (also one that stopped half way); returns the problems (texts with the paths)."""
	problems = []
	target = record["target"]
	for source, backup in reversed(record.get("sources", [])):
		if exists(source) or islink(source):
			problems.append(source)
			continue
		try:
			rename(backup, source)
			if onRename:
				with suppress(Exception):
					onRename(backup, source)
		except OSError:
			problems.append(backup)
	for name in record.get("copied", []) + record.get("links", []):
		path = join(target, name)
		with suppress(OSError):
			if islink(path) or exists(path):
				remove(path)
	backupFolder = record.get("targetBackup") or ""
	for name in record.get("replaced", []):
		old = join(backupFolder, name)
		try:
			with suppress(OSError):
				remove(join(target, name))
			rename(old, join(target, name))
		except OSError:
			problems.append(old)
	for name, link in record.get("fixed", []):
		path = join(target, name)
		try:
			with suppress(OSError):
				remove(path)
			symlink(link, path)
		except OSError:
			problems.append(path)
	if backupFolder:
		with suppress(OSError):
			rmdir(backupFolder)
	return problems


def undoMerge(record, onRename=None):
	"""Put back the state before the merge; the record goes when nothing was left over. Returns the problems."""
	problems = _putBack(record, onRename)
	if not problems:
		removeRecord(record)
	return problems


KEEP_PARENTS = ("/usr/share/enigma2", "/etc/enigma2", "/home/root", "/var/lib", "/usr/lib")


def removeEmptyParent(folder):
	"""The folder a deleted backup was in, when it is empty now (e.g. XPicons of XPicons/picon): never a mount point,
	a folder of the first two levels (/media/hdd, /usr/share) or a folder of the image."""
	parent = dirname(folder.rstrip("/"))
	if parent.count("/") <= 2 or parent in KEEP_PARENTS or ismount(parent) or islink(parent):
		return
	with suppress(OSError):
		if not listdir(parent):
			rmdir(parent)


def deleteBackups(record):
	"""Remove the renamed folders and the replaced picons of a merge (it cannot be undone then) and a folder that is
	empty then because it only held the merged folder."""
	problems = []
	for _source, backup in record.get("sources", []):
		if isdir(backup) and not islink(backup):
			try:
				rmtree(backup)
			except OSError:
				problems.append(backup)
				continue
		elif islink(backup):
			with suppress(OSError):
				remove(backup)
		removeEmptyParent(backup)
	if record.get("targetBackup") and isdir(record["targetBackup"]):
		try:
			rmtree(record["targetBackup"])
		except OSError:
			problems.append(record["targetBackup"])
	if not problems:
		removeRecord(record)
	return problems


def backupBytes(record):
	"""The bytes of the backups of a merge (what deleting them frees)."""
	total = 0
	for folder in [x[1] for x in record.get("sources", [])] + [record.get("targetBackup") or ""]:
		if folder and isdir(folder) and not islink(folder):
			with suppress(OSError):
				with scandir(folder) as entries:
					for entry in entries:
						with suppress(OSError):
							if not entry.is_symlink():
								total += lstat(entry.path).st_size
	return total
