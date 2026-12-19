"""Logo sets besides the picon server: logos by channel name, saved as the picons of the channels.

PiconBrowser (piconbrowser.github.io): logos of picons/picons and extra-logos, built daily in variants (100, 220,
400 px wide, light / dark transparent or dark blue background, more styles may come). Every variant has the same file
names: channel names in utf8snp spelling (lower case); info/files.md5 lists the real files, info/files.map other
spellings (alias=file) and info/srefs.map logos by service reference (also prefixes, the longest one wins).

The variants: the list of the PiconBrowser (sets.json, built daily from the info/set.json of every set) and the 9
variants known since 11/2026 (until the list has them); without the list the repositories of their GitHub
organisation that publish GitHub Pages and are named <width>-<style>, else the 9 known variants.

PiconsUpdater (templates of gigablue-support-org on GitHub): transparent 220x132 logos named with a slug of the
channel name ("das-erste-hd"), the file list comes from the GitHub API.

OwnerPlugins (logos of Lululla / Belfagor2005 on GitHub): logos/SNP, mostly transparent 220x132 logos named like
the utf8snp picons ("daserstehd"); logos_list.txt lists them, the version of all of them is the last commit of the
folder (the tree of the 40000 logos would be 12 MB)."""
from datetime import date
from json import loads
from re import compile as re_compile, sub
from threading import Lock
from time import monotonic
from unicodedata import normalize

PB_BASE = "https://piconbrowser.github.io/"
PB_GROUP = "picons/picons"
PB_CREATOR = "PiconBrowser"
PB_SAMPLE = "prosieben.png"
PB_SIZES = (("100", "100x60"), ("220", "220x132"), ("400", "400x240"))
PB_THEMES = ("light-transparent", "dark-transparent", "dark-blue")
PB_ORG = "PiconBrowser"
PB_INDEX = f"https://raw.githubusercontent.com/{PB_ORG}/.github/sets/sets.json"  # the list of the sets
PB_REPOS = f"https://api.github.com/users/{PB_ORG}/repos?per_page=100"  # without a token: 60 requests an hour
PB_SET_ID = re_compile(r"^(\d{2,4})-([A-Za-z0-9][A-Za-z0-9._+-]*)$")  # 220-light-transparent, 220-gio-egami-19.2E
PIXEL_SIZE = re_compile(r"^\d{2,4}x\d{2,4}$")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

PU_REPO = "gigablue-support-org/templates_PiconsUpdater"
PU_URL = f"https://raw.githubusercontent.com/{PU_REPO}/master/picon_all"
PU_TREE = f"https://api.github.com/repos/{PU_REPO}/git/trees/master?recursive=1"
PU_COMMITS = f"https://api.github.com/repos/{PU_REPO}/commits?path=picon_all&per_page=1"
PU_GROUP = "PiconsUpdater"
PU_CREATOR = "gigablue-support"
PU_SAMPLE = "das-erste-hd.png"

OP_REPO = "OwnerPlugins/logos"
OP_URL = f"https://raw.githubusercontent.com/{OP_REPO}/main/logos/SNP"
OP_LIST = f"https://raw.githubusercontent.com/{OP_REPO}/main/logos_list.txt"
OP_COMMITS = f"https://api.github.com/repos/{OP_REPO}/commits?path=logos/SNP&per_page=1"
OP_GROUP = "OwnerPlugins"
OP_CREATOR = "Lululla"
OP_SAMPLE = "daserstehd.png"


def pbVariants():
	"""(name, folder url, size) of the 9 variants, e.g. ("220 light-transparent", ".../220-light-transparent", "220x132")."""
	return [(f"{width} {theme}", f"{PB_BASE}{width}-{theme}", size) for width, size in PB_SIZES for theme in PB_THEMES]


def pbSetName(setId):
	"""The shown name of a set: "220-light-transparent" -> "220 light-transparent"."""
	return setId.replace("-", " ", 1)


def isoDate(value):
	"""The date of an ISO time ("2026-12-06T05:04:12Z"), None for anything else."""
	try:
		return date.fromisoformat(str(value)[:10])
	except ValueError:
		return None


def _sortedSets(sets):
	"""By width, then set id (from the folder url: the name may be a title like "220x132 GioppyGio ...")."""
	def key(entry):
		setId = entry[1].rsplit("/", 1)[-1]
		match = PB_SET_ID.match(setId)
		return (int(match.group(1)) if match else 0, setId.lower())
	return sorted(sets, key=key)


def pbSetsFromIndex(data):
	"""([(name, folder url, size, date)] of the active sets of sets.json (see PB_INDEX), folder urls of the sets it
	lists as not active); ([], []) for no usable list. Only sets on the PiconBrowser pages: the logo lists of a set
	are read from there."""
	try:
		index = loads(data.decode("utf-8", "replace") if isinstance(data, bytes) else data)
	except ValueError:
		return [], []
	sets, retired = [], []
	for entry in index.get("sets", []) if isinstance(index, dict) else []:
		if not isinstance(entry, dict):
			continue
		setId = str(entry.get("id", ""))
		size = str(entry.get("size", "")).lower()
		url = str(entry.get("url") or f"{PB_BASE}{setId}").rstrip("/")
		if not PB_SET_ID.match(setId) or url != f"{PB_BASE}{setId}":
			continue
		if entry.get("status", "active") != "active":
			retired.append(url)
		elif PIXEL_SIZE.match(size):
			title = entry.get("title")
			sets.append((title.strip() if isinstance(title, str) and title.strip() else pbSetName(setId), url, size, isoDate(entry.get("updated"))))
	return _sortedSets(sets), retired


def pbSetsFromRepos(data):
	"""[(name, folder url, size, date)] of the repositories of the PiconBrowser organisation (GitHub API) that are
	sets: named <width>-<style>, with GitHub Pages, not archived. size "" for a width without a known size (the
	sample picon tells it); date: the last push (the daily build)."""
	try:
		repos = loads(data.decode("utf-8", "replace") if isinstance(data, bytes) else data)
	except ValueError:
		return []
	sizes = dict(PB_SIZES)
	sets = []
	for repo in repos if isinstance(repos, list) else []:
		if not isinstance(repo, dict) or not repo.get("has_pages") or repo.get("archived") or repo.get("disabled"):
			continue
		setId = str(repo.get("name", ""))
		match = PB_SET_ID.match(setId)
		if match:
			sets.append((pbSetName(setId), f"{PB_BASE}{setId}", sizes.get(match.group(1), ""), isoDate(repo.get("pushed_at"))))
	return _sortedSets(sets)


def pngSize(data):
	""""WIDTHxHEIGHT" of the first bytes (at least 24) of a PNG, "" when it is none."""
	if len(data) < 24 or data[:8] != PNG_MAGIC or data[12:16] != b"IHDR":
		return ""
	return f"{int.from_bytes(data[16:20], 'big')}x{int.from_bytes(data[20:24], 'big')}"


def pbIndexUrl(dirUrl):
	"""The list of the real files of a PiconBrowser variant (its Last-Modified is the build time of the set)."""
	return f"{dirUrl}/info/files.md5"


def puSlug(value):
	"""The PiconsUpdater file name of a channel name (getCleanFileName of the PiconsUpdater, a django slug)."""
	value = normalize("NFKD", value).replace("+", "___plus___").replace("&", "___and___")
	value = sub(r"[^\w\s-]", "", value).strip().lower()
	return sub(r"[-\s]+", "-", value)


def legacyName(value):
	return sub("[^a-z0-9]", "", value.replace("___plus___", "plus").replace("___and___", "and"))


MAX_AGE = 6 * 3600  # seconds: the lists are loaded again after that (the PiconBrowser sets are built daily)


class LogoNames:
	"""The file names of a logo source, loaded again after MAX_AGE (enigma2 runs for weeks) and after a failed load."""

	def __init__(self):
		self.lock = Lock()
		self.loadedAt = None  # monotonic() of the last load that worked
		self.files = set()  # real logo names (without .png)
		self.aliases = {}  # other spelling: logo name
		self.srefs = {}  # SERVICE_REFERENCE (upper case, "_" separated, also shorter prefixes): logo name
		self.versions = {}  # file name (with .png): md5 / git sha, changes with the file (see setindex)
		self.dirUrl = None  # the set the lists belong to (the variants of the PiconBrowser have other md5)

	def load(self, dirUrl, fetch, maxAge=MAX_AGE):
		"""Load the lists of the set dirUrl with fetch(url) -> bytes (runs in a thread); True when there are logos.
		maxAge 0: load again (a download needs the current versions; fetch revalidates with the ETag). A failed
		load keeps the lists of an earlier one of the same set (raises without them) and is tried again next time."""
		with self.lock:
			if self.dirUrl == dirUrl and self.loadedAt is not None and monotonic() - self.loadedAt < maxAge:
				return bool(self.files)
			fresh = type(self)()  # filled apart: a download may read the current lists meanwhile
			try:
				fresh.read(dirUrl, fetch)
			except Exception:
				if self.files and self.dirUrl == dirUrl:
					return True
				raise
			# a logo name is a file name: names with a path ("../x", "sub/x") would be saved outside the picon folder
			self.files = {x for x in fresh.files if x and "/" not in x and "\\" not in x and not x.startswith(".")}
			self.aliases = {k: v for k, v in fresh.aliases.items() if v in self.files}
			self.srefs = {k: v for k, v in fresh.srefs.items() if v in self.files}
			self.versions = {k: v for k, v in fresh.versions.items() if k[:-4] in self.files}
			self.dirUrl = dirUrl
			self.loadedAt = monotonic()
			return bool(self.files)

	def read(self, dirUrl, fetch):
		raise NotImplementedError

	def byRef(self, refName):
		"""The logo of a service reference picon name (1_0_19_..._0_0_0) by the reference list, the fallbacks of the
		picon renderer (namespace without sub-network, reftype 1, service type 1) and the prefixes; None without one."""
		if not self.srefs:
			return None
		fields = refName.upper().split("_")
		candidates = [refName.upper()]
		if len(fields) == 10:
			if not fields[6].endswith("0000"):
				fields[6] = f"{fields[6][:-4]}0000"
				candidates.append("_".join(fields))
			if fields[0] != "1":
				fields[0] = "1"
				candidates.append("_".join(fields))
			if fields[2] != "1":
				fields[2] = "1"
				candidates.append("_".join(fields))
		logo = next((self.srefs[x] for x in candidates if x in self.srefs), None)
		if logo:
			return logo
		parts = candidates[0].split("_")
		for end in range(min(len(parts) - 1, 9), 0, -1):  # the longest prefix first: a lookup per prefix, no list scan
			prefix = "_".join(parts[:end])
			if prefix in self.srefs:
				return self.srefs[prefix]
		return None

	def byName(self, names):
		"""The logo of the first of the channel names (utf8 / legacy SNP spellings) the source has; None without one."""
		for name in names:
			if name in self.files:
				return name
			if name in self.aliases:
				return self.aliases[name]
		return None


class PiconBrowserNames(LogoNames):
	def read(self, dirUrl, fetch):
		for line in fetch(pbIndexUrl(dirUrl)).decode("utf-8", "replace").splitlines():
			parts = line.split(None, 1)
			if len(parts) == 2 and parts[1].lstrip("*").endswith(".png"):
				name = parts[1].lstrip("*")
				self.files.add(name[:-4])
				self.versions[name] = parts[0]
		for line in fetch(f"{dirUrl}/info/files.map").decode("utf-8", "replace").splitlines():
			alias, sep, name = line.partition("=")
			if sep and name in self.files:
				self.aliases[alias] = name
		try:
			for line in fetch(f"{dirUrl}/info/srefs.map").decode("utf-8", "replace").splitlines():
				ref, sep, name = line.partition("=")
				if sep and not ref.startswith("#") and name.strip() in self.files:
					self.srefs[ref.strip().upper()] = name.strip()
		except Exception:  # optional
			pass


class PiconsUpdaterNames(LogoNames):
	def read(self, dirUrl, fetch):
		tree = loads(fetch(PU_TREE).decode("utf-8")).get("tree", [])
		prefix = "picon_all/"
		self.versions = {x["path"][len(prefix):]: x.get("sha", "") for x in tree if x.get("path", "").startswith(prefix) and x["path"].endswith(".png")}
		self.files = {x[:-4] for x in self.versions}
		for name in sorted(self.files, key=len, reverse=True):  # the shortest slug wins a legacy name
			self.aliases[legacyName(name)] = name

	def byName(self, names):
		# the names come as utf8 / legacy SNP names: their slug is the PiconsUpdater name, the legacy name an alias
		return super().byName([y for x in names for y in (puSlug(x), x)])


class OwnerPluginsNames(LogoNames):
	def read(self, dirUrl, fetch):
		version = loads(fetch(OP_COMMITS).decode("utf-8"))[0]["sha"]  # a changed folder loads all logos again
		names = fetch(OP_LIST).decode("utf-8", "replace").splitlines()
		self.files = {x[:-4] if x.endswith(".png") else x for x in (y.strip() for y in names) if x}
		self.versions = {f"{x}.png": version for x in self.files}


pbNames = PiconBrowserNames()
puNames = PiconsUpdaterNames()
opNames = OwnerPluginsNames()


def logoNames(dirUrl):
	"""The names object of the logo source of a set folder url."""
	if dirUrl.startswith(PU_URL):
		return puNames
	return opNames if dirUrl.startswith(OP_URL) else pbNames
