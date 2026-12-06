"""The file index of a picon set and the manifest of a picon folder: only new and changed picons get loaded, with
one request for the index of the set instead of one request per picon.

Index: {file name: version}, the version changes when the file on the server changes:
- picon server (nginx): the directory listing of the set folder, "date time size" of every file (the file system
  of the server, not the date the uploader writes into the picon list)
- PiconBrowser: the md5 of info/files.md5
- PiconsUpdater: the git blob sha of the GitHub tree

Manifest (MANIFEST_FILE in the picon folder): for every picon the plugin saved, the file of the set, its version
and the size / time of the local file after the picon style. A picon is up to date when the set has the same
version and the local file was not changed or replaced since."""
from datetime import date
from html import unescape
from os import remove, replace, stat
from os.path import basename, isfile, islink, join
from re import compile as re_compile
from threading import Lock
from urllib.parse import unquote

MANIFEST_FILE = ".piconmanager_files"

# nginx autoindex: <a href="name.png">shown name</a>   07-Oct-2026 19:52    7868
LISTING_LINE = re_compile(r'<a href="([^"?]+)">[^<]*</a>\s+(\d{2}-\w{3}-\d{4} \d{2}:\d{2})\s+(\S+)')


def parseListing(html):
	"""{file name: "date time size"} of the PNG files of a directory listing, {} for anything else."""
	index = {}
	for href, when, size in LISTING_LINE.findall(html):
		name = unquote(unescape(href))
		# like the picon list: no names with spaces around (" .png", uploads by mistake), no hidden files
		if name.endswith(".png") and name == name.strip() and len(name) > 4 and not name.startswith(".") and "/" not in name:
			index[name] = f"{when} {size}"
	return index


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def listingDate(version):
	"""The date of a listing version ("07-Oct-2026 19:52 7868"), None for other versions (md5, sha). The month
	names of nginx are English, strptime("%b") would use the locale of the image ("Okt")."""
	try:
		day, month, year = version.split(" ", 1)[0].split("-")
		return date(int(year), MONTHS.index(month) + 1, int(day))
	except (ValueError, AttributeError):
		return None


def localState(path):
	"""(size, time) of a picon file, None for a symlink or a missing file (they are loaded again)."""
	try:
		if islink(path) or not isfile(path):
			return None
		st = stat(path)
		return st.st_size, int(st.st_mtime)
	except OSError:
		return None


class Manifest:
	"""The picons of a picon folder with the file and version of the set they come from."""

	def __init__(self, folder, load=True):
		self.path = join(folder, MANIFEST_FILE)
		self.lock = Lock()
		self.entries = {}  # saved file name: (file of the set, version, (size, time))
		self.touched = set()  # the saved names of this download
		if load:
			self.read()

	def read(self):
		try:
			with open(self.path, encoding="utf-8", errors="replace") as f:
				for line in f:
					parts = line.rstrip("\n").split("\t")
					if len(parts) == 5:
						try:
							self.entries[parts[0]] = (parts[1], parts[2], (int(parts[3]), int(parts[4])))
						except ValueError:  # a broken line: that picon is loaded again
							pass
		except OSError:
			pass

	def __len__(self):
		return len(self.entries)

	def unchanged(self, path, name, version):
		"""True when path holds the picon of the set file name in this version, as it was saved."""
		entry = self.entries.get(basename(path))
		if entry and entry[0] == name and entry[1] == version and entry[2] == localState(path):
			with self.lock:
				self.touched.add(basename(path))
			return True
		return False

	def known(self, path):
		return basename(path) in self.entries

	def record(self, path, name, version):
		state = localState(path)
		with self.lock:
			if state:
				self.entries[basename(path)] = (name, version, state)
				self.touched.add(basename(path))
			else:
				self.entries.pop(basename(path), None)

	def forget(self, path):
		with self.lock:
			self.entries.pop(basename(path), None)

	def changed(self, index):
		"""The saved picons whose file in the set index has another version (the set got a new one)."""
		return [saved for saved, (name, version, _state) in self.entries.items() if name in index and index[name] != version]

	def save(self, complete):
		"""Write the manifest; a complete download keeps only the picons of this download."""
		with self.lock:
			entries = {x: y for x, y in self.entries.items() if x in self.touched} if complete else dict(self.entries)
		tmp = f"{self.path}.part"
		try:
			if not entries:
				if isfile(self.path):
					remove(self.path)
				return
			with open(tmp, "w", encoding="utf-8") as f:
				for saved, (name, version, (size, mtime)) in sorted(entries.items()):
					if "\t" not in saved + name + version and "\n" not in saved + name + version:
						f.write(f"{saved}\t{name}\t{version}\t{size}\t{mtime}\n")
			replace(tmp, self.path)
		except OSError:
			try:
				remove(tmp)
			except OSError:
				pass
			raise


def removeManifest(folder):
	try:
		remove(join(folder, MANIFEST_FILE))
	except OSError:
		pass
