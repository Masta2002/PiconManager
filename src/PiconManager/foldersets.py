"""The sets of a picon folder: a download with some of the bouquets keeps the set and style of the other bouquets, the
update of the picon folders loads every set again for the channels of its bouquets.

SETS_FILE in the data folder of the picon folder (datapaths, JSON): {"sets": [set, ...]}, the oldest first, a set: {"url": set url with the style,
"mode", "list", "id", "size", "name", "loaded": ISO date, "bouquets": None (all bouquets of the download settings)
or the bouquet files}. A channel in the bouquets of several sets gets the picon of the newest one. The set marker
(.piconmanager_set, plugin.py) holds the newest set as before: older versions and the screen read it; a sets file
whose newest set is not the marker (an older version downloaded since) is not used. Without a sets file the
marker is the one set of all bouquets."""
from json import dump, load
from os import remove, replace

try:
	from .datapaths import dataPath
except ImportError:  # the tests load the module on its own
	from datapaths import dataPath

SETS_FILE = ".piconmanager_sets"
SET_KEYS = ("url", "mode", "list", "id", "size", "name", "loaded")


def _valid(entry):
	return (isinstance(entry, dict) and all(isinstance(entry.get(x), str) for x in SET_KEYS)
		and (entry.get("bouquets") is None or (isinstance(entry["bouquets"], list) and all(isinstance(x, str) for x in entry["bouquets"]))))


def readSets(folder, marker):
	"""The sets of the folder, the oldest first; marker: readMarker() of the folder ([] without one)."""
	if not marker.get("mode"):
		return []
	try:
		with open(dataPath(folder, SETS_FILE), encoding="utf-8") as f:
			sets = load(f)["sets"]
		if isinstance(sets, list) and sets and all(_valid(x) for x in sets) and sets[-1]["url"] == marker["url"]:
			return [{**x, "bouquets": None if x["bouquets"] is None else sorted(x["bouquets"])} for x in sets]
	except (OSError, ValueError, KeyError, TypeError):
		pass
	loaded = marker.get("loaded")
	entry = {x: str(marker.get(x, "")) for x in SET_KEYS}
	entry["loaded"] = loaded.isoformat() if hasattr(loaded, "isoformat") else ""
	entry["bouquets"] = None
	return [entry]


def writeSets(folder, sets):
	"""Write the sets of the folder (raises OSError); one set of all bouquets needs no file (the marker holds it)."""
	path = dataPath(folder, SETS_FILE, len(sets) > 1 or bool(sets and sets[0]["bouquets"] is not None))
	if len(sets) < 2 and (not sets or sets[0]["bouquets"] is None):
		try:
			remove(path)
		except FileNotFoundError:
			pass
		return
	tmp = f"{path}.part"
	try:
		with open(tmp, "w", encoding="utf-8") as f:
			dump({"sets": sets}, f, ensure_ascii=False, indent=1)
		replace(tmp, path)
	except OSError:
		try:
			remove(tmp)
		except OSError:
			pass
		raise


def pruneSets(sets):
	"""The sets without those whose bouquets newer sets hold all (no channel gets a picon of them any more)."""
	kept = []
	covered = set()
	for entry in reversed(sets):
		if covered is None or (entry["bouquets"] is not None and set(entry["bouquets"]) <= covered):
			continue
		kept.append(entry)
		covered = None if entry["bouquets"] is None else covered | set(entry["bouquets"])
	return kept[::-1]


def _overlaps(a, b):
	return a is None or b is None or bool(set(a) & set(b))


def _covers(entry, bouquets):
	return entry["bouquets"] is None or (bouquets is not None and set(bouquets) <= set(entry["bouquets"]))


def sameSet(sets, url, bouquets):
	"""The set the channels of bouquets have their picons from, when it is url and holds them all: the newest set with
	one of the bouquets (only then the files of these channels come from that set and style); else None."""
	for entry in reversed(sets):
		if _overlaps(entry["bouquets"], bouquets):
			return entry if entry["url"] == url and _covers(entry, bouquets) else None
	return None


def addSet(sets, new):
	"""The sets after a complete download of new: the same set of these bouquets only gets the new date, else new
	is the newest set and the sets it covers are dropped."""
	same = sameSet(sets, new["url"], new["bouquets"])
	if same is not None:
		return [{**x, "loaded": new["loaded"]} if x is same else x for x in sets]
	return pruneSets(list(sets) + [new])


def remainingSets(sets, bouquets):
	"""The sets while a download of another set or style for bouquets runs: those it replaces are gone (an
	interrupted download leaves these bouquets without set, the update does not touch them)."""
	return pruneSets(list(sets) + [{"url": "", "bouquets": bouquets}])[:-1]


def ownedChannels(sets, channelsOf, key):
	"""[(set, its channels)] in the order of sets: channelsOf(bouquets) the channels of the bouquets, key(channel) the
	key that makes two channels the same; a channel belongs to the newest set with one of its bouquets."""
	claimed = set()
	result = []
	for entry in reversed(sets):
		channels = []
		for channel in channelsOf(entry["bouquets"]):
			k = key(channel)
			if k not in claimed:
				claimed.add(k)
				channels.append(channel)
		result.append((entry, channels))
	return result[::-1]
