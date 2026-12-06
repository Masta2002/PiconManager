"""Logo sets besides the picon server: logos by channel name, saved as the picons of the channels.

PiconBrowser (piconbrowser.github.io): logos of picons/picons and extra-logos, built daily in 9 variants (100, 220,
400 px wide, light / dark transparent or dark blue background). Every variant has the same file names: channel names
in utf8snp spelling (lower case); info/files.md5 lists the real files, info/files.map other spellings (alias=file)
and info/srefs.map logos by service reference (also prefixes, the longest one wins).

PiconsUpdater (templates of gigablue-support-org on GitHub): transparent 220x132 logos named with a slug of the
channel name ("das-erste-hd"), the file list comes from the GitHub API."""
from json import loads
from re import sub
from threading import Lock
from time import monotonic
from unicodedata import normalize

PB_BASE = "https://piconbrowser.github.io/"
PB_GROUP = "picons/picons"
PB_CREATOR = "PiconBrowser"
PB_SAMPLE = "prosieben.png"
PB_SIZES = (("100", "100x60"), ("220", "220x132"), ("400", "400x240"))
PB_THEMES = ("light-transparent", "dark-transparent", "dark-blue")

PU_REPO = "gigablue-support-org/templates_PiconsUpdater"
PU_URL = f"https://raw.githubusercontent.com/{PU_REPO}/master/picon_all"
PU_TREE = f"https://api.github.com/repos/{PU_REPO}/git/trees/master?recursive=1"
PU_COMMITS = f"https://api.github.com/repos/{PU_REPO}/commits?path=picon_all&per_page=1"
PU_GROUP = "PiconsUpdater"
PU_CREATOR = "gigablue-support"
PU_SAMPLE = "das-erste-hd.png"


def pbVariants():
	"""(name, folder url, size) of the 9 variants, e.g. ("220 light-transparent", ".../220-light-transparent", "220x132")."""
	return [(f"{width} {theme}", f"{PB_BASE}{width}-{theme}", size) for width, size in PB_SIZES for theme in PB_THEMES]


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
		self.prefixes = []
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
			self.prefixes = sorted((x for x in self.srefs if x.count("_") < 9), key=len, reverse=True)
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
		return logo or next((self.srefs[x] for x in self.prefixes if candidates[0].startswith(f"{x}_")), None)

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


pbNames = PiconBrowserNames()
puNames = PiconsUpdaterNames()


def logoNames(dirUrl):
	"""The names object of the logo source of a set folder url."""
	return puNames if dirUrl.startswith(PU_URL) else pbNames
