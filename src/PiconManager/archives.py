"""Picons out of archives and folders: backups of the plugin, picon packages of feeds (ipk), ZIP files of other
tools and the archives of picon sources (zip, tar with gzip / bzip2 / xz / zstd, ipk / deb, 7z, rar; zstd needs
Python 3.14).

readPicons(path) gives the picon names of an archive or folder, extractPicons() copies some of them into a picon
folder. Only file names are taken from an archive (never its paths), a picon is written to a temporary file first.
A symlink picon (picon packages link the service reference names to their logos) gives the file it points to.
7z and rar need the programs of the image (7za / 7z / 7zr, unrar): without them MissingTool tells the package that
has them. pngProblem() checks a picon file (downloads too)."""
from contextlib import suppress
from os import environ, listdir, makedirs, remove, replace
from os.path import basename, isdir, isfile, islink, join
from posixpath import dirname as memberDir, join as memberJoin, normpath
from shutil import rmtree, which
from subprocess import DEVNULL, PIPE, Popen, TimeoutExpired
from tarfile import open as tarOpen, TarError
from threading import get_ident
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from . import _
from .overviewtools import PNG_MAGIC

PNG_END = b"IEND\xaeB`\x82"
PNG_TAIL = 1024  # the end mark is looked for in the last bytes (a few picons have data after it)
MAX_PICON_SIDE = 4096  # bigger is no picon (and would cost the box a lot of memory)
MAX_PICON_BYTES = 8 * 1024 * 1024
MAX_LINK_BYTES = 4096  # the target of a symlink member of a ZIP file

# the file name endings of archives with picons (findBackups lists them)
ARCHIVE_ENDINGS = (".zip", ".tar", ".tgz", ".tar.gz", ".tbz", ".tbz2", ".tar.bz2", ".txz", ".tar.xz", ".tzst",
	".tar.zst", ".ipk", ".deb", ".7z", ".rar")
TOOLS = {"7z": (("7za", "7z", "7zr"), "7zip"), "rar": (("unrar",), "unrar")}  # programs, package of the feed
EXTRACT_PART = ".extract_"  # the temporary folder of a 7z / rar import in the picon folder
TOOL_TIMEOUT = 600  # seconds for the program of a 7z / rar archive
TOOL_ENV = {**environ, "LC_ALL": "C.UTF-8"}  # unrar lists and reads names in the charset of the locale
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
_MAGIC = (
	(b"PK\x03\x04", "zip"), (b"PK\x05\x06", "zip"), (b"7z\xbc\xaf\x27\x1c", "7z"), (b"Rar!\x1a\x07", "rar"),
	(b"!<arch>\n", "ar"), (b"\x1f\x8b", "tar"), (b"\xfd7zXZ\x00", "tar"), (b"BZh", "tar"), (ZSTD_MAGIC, "tar"),
)
_TAR_ERRORS = (TarError, EOFError, OSError)
_PACKAGE_PARTS = ("debian-binary", "control.tar", "data.tar")  # the members of an old ipk (a tar.gz, not an ar archive)


class ArchiveError(Exception):
	"""The archive can not be read (broken, unknown kind, no data part in a package)."""


class MissingTool(ArchiveError):
	"""A 7z or rar archive and the program for it is missing: package is the one of the feed that has it."""

	def __init__(self, kind):
		self.kind = kind
		self.package = TOOLS[kind][1]
		super().__init__(f"no program for {kind} archives (package {self.package})")


def isArchiveName(name):
	return name.lower().endswith(ARCHIVE_ENDINGS)


def archiveKind(path):
	""""folder", "zip", "tar" (also compressed), "ar" (ipk / deb), "7z", "rar" or None (unknown) by the first bytes."""
	if isdir(path):
		return "folder"
	try:
		with open(path, "rb") as f:
			head = f.read(512)
	except OSError:
		return None
	for magic, kind in _MAGIC:
		if head.startswith(magic):
			return kind
	if len(head) >= 262 and head[257:262] == b"ustar":
		return "tar"
	return None


def _tool(kind):
	return next((x for x in TOOLS[kind][0] if which(x)), None)


def pngProblem(data):
	"""What is wrong with the PNG data (the bytes of a file or its first 24 and its last bytes joined), "" when it is
	a whole picon: a PNG header with a picture size, the end mark (a download that broke off has none)."""
	if not data.startswith(PNG_MAGIC):
		return "no PNG"
	if len(data) < 36 or data[12:16] != b"IHDR":
		return "no PNG header"
	width, height = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
	if not (0 < width <= MAX_PICON_SIDE and 0 < height <= MAX_PICON_SIDE):
		return f"picture size {width}x{height}"
	if PNG_END not in data[-PNG_TAIL:]:
		return "incomplete (no PNG end)"
	return ""


def pngFileProblem(path):
	"""pngProblem() of a file (only its beginning and end are read)."""
	try:
		with open(path, "rb") as f:
			head = f.read(24)
			f.seek(0, 2)
			size = f.tell()
			f.seek(max(24, size - PNG_TAIL))
			tail = f.read()
	except OSError as e:
		return str(e)
	return pngProblem(head + tail)


def _isPicon(name):
	return name.lower().endswith(".png") and not name.startswith(".")


def _member(name):
	"""The member path without ./ and leading /."""
	return normpath(name.replace("\\", "/")).lstrip("/")


class _Part:
	"""The part of a file at offset with size, for reading in one go (the data tar of a package)."""

	def __init__(self, f, offset, size):
		self.f, self.left = f, size
		f.seek(offset)

	def read(self, size=-1):
		if size < 0 or size > self.left:
			size = self.left
		data = self.f.read(size)
		self.left -= len(data)
		return data


def _arData(f):
	"""(offset, size, name) of the data.tar.* member of an ar archive (ipk / deb)."""
	f.seek(8)
	while True:
		header = f.read(60)
		if len(header) < 60:
			raise ArchiveError(_("no picon data in the package"))
		name = header[:16].decode("ascii", "replace").strip().rstrip("/")
		try:
			size = int(header[48:58].decode("ascii").strip())
		except ValueError:
			raise ArchiveError(_("broken package")) from None
		if name.startswith("data.tar"):
			return f.tell(), size, name
		f.seek(size + (size & 1), 1)


class _TarStream:
	"""The members of a tar (or the data tar of an ipk / deb) read in one go (a compressed tar can not be read at
	random places quickly)."""

	def __init__(self, path, ar):
		self.path, self.ar = path, ar

	def __enter__(self):
		self.file = open(self.path, "rb")
		self.outer = None
		try:
			part = _arData(self.file)[:2] if self.ar else None
			self.tar = self._open(lambda: _Part(self.file, *part) if part else self._rewound())
			first = self.tar.firstmember
			if not self.ar and first and basename(first.name).startswith(_PACKAGE_PARTS):
				self.outer, self.tar = self.tar, self._inner(self.tar)
		except BaseException:
			self.__exit__()
			raise
		return self.tar

	def _inner(self, outer):
		"""The data tar inside an old ipk."""
		try:
			for info in outer:
				if basename(info.name).startswith("data.tar") and info.isfile():
					return tarOpen(fileobj=outer.extractfile(info), mode="r|*")
		except _TAR_ERRORS as e:
			raise ArchiveError(str(e)) from None
		raise ArchiveError(_("no picon data in the package"))

	def _rewound(self):
		self.file.seek(0)
		return self.file

	def _open(self, data):
		"""The tar of data() (a new reader from the start each call)."""
		try:
			return tarOpen(fileobj=data(), mode="r|*")
		except _TAR_ERRORS as e:
			if data().read(4) == ZSTD_MAGIC:  # tarfile knows zstd since Python 3.14
				raise ArchiveError(_("This image can not read zstd archives (needs Python 3.14).")) from None
			raise ArchiveError(str(e)) from None

	def __exit__(self, *args):
		for tar in (getattr(self, "tar", None), self.outer):
			with suppress(Exception):
				tar.close()
		self.file.close()


def readPicons(path, cancelled=None):
	"""{picon file name: member} of the picons of an archive or a folder (the member of a symlink picon is the file it
	points to; a file only linked from a picon of another folder, the logos of a picon package, is no picon of its
	own). Raises ArchiveError (MissingTool); cancelled() stops the program of a 7z / rar archive ({} then)."""
	kind = archiveKind(path)
	if kind == "folder":
		names = {}
		with suppress(OSError):
			for name in sorted(listdir(path)):
				if _isPicon(name) and isfile(join(path, name)):
					names[name] = join(path, name)
		return names
	if kind == "zip":
		try:
			with ZipFile(path) as archive:
				files, links = {}, {}
				for info in archive.infolist():
					if info.is_dir():
						continue
					member = _member(info.filename)
					if (info.external_attr >> 16) & 0o170000 == 0o120000:  # a symlink, its target is its content
						if info.file_size <= MAX_LINK_BYTES:
							links[member] = archive.read(info).decode("utf-8", "replace")
					else:
						files[member] = info.filename
				return _names(files, links)
		except (OSError, BadZipFile, ValueError) as e:
			raise ArchiveError(str(e)) from None
	if kind in ("tar", "ar"):
		files, links = {}, {}
		try:
			with _TarStream(path, kind == "ar") as tar:
				for info in tar:
					member = _member(info.name)
					if info.issym() or info.islnk():
						links[member] = info.linkname if info.issym() else "/" + _member(info.linkname)
					elif info.isfile():
						files[member] = member
		except _TAR_ERRORS as e:
			raise ArchiveError(str(e)) from None
		return _names(files, links)
	if kind in TOOLS:
		return {basename(x): x for x in _toolList(path, kind, cancelled) if _isPicon(basename(x))}
	raise ArchiveError(_("unknown kind of archive"))


def _names(files, links):
	"""{picon name: member file} of the files and symlinks {member: link target} of an archive."""
	targets = {}
	for member in links:
		resolved = member
		for _depth in range(8):  # a link to a link
			target = links.get(resolved)
			if target is None:
				break
			resolved = _member(target) if target.startswith("/") else _member(memberJoin(memberDir(resolved), target))
		if resolved in files:
			targets[member] = resolved
	linked = {target for member, target in targets.items() if memberDir(member) != memberDir(target)}
	names = {}
	for member in sorted(files):
		if member not in linked and _isPicon(basename(member)):
			names.setdefault(basename(member), files[member])
	for member in sorted(targets):
		if _isPicon(basename(member)):
			names.setdefault(basename(member), files[targets[member]])
	return names


def _toolList(path, kind, stop=None):
	"""The file members of a 7z or rar archive (by its program)."""
	tool = _tool(kind)
	if not tool:
		raise MissingTool(kind)
	if kind == "7z":
		output = _runTool([tool, "l", "-slt", "-sccUTF-8", path], stop)
		members, entry, started = [], {}, False
		for line in output.splitlines() + [""]:
			if line.startswith("----------"):
				started = True
			elif started and " = " in line:
				key, value = line.split(" = ", 1)
				entry[key] = value
			elif started and not line.strip() and entry:
				size = entry.get("Size", "")
				big = size.isdigit() and int(size) > MAX_PICON_BYTES  # never extracted: it could fill the drive
				if "Path" in entry and entry.get("Folder") != "+" and "D" not in entry.get("Attributes", "")[:1] and not big:
					members.append(entry["Path"])
				entry = {}
		return members
	return [x for x in _runTool([tool, "lb", "-p-", path], stop).splitlines() if x.strip()]


def _runTool(command, stop=None):
	"""The output of the program of an archive; "" when stop() ended it. Raises ArchiveError (also after TOOL_TIMEOUT)."""
	try:
		with Popen(command, stdout=PIPE, stderr=PIPE, stdin=DEVNULL, env=TOOL_ENV) as process:
			waited = 0
			while True:
				try:
					output, errors = process.communicate(timeout=1)
					break
				except TimeoutExpired:
					waited += 1
					stopped = bool(stop and stop())
					if stopped or waited >= TOOL_TIMEOUT:
						process.kill()
						process.communicate()
						if stopped:
							return ""
						raise ArchiveError(_("%s did not finish in time") % command[0]) from None
	except (OSError, ValueError) as e:
		raise ArchiveError(str(e)) from None
	if process.returncode not in (0, 1):  # 1: warnings
		lines = errors.decode("utf-8", "replace").strip().splitlines()
		raise ArchiveError(lines[-1] if lines else _("%s failed") % command[0])
	return output.decode("utf-8", "replace")


def extractPicons(path, wanted, folder, share=None, progress=None, cancelled=None):
	"""Copy picons of the archive or folder path into folder: wanted {file name in folder: member (readPicons())}.
	A member several names want is written once, the others get share(written path, path) (a symlink or a copy;
	default a copy). A picon pngProblem() finds fault with is left out. Returns {"restored", "failed", "cancelled",
	"broken": [file names], "names": [the file names written]} (runs in a thread; progress(done) now and then,
	cancelled() stops it). share() returns True when the name has its picon (also when it had it before)."""
	result = {"restored": 0, "failed": 0, "cancelled": False, "broken": [], "names": []}
	byMember = {}
	for name, member in sorted(wanted.items()):
		byMember.setdefault(member, []).append(name)
	done = [0]

	def stop():
		if cancelled and cancelled():
			result["cancelled"] = True
		return result["cancelled"]

	def write(member, data, source=None):
		"""The picon data of a member under its names; source: its file in the folder's drive, moved instead of written."""
		names = byMember.pop(member, [])
		if not names:
			return
		problem = pngProblem(data) if len(data) <= MAX_PICON_BYTES else "too big"
		if problem:
			result["failed"] += len(names)
			result["broken"].append(f"{names[0]}: {problem}")
		else:
			first = None
			for name in names:
				target = join(folder, name)
				if first is not None and share is not None:
					ok = share(first, target)
				else:
					ok = _moveFile(source, target) if source and first is None else _writeFile(target, data)
				if ok and first is None:
					first = target
				result["restored" if ok else "failed"] += 1
				if ok:
					result["names"].append(name)
		done[0] += len(names)
		if progress and (done[0] % 25 < len(names) or not byMember):
			progress(done[0])

	kind = archiveKind(path)
	if kind == "folder":
		for member in list(byMember):
			if stop():
				break
			try:
				with open(member, "rb") as f:
					data = f.read(MAX_PICON_BYTES + 1)
			except OSError:
				result["failed"] += len(byMember.pop(member))
				continue
			write(member, data)
	elif kind == "zip":
		try:
			with ZipFile(path) as archive:
				for member in list(byMember):
					if stop():
						break
					try:
						with archive.open(member) as f:
							data = f.read(MAX_PICON_BYTES + 1)
					except (OSError, BadZipFile, KeyError, RuntimeError):
						result["failed"] += len(byMember.pop(member))
						continue
					write(member, data)
		except (OSError, BadZipFile) as e:
			raise ArchiveError(str(e)) from None
	elif kind in ("tar", "ar"):
		try:
			with _TarStream(path, kind == "ar") as tar:
				for info in tar:
					if not byMember or stop():
						break
					member = _member(info.name)
					if info.isfile() and member in byMember:
						f = tar.extractfile(info)
						write(member, f.read(MAX_PICON_BYTES + 1) if f else b"")
		except _TAR_ERRORS as e:
			raise ArchiveError(str(e)) from None
	elif kind in TOOLS:
		_toolExtract(path, kind, folder, byMember, write, stop)
	else:
		raise ArchiveError(_("unknown kind of archive"))
	if not result["cancelled"]:
		result["failed"] += sum(len(x) for x in byMember.values())  # not in the archive (any more)
	if progress:
		progress(done[0])
	return result


def _toolExtract(path, kind, folder, byMember, write, stop):
	"""The wanted members of a 7z or rar archive by its program into a temporary folder next to the picons (flat: no
	paths of the archive), then into the folder."""
	tool = _tool(kind)
	if not tool:
		raise MissingTool(kind)
	tmp = join(folder, f"{EXTRACT_PART}{uuid4().hex[:8]}")
	try:
		makedirs(tmp)
		listFile = join(tmp, ".members")
		with open(listFile, "w", encoding="utf-8") as f:
			f.write("\n".join(byMember) + "\n")
		if kind == "7z":
			_runTool([tool, "e", "-y", "-scsUTF-8", "-sccUTF-8", f"-o{tmp}", path, f"@{listFile}"], stop)
		else:
			_runTool([tool, "e", "-o+", "-y", "-inul", "-scfl", path, f"@{listFile}", tmp + "/"], stop)
		for member in list(byMember):
			if stop():
				break
			source = join(tmp, basename(member))
			try:
				with open(source, "rb") as f:
					data = f.read(MAX_PICON_BYTES + 1)
			except OSError:
				continue  # counted as failed at the end
			# moved into place: the drive never holds the picons twice; a symlink of the archive is written as a file
			# (moved, it would point anywhere)
			write(member, data, None if islink(source) else source)
	finally:
		rmtree(tmp, ignore_errors=True)


def _moveFile(source, path):
	"""The file source to path (same drive; a symlink at path gets replaced, not its target). True when moved."""
	try:
		replace(source, path)
		return True
	except OSError:
		return False


def _writeFile(path, data):
	"""data into the file path (a symlink at path gets replaced, not its target). True when written."""
	tmp = f"{path}.{get_ident()}.part"
	try:
		with open(tmp, "wb") as f:
			f.write(data)
		replace(tmp, path)
		return True
	except OSError:
		with suppress(OSError):
			remove(tmp)
	return False


def downloadName(url):
	"""A file name for the download of an archive url (its last part, safe for the drive)."""
	name = basename(url.split("?", 1)[0].split("#", 1)[0].rstrip("/")) or "source"
	name = "".join(x if x.isalnum() or x in "._-" else "_" for x in name)[-80:]
	return name if isArchiveName(name) else f"{name}.archive"
