# -*- coding: utf-8 -*-
#######################################################################
# maintainer: einfall & schomi (schomi@vuplus-support.org)
# This plugin is free software, you are allowed to
# modify it (if you keep the license),
# but you are not allowed to distribute/publish
# it without source code (this version and your modifications).
# This means you also have to distribute
# source code of your modifications.
#######################################################################
# this version is complete modified by shadowrider and NaseDC
# python3 fix by jbleyel
#######################################################################
#  Thanks to vuplus-support.org for the webspace
#######################################################################
# 20250328 recode by @lululla
#######################################################################

# Built-in
from __future__ import absolute_import, division, print_function

from datetime import date
from platform import python_version
from email.utils import formatdate, mktime_tz, parsedate_tz
from os import access, listdir, readlink, remove, statvfs, symlink, utime, W_OK
from os.path import basename, dirname, exists, getmtime, getsize, isdir, isfile, islink, ismount, join, realpath
from random import choice
from re import search, sub
from shutil import copy2, rmtree
from unicodedata import normalize
from threading import current_thread, local
from uuid import uuid4

from twisted.internet import defer, threads
import requests

# Enigma2
import enigma
from enigma import (
	eListboxPythonMultiContent, eServiceCenter, eServiceReference, getDesktop, gFont,
	RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER
)
from Screens.ChannelSelection import SimpleChannelSelection, service_types_radio, service_types_tv
from Screens.ChoiceBox import ChoiceBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap, HelpableActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import (
	ConfigInteger, ConfigNothing, ConfigSelection, ConfigSubsection, ConfigText,
	ConfigYesNo, NoSave, config, getConfigListEntry
)
from Components.FileList import FileList
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.ProgressBar import ProgressBar
from Components.SelectionList import SelectionEntryComponent, SelectionList
from Components.Sources.StaticText import StaticText
from Plugins.Plugin import PluginDescriptor
from Tools.Directories import resolveFilename, SCOPE_CONFIG, SCOPE_PLUGINS

# Local/project-specific
from ServiceReference import ServiceReference
from skin import parameters

from . import _, __version__, PICON_PATHS, DEFAULT_PICON_PATH
from .compat import PY2, makeDirs, monotonic, openText, quote, replaceFile, suppress, toNative, toText, unique, unquote
from .log import CONSOLE, LOG_FILES, log, logError, logTarget
from .piconnames import correctedFileName, getInteroperableNames, interoperableName, reducedName, VTiName


# constants
pname = _("PiconManager")
pdesc = _("Manage your Picons")
pversion = __version__

picon_tmp_dir = "/tmp/piconmanager/"
picon_info_file = "picons/picon_info.txt"
picon_list_file = "zz_picon_list.txt"
USER_DEFINED = "user_defined"  # old savetopath value of a folder chosen by the user
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PROTECTED_PICONS = ("picon_default.png",)
MODE_REF, MODE_NAME, MODE_SNP = "ref", "name", "snp"
NOT_MODIFIED = "not modified"  # fetchFile(): the local picon is up to date
SET_MARKER = ".piconmanager_set"  # picon folder: the set downloaded last (url), "only changed picons" needs the same set
INSTALLED_COLOR = 0x0000d000  # list text color of the picon set the picon folder holds
REMOVED_FOLDER = "removed"  # picon folder subfolder for removed picons ("move instead of delete")
MISSING_FILE = "missing_picons.txt"  # picon folder: the channels the last complete download found no picon for
MISSING_COLOR = 0x00ff6060  # list text color of a channel without picon


def rendererPiconPath():
	"""The picon folder the picon renderer shows the picons from when no path is set ("" when there is none or it
	is not writable): openATV's renderer searches the picon folders with picons of the flash and the drives
	(searchPaths, network shares not) and keeps the one it found a picon in (getDefaultPiconPath)."""
	try:
		from Components.Renderer import Picon as piconRenderer
	except Exception:
		return ""
	paths = []
	with suppress(Exception):
		paths.append(piconRenderer.getDefaultPiconPath() or "")
	paths += [x for x in getattr(piconRenderer, "searchPaths", None) or [] if not x.startswith("/media/net")]
	return next((x.rstrip("/") for x in paths if x and isdir(x) and access(x, W_OK)), "")


def imagePiconPath():
	"""The picon folder of the image ("" when there is none): openATV's multi-path mode uses the path set for the
	infobar, its single-path mode none of the paths (the renderer searches the picon folders, see
	rendererPiconPath); VTi and others config.usage.picon_dir."""
	with suppress(Exception):
		picon = config.picon
		if picon.mode.value:
			path = getattr(picon, "set{}".format(picon.infobar.value)).path.value
			if path and path.strip("/"):
				return path.rstrip("/")
		return rendererPiconPath()
	with suppress(Exception):
		path = config.usage.picon_dir.value
		if path and path.strip("/"):
			return path.rstrip("/")
	return rendererPiconPath()


# http: the TLS handshake of the server often hangs ~10 s and gets reset (checked 2026-10), http answers at once
server_choices = [("http://picons.vuplus-support.org/", "VTi: vuplus-support.org"), ]
agents = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.10 Safari/605.1.1'}

# config declare
config.plugins.piconmanager = ConfigSubsection()
config.plugins.piconmanager.alter = ConfigInteger(default=0, limits=(0, 1000))
config.plugins.piconmanager.debug = ConfigYesNo(default=False)  # old "debug logging" switch, see logfile
config.plugins.piconmanager.logfile = ConfigSelection(default="", choices=[("", _("No")), (CONSOLE, _("Yes, to the enigma2 log"))] + [(x, _("Yes, to file %s") % x) for x in LOG_FILES])
config.plugins.piconmanager.logsize = ConfigSelection(default="2", choices=[(x, "{} MB".format(x)) for x in ("1", "2", "5", "10")])
if config.plugins.piconmanager.debug.value:  # the old switch on: the log goes to the image log folder
	config.plugins.piconmanager.logfile.value = LOG_FILES[0]
	config.plugins.piconmanager.logfile.save()
	config.plugins.piconmanager.debug.value = False
	config.plugins.piconmanager.debug.save()
config.plugins.piconmanager.savetopath = ConfigText(default=imagePiconPath() or DEFAULT_PICON_PATH, fixed_size=False)
# PiconManager 2.5 of VTi saved the drive ("/media/hdd/") and the folder name (piconname, "picon") apart; this
# version saves the whole folder: without the update the drive itself would become the picon folder
config.plugins.piconmanager.piconname = ConfigText(default="picon", fixed_size=False)
if config.plugins.piconmanager.savetopath.value in ("/usr/share/enigma2/", "/media/usb/", "/media/hdd/"):
	config.plugins.piconmanager.savetopath.value = config.plugins.piconmanager.savetopath.value + (config.plugins.piconmanager.piconname.value.strip("/") or "picon")
	config.plugins.piconmanager.savetopath.save()
	config.plugins.piconmanager.piconname.value = "picon"
	config.plugins.piconmanager.piconname.save()
config.plugins.piconmanager.saving = ConfigYesNo(default=True)
config.plugins.piconmanager.selected = ConfigText(default="All", fixed_size=False)
config.plugins.piconmanager.server = ConfigSelection(default=server_choices[0][0], choices=server_choices)
config.plugins.piconmanager.spicon = ConfigText(default="", fixed_size=False)
config.plugins.piconmanager.snpsave = ConfigSelection(default="ref", choices=[("ref", _("Service reference (all images)")), ("snp", _("Service name (SNP)")), ("vti", _("VTi name"))])
config.plugins.piconmanager.exclude_iptv = ConfigYesNo(default=False)
config.plugins.piconmanager.protected = ConfigYesNo(default=True)
config.plugins.piconmanager.exclude_radio = ConfigYesNo(default=False)
config.plugins.piconmanager.only_changed = ConfigYesNo(default=True)
config.plugins.piconmanager.move_unused = ConfigYesNo(default=False)
# unused picons: "all" counts the channels of every bouquet (IPTV and radio too), "download" those the download uses
config.plugins.piconmanager.unused_scope = ConfigSelection(default="all", choices=[("all", _("all bouquets")), ("download", _("as for the download"))])
config.plugins.piconmanager.whole_set = ConfigYesNo(default=False)
config.plugins.piconmanager.skip_lastscanned = ConfigYesNo(default=False)  # download: leave out the bouquet "Last Scanned"
# download / channel overview: a picon several channels share is saved once, the other channels get a symlink to it
config.plugins.piconmanager.symlinks = ConfigYesNo(default=True)
# OScam streamrelay channels (DVB reference with the relayed reference in the URL): the VTi picon renderer only looks
# for the reference before the URL, it gets a symlink to the picon of the relayed channel
config.plugins.piconmanager.streamrelay = ConfigYesNo(default=True)
config.plugins.piconmanager.lastdownload = ConfigText(default="", fixed_size=False)  # date of the last complete download
config.plugins.piconmanager.lastdownloadset = ConfigText(default="", fixed_size=False)  # and the picon set it loaded
# bouquet files left out (| separated, e.g. userbouquet.iptv.tv): new bouquets are used without a change of the settings
config.plugins.piconmanager.skipped_bouquets = ConfigText(default="", fixed_size=False)

# the skins below are designed for 1280x720 and get scaled to the real desktop size
SCALE = getDesktop(0).size().width() / 1280.0
LIST_ITEM_HEIGHT = int(30 * SCALE)
LIST_FONT_SIZE = int(22 * SCALE)
RT_ELLIPSIS = getattr(enigma, "RT_ELLIPSIS", 0)  # "..." at the end of a cut text (openATV), else just cut
PLUGIN_PIC = resolveFilename(SCOPE_PLUGINS, "Extensions/PiconManager/pic/")


def scaleSkin(skin):
	skin = skin.replace("{pic}", PLUGIN_PIC)
	if abs(SCALE - 1.0) < 0.01:
		return skin

	def scaleNumbers(match):
		values = (str(int(round(int(x) * SCALE))) if x.strip().isdigit() else x for x in match.group(2).split(","))
		return '{}{}"'.format(match.group(1), ",".join(values))

	skin = sub(r'((?:position|size|itemHeight)=")([^"]+)"', scaleNumbers, skin)
	return sub(r'(font="[^;"]+;)(\d+)"', scaleNumbers, skin)


def colorButtons(y, colors, x=20, step=245, widths=(200,), font=22, source=False, gap=None):
	"""Skin snippet of the color buttons: the round button picture (scaled with the skin) centered to its key_xxx label;
	source: the key_xxx texts are StaticText sources (like the skins of VTi expect them in the folder screen).
	With gap the buttons follow each other (label width + gap) instead of a fixed step. The labels do not wrap: a
	second line was cut off and moved the first one up."""
	parts = []
	left = x
	for i, color in enumerate(colors):
		width = widths[min(i, len(widths) - 1)]
		parts.append('<ePixmap position="{},{}" size="25,25" zPosition="3" pixmap="{{pic}}button_{}.png" scale="1" transparent="1" alphatest="blend" />'.format(left, y + 3, color))
		widget = 'source="key_{}" render="Label"' if source else 'name="key_{}"'
		parts.append(('<widget ' + widget + ' position="{},{}" size="{},31" font="Regular;{}" transparent="1" zPosition="3" valign="center" noWrap="1" />').format(color, left + 32, y, width, font))
		left += 32 + width + gap if gap is not None else step
	return "\n".join(parts)


def percent(done, total):
	"""done of total in percent (0-100) for a progress bar."""
	return min(100, int(done * 100 / total)) if total > 0 else 0


def formatGroup(value):
	"""The display text of a picon group ("All" translated, "+" / "_" of old group names as space / comma)."""
	return _("All") if value == "All" else str(value).replace("_", ", ").replace("+", " ")


def ensure_str(s):
	return toNative(s)


def widgetWidth(widget):
	"""The width of a shown widget, 0 before it exists."""
	instance = getattr(widget, "instance", None)
	return instance.size().width() if instance else 0


def ListEntry(entry, installed=False, listWidth=0):
	"""A list line with the text entry[0]; installed: the picon set the picon folder holds (green, "installed" note).
	listWidth: the width of the list (a skin parameter for the screen of another skin must not reach beyond it)."""
	x, y, w, h = parameters.get("PiconManagerList", (int(5 * SCALE), 0, int(1120 * SCALE), LIST_ITEM_HEIGHT))
	if listWidth:
		w = min(w, listWidth - x)
	color = (INSTALLED_COLOR, INSTALLED_COLOR) if installed else ()
	if len(entry) <= 8:  # a message line
		return [entry, (eListboxPythonMultiContent.TYPE_TEXT, x, y, w, h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER, entry[0]) + color]
	# a picon set: the name left (shortened with "..." where the image can), size / bit / date / uploader in
	# a column of their own on the right, always visible
	setName, setData = entry[8]
	if installed:
		setName = "• {}".format(setName)  # the bullet is in the usual skin fonts, the green colour says the rest
	gap = int(10 * SCALE)
	w -= int(30 * SCALE)  # room for the scrollbar (drawn inside the list, VTi too)
	dataWidth = int(w * 0.36)
	return [entry,
		(eListboxPythonMultiContent.TYPE_TEXT, x, y, w - dataWidth - gap, h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER | RT_ELLIPSIS, setName) + color,
		(eListboxPythonMultiContent.TYPE_TEXT, x + w - dataWidth, y, dataWidth, h, 0, RT_HALIGN_RIGHT | RT_VALIGN_CENTER | RT_ELLIPSIS, setData) + color]


def createPiconMenuList():
	menuList = MenuList([], enableWrapAround=True, content=eListboxPythonMultiContent)
	font, size = parameters.get("PiconManagerListFont", ('Regular', LIST_FONT_SIZE))
	menuList.l.setFont(0, gFont(font, size))
	menuList.l.setItemHeight(LIST_ITEM_HEIGHT)
	return menuList


def showPiconPixmap(widget, path):
	"""Show the picon file path in the Pixmap widget, hide the widget when that fails."""
	if path and exists(path):
		try:
			instance = widget.instance
			instance.setPixmapFromFile(path)
			if hasattr(instance, "setPixmapScale") and hasattr(enigma, "BT_SCALE"):
				instance.setPixmapScale(enigma.BT_SCALE)
			else:  # images without the scale flags (setScale is deprecated where they exist)
				instance.setScale(1)
			widget.show()
			return
		except Exception as e:
			print("[PiconManager] Error loading picon {}: {}".format(path, e))
			logError("Failed to load {}".format(path))
	widget.hide()


_threadData = local()


def httpSession():
	"""The requests session of the current thread: keeps the connection to the picon server open between
	the picons (a new connection per picon is several times slower)."""
	session = getattr(_threadData, "session", None)
	if session is None:
		session = _threadData.session = requests.Session()
		session.headers.update(agents)
	return session


def fetchData(url):
	"""Download url and return the content, raises on errors (runs in a thread)."""
	response = httpSession().get(url, timeout=(3.05, 10))
	response.raise_for_status()
	return response.content


def fetchFile(url, path, png=False, conditional=False):
	"""Download url to path (runs in a thread).

	The data goes to a temporary file first, so a failed or aborted download never leaves a broken
	picon behind and an existing symlink gets replaced instead of overwriting the shared target.
	With png=True everything that is not a PNG (error pages ...) is rejected. With conditional=True an
	existing file is only replaced when the server has a newer one (If-Modified-Since), else
	NOT_MODIFIED is returned. The file gets the Last-Modified time of the server. Returns True/False.
	"""
	headers = {}
	if conditional and isfile(path) and not islink(path):
		headers["If-Modified-Since"] = formatdate(getmtime(path), usegmt=True)
	tmp = "{}.{}.part".format(path, current_thread().ident)  # per thread: two downloads of the same file never share it
	# log: the file name (the download logs the set url and the folder once), the saved name when it differs
	fileName, savedName = unquote(url.rsplit("/", 1)[-1]), basename(path)
	if path.startswith(picon_tmp_dir):
		name = "(preview) {}".format(fileName)
	else:
		name = fileName if savedName == fileName else "{} -> {}".format(fileName, savedName)
	try:
		with httpSession().get(url, stream=True, timeout=(10, 30), headers=headers) as response:
			if response.status_code == 304 and headers:
				log("unchanged  {}".format(name))
				return NOT_MODIFIED
			lastModified = response.headers.get("Last-Modified")
			if response.status_code != 200:
				log("HTTP {}   {}".format(response.status_code, url))  # the whole url: it can be opened in a browser
				return False
			size = 0
			with open(tmp, "wb") as f:
				for chunk in response.iter_content(chunk_size=8192):
					if not chunk:
						continue
					if png and size == 0 and not chunk.startswith(PNG_MAGIC):
						log("not a PNG  {}".format(url))  # mostly an error page of the server
						break
					f.write(chunk)
					size += len(chunk)
		if size:
			if lastModified:
				with suppress(Exception):
					mtime = mktime_tz(parsedate_tz(lastModified))
					utime(tmp, (mtime, mtime))
			replaceFile(tmp, path)
			log("loaded     {} ({} B)".format(name, size))
			return True
	except Exception as e:
		log("failed     {}: {}".format(url, e))
	with suppress(EnvironmentError):
		remove(tmp)
	return False


def piconFields(serviceref):
	"""The first 10 fields of a service reference (the picon file name parts) or None."""
	fields = str(serviceref).split(":", 10)[:10]
	if len(fields) < 10:
		return None
	return fields


def piconRefName(serviceref):
	"""The service reference picon name with reftype 1 like the picon servers use it (IPTV 4097/5001/... too)."""
	fields = piconFields(serviceref)
	if not fields:
		return ""
	fields[0] = "1"
	return "_".join(fields)


def piconRefNames(serviceref):
	"""All service reference names the picon renderers try for a service (see Components/Renderer/Picon.py)."""
	fields = piconFields(serviceref)
	if not fields:
		return []
	names = ["_".join(fields)]
	if not fields[6].endswith("0000"):
		fields[6] = fields[6][:-4] + "0000"  # namespace without sub-network
		names.append("_".join(fields))
	if fields[0] != "1":
		fields[0] = "1"
		names.append("_".join(fields))
	if fields[2] != "1":
		fields[2] = "1"
		names.append("_".join(fields))
	return names


def cleanServiceName(name):
	"""The name without the control characters of the DVB (emphasis on / off)."""
	return toNative(toText(name or "").replace(u'\x80', u'').replace(u'\x86', u'').replace(u'\x87', u''))


def _snpNames(name):
	name = toText(cleanServiceName(name))
	if not name or u"SID 0x" in name or name == u"<n/a>":
		return "", ""
	utf8Name = normalize("NFKD", u"".join(c for c in name if c not in u'\\/:*?"<>|' and ord(c) > 31)).strip().rstrip(u". ").lower()  # like sanitizeFilename
	legacyName = sub(u"[^a-z0-9]", u"", utf8Name.replace(u"&", u"and").replace(u"+", u"plus").replace(u"*", u"star"))
	return toNative(utf8Name), toNative(legacyName)


def snpFileName(name):
	"""The service name picon file name (without .png) to save a picon with: the legacy name (a-z0-9) the picon
	renderers look for, the utf8 name when no letter of it is left (e.g. a Cyrillic name)."""
	utf8Name, legacyName = _snpNames(name)
	return legacyName or utf8Name


def stripQuality(name):
	return sub(r"(fhd|uhd|hd|sd|4k)$", "", name).strip()


def piconSnpNames(name):
	"""Service name picon names (utf8 / legacy SNP names) in the order the picon renderers try them."""
	utf8Name, legacyName = _snpNames(name)
	names = [utf8Name, legacyName, stripQuality(utf8Name), stripQuality(legacyName)]
	names += [toNative(normalize("NFC", toText(x))) for x in (utf8Name, stripQuality(utf8Name))]  # utf8 names as files usually store them ("ü", not "u" + diaeresis)
	return unique(x for x in names if x)


def piconLegacyNames(name):
	"""The legacy SNP names (a-z0-9 only) of a service name, with and without HD/UHD/... suffix
	("ZDF HD": zdfhd, zdf - and zd like the picon renderer strips "fhd" from "zdfhd")."""
	utf8Name, legacyName = _snpNames(name)
	return unique(x for x in (legacyName, _snpNames(stripQuality(utf8Name))[1], stripQuality(legacyName)) if x)


def getServiceList(ref):
	try:
		root = eServiceReference(str(ref))
		serviceHandler = eServiceCenter.getInstance()
		if serviceHandler is None:
			print("[PiconManager] Error: Cannot get service handler instance")
			return []
		return serviceHandler.list(root).getContent("SN", True) or []
	except Exception as e:
		print("[PiconManager] Error getting service list: {}".format(e))
		logError("service list")
		return []


def getTVBouquets():
	return getServiceList(service_types_tv + ' FROM BOUQUET "bouquets.tv" ORDER BY bouquet')


def getRadioBouquets():
	return getServiceList(service_types_radio + ' FROM BOUQUET "bouquets.radio" ORDER BY bouquet')


def iterBouquetServices(ref, allAlternatives, depth=0):
	"""Yield (serviceref, servicename) of a bouquet: markers skipped, sub bouquets followed and
	alternatives resolved (the first service like the picon renderer does, or all of them)."""
	for serviceref, servicename in getServiceList(ref):
		if not serviceref:
			continue
		flags = eServiceReference(serviceref).flags
		if flags & eServiceReference.isMarker:
			continue
		if flags & eServiceReference.isGroup:
			members = [x for x in getServiceList(serviceref) if x and x[0]]
			for member in (members if allAlternatives else members[:1]):
				yield member[0], servicename or member[1]
		elif flags & eServiceReference.isDirectory:
			if depth < 3:
				for service in iterBouquetServices(serviceref, allAlternatives, depth + 1):
					yield service
		elif servicename:
			yield serviceref, servicename


def isIptvService(serviceref):
	"""True for a stream (IPTV) service: a service type other than DVB (4097, 5001, 5002 ...) or a URL in the path
	field. IPTV bouquets often reuse the satellite reference of a channel, so the reference alone is no hint.
	HDMI-IN (8192) is a local input, not a stream."""
	fields = str(serviceref).split(":", 10)
	return fields[0] not in ("1", "8192") or (len(fields) > 10 and "%3a" in fields[10].lower())


def streamrelayRef(serviceref):
	"""The DVB reference an OScam streamrelay service relays, "" for other services (and with the setting off):
	1:0:19:6E:D:85:21:0:0:0:http%3a//127.0.0.1%3a17999/1%3a0%3a19%3a6E%3aD%3a85%3aC00000%3a0%3a0%3a0%3a:Sky Atlantic
	-> 1:0:19:6E:D:85:C00000:0:0:0:"""
	if not config.plugins.piconmanager.streamrelay.value:
		return ""
	fields = str(serviceref).split(":", 10)
	if len(fields) < 11 or fields[0] != "1":
		return ""
	# the relayed reference with or without the colon after its 10th field (bouquet editors write both)
	match = search(r"^https?://[^/]+/((?:[0-9A-Fa-f]+:){9}[0-9A-Fa-f]+)", unquote(fields[10].split(":", 1)[0]))
	return match.group(1) + ":" if match else ""


def streamrelayPiconName(serviceref):
	"""The picon file name the VTi picon renderer looks for: the fields before the URL as they are."""
	fields = piconFields(serviceref)
	return "{}.png".format("_".join(fields)) if fields else ""


def refKey(serviceref):
	"""The first 10 fields of a service reference in upper case, to compare references."""
	return ":".join(str(serviceref).strip().split(":")[:10]).upper()


def bouquetFile(bouquetRef):
	"""The file name of a bouquet reference (... FROM BOUQUET "userbouquet.favourites.tv" ...)."""
	match = search(r'FROM BOUQUET "([^"]+)"', str(bouquetRef))
	return match.group(1) if match else ""


def skippedBouquets():
	"""The bouquet files the settings leave out."""
	return {x for x in config.plugins.piconmanager.skipped_bouquets.value.split("|") if x}


def isLastScanned(bouquet):
	"""True for the bouquet of the channels found by the last scan (userbouquet.LastScanned.tv, "Last Scanned" /
	"Zuletzt gescannt")."""
	name = str(bouquet[1] or "").lower().replace(" ", "")
	return "lastscanned" in bouquetFile(bouquet[0]).lower() or name in ("lastscanned", "zuletztgescannt")


def copyPicon(source, path):
	"""Copy the picon file source to path (a symlink at path gets replaced, not its target). True when written."""
	tmp = "{}.{}.part".format(path, current_thread().ident)
	try:
		copy2(source, tmp)  # follows a symlink source, keeps the time (only changed picons)
		replaceFile(tmp, path)
		return True
	except EnvironmentError as e:
		print("[PiconManager] Error copying {} to {}: {}".format(source, path, e))
		logError("copying {} to {}".format(source, path))
		with suppress(EnvironmentError):
			remove(tmp)
	return False


def linkPicon(target, path):
	"""Make path a symlink to the picon file target of the same folder (relative link, the folder may be moved).
	A file system without symlinks (FAT) gets a copy instead. True when path was changed."""
	link = basename(target) if dirname(target) == dirname(path) else target
	if islink(path) and readlink(path) == link:
		return False
	tmp = "{}.{}.link".format(path, current_thread().ident)
	with suppress(EnvironmentError):
		remove(tmp)
	try:
		symlink(link, tmp)
		replaceFile(tmp, path)
		log("linked     {} -> {}".format(basename(path), link))
		return True
	except EnvironmentError:
		with suppress(EnvironmentError):
			remove(tmp)
	if not islink(path) and isfile(path) and getsize(path) == getsize(target) and int(getmtime(path)) == int(getmtime(target)):
		return False  # the copy of an earlier download
	if copyPicon(target, path):
		log("copied     {} <- {} (no symlinks on this drive)".format(basename(path), basename(target)))
		return True
	return False


def channelPiconNames(serviceref, servicename):
	"""The picon file names (without .png) the picon renderers look for, in their order: service reference names
	with the fallbacks, service name (SNP) names, the VTi by-name name."""
	names = piconRefNames(serviceref)
	name = cleanServiceName(servicename)
	if name and name != "<n/a>":
		names += piconSnpNames(name) + [VTiName(name)[:-4]]
	return unique(x for x in names if x)


def channelPicon(files, serviceref, servicename):
	"""The file name of the picon a renderer shows for a channel ("" without picon); files: the names of the folder."""
	return next(("{}.png".format(x) for x in channelPiconNames(serviceref, servicename) if "{}.png".format(x) in files), "")


def isRefPicon(fileName):
	"""True for a service reference picon name (1_0_19_2B66_3F3_1_C00000_0_0_0.png)."""
	return bool(search(r"^[0-9A-Fa-f]+(_[0-9A-Fa-f]+){9}", fileName))


def piconTargetName(fmt, serviceref, servicename):
	"""The picon file name of a channel in a name format ("ref", "snp", "vti"); "" when the channel has none."""
	if fmt == "ref":
		names = piconRefNames(serviceref)
		return "{}.png".format(names[0]) if names else ""
	name = cleanServiceName(servicename)
	if not name or name == "<n/a>" or "SID 0x" in name:
		return ""
	if fmt == "vti":
		return VTiName(name)
	snpName = snpFileName(name)
	return "{}.png".format(snpName) if snpName else ""


def allBouquets(withRadio=None):
	"""(bouquetref, name) of the TV bouquets and, unless the settings exclude radio, the radio bouquets."""
	if withRadio is None:
		withRadio = not config.plugins.piconmanager.exclude_radio.value
	return getTVBouquets() + (getRadioBouquets() if withRadio else [])


def bouquetFileRefs(extensions, skipped=()):
	"""refKey() of every service a bouquet file (extensions: ".tv", ".radio") of the config folder holds (hidden
	ones included), without the bouquet files skipped."""
	folder = resolveFilename(SCOPE_CONFIG)
	refs = set()
	for name in listdir(folder):
		if name.startswith(("userbouquet.", "subbouquet.")) and name.endswith(extensions) and name not in skipped:
			with suppress(EnvironmentError), openText(join(folder, name)) as f:
				refs.update(refKey(line[9:]) for line in f if line.startswith("#SERVICE "))
	return refs


def protectedServices(extensions, skipped=()):
	"""(serviceref, servicename) of the parental control blacklist services a bouquet holds: with "hide
	blacklisted services" the service lists leave them out, their picons are needed all the same."""
	try:
		with openText(resolveFilename(SCOPE_CONFIG, "blacklist")) as f:
			refs = [x.strip() for x in f if x.strip() and "FROM BOUQUET" not in x]
	except EnvironmentError:
		return []
	if not refs:
		return []
	inBouquets = bouquetFileRefs(extensions, skipped)
	return [(ref, cleanServiceName(ServiceReference(ref).getServiceName())) for ref in refs if refKey(ref) in inBouquets]


LOGGED_SETTINGS = ("savetopath", "server", "selected", "creator", "size", "bit", "alter", "saving", "skipped_bouquets",
	"exclude_iptv", "exclude_radio", "skip_lastscanned", "protected", "whole_set", "only_changed", "snpsave", "symlinks", "streamrelay", "unused_scope", "move_unused",
	"spicon", "lastdownload", "logsize")


def imageInfo():
	"""Image name, version, build and box of /etc/image-version (OE-A images), else the version line of /etc/issue."""
	with suppress(EnvironmentError), openText("/etc/image-version") as f:
		values = dict(line.strip().split("=", 1) for line in f if "=" in line)
		if values:
			return " ".join(values.get(x, "") for x in ("distro", "imageversion", "imagebuild", "box_type")).strip()
	with suppress(EnvironmentError), openText("/etc/issue") as f:
		lines = [x.replace("\\n", "").replace("\\l", "").strip() for x in f if x.strip()]
		return lines[1] if len(lines) > 1 else lines[0]
	return "unknown image"


def logSettings(channels):
	"""Log the settings and the channel count."""
	if not logTarget():
		return
	items = config.plugins.piconmanager.content.items  # the filter settings exist once the picon list was loaded
	log("settings: " + ", ".join("{}={!r}".format(x, items[x].value) for x in LOGGED_SETTINGS if x in items))
	log("{} channels in the bouquets the download uses".format(channels))


def logStart(channels):
	"""Log header of a plugin start: versions, settings, channels."""
	if logTarget():
		log("===== PiconManager {} | {} | Python {} =====".format(pversion, imageInfo(), python_version()))
		logSettings(channels)


def buildChannellist(allAlternatives=False, asDownload=True):
	"""(serviceref, servicename) of the services of the bouquets chosen in the settings, without the IPTV / radio
	services when the settings exclude them; with asDownload=False the services of every bouquet. A streamrelay
	service is no IPTV service, the relayed DVB service follows it (its picon is the one the streamrelay one links to)."""
	channellist = []
	seen = set()
	excludeIptv = asDownload and config.plugins.piconmanager.exclude_iptv.value
	withRadio = not (asDownload and config.plugins.piconmanager.exclude_radio.value)
	skipped = skippedBouquets() if asDownload else set()
	try:
		bouquets = [x for x in allBouquets(withRadio) if x and x[0]]
		if asDownload and config.plugins.piconmanager.skip_lastscanned.value:
			skipped |= {bouquetFile(x[0]) for x in bouquets if isLastScanned(x)}
		bouquets = [x for x in bouquets if bouquetFile(x[0]) not in skipped]
		print("[PiconManager] Using {} bouquets".format(len(bouquets)))
		services = []
		for bouquet in bouquets:
			services.extend(iterBouquetServices(bouquet[0], allAlternatives))
		if config.plugins.piconmanager.protected.value:
			services.extend(protectedServices((".tv", ".radio") if withRadio else (".tv",), skipped))
		for serviceref, servicename in services:
			relayed = streamrelayRef(serviceref)
			if excludeIptv and not relayed and isIptvService(serviceref):
				continue
			for ref in (serviceref, relayed):
				if ref and refKey(ref) not in seen:
					seen.add(refKey(ref))
					channellist.append((ref, servicename))
		print("[PiconManager] Built channel list with", len(channellist), "entries")
	except Exception as e:
		print("[PiconManager] Critical error building channel list: {}".format(e))
		logError("building the channel list")
	return channellist


def detectSetMode(groupName, creator, folder):
	"""MODE_NAME for VTi by-name sets (group "by Name"), MODE_SNP for service name picon sets ("SNP" as a word
	in creator or folder), else MODE_REF."""
	if "by name" in groupName.lower():
		return MODE_NAME
	if search(r"(?<![a-z])snp(?![a-z])", "{} {}".format(creator, folder).lower()):
		return MODE_SNP
	return MODE_REF


def nameIndex(pairs):
	"""{key: [names]} of (key, name) pairs. Names with the same key are spellings of one logo ("SAT.1",
	"Sat 1"). Keys without a letter are left out: "3" is all that is left of "БНТ 3"."""
	index = {}
	for key, name in pairs:
		if key and not key.isdigit():
			index.setdefault(key, []).append(name)
	return index


def pickName(candidates, channelName):
	"""The candidate spelled like the channel (case ignored), else the first; None without candidates."""
	if not candidates:
		return None
	lower = channelName.lower()
	return next((x for x in candidates if x.lower() == lower), candidates[0])


def piconSetMode(item):
	"""The mode of a picon list entry (MODE_REF / MODE_NAME / MODE_SNP)."""
	return item[7]


def listPiconName(line):
	"""The picon name (without .png) of a zz_picon_list.txt line, "" for other lines.
	Some lists name the picons .txt, the server has them as .png."""
	name = line.strip()
	return name[:-4] if name.endswith((".png", ".txt")) else ""


def loadPiconNames(listUrl, list_file, withReduced=False):
	"""Picon names (without .png) of a picon set from its zz_picon_list.txt, a cached copy in
	list_file first, and their reduced names (only by-name sets need them) (runs in a thread)."""
	nameList = []
	reducedList = []
	try:
		if exists(list_file):
			with openText(list_file) as f:
				content = f.read()
		else:
			content = ensure_str(fetchData(listUrl))
		for line in content.splitlines():
			name = listPiconName(line)
			if name:
				nameList.append(name)
				if withReduced:
					reducedList.append(reducedName(name))
	except Exception as e:
		print("[PiconManager] Error loading picon list: {}".format(e))
		logError("loading the picon name list")
	return nameList, reducedList


def screenHeader(name, title, showTitle=True):
	"""Start of a borderless screen; showTitle: the screen title top right (a borderless window has no title bar,
	so in every skin without its own layout of the screen the title was missing)."""
	header = '<screen name="{}" title="{}" position="center,center" size="1160,700" flags="wfNoBorder">'.format(name, title)
	if showTitle:
		header += '\n\t\t<widget source="Title" render="Label" position="740,8" size="400,45" font="Regular;28" foregroundColor="#00fba207" halign="center" valign="center" transparent="1" zPosition="3" />'
	return header


class PiconManagerScreen(Screen, HelpableScreen):
	# the plugin name and version top left (showTitle(), also the window title); the preview picon fills the top right
	# corner; the download progress below the filters (with the percent it reached, also of a cancelled download)
	skin = scaleSkin(screenHeader("PiconManager", "PiconManager", showTitle=False) + """
		<widget name="pmtitle" position="20,4" size="690,36" font="Regular;26" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" valign="center" noWrap="1" />
		<widget name="piconpath" position="20,44" size="190,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="piconpath2" position="210,44" size="500,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="piconspace" position="20,72" size="350,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="piconcount" position="380,72" size="335,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="picondownload" position="20,100" size="350,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="piconerror" position="380,100" size="335,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="lastdownload" position="740,258" size="400,54" font="Regular;18" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" noWrap="1" />
		<widget name="spiconname" position="20,128" size="190,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="spicon" position="210,128" size="503,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="selectedname" position="20,158" size="160,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="selected" position="180,158" size="210,28" noWrap="1" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="sizename" position="390,158" size="220,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="size" position="615,158" size="100,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="creatorname" position="20,188" size="160,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="creator" position="180,188" size="210,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="bitname" position="390,188" size="220,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="bit" position="615,188" size="100,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconslider" position="20,226" size="260,22" borderWidth="1" borderColor="#00f8f2e6" foregroundColor="#00fba207" transparent="1" zPosition="3" />
		<widget name="piconpercent" position="288,222" size="70,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" valign="center" />
		<widget name="altername" position="360,220" size="250,30" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="alter" position="615,220" size="100,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconslidername" position="20,254" size="690,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<eLabel position="736,6" size="408,2" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="736,252" size="408,2" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="736,6" size="2,248" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="1142,6" size="2,248" backgroundColor="#00f8f2e6" zPosition="4" />
		<widget name="picon" position="740,10" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#0000000" alphatest="blend" />
		<widget name="list" position="10,315" size="1130,330" zPosition="3" foregroundColor="#00ffffff" foregroundColorSelected="#00fff000" scrollbarMode="showOnDemand" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), x=10, widths=(165, 110, 165, 245), font=18, gap=8) + """
		<ePixmap position="896,650" size="47,35" zPosition="3" pixmap="{pic}button_info.png" transparent="1" alphatest="on" />
		<ePixmap position="946,650" size="47,35" zPosition="3" pixmap="{pic}button_epg.png" transparent="1" alphatest="on" />
		<ePixmap position="996,650" size="47,35" zPosition="3" pixmap="{pic}button_menu.png" transparent="1" alphatest="on" />
		<ePixmap position="1046,650" size="47,35" zPosition="3" pixmap="{pic}button_channel.png" transparent="1" alphatest="on" />
		<ePixmap position="1096,650" size="47,35" zPosition="3" pixmap="{pic}button_help.png" transparent="1" alphatest="on" />
	</screen>""")

	def __init__(self, session):
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.server_url = config.plugins.piconmanager.server.value
		self.picondir = config.plugins.piconmanager.savetopath.value.rstrip("/")
		if not self.picondir or self.picondir == USER_DEFINED:
			self.picondir = imagePiconPath() or DEFAULT_PICON_PATH
		self.piconfolder = join(self.picondir, '')
		self.piconlist = []
		self.tried_mirrors = []
		self.group_list = []
		self.creator_list = []
		self.size_list = []
		self.bit_list = []
		self.picon_files = []
		self.prev_sel = None
		self.selectedSetId = ""
		self.selectedDirUrl = ""
		self.picon_list_file = ""
		self.downloadPiconPath = ""
		self.countload = 0
		self.counterrors = 0
		self.countskipped = 0
		self.countunchanged = 0
		self.countlinked = 0
		self.notFound = []
		self.setUrl = ""
		self.conditional = False
		self.total_downloads = 0
		self.lastProgressUpdate = 0.0
		self.cancelled = False
		self.progressDialog = None
		self.finishedMessage = None
		self.nameSet = set()
		self.fullNames = {}
		self.reducedNames = {}
		self.downloading = False
		self.closed = False
		self['piconpath'] = Label(_("Picon folder: "))
		self['piconpath2'] = Label(self.piconfolder)
		self['piconspace'] = Label("")
		self['piconcount'] = Label(_("Reading Channels..."))
		self['picondownload'] = Label(_("Picons loaded: "))
		self['piconerror'] = Label(_("Picons not found: "))
		self['piconslidername'] = Label()  # state of the last download below its progress bar
		self['piconpercent'] = Label()  # the percent in the progress bar
		self['pmtitle'] = Label()
		self['lastdownload'] = Label()
		self['selectedname'] = Label(_("Show group: "))
		self['selected'] = Label()
		self['creatorname'] = Label(_("Creator: "))
		self['creator'] = Label()
		self['sizename'] = Label(_("Size: "))
		self['size'] = Label()
		self['bitname'] = Label(_("Color depth: "))
		self['bit'] = Label()
		self['altername'] = Label(_("Not older than X days: "))
		self['alter'] = Label(str(config.plugins.piconmanager.alter.value))
		self['spiconname'] = Label(_("Standard picon: "))
		self['spicon'] = Label()
		self.chlist = buildChannellist()
		logStart(len(self.chlist))
		self.getFreeSpace()
		self.countchlist = len(self.chlist)
		self.activityslider = ProgressBar()
		self["piconslider"] = self.activityslider
		self["piconslider"].hide()
		self['key_red'] = Label(_("Select drive"))
		self['key_green'] = Label(_("Download picons"))
		self['key_yellow'] = Label(_("Select path"))
		self['key_blue'] = Label(_("Remove unused picons"))
		self['picon'] = Pixmap()
		self["OkCancelActions"] = HelpableActionMap(
			self, "OkCancelActions",
			{
				"ok": (self.keyOK, _("Show random Picon")),
				"cancel": (self.keyCancel, _("Exit")),
			},
			-2
		)

		self["SetupActions"] = HelpableActionMap(
			self, "SetupActions",
			{
				"1": (self.sel_creator_back, _("Previous picon creator")),
				"3": (self.sel_creator_next, _("Next picon creator")),
				"4": (self.sel_size_back, _("Previous picon size")),
				"6": (self.sel_size_next, _("Next picon size")),
				"7": (self.sel_bit_back, _("Previous color depth")),
				"9": (self.sel_bit_next, _("Next color depth")),
			}
		)

		self["MenuActions"] = HelpableActionMap(
			self, "MenuActions",  # VTi maps MENU in EPGSelectActions to "input_date_time", not to "menu"
			{
				"menu": (self.settings, _("More selections")),
			},
			-2
		)
		self["EPGSelectActions"] = HelpableActionMap(
			self, "EPGSelectActions",
			{
				"nextService": (self.sel_satpos_next, _("Next Group")),
				"prevService": (self.sel_satpos_back, _("Previous Group")),
				"nextBouquet": (self.sel_satpos_next, _("Next Group")),
				"prevBouquet": (self.sel_satpos_back, _("Previous Group")),
				"info": (self.set_picon, _("Set / clear standard Picon")),  # VTi: the EPG key of Vu+ remotes sends KEY_INFO
				"epg": (self.set_picon, _("Set / clear standard Picon")),
				"red": (self.changeDrive, _("Select drive")),
				"timerAdd": (self.downloadPicons, _("Download picons")),
				"yellow": (self.keyYellow, _("Select path")),
				"blue": (self.showPiconRemover, _("Open picon remover")),
			},
			-2
		)
		self.channelMenuList = createPiconMenuList()
		self.showTitle()
		self['list'] = self.channelMenuList
		self['list'].onSelectionChanged.append(self.showPic)
		self.keyLocked = True
		self.piconTempDir = picon_tmp_dir
		try:
			makeDirs(self.piconTempDir)
		except EnvironmentError as e:
			print("[PiconManager] Error creating {}: {}".format(self.piconTempDir, e))
			logError("creating {}".format(self.piconTempDir))
		self.onLayoutFinish.append(self.getPiconList)
		self.onClose.append(self.__onClose)

	def __onClose(self):
		self.closed = True

	def selectedMediaFile(self, res):
		if res is not None:
			try:
				self.picondir = res.rstrip('/') or "/"
				self.piconfolder = join(self.picondir, '')
				makeDirs(self.picondir)
				self['piconpath2'].setText(self.piconfolder)
				self.getFreeSpace()
				self.refreshList()  # the set the new folder holds
				print("[PiconManager] New Path: {}".format(self.piconfolder))
			except Exception as e:
				print("[PiconManager] Path selection failed: {}".format(e))
				self.session.open(
					MessageBox,
					_("Error selecting path:") + "\n{}".format(e),
					MessageBox.TYPE_ERROR
				)

	def showPiconRemover(self):
		if self.downloading:
			return
		self.session.openWithCallback(
			self.afterRemoval,
			PicRemoverScreen,
			self.piconfolder
		)

	def afterRemoval(self, result=None):
		self.getFreeSpace()

	def settings(self):
		if self.piconlist and self.group_list and not self.keyLocked:
			self.session.openWithCallback(self.settingsClosed, pm_conf)

	def settingsClosed(self, *args):
		"""Rebuild the channel list (the IPTV setting may have changed), then filter the picon list."""
		self.chlist = buildChannellist()
		self.countchlist = len(self.chlist)
		self['piconcount'].setText("{} {}".format(_('Channels:'), self.countchlist))
		if args and args[4]:  # saved
			logSettings(self.countchlist)
		self.makeList(*args)

	def set_picon(self):
		if self.keyLocked:
			return
		if config.plugins.piconmanager.spicon.value == "":
			self.session.openWithCallback(self.got_picon, SimpleChannelSelection, _("Select service for preferred picon"))
		else:
			self.got_picon()

	def showStandardPicon(self, serviceName):
		"""The channel of the preview picon (INFO); without one its label is hidden too (a lone label, in skins
		with the label beside the picon only half readable)."""
		self["spicon"].setText(serviceName)
		if serviceName:
			self["spiconname"].show()
		else:
			self["spiconname"].hide()

	def got_picon(self, service=""):
		if service is None:  # channel selection cancelled
			return
		service_name = ""

		if isinstance(service, eServiceReference):
			service_name = ServiceReference(service).getServiceName()
			service2 = service.toString()
			for channel in self.chlist:
				if channel[0] == service2:
					service_name = channel[1]
					break
			config.plugins.piconmanager.spicon.value = "{}.png|{}".format(piconRefName(service2), service_name)
		else:
			config.plugins.piconmanager.spicon.value = ""

		config.plugins.piconmanager.spicon.save()
		self.showStandardPicon(service_name)
		with suppress(EnvironmentError):  # the cached previews show the old standard picon
			rmtree(self.piconTempDir)
		with suppress(EnvironmentError):
			makeDirs(self.piconTempDir)
		self.showPic()  # the preview of the selected set again; the list and the cursor stay

	def sel_creator_next(self):
		self.change_filter_mode(+1, 0)

	def sel_creator_back(self):
		self.change_filter_mode(-1, 0)

	def sel_bit_next(self):
		self.change_filter_mode(+1, 1)

	def sel_bit_back(self):
		self.change_filter_mode(-1, 1)

	def sel_size_next(self):
		self.change_filter_mode(+1, 2)

	def sel_size_back(self):
		self.change_filter_mode(-1, 2)

	def sel_satpos_next(self):
		self.change_filter_mode(+1, 3)

	def sel_satpos_back(self):
		self.change_filter_mode(-1, 3)

	def change_filter_mode(self, direction, filter_type):
		# the filter config entries and lists exist once the picon list is loaded
		if self.keyLocked or not self.piconlist:
			return

		def formatValue(x):
			return _("All") if x == "All" else str(x)

		filter_configs = {
			0: ('creator', self.creator_list, 'creator', formatValue),
			1: ('bit', self.bit_list, 'bit', formatValue),
			2: ('size', self.size_list, 'size', formatValue),
			3: ('selected', self.group_list, 'selected', formatGroup)
		}
		config_name, current_list, widget, formatter = filter_configs[filter_type]
		if not current_list:
			return
		config_entry = getattr(config.plugins.piconmanager, config_name)

		try:
			idx = (current_list.index(config_entry.value) + direction) % len(current_list)
		except ValueError:
			idx = 0

		new_value = current_list[idx]
		config_entry.value = new_value
		self[widget].setText(formatter(new_value))
		if config.plugins.piconmanager.saving.value:
			config_entry.save()

		self.refreshList()

	def getFreeSpace(self):
		path = self.picondir
		while not exists(path):  # not created yet: show the space of the drive it will be created on
			parent = dirname(path)
			if parent == path:
				break
			path = parent
		if not access(path, W_OK):
			self['piconspace'].setText(_("No Write Permissions!"))
			return

		try:
			stat = statvfs(path)
			free_bytes = stat.f_frsize * stat.f_bavail

			if free_bytes >= 1024**3:  # 1 GB
				free_space = round(free_bytes / 1024**3, 1)
				unit = "GB"
			else:
				free_space = round(free_bytes / 1024**2, 1)
				unit = "MB"

			self['piconspace'].setText(
				_("Free space:") + " {} {}".format(free_space, unit)
			)

		except EnvironmentError as e:
			self['piconspace'].setText(
				_("Free space: error - {error}").format(error=e)
			)

	def showPic(self):
		self["picon"].hide()

		current_item = self['list'].getCurrent()
		if not self.piconlist or not current_item or len(current_item[0]) < 6:
			return

		sampleUrl = current_item[0][2]
		previewUrl = sampleUrl
		parts = config.plugins.piconmanager.spicon.value.split('|')
		if parts[0]:  # standard picon set: show it instead of the sample picon of the set
			mode = piconSetMode(current_item[0])
			if mode == MODE_NAME and len(parts) > 1:
				name = VTiName(parts[1])
			elif mode == MODE_SNP and len(parts) > 1:
				legacyNames = piconLegacyNames(parts[1])
				name = "{}.png".format(legacyNames[0]) if legacyNames else ""
			else:
				name = parts[0]
			if name:
				previewUrl = "{}/{}".format(current_item[0][1], quote(name))

		self.downloadPiconPath = join(self.piconTempDir, "{}.png".format(current_item[0][4]))
		if exists(self.downloadPiconPath):
			self.showPiconFile(self.downloadPiconPath)
		else:
			self.downloadPreview(previewUrl, self.downloadPiconPath, sampleUrl if previewUrl != sampleUrl else None)

	def downloadPreview(self, url, path, fallbackUrl=None):
		"""Download and show a preview picon, fallbackUrl (the sample picon) when the set does not have url."""
		def done(ok):
			# the selection may have changed while downloading
			if self.closed or path != self.downloadPiconPath:
				return
			if ok:
				self.showPiconFile(path)
			elif fallbackUrl:
				self.downloadPreview(fallbackUrl, path)
			else:
				self.dataError(url)

		threads.deferToThread(fetchFile, url, path, True).addCallback(done)

	def getPiconList(self):
		print("[PiconManager] Started fetching picon list...")
		self.keyLocked = True

		self['piconcount'].setText("{} {}".format(_('Channels:'), self.countchlist))

		self['selected'].setText(formatGroup(config.plugins.piconmanager.selected.value))

		spicon_value = config.plugins.piconmanager.spicon.value
		if spicon_value:
			parts = spicon_value.split('|')
			display_text = parts[1] if len(parts) > 1 else parts[0]
		else:
			display_text = ""
		self.showStandardPicon(display_text)

		url = "{}{}".format(self.server_url, picon_info_file)
		print("[PiconManager] Server: {}".format(self.server_url))
		log("picon list: {}".format(url))
		self.listStart = monotonic()

		loading_entry = ListEntry((_("Loading, please wait..."),))
		self.channelMenuList.setList([loading_entry])

		d = threads.deferToThread(fetchData, url)
		d.addCallback(self.parsePiconList)
		d.addErrback(self.dataError2)

	def parsePiconList(self, data):
		if self.closed:
			return
		print("[PiconManager] Parsing picon list...")

		self.size_list = ["All"]
		self.bit_list = ["All"]
		self.creator_list = ["All"]
		self.piconlist = []
		self.group_list = ["All"]

		data = cleanServiceName(ensure_str(data))  # as text: on Python 2 the bytes \x86 / \x87 are parts of letters
		picon_data = [line for line in data.splitlines() if line and not line.startswith('<meta')]

		for picon_info in picon_data:
			info_list = picon_info.split(';')
			if len(info_list) < 9:
				continue

			# Extract picon info: folder;sample picon;date;name;group;creator;color depth;size;uploader
			dirUrl = self.server_url + quote(info_list[0].strip().strip("/"), safe="/")
			picUrl = "{}/{}".format(dirUrl, quote(info_list[1].strip()))
			listUrl = "{}/{}".format(dirUrl, picon_list_file)
			p_creator = info_list[5]
			p_bit = info_list[6].replace(' ', '').lower().replace('bit', ' bit')
			p_size = info_list[7].replace(' ', '').lower()
			p_pos = info_list[4]
			try:
				day, month, year = info_list[2].strip().split(".")
				p_date = date(int(year), int(month), int(day))
			except ValueError:
				p_date = None

			for item, target_list in [
				(p_size, self.size_list),
				(p_bit, self.bit_list),
				(p_creator, self.creator_list),
				(p_pos, self.group_list)
			]:
				if item not in target_list:
					target_list.append(item)

			setName = "{} | {} - {}".format(p_pos, p_creator, info_list[3])
			setData = "{} | {} | {} | {}".format(p_size, p_bit, info_list[2], info_list[8])
			# entry: (text, folder URL, sample picon URL, filter values, id, picon list URL, date, mode,
			# (list columns: name, size / bit / date / uploader))
			self.piconlist.append((
				"{} | {}".format(setName, setData), dirUrl, picUrl,
				(p_creator, p_size, p_bit, p_pos),
				str(uuid4()), listUrl, p_date, detectSetMode(p_pos, p_creator, info_list[0]),
				(setName, setData)
			))

		if not self.piconlist:
			self.dataError2(None)
			return

		for lst in [self.size_list, self.bit_list, self.creator_list, self.group_list]:
			lst[1:] = sorted(lst[1:])  # "All" stays first
		self.piconlist.sort(key=lambda x: x[0].lower())
		log("picon list: {} sets, {} characters in {:.1f} s".format(len(self.piconlist), len(data), monotonic() - self.listStart))

		self._update_config_selections()

		self.keyLocked = False
		self.refreshList()

	def _update_config_selections(self):
		"""Update configuration selections while preserving current values."""
		# ConfigSubsection raises KeyError (not AttributeError) on some images, so hasattr() can not be used
		items = config.plugins.piconmanager.content.items
		for attr, source_list, display in (('bit', self.bit_list, str), ('size', self.size_list, str), ('creator', self.creator_list, str), ('selected', self.group_list, formatGroup)):
			prev_value = items[attr].value if attr in items else None
			choices = [("All", _("All"))] + [(x, display(x)) for x in source_list if x != "All"]
			# the new element gets its saved value from the settings file (ConfigSubsection.__setattr__)
			setattr(config.plugins.piconmanager, attr, ConfigSelection(default="All", choices=choices))
			if prev_value and prev_value in source_list:
				getattr(config.plugins.piconmanager, attr).value = prev_value
		self.showFilterTexts()

	def showFilterTexts(self):
		"""Show the filter values (group, creator, size, color depth, age) of the settings in the screen."""
		for attr in ('creator', 'size', 'bit'):
			value = getattr(config.plugins.piconmanager, attr).value
			self[attr].setText(_("All") if value == "All" else str(value))
		self['selected'].setText(formatGroup(config.plugins.piconmanager.selected.value))
		self['alter'].setText(str(config.plugins.piconmanager.alter.value))

	def installedSet(self):
		"""The url of the picon set downloaded last into the picon folder ("" when unknown)."""
		with suppress(EnvironmentError), openText(join(self.piconfolder, SET_MARKER)) as f:
			return f.read().strip()
		return ""

	def refreshList(self):
		"""Filter the picon list again with the settings (keeps the server)."""
		if self.piconlist:
			self.makeList(
				config.plugins.piconmanager.creator.value,
				config.plugins.piconmanager.size.value,
				config.plugins.piconmanager.bit.value,
				self.server_url,
				True,
				False,
				config.plugins.piconmanager.alter.value
			)

	def showTitle(self):
		"""Plugin name and version, with the date of the last complete picon download; the date and the set also
		below the preview picon (the plugin skin has no title bar)."""
		title = "{}   {} {}".format(pname, _('V'), pversion)
		lastDate = config.plugins.piconmanager.lastdownload.value
		if lastDate:
			title += "   (" + _("Last download:") + " {})".format(lastDate)
		self.setTitle(title)
		self["pmtitle"].setText("{}   {} {}".format(pname, _("V"), pversion))
		# the set: "satellites | creator - name | size | bit | date | uploader": the date of the download and the size
		# on the first line, only the set name on the second (the whole entry needs three lines)
		fields = config.plugins.piconmanager.lastdownloadset.value.split(" | ")
		first = _("Last download:") + " {}".format(lastDate) if lastDate else ""
		if first and len(fields) > 2:
			first += " | {}".format(fields[2])
		setName = fields[1] if len(fields) > 1 else fields[0]
		self["lastdownload"].setText("\n".join(x for x in (first, setName) if x))

	def makeList(self, creator="All", size="All", bit="All", server=None, update=True, reload_picons=False, alter=0):
		"""
		Filter and display the picon list based on specified criteria.
		Args:
			creator: Filter by creator name ('All' for no filter)
			size: Filter by size ('All' for no filter)
			bit: Filter by bit depth ('All' for no filter)
			server: Server URL to use
			update: Whether to update the list display
			reload_picons: Whether to reload the picon list from server
			alter: Days threshold for filtering by date (0 = no date filter)
		"""
		if reload_picons:
			self.server_url = server or self.server_url
			self.channelMenuList.setList([])
			self.getPiconList()
			return

		if not update:
			return

		self.showFilterTexts()
		group = config.plugins.piconmanager.selected.value
		new_list = []
		today = date.today()

		for item in self.piconlist:
			if alter > 0:
				item_date = item[6]
				if item_date is None or (today - item_date).days > alter:
					continue

			p_creator, p_size, p_bit, p_group = item[3]
			if group not in ("All", p_group) or creator not in ("All", p_creator) or size not in ("All", p_size) or bit not in ("All", p_bit):
				continue

			new_list.append(item)

		if new_list:
			installed = self.installedSet()
			index = next((i for i, x in enumerate(new_list) if "{}/".format(x[1]) == installed), None)
			listWidth = widgetWidth(self.channelMenuList)
			self.channelMenuList.setList([ListEntry(x, i == index, listWidth) for i, x in enumerate(new_list)])
			if index is not None:
				self.channelMenuList.moveToIndex(index)
		else:
			no_results_msg = _("No search results, please change filter options...")
			self.channelMenuList.setList(list(map(ListEntry, [(no_results_msg,)])))

	def keyOK(self):
		if not self.piconlist or self.keyLocked:
			return
		current = self['list'].getCurrent()
		if current is None or len(current[0]) < 6:
			return
		self.selectedSetId = current[0][4]
		self.selectedDirUrl = current[0][1]
		self.picon_list_file = self.listFilePath(current[0])
		if exists(self.picon_list_file):
			self.getPiconFiles()
		else:
			url = current[0][5]
			list_file = self.picon_list_file

			def done(ok):
				if self.closed or list_file != self.picon_list_file:
					return
				if ok:
					self.getPiconFiles()
				else:
					self.dataError(url)

			threads.deferToThread(fetchFile, url, list_file).addCallback(done)

	def listFilePath(self, entry):
		"""Local copy of the picon list of a picon list entry."""
		return "{}{}_list".format(self.piconTempDir, entry[4])

	def getPiconFiles(self):
		if not exists(self.picon_list_file):
			return
		if self.prev_sel != self.picon_list_file:
			self.prev_sel = self.picon_list_file
			with openText(self.picon_list_file) as f:
				self.picon_files = ["{}.png".format(name) for name in (listPiconName(line) for line in f) if name]
		if self.picon_files:
			self.downloadPiconPath = "{}{}.png".format(self.piconTempDir, self.selectedSetId)
			self.downloadPreview("{}/{}".format(self.selectedDirUrl, quote(choice(self.picon_files))), self.downloadPiconPath)
		else:
			print("[PiconManager] Empty picon list file")
			self['piconerror'].setText(_("No picons available in selected list"))

	def keyCancel(self):
		config.plugins.piconmanager.savetopath.value = self.picondir
		config.plugins.piconmanager.savetopath.save()
		self.closed = True
		self.channelMenuList.setList([])
		with suppress(EnvironmentError):
			rmtree(self.piconTempDir)
		self.close()

	def keyYellow(self):
		if self.downloading:
			return
		setNames = dict(("{}/".format(x[1]), x[0]) for x in self.piconlist if len(x) > 1)  # the set marker holds the url of a set
		self.session.openWithCallback(self.selectedMediaFile, PiconManagerFolderScreen, self.picondir, setNames)

	def changeDrive(self):
		if self.downloading:
			return
		imagePath = imagePiconPath()
		paths = PICON_PATHS if not imagePath or imagePath in PICON_PATHS else [imagePath] + PICON_PATHS
		current = self.picondir.rstrip("/")
		if current in paths:
			idx = paths.index(current) + 1
			if idx >= len(paths):  # after the last drive: let the user choose a folder
				self.keyYellow()
				return
		else:
			idx = 0
		self.picondir = paths[idx]
		self.piconfolder = join(self.picondir, "")
		self["piconpath2"].setText(self.piconfolder)
		print("[PiconManager] set picon path to: {}".format(self.piconfolder))
		self.getFreeSpace()
		self.refreshList()  # the set the new folder holds

	def setPiconNames(self, nameList, reducedList):
		"""Index the picon names of a set for comparableChannelName()."""
		self.nameSet = set(nameList)
		fullList = [interoperableName(x) for x in nameList]
		self.fullNames = nameIndex(zip(fullList, nameList))
		# only base logos ("WDR", not "BBC One HD") stand in for the reduced name of another channel
		self.reducedNames = nameIndex((reduced, name) for reduced, full, name in zip(reducedList, fullList, nameList) if reduced == full)

	def comparableChannelName(self, channelName):
		"""The picon name of the set for a channel: the same name, else the same name in other spelling
		("RTL Nitro HD" / "RTL NITRO HD", "SAT.1 HH/SH" / "SAT.1 HH_SH"), else the base logo of the reduced
		name (regional variants: "WDR Köln" -> "WDR"). Without a match the channel name itself."""
		if channelName in self.nameSet:
			return channelName
		return (pickName(self.fullNames.get(interoperableName(channelName)), channelName)
			or pickName(self.reducedNames.get(reducedName(channelName)), channelName) or channelName)

	def drivePresent(self):
		"""False if the picon folder is on a drive (/media/xxx) that is not mounted."""
		parts = self.picondir.split("/")
		if len(parts) > 2 and parts[1] == "media":
			return ismount("/".join(parts[:3]))
		return True

	def downloadPicons(self, result=None):
		if self.keyLocked or self.downloading:
			return
		current_item = self['list'].getCurrent()
		if not current_item or len(current_item[0]) < 6:
			return
		if not (self.countchlist or config.plugins.piconmanager.whole_set.value):
			self.session.open(MessageBox, _("No channels found in the bouquets.\nCreate a bouquet with your channels or check the bouquets, IPTV and radio in the settings (MENU)."), MessageBox.TYPE_INFO)
			return

		if result is None:
			self.session.openWithCallback(
				self.downloadPicons,
				MessageBox,
				_("Do you want to download the selected picons?"),
				MessageBox.TYPE_YESNO
			)
			return

		if not result:
			return

		if not self.drivePresent():
			txt = "{}\n{}".format(self.picondir, _('is not installed.'))
			self.session.open(MessageBox, txt, MessageBox.TYPE_INFO, timeout=3)
			return

		try:
			makeDirs(self.picondir)
		except EnvironmentError as e:
			self.session.open(MessageBox, _("Error creating folder:") + "\n{}".format(e), MessageBox.TYPE_ERROR)
			return

		self.downloading = True
		self.keyLocked = True
		self.cancelled = False
		self.countload = 0
		self.counterrors = 0
		self.countskipped = 0
		self.countunchanged = 0
		self['piconslidername'].setText("")
		self['piconpath2'].setText(_("loading"))
		self.notFound = []
		self.downloadStart = monotonic()
		log("----- download: {}".format(current_item[0][0]))

		if piconSetMode(current_item[0]) != MODE_REF or config.plugins.piconmanager.whole_set.value:
			d = threads.deferToThread(loadPiconNames, current_item[0][5], self.listFilePath(current_item[0]), piconSetMode(current_item[0]) == MODE_NAME)
		else:
			d = defer.succeed(([], []))
		d.addCallback(self.startDownloads, current_item)
		d.addErrback(self.downloadFailed)

	def startDownloads(self, nameLists, current_item):
		if self.closed:
			self.downloading = False
			return
		self.setPiconNames(*nameLists)
		mode = piconSetMode(current_item[0])
		baseUrl = "{}/".format(current_item[0][1])
		available = self.nameSet

		# job: [(url, path) candidates tried in order, picons to remove after a download, label, linked jobs]
		jobs = []
		linkedCount = 0
		# streamrelay channels: no picon of their own on the server, linked to the relayed channel after the download
		self.relays = [(channel[0], relayed, channel[1]) for channel in self.chlist for relayed in [streamrelayRef(channel[0])] if relayed]
		if config.plugins.piconmanager.whole_set.value and available:
			# every picon of the set with its own name, whatever the bouquets hold (new channels of a scan have
			# their picon at once)
			for name in sorted(available):
				if name and "/" not in name:
					jobs.append(([(baseUrl + quote("{}.png".format(name)), join(self.piconfolder, "{}.png".format(name)))], None, name, []))
		else:
			if config.plugins.piconmanager.whole_set.value:
				print("[PiconManager] no picon list of the set, only the picons of the bouquets get loaded")
			targets = set()
			# name picons several channels share ("WDR" for the regional WDR channels, a by-name picon saved with the
			# service reference of each channel): loaded once, the other channels get a symlink to it
			byUrls = {} if mode != MODE_REF and config.plugins.piconmanager.symlinks.value else None
			relayRefs = {x[0] for x in self.relays}
			for channel in self.chlist:
				if channel[0] in relayRefs:
					continue
				job = self.getDownloadPaths(channel, mode, baseUrl, available)
				if not job:
					continue
				# one download per target file (same name in two bouquets, IPTV and DVB with the same picon name ...)
				target = tuple(job[0])
				if target in targets:
					continue
				targets.add(target)
				job = tuple(job) + ([],)
				urls = tuple(url for url, path in job[0])
				if byUrls is not None and urls and urls in byUrls:
					byUrls[urls][3].append(job[:3])
					linkedCount += 1
					continue
				if byUrls is not None and urls:
					byUrls[urls] = job
				jobs.append(job)

		self.total_downloads = len(jobs)
		self.countlinked = 0
		modeNames = {MODE_REF: "service reference", MODE_NAME: "by name", MODE_SNP: "SNP"}
		log("set {}, {} picons, saved as {}, {} names in the set list, {} channels -> {} downloads into {}".format(baseUrl, modeNames.get(mode, mode), config.plugins.piconmanager.snpsave.value, len(available), len(self.chlist), len(jobs), self.piconfolder)
			+ (" (+ {} channels with a symlink to one of them)".format(linkedCount) if linkedCount else "")
			+ (" (+ {} streamrelay channels)".format(len(self.relays)) if self.relays else ""))
		if not jobs:
			self.downloadFinished(None)
			return

		# only changed picons: the files of the folder must come from this set, a file of another set may be newer
		markerPath = join(self.piconfolder, SET_MARKER)
		self.setUrl = baseUrl
		self.conditional = False
		if config.plugins.piconmanager.only_changed.value:
			with suppress(EnvironmentError), openText(markerPath) as f:
				self.conditional = f.read().strip() == baseUrl
		if not self.conditional:
			with suppress(EnvironmentError):
				remove(markerPath)  # written again when the download of this set is complete
		log("only new and changed picons (If-Modified-Since)" if self.conditional else "all picons (another set in the folder or setting off)")

		self.setProgress(0)
		self['piconslidername'].setText(_("Download Progress"))
		self["piconslider"].show()
		self.setName = current_item[0][0]
		self.progressDialog = self.session.openWithCallback(self.progressDialogClosed, PiconDownloadScreen, current_item[0][0], self.total_downloads)
		self.updateProgress()

		ds = defer.DeferredSemaphore(tokens=10)
		downloads = []
		for candidates, otherPaths, label, linked in jobs:
			d = ds.run(threads.deferToThread, self.downloadJob, candidates)
			d.addBoth(self.downloadDone, otherPaths, label, candidates, linked)
			downloads.append(d)

		defer.DeferredList(downloads).addCallback(self.downloadFinished)

	def progressDialogClosed(self, cancelled=False):
		self.progressDialog = None
		if not self.closed:
			self.show()  # hidden with the progress window
		if cancelled and self.downloading:
			self.cancelled = True
		message, self.finishedMessage = self.finishedMessage, None
		if message and not self.closed:
			self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=10)

	def downloadJob(self, candidates):
		"""Try the (url, path) candidates of a channel: the path of the downloaded picon, (path,) when the local
		picon is up to date, None when the set has no picon for it, False when the download was cancelled."""
		for url, path in candidates:
			if self.closed or self.cancelled:  # screen closed or download cancelled: skip the remaining downloads
				return False
			result = fetchFile(url, path, png=True, conditional=self.conditional)
			if result == NOT_MODIFIED:
				return (path,)
			if result:
				return path
		return None

	def downloadDone(self, result, otherPaths, label, candidates=(), linked=()):
		if isinstance(result, str):
			self.countload += 1
			self.removeDouble(result, otherPaths)
			self.linkChannels(result, candidates, linked)
		elif isinstance(result, tuple):
			self.countunchanged += 1
			self.removeDouble(result[0], otherPaths)
			self.linkChannels(result[0], candidates, linked)
		elif result is False:
			self.countskipped += 1
		else:
			self.counterrors += 1
			for x in [label] + [job[2] for job in linked]:
				self.notFound.append(x)
				log("not found  {}".format(x))
		if not self.closed:
			self.updateProgress(label)

	def linkChannels(self, path, candidates, linked):
		"""The channels sharing the picon just loaded to path get a symlink to it (same candidate as the download)."""
		index = next((i for i, x in enumerate(candidates) if x[1] == path), None)
		if index is None:
			return
		for linkCandidates, linkOtherPaths, linkLabel in linked:
			linkPath = linkCandidates[index][1]
			if linkPath != path:
				if linkPicon(path, linkPath):
					self.countlinked += 1
				self.removeDouble(linkPath, linkOtherPaths)

	def linkStreamrelay(self):
		"""A streamrelay channel gets a symlink to the picon its relayed channel shows (a picon file of its own is kept)."""
		relays = getattr(self, "relays", ())
		if not relays:
			return
		with suppress(EnvironmentError):
			files = set(listdir(self.piconfolder))
			for serviceref, relayed, servicename in relays:
				name = streamrelayPiconName(serviceref)
				path = join(self.piconfolder, name)
				if not name or (isfile(path) and not islink(path)):
					continue
				source = channelPicon(files, relayed, servicename)
				if not source or source == name:
					log("streamrelay {}: no picon of {}".format(cleanServiceName(servicename), relayed))
					continue
				if linkPicon(join(self.piconfolder, source), path):
					self.countlinked += 1

	def updateProgress(self, label=""):
		done = self.countload + self.countunchanged + self.counterrors + self.countskipped
		now = monotonic()
		if done < self.total_downloads and now - self.lastProgressUpdate < 0.2:  # at most 5 redraws a second
			return
		self.lastProgressUpdate = now
		self.setProgress(percent(done - self.countskipped, self.total_downloads))  # skipped: cancelled, not done
		self['picondownload'].setText(_("Picons loaded: ") + " {}".format(self.countload))
		self['piconerror'].setText(_("Picons not found: ") + " {}".format(self.counterrors))
		if self.progressDialog:
			self.progressDialog.update(done, self.countload, self.counterrors, label, self.countunchanged)

	def setProgress(self, value):
		"""The progress bar below the filters and its percent (percent, see PiconDownloadScreen)."""
		self.activityslider.setValue(value)
		self["piconpercent"].setText("{} %".format(value))

	def downloadFinished(self, result):
		self.downloading = False
		dialog, self.progressDialog = self.progressDialog, None
		if self.closed:
			if dialog:
				dialog.close()
			return
		self.keyLocked = False
		self['piconslidername'].setText(_("Download cancelled") if self.cancelled else _("Download Completed"))
		self["piconpath2"].setText(self.piconfolder)
		done = self.countload + self.countunchanged + self.counterrors
		self.setProgress(percent(done, self.total_downloads) if self.cancelled else 100)  # how far a cancelled one came
		if not self.cancelled and self.total_downloads:
			with suppress(EnvironmentError), openText(join(self.piconfolder, SET_MARKER), "w") as f:
				f.write(self.setUrl)
			self.linkStreamrelay()
			self.writeMissing()
			config.plugins.piconmanager.lastdownload.value = date.today().strftime("%d.%m.%Y")  # the date format of the picon list
			config.plugins.piconmanager.lastdownload.save()
			config.plugins.piconmanager.lastdownloadset.value = self.setName
			config.plugins.piconmanager.lastdownloadset.save()
			self.showTitle()
			self.refreshList()  # mark the set as installed
		self.getFreeSpace()
		message = (_("Download cancelled") if self.cancelled else _("Downloads completed")) + "\n" + _("Success: %d") % self.countload + "\n" + _("Errors: %d") % self.counterrors
		if self.countunchanged:
			message += "\n" + _("Unchanged: %d") % self.countunchanged
		if self.countskipped:
			message += "\n" + _("Skipped: %d") % self.countskipped
		if self.countlinked:
			message += "\n" + _("Symlinks: %d") % self.countlinked
		if self.notFound and not self.cancelled:
			message += "\n\n" + _("The channels without picon are listed in %s") % join(self.piconfolder, MISSING_FILE)
		log("----- download {} in {:.1f} s: loaded {}, unchanged {}, not found {}, skipped {}, new symlinks {}".format('cancelled' if self.cancelled else 'done', monotonic() - self.downloadStart, self.countload, self.countunchanged, self.counterrors, self.countskipped, self.countlinked))
		if self.notFound:
			log("not found ({}):\n".format(len(self.notFound)) + "\n".join("  {}".format(x) for x in sorted(self.notFound, key=str.lower)))
		if dialog:
			# no modal screen can be opened while the progress dialog closes: progressDialogClosed shows the result
			self.finishedMessage = message
			dialog.close()
		else:
			self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=10)

	def writeMissing(self):
		"""List the channels without picon of a complete download in missing_picons.txt of the picon folder
		(one "channel (picon name)" a line), remove the list of an earlier download when nothing is missing."""
		path = join(self.piconfolder, MISSING_FILE)
		try:
			if self.notFound:
				with openText(path, "w") as f:
					f.write("".join("{}\n".format(x) for x in sorted(set(self.notFound), key=str.lower)))
			elif exists(path):
				remove(path)
		except EnvironmentError as e:
			print("[PiconManager] Error writing {}: {}".format(path, e))
			logError("writing {}".format(path))

	def downloadFailed(self, failure):
		print("[PiconManager] Download error: {}".format(failure.getErrorMessage()))
		log("ERROR download: {}".format(failure.getTraceback()))
		self.downloading = False
		if self.progressDialog:
			self.progressDialog.close()
			self.progressDialog = None
		if not self.closed:
			self.keyLocked = False
			self["piconpath2"].setText(self.piconfolder)

	def getDownloadPaths(self, channel, mode, baseUrl, available=None):
		"""Download job of a channel: ([(url, path), ...] tried in order, picon to remove after a download, label).

		MODE_REF: the service reference picon.
		MODE_NAME: the by-name picon of the channel name (in other spelling or the base logo when the set has it so).
		MODE_SNP: the service name picon (SNP) like the picon renderer looks it up, picked from the picon list of
		the set (without list: the SNP name with and without HD suffix are tried).
		Name picons are saved as the setting says: with the service reference name (every image finds it), the
		SNP name or the VTi name; with a name the service reference picon gets removed, it is found first.
		"""
		try:
			if not channel or len(channel) < 2 or not channel[1] or channel[1] == '<n/a>':
				return None
			refName = piconRefName(channel[0])
			if not refName:
				return None
			refPath = join(self.piconfolder, "{}.png".format(refName))
			channelName = cleanServiceName(channel[1])
			label = "{} ({})".format(channelName, refName)
			if mode == MODE_REF:
				return [(baseUrl + "{}.png".format(refName), refPath)], None, label

			saveAs = config.plugins.piconmanager.snpsave.value
			if mode == MODE_NAME:
				names = [self.comparableChannelName(channelName)]
				snpName = snpFileName(channelName)  # the set has VTi names, the renderers look for this one
			elif available:
				if refName in available:  # some SNP sets contain service reference picons too
					return [(baseUrl + "{}.png".format(refName), refPath)], None, label
				names = [x for x in piconSnpNames(channelName) if x in available][:1]
				snpName = None  # the name of the set
			else:
				names = piconLegacyNames(channelName)
				snpName = None
			if saveAs == "ref":
				return [(baseUrl + quote("{}.png".format(x)), refPath) for x in names], None, label
			# the picon of the channel in the other formats goes (a switch of the setting leaves no doubles)
			vtiPath = join(self.piconfolder, VTiName(channelName))
			snpPath = join(self.piconfolder, "{}.png".format(snpFileName(channelName)))
			if saveAs == "vti":
				return [(baseUrl + quote("{}.png".format(x)), vtiPath) for x in names], (refPath, snpPath), label
			if mode == MODE_NAME and not snpName:
				return None  # no SNP name for this channel name
			return [(baseUrl + quote("{}.png".format(x)), join(self.piconfolder, "{}.png".format(snpName or x))) for x in names], (refPath, vtiPath), label

		except Exception as e:
			print("[PiconManager] Error in getDownloadPaths: {}".format(e))
			logError("download paths of {}".format(channel))
			return None

	def removeDouble(self, path, otherPaths):
		"""A service reference picon is found before a by-name / SNP one: remove it (and the picon of the channel
		in the other name format) for a freshly downloaded by-name / SNP picon, so the downloaded one gets shown."""
		for otherPath in otherPaths or ():
			if otherPath != path and (exists(otherPath) or islink(otherPath)):
				try:
					remove(otherPath)
					log("removed    {} (other name format)".format(otherPath))
				except EnvironmentError as e:
					print("[PiconManager] Error removing {}: {}".format(otherPath, e))
					logError("removing {}".format(otherPath))

	def dataError2(self, error=None):
		if self.closed:
			return
		print("[PiconManager] Error loading picon list: {}".format(error))
		log("ERROR picon list of {}: ".format(self.server_url) + (error.getTraceback() if hasattr(error, "getTraceback") else "no picon sets in the list"))
		self.tried_mirrors.append(self.server_url)
		for x in server_choices:
			if x[0] not in self.tried_mirrors:
				self.server_url = x[0]
				self.getPiconList()
				return
		self.channelMenuList.setList(list(map(ListEntry, [(_("Sorry, service is temporarily unavailable"),)])))

	def dataError(self, url):
		print("[PiconManager] ERROR: download failed {}".format(url))
		log("ERROR preview download failed: {}".format(url))
		if not self.closed:
			self["picon"].hide()

	def showPiconFile(self, picPath):
		showPiconPixmap(self["picon"], picPath)


class PiconDownloadScreen(Screen):
	"""Progress of a picon download: bar, counters, last channel; RED / EXIT cancels the download, GREEN hides the
	window (the TV picture, the download goes on; the session already hides the screen that opened it), any key
	shows it again."""

	skin = scaleSkin("""<screen name="PiconDownloadScreen" title="Download picons" position="center,center" size="760,280">
		<widget name="setname" position="20,12" size="720,56" font="Regular;22" foregroundColor="#00fba207" transparent="1" valign="center" />
		<widget name="progress" position="20,85" size="640,22" borderWidth="1" borderColor="#00f8f2e6" foregroundColor="#00fba207" />
		<widget name="percent" position="670,81" size="70,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" halign="right" valign="center" />
		<widget name="status" position="20,120" size="720,30" font="Regular;22" transparent="1" />
		<widget name="channel" position="20,155" size="720,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" noWrap="1" />
""" + colorButtons(232, ("red", "green"), widths=(300, 300), step=370, font=20) + """
	</screen>""")

	def __init__(self, session, setName, total):
		Screen.__init__(self, session)
		self.total = total
		self.hidden = False
		self.setTitle(_("Download picons"))
		self["setname"] = Label(setName)
		# percent with the default range 0-100: VTi's ProgressBar.setRange() keeps no range before the widget
		# exists (the bar was full after 100 picons)
		self["progress"] = ProgressBar()
		self["percent"] = Label()
		self["status"] = Label()
		self["channel"] = Label()
		self["key_red"] = Label(_("Cancel download"))
		self["key_green"] = Label(_("Hide window"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"cancel": self.cancel,
			"red": self.cancel,
			"green": self.toggleHide,
			"ok": self.unhide,
			"yellow": self.unhide,
			"blue": self.unhide,
		}, -1)
		self.update(0, 0, 0)

	def toggleHide(self):
		self.hidden = not self.hidden
		if self.hidden:
			self.hide()
		else:
			self.show()

	def unhide(self):
		if self.hidden:
			self.toggleHide()

	def update(self, done, loaded, notFound, label="", unchanged=0):
		self["progress"].setValue(percent(done, self.total))
		self["percent"].setText("{} %".format(percent(done, self.total)))
		status = _("{done} of {total} - loaded: {loaded}, not found: {notfound}").format(done=done, total=self.total, loaded=loaded, notfound=notFound)
		if unchanged:
			status += ", " + _("unchanged: %d") % unchanged
		self["status"].setText(status)
		if label:
			self["channel"].setText(label)

	def cancel(self):
		if self.hidden:  # a hidden window only comes back, a key pressed blind must not cancel the download
			self.toggleHide()
		else:
			self.close(True)


class PicRemoverScreen(Screen):
	"""Lists the picons of the picon folder no channel of the bouquets uses and deletes them.

	A picon counts as used when a picon renderer would find it for one of the channels (service
	reference names with their fallbacks, utf8 / SNP names, VTi by-name names). Symlinks are removed
	as links, a file a used symlink points to is kept.
	"""

	skin = scaleSkin(screenHeader("PicRemoverScreen", "Picon Remover") + """
		<widget name="piconpath" position="21,14" size="220,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="piconpath2" position="244,14" size="500,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconcount" position="745,397" size="400,30" font="Regular;24" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" />
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#0000000" alphatest="blend" />
		<widget name="list" position="20,54" size="700,520" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="745,356" size="400,30" font="Regular;24" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), widths=(200, 200, 200, 300)) + """
	</screen>""")

	def __init__(self, session, picon_path):
		Screen.__init__(self, session)
		self.skinName = "PicRemoverScreen"
		self.piconfolder = picon_path
		self.unused_picons_list = []
		self.setTitle(_("Remove unused picons"))
		self['list'] = createPiconMenuList()
		self['list'].onSelectionChanged.append(self.showPic)
		self["info"] = Label()
		self['piconpath'] = Label(_("Picon folder: "))
		self['piconcount'] = Label(_("Reading Picons..."))
		self['piconpath2'] = Label(self.piconfolder)
		self['picon'] = Pixmap()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Delete"))
		self["key_yellow"] = Label(_("Delete all picons"))
		self["key_blue"] = Label(_("Channel overview"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"red": self.close,
			"green": self.askRemoval,
			"yellow": self.askRemoveAll,
			"blue": self.showOverview,
			"cancel": self.close
		}, -1)

		self.channel_refs = set()
		self.onLayoutFinish.append(self.start_workflow)

	def start_workflow(self):
		if not isdir(self.piconfolder):
			self['info'].setText(_("Invalid path!"))
			self['piconcount'].setText("")
			return

		# default all bouquets (IPTV and radio too): the download settings only limit the downloads, a bouquet
		# left out still needs its picons; "as for the download" keeps the picons of the downloaded channels only
		asDownload = config.plugins.piconmanager.unused_scope.value == "download"
		channel_list = buildChannellist(allAlternatives=True, asDownload=asDownload)
		self.channel_refs = self.generate_picon_refs(channel_list)
		# without channels every picon would count as unused
		self.unused_picons_list = self.find_unused(self.piconfolder, self.channel_refs) if channel_list else []
		print("[PiconManager] unused picons: {}".format(len(self.unused_picons_list)))
		log("----- picon remover: {}, channels of {}: {}, {} unused picons".format(self.piconfolder, 'the download' if asDownload else 'all bouquets', len(channel_list), len(self.unused_picons_list)))
		self._update_ui()

	@staticmethod
	def find_unused(folder, used_names):
		"""Picon file names of folder not in used_names (lower case). A file a used symlink points to
		is not listed, it is needed."""
		files = [f for f in listdir(folder) if f.lower().endswith('.png') and f.lower() not in PROTECTED_PICONS]
		used_targets = set()
		for f in files:
			path = join(folder, f)
			if f.lower() in used_names and islink(path):
				used_targets.add(realpath(path))
		unused = []
		for f in files:
			if f.lower() in used_names:
				continue
			path = join(folder, f)
			if not islink(path) and realpath(path) in used_targets:
				continue
			unused.append(f)
		return sorted(unused, key=str.lower)

	@staticmethod
	def generate_picon_refs(channel_list):
		refs = set()
		for serviceref, servicename in channel_list:
			names = []
			for base in piconRefNames(serviceref):
				names.append(base)
				names.extend("{}{}".format(base, suffix) for suffix in ("~", "-hd", "_hd", "_fhd", "-4k", "_uhd"))
				names.extend("{}~{}".format(base, i) for i in range(5))
			name = cleanServiceName(servicename)
			if name:
				names.extend(piconSnpNames(name))
				names.append(VTiName(name)[:-4])
				names.append(correctedFileName(name))
				names.extend(getInteroperableNames(name))
				names.append(sub(r'[^\w\-]', '', name.replace(' ', '_')))
			refs.update("{}.png".format(x).lower() for x in names if x)
		return refs

	def _update_ui(self):
		count = len(self.unused_picons_list)
		self['piconcount'].setText(_("Picons to be deleted: {}").format(count))
		if count == 0:
			self["info"].setText(_("No picons to delete"))
			self["list"].setList(list(map(ListEntry, [(_("No picons to delete"),)])))
		else:
			self["info"].setText(_("Picons found: {}").format(count))
			self["list"].setList([ListEntry((x,)) for x in self.unused_picons_list])
			self.showPic()

	def askRemoval(self):
		if not self.unused_picons_list:
			return
		if config.plugins.piconmanager.move_unused.value:
			question = _("Move %d unused picons to %s?") % (len(self.unused_picons_list), join(self.piconfolder, REMOVED_FOLDER))
		else:
			question = _("Delete %d unused picons?") % len(self.unused_picons_list)
		self.session.openWithCallback(
			lambda answer: answer and self.executeRemoval(self.unused_picons_list),
			MessageBox,
			question,
			MessageBox.TYPE_YESNO,
			default=False
		)

	def askRemoveAll(self):
		"""Delete every picon of the folder (picon_default.png is kept), e.g. before loading another set."""
		if not isdir(self.piconfolder):
			return
		allPicons = sorted((f for f in listdir(self.piconfolder) if f.lower().endswith(".png") and f.lower() not in PROTECTED_PICONS), key=str.lower)
		if not allPicons:
			return
		self.session.openWithCallback(
			lambda answer: answer and self.executeRemoval(allPicons),
			MessageBox,
			_("Move all %d picons to %s?") % (len(allPicons), join(self.piconfolder, REMOVED_FOLDER)) if config.plugins.piconmanager.move_unused.value else _("Delete all %d picons in %s?") % (len(allPicons), self.piconfolder),
			MessageBox.TYPE_YESNO,
			default=False
		)

	def executeRemoval(self, picons):
		"""Delete the picons, or move them to the subfolder "removed" ("move instead of delete"; the picon
		renderers do not look into subfolders, and a move on the same drive is only a rename)."""
		deleted = 0
		errors = 0
		movePath = join(self.piconfolder, REMOVED_FOLDER) if config.plugins.piconmanager.move_unused.value else None
		if movePath:
			try:
				makeDirs(movePath)
			except EnvironmentError as e:
				self.session.open(MessageBox, _("Error creating folder:") + "\n{}".format(e), MessageBox.TYPE_ERROR)
				return
		for picon in picons:
			path = join(self.piconfolder, picon)
			try:
				if movePath and not islink(path):
					replaceFile(path, join(movePath, picon))
					log("moved      {} -> {}".format(path, movePath))
				else:
					remove(path)  # a symlink gets removed itself, not its target (moved, a relative link would break)
					log("deleted    {}".format(path))
				deleted += 1
			except EnvironmentError as e:
				print("[PiconManager] Error deleting {}: {}".format(path, e))
				logError("removing {}".format(path))
				errors += 1
		log("----- picon remover done: {} {}, {} errors".format(deleted, 'moved' if movePath else 'deleted', errors))
		self._show_result(deleted, errors, movePath)

	def _show_result(self, deleted, errors, movePath=None):
		msg = _("Operation completed!") + "\n"
		if movePath:
			msg += _("Moved to %s: %d") % (movePath, deleted) + "\n"
		else:
			msg += _("Deleted: {}").format(deleted) + "\n"
		msg += _("Errors: {}").format(errors)
		self.session.openWithCallback(
			lambda *args: self.close(deleted),
			MessageBox,
			msg,
			MessageBox.TYPE_INFO
		)

	def showPic(self):
		current_index = self["list"].l.getCurrentSelectionIndex()
		path = None
		if 0 <= current_index < len(self.unused_picons_list):
			path = join(self.piconfolder, self.unused_picons_list[current_index])
		showPiconPixmap(self["picon"], path)

	def showOverview(self):
		if isdir(self.piconfolder):
			self.session.openWithCallback(lambda *args: self.start_workflow(), PiconOverviewScreen, self.piconfolder)


def overviewChannels():
	"""(serviceref, servicename, bouquet name) of the channels of all TV and radio bouquets, each once."""
	channels = []
	seen = set()
	for bouquet in allBouquets(withRadio=True):
		if not bouquet or not bouquet[0]:
			continue
		for serviceref, servicename in iterBouquetServices(bouquet[0], False):
			key = refKey(serviceref)
			if key not in seen:
				seen.add(key)
				channels.append((serviceref, cleanServiceName(servicename), bouquet[1]))
	return channels


def piconKind(fileName, servicename):
	"""The name format of a picon file for the channel overview."""
	if isRefPicon(fileName):
		return _("Service reference")
	if fileName == VTiName(cleanServiceName(servicename)):
		return _("VTi name")
	return _("Service name (SNP)")


def convertPicons(folder, rows, fmt, useLinks):
	"""Save the picon every channel shows in the name format fmt ("ref", "snp", "vti") and remove the picon
	files that are not needed any more: the old names and, for a name format, the service reference picons of
	the channels (the renderers look for them first). rows: (serviceref, servicename, bouquet, picon file).
	With useLinks a picon several channels share is copied once, the other channels get a symlink to it.
	Returns (picons written, files removed, errors) (runs in a thread)."""
	keep = set()  # picon files the channels show afterwards
	noop = set()  # files a channel already shows with the right name: never overwritten
	plan = []
	removeNames = set()
	for serviceref, servicename, bouquet, picon in rows:
		if not picon:
			continue
		target = piconTargetName(fmt, serviceref, servicename)
		if not target:  # no name of that format (no service name): the channel keeps its picon
			keep.add(picon)
			continue
		keep.add(target)
		if target == picon:
			noop.add(target)
			continue
		plan.append((picon, target))
		removeNames.add(picon)
		if fmt != "ref":
			removeNames.update("{}.png".format(x) for x in piconRefNames(serviceref))
	written = {}  # source file -> the first file written from it
	done = set()
	count = errors = 0
	for source, target in plan:
		if target in done or target in noop:
			continue
		done.add(target)
		sourcePath, targetPath = join(folder, source), join(folder, target)
		if useLinks and source in written:
			ok = linkPicon(join(folder, written[source]), targetPath) or islink(targetPath)
		else:
			ok = copyPicon(sourcePath, targetPath)
			if ok:
				written.setdefault(source, target)
				log("copied     {} -> {}".format(source, target))
		if ok:
			count += 1
		else:
			errors += 1
	keepReal = {realpath(join(folder, x)) for x in keep}
	removed = 0
	for name in sorted(removeNames - keep):
		path = join(folder, name)
		if not (exists(path) or islink(path)):
			continue
		if not islink(path) and realpath(path) in keepReal:  # a picon file a kept symlink points to
			continue
		try:
			remove(path)
			removed += 1
			log("removed    {} (renamed)".format(name))
		except EnvironmentError as e:
			print("[PiconManager] Error removing {}: {}".format(path, e))
			logError("removing {}".format(path))
			errors += 1
	log("----- picons saved as {}: {} written, {} removed, {} errors".format(fmt, count, removed, errors))
	return count, removed, errors


piconClipboard = {}  # the picon the channel overview copied (RED): path, channel name; kept while enigma2 runs


class PiconOverviewScreen(Screen):
	"""The channels of all bouquets with the picon a picon renderer shows for them (service reference names with
	their fallbacks, service name / SNP names, VTi names), channels without picon in red. A picon can be copied
	(RED) and saved for another channel (GREEN), also from another picon folder; BLUE deletes the picon of a
	channel, MENU saves the picons of all channels in another name format."""

	skin = scaleSkin(screenHeader("PiconOverviewScreen", "Channel overview") + """
		<widget name="piconpath" position="21,14" size="220,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="piconpath2" position="244,14" size="480,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="list" position="20,54" size="700,580" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#0000000" alphatest="blend" />
		<widget name="info" position="745,320" size="400,250" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
		<widget name="count" position="745,575" size="400,60" font="Regular;22" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" valign="center" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), x=10, step=217, widths=(180, 180, 180, 200), font=20) + """
		<ePixmap position="1038,650" size="60,35" zPosition="3" pixmap="{pic}button_menu.png" transparent="1" alphatest="on" />
	</screen>""")

	def __init__(self, session, folder):
		Screen.__init__(self, session)
		self.folder = join(folder, "")
		self.channels = []
		self.rows = []  # (serviceref, servicename, bouquet, picon file or "")
		self.listedRows = []
		self.onlyMissing = False
		self.setTitle(_("Channel overview"))
		self["list"] = createPiconMenuList()
		self["list"].onSelectionChanged.append(self.showCurrent)
		self["piconpath"] = Label(_("Picon folder: "))
		self["piconpath2"] = Label(self.folder)
		self["picon"] = Pixmap()
		self["info"] = Label()
		self["count"] = Label(_("Reading Channels..."))
		self["key_red"] = Label(_("Copy picon"))
		self["key_green"] = Label(_("Insert picon"))
		self["key_yellow"] = Label(_("Only without picon"))
		self["key_blue"] = Label(_("Delete picon"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "MenuActions"], {
			"ok": self.nextMissing,
			"cancel": self.close,
			"red": self.copyPicon,
			"green": self.insertPicon,
			"yellow": self.toggleFilter,
			"blue": self.deletePicon,
			"menu": self.askConvert,
		}, -1)
		self.onLayoutFinish.append(self.load)

	def load(self):
		self.channels = overviewChannels()
		self.scan()

	def scan(self):
		"""Look up the picon of every channel in the folder again and show the list (the cursor stays)."""
		files = set(listdir(self.folder)) if isdir(self.folder) else set()
		self.rows = [(serviceref, name, bouquet, channelPicon(files, serviceref, name)) for serviceref, name, bouquet in self.channels]
		self.showList()

	def showList(self):
		current = self.currentRow()
		oldIndex = self["list"].getSelectedIndex() if self.listedRows else 0
		self.listedRows = [x for x in self.rows if not (self.onlyMissing and x[3])]
		self["list"].setList([self.entry(x) for x in self.listedRows])
		# the same channel again; gone (it got a picon while only the channels without are shown): the next one
		index = next((i for i, x in enumerate(self.listedRows) if current and x[0] == current[0]), None)
		if self.listedRows:
			self["list"].moveToIndex(index if index is not None else min(oldIndex, len(self.listedRows) - 1))
		missing = sum(1 for x in self.rows if not x[3])
		self["count"].setText(_("Channels: %d, without picon: %d") % (len(self.rows), missing))
		self["key_yellow"].setText(_("All channels") if self.onlyMissing else _("Only without picon"))
		self.showCurrent()

	def entry(self, row):
		"""A list line: channel name left, the name format of its picon right (red without picon)."""
		serviceref, name, bouquet, picon = row
		x, y, w, h = parameters.get("PiconManagerList", (int(5 * SCALE), 0, int(1120 * SCALE), LIST_ITEM_HEIGHT))
		# the list width without the scrollbar (VTi draws the lines narrower than the widget while it shows one)
		w = min(w, self["list"].instance.size().width() if self["list"].instance else w) - x - int(30 * SCALE)
		if picon:
			status = piconKind(picon, name)
			if islink(join(self.folder, picon)):
				status += " (" + _("symlink") + ")"
			color = ()
		else:
			status = _("no picon")
			color = (MISSING_COLOR, MISSING_COLOR)
		statusWidth = int(w * 0.42)
		return [row,
			(eListboxPythonMultiContent.TYPE_TEXT, x, y, w - statusWidth - int(10 * SCALE), h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER | RT_ELLIPSIS, name or "<n/a>") + color,
			(eListboxPythonMultiContent.TYPE_TEXT, x + w - statusWidth, y, statusWidth, h, 0, RT_HALIGN_RIGHT | RT_VALIGN_CENTER | RT_ELLIPSIS, status) + color]

	def currentRow(self):
		index = self["list"].getSelectedIndex() if self.listedRows else -1
		return self.listedRows[index] if 0 <= index < len(self.listedRows) else None

	def showCurrent(self):
		row = self.currentRow()
		lines = []
		path = None
		if row:
			serviceref, name, bouquet, picon = row
			lines += [name or "<n/a>", _("Bouquet:") + " {}".format(bouquet), ":".join(str(serviceref).split(":")[:10])]
			relayed = streamrelayRef(serviceref)
			if relayed:
				lines.append("Streamrelay -> {}".format(relayed.rstrip(":")))
			if picon:
				path = join(self.folder, picon)
				lines.append(_("Picon:") + " {}".format(picon))
				if islink(path):
					with suppress(EnvironmentError):
						lines.append("  -> {}".format(readlink(path)))
				users = sum(1 for x in self.rows if x[3] == picon)
				if users > 1:
					lines.append(_("%d channels use this picon") % users)
			else:
				lines.append(_("no picon"))
		if piconClipboard:
			lines += ["", _("Copied:") + " {}".format(piconClipboard['name'])]
		self["info"].setText("\n".join(lines))
		showPiconPixmap(self["picon"], path)

	def nextMissing(self):
		"""OK: the next channel without picon."""
		if not self.listedRows:
			return
		index = self["list"].getSelectedIndex()
		order = list(range(index + 1, len(self.listedRows))) + list(range(index + 1))
		nextIndex = next((i for i in order if not self.listedRows[i][3]), None)
		if nextIndex is not None:
			self["list"].moveToIndex(nextIndex)

	def toggleFilter(self):
		self.onlyMissing = not self.onlyMissing
		self.showList()

	def copyPicon(self):
		row = self.currentRow()
		if not row:
			return
		if not row[3]:
			self.session.open(MessageBox, _("This channel has no picon."), MessageBox.TYPE_INFO, timeout=5)
			return
		piconClipboard.clear()
		piconClipboard.update(path=realpath(join(self.folder, row[3])), name=row[1] or row[3])
		self.showCurrent()

	def insertPicon(self):
		row = self.currentRow()
		if not row:
			return
		if not piconClipboard or not exists(piconClipboard["path"]):
			self.session.open(MessageBox, _("Copy a picon with the red button first."), MessageBox.TYPE_INFO, timeout=5)
			return
		target = piconTargetName("ref", row[0], row[1])
		if not target or realpath(join(self.folder, target)) == piconClipboard["path"]:
			return
		self.session.openWithCallback(
			lambda answer: answer and self.doInsert(row, target),
			MessageBox,
			_("Save the picon of %s for %s?") % (piconClipboard["name"], row[1] or target) + "\n\n{}".format(join(self.folder, target)),
			MessageBox.TYPE_YESNO
		)

	def doInsert(self, row, target):
		"""Save the copied picon with the service reference name of the channel (the renderers look for it first):
		a symlink when it is a picon of this folder and the settings say so, else a copy."""
		source = piconClipboard["path"]
		path = join(self.folder, target)
		if config.plugins.piconmanager.symlinks.value and dirname(source) == realpath(self.folder.rstrip("/")):
			ok = linkPicon(source, path) or islink(path)
		else:
			ok = copyPicon(source, path)
		log("overview: {} -> {} ({}): {}".format(source, path, row[1], 'ok' if ok else 'failed'))
		if not ok:
			self.session.open(MessageBox, _("Error saving %s") % path, MessageBox.TYPE_ERROR)
		self.scan()

	def deletePicon(self):
		row = self.currentRow()
		if not row or not row[3]:
			return
		path = join(self.folder, row[3])
		users = [x for x in self.rows if x[3] and (x[3] == row[3] or (not islink(path) and realpath(join(self.folder, x[3])) == realpath(path)))]
		question = _("Delete the picon %s?") % row[3]
		if len(users) > 1:
			question += "\n" + _("%d channels use this picon") % len(users)
		self.session.openWithCallback(lambda answer: answer and self.doDelete(path), MessageBox, question, MessageBox.TYPE_YESNO, default=False)

	def doDelete(self, path):
		"""Delete a picon (a symlink itself, not its target); the symlinks to a deleted picon file go with it."""
		try:
			wasLink = islink(path)
			remove(path)
			log("overview: deleted {}".format(path))
			if not wasLink:
				for name in listdir(self.folder):
					linkPath = join(self.folder, name)
					if islink(linkPath) and not exists(linkPath):
						remove(linkPath)
						log("overview: deleted {} (symlink to the deleted picon)".format(linkPath))
		except EnvironmentError as e:
			self.session.open(MessageBox, _("Error deleting %s") % path + "\n{}".format(e), MessageBox.TYPE_ERROR)
		self.scan()

	def askConvert(self):
		if not any(x[3] for x in self.rows):
			return
		choices = [
			(_("Service reference (all images)"), "ref"),
			(_("Service name (SNP)"), "snp"),
			(_("VTi name"), "vti"),
		]
		self.session.openWithCallback(self.convertChosen, ChoiceBox, title=_("Save the picons of all channels as:"), list=choices)

	def convertChosen(self, answer):
		if not answer:
			return
		count = sum(1 for x in self.rows if x[3])
		self.session.openWithCallback(
			lambda ok: ok and self.convert(answer[1]),
			MessageBox,
			_("Save the picons of %d channels as \"%s\"?\nPicon files no channel needs afterwards are deleted.") % (count, answer[0]),
			MessageBox.TYPE_YESNO,
			default=False
		)

	def convert(self, fmt):
		self["count"].setText(_("Please wait..."))
		log("----- overview: save the picons of {} as {}".format(self.folder, fmt))
		d = threads.deferToThread(convertPicons, self.folder, list(self.rows), fmt, config.plugins.piconmanager.symlinks.value)
		d.addCallback(self.converted)

	def converted(self, result):
		written, removed, errors = result
		self.scan()
		self.session.open(MessageBox, _("Picons saved: %d\nRemoved: %d\nErrors: %d") % (written, removed, errors), MessageBox.TYPE_INFO, timeout=10)


def folderInfo(path, setNames):
	"""Picons, symlinks, the set downloaded last and the free space of a folder (folder choice)."""
	lines = []
	try:
		pngs = [x for x in listdir(path) if x.lower().endswith(".png")]
	except OSError:
		pngs = []
	links = sum(1 for x in pngs if islink(join(path, x)))
	lines.append(_("Picons found: {}").format(len(pngs)))
	if links:
		lines.append(_("Symlinks: %d") % links)
	with suppress(EnvironmentError), openText(join(path, SET_MARKER)) as f:
		name = setNames.get(f.read().strip(), "")
		if name:  # "satellites | creator - name | size | ...": the set name and the size
			fields = name.split(" | ")
			lines += ["", _("Last download:"), fields[1] if len(fields) > 1 else fields[0]]
			if len(fields) > 2:
				lines.append(fields[2])
	with suppress(EnvironmentError):
		stat = statvfs(path)
		free = stat.f_frsize * stat.f_bavail
		size = "{:.1f} GB".format(free / 1024.0 ** 3) if free >= 1024 ** 3 else "{:.1f} MB".format(free / 1024.0 ** 2)
		lines += ["", _("Free space:") + " " + size]
	return "\n".join(lines)


class PiconManagerFolderScreen(Screen):
	skin = scaleSkin(screenHeader("PiconManagerFolderScreen", "Choose Picon folder") + """
		<widget name="media" position="21,9" size="700,40" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="center" />
		<widget name="folderlist" position="20,54" size="700,520" itemHeight="35" font="Regular;28" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="750,74" size="390,500" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow"), widths=(200, 200, 300), source=True) + """
	</screen>""")

	def __init__(self, session, initDir, setNames=None):
		Screen.__init__(self, session)
		if not initDir or not isdir(initDir):
			initDir = "/usr/share/enigma2/"
		self.setNames = setNames or {}  # set url (as in the set marker): name of the set
		self.setTitle(_("Choose Picon folder"))
		self["folderlist"] = FileList(initDir, inhibitMounts=False, inhibitDirs=False, showMountpoints=False, showFiles=False)
		self["media"] = Label()
		self["info"] = Label()
		self["key_green"] = StaticText(_("OK"))
		self["key_red"] = StaticText(_("Cancel"))
		self["key_yellow"] = StaticText(_("New folder"))
		self["actions"] = ActionMap(
			["WizardActions", "DirectionActions", "ColorActions", "EPGSelectActions"],
			{
				"back": self.cancel,
				"left": self.left,
				"right": self.right,
				"up": self.up,
				"down": self.down,
				"ok": self.ok,
				"green": self.green,
				"red": self.cancel,
				"yellow": self.newFolder
			},
			-1
		)
		self.onLayoutFinish.append(self.updateFile)

	def cancel(self):
		self.close(None)

	def newFolder(self):
		"""Create a folder in the shown folder, name from the virtual keyboard (openATV shows picons of a folder
		other than .../picon/ in the multi-path mode of the picon settings)."""
		parent = self["folderlist"].getCurrentDirectory()
		if not parent:  # the list of the mount points
			return
		self.session.openWithCallback(lambda name: self.createFolder(parent, name), VirtualKeyBoard, title=_("Enter Picon Dir:"), text="picon")

	def createFolder(self, parent, name):
		name = (name or "").strip().strip("/")
		if not name:
			return
		if "/" in name or name in (".", ".."):
			self.session.open(MessageBox, _("Invalid folder name!"), MessageBox.TYPE_ERROR, timeout=5)
			return
		path = join(parent, name, "")
		try:
			makeDirs(path)
		except EnvironmentError as e:
			self.session.open(MessageBox, _("Error creating folder:") + "\n{}".format(e), MessageBox.TYPE_ERROR)
			return
		self["folderlist"].changeDir(parent, select=path)
		self.updateFile()

	def green(self):
		selection = self["folderlist"].getSelection()
		if not selection or not selection[0]:
			return
		self.close(join(selection[0], ""))

	def up(self):
		self["folderlist"].up()
		self.updateFile()

	def down(self):
		self["folderlist"].down()
		self.updateFile()

	def left(self):
		self["folderlist"].pageUp()
		self.updateFile()

	def right(self):
		self["folderlist"].pageDown()
		self.updateFile()

	def ok(self):
		if self["folderlist"].canDescent():
			self["folderlist"].descent()
			self.updateFile()

	def updateFile(self):
		selection = self["folderlist"].getSelection()
		path = selection[0] if selection and selection[0] else ""
		self["media"].setText(path)
		self["info"].setText(folderInfo(path, self.setNames) if path and isdir(path) else "")


class PiconManagerBouquetScreen(Screen):
	"""Choose the bouquets whose channels get picons (OK toggles a bouquet)."""
	skin = scaleSkin(screenHeader("PiconManagerBouquetScreen", "Choose the bouquets") + """
		<widget name="list" position="20,54" size="700,520" itemHeight="35" font="Regular;28" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="750,74" size="390,500" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow")) + """
	</screen>""")

	def __init__(self, session):
		Screen.__init__(self, session)
		self.setTitle(_("Choose the bouquets"))
		self["info"] = Label()
		self.channels = {}  # bouquet file: refKey() of its channels, as the download counts them
		# openATV loads the check icons when the SelectionList is created: create it before the entries
		self["list"] = SelectionList([], enableWrapAround=True)
		skipped = skippedBouquets()
		excludeIptv = config.plugins.piconmanager.exclude_iptv.value
		skipLastScanned = config.plugins.piconmanager.skip_lastscanned.value
		entries = []
		for index, (ref, name) in enumerate(x for x in allBouquets() if x and x[0]):
			fileName = bouquetFile(ref)
			if skipLastScanned and isLastScanned((ref, name)):
				self.channels[fileName] = set()  # the download leaves it out
			else:
				self.channels[fileName] = keys = set()
				for serviceref, _name in iterBouquetServices(ref, False):  # as buildChannellist() counts them
					relayed = streamrelayRef(serviceref)
					if excludeIptv and not relayed and isIptvService(serviceref):
						continue
					keys.update(refKey(x) for x in (serviceref, relayed) if x)
			if fileName.endswith(".radio") and "radio" not in name.lower():  # e.g. "Favourites (Radio)" already says it
				name += " (" + _("Radio") + ")"
			entries.append(SelectionEntryComponent(name, fileName, index, fileName not in skipped))
		self["list"].setList(entries)
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["key_yellow"] = Label(_("All / none"))
		self["actions"] = ActionMap(
			["OkCancelActions", "ColorActions"],
			{
				"ok": self.toggle,
				"cancel": self.close,
				"red": self.close,
				"green": self.save,
				"yellow": self.toggleAll,
			},
			-1
		)
		self["list"].onSelectionChanged.append(self.showInfo)
		self.onLayoutFinish.append(self.showInfo)

	def showInfo(self):
		"""Channels of the bouquet under the cursor and of all bouquets chosen (as the download counts them)."""
		entries = [x[0] for x in self["list"].list]
		current = self["list"].getCurrent()
		chosen = [x for x in entries if x[3]] or entries  # none chosen is the same as all
		total = set()
		for x in chosen:
			total |= self.channels.get(x[1], set())
		lines = []
		if current:
			lines += [_("Bouquet:") + " " + current[0][0], _("Channels:") + " {}".format(len(self.channels.get(current[0][1], ()))), ""]
		lines += [_("For the download:"), _("Bouquets:") + " {} / {}".format(len(chosen), len(entries)), _("Channels:") + " {}".format(len(total))]
		self["info"].setText("\n".join(lines))

	def toggle(self):
		self["list"].toggleSelection()
		self.showInfo()

	def toggleAll(self):
		selectionList = self["list"]
		if hasattr(selectionList, "toggleAllSelection"):
			selectionList.toggleAllSelection()
		else:  # VTi has no toggleAllSelection: all on, or all off when all are on
			entries = [x[0] for x in selectionList.list]
			state = not all(x[3] for x in entries)
			index = selectionList.getSelectedIndex()
			selectionList.setList([SelectionEntryComponent(x[0], x[1], x[2], state) for x in entries])
			selectionList.moveToIndex(index)
		self.showInfo()

	def save(self):
		"""Keep the bouquets left out (new bouquets are used then); all left out is the same as none."""
		entries = [x[0] for x in self["list"].list]
		skipped = {x[1] for x in entries if not x[3]}
		if len(skipped) == len(entries):
			skipped = set()
		# radio bouquets are not listed while radio is excluded: their choice stays
		shown = {x[1] for x in entries}
		skipped |= skippedBouquets() - shown
		config.plugins.piconmanager.skipped_bouquets.value = "|".join(sorted(skipped))
		self.close()


class pm_conf(ConfigListScreen, Screen, HelpableScreen):
	skin = scaleSkin(screenHeader("pm_conf", "PiconManager - Settings") + """
		<widget name="config" position="20,54" size="700,520" itemHeight="35" font="Regular;28" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="settinghelp" position="750,74" size="390,500" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow")) + """
	</screen>""")

	def __init__(self, session):
		self.liste = []
		self.helps = []  # the explanation of each entry of self.liste
		self.size = config.plugins.piconmanager.size.value
		self.creator = config.plugins.piconmanager.creator.value
		self.bit = config.plugins.piconmanager.bit.value
		self.server = config.plugins.piconmanager.server.value
		self.alter = config.plugins.piconmanager.alter.value
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		ConfigListScreen.__init__(self, self.liste, on_change=self.load_list)
		self.setTitle(_("PiconManager - Settings"))
		self["key_green"] = Label(_("OK"))
		self["key_red"] = Label(_("Cancel"))
		self["key_yellow"] = Label(_("Choose the bouquets"))
		self["settinghelp"] = Label()

		self["SetupActions"] = HelpableActionMap(
			self, "SetupActions",
			{
				"cancel": (self.cancel, _("Cancel")),
				"ok": (self.save, _("OK and exit")),
			},
			-1
		)

		self["ColorActions"] = HelpableActionMap(
			self, "ColorActions",
			{
				"green": (self.save, _("OK and exit")),
				"red": (self.cancel, _("Cancel")),
				"yellow": (self.selectBouquets, _("Choose the bouquets")),
			},
			-1
		)

		self["config"].onSelectionChanged.append(self.showDescription)
		self.onLayoutFinish.append(self.load_list)

	def showDescription(self):
		"""The explanation of the entry under the cursor (right of the list)."""
		index = self["config"].getCurrentIndex()
		self["settinghelp"].setText(self.helps[index] if 0 <= index < len(self.helps) else "")

	def load_list(self):
		pm = config.plugins.piconmanager
		self.liste = []
		self.helps = []

		def textLine(text):
			# VTi's config list wants a config element in every line: an empty one that can not change
			self.liste.append(getConfigListEntry(text, NoSave(ConfigNothing())) if PY2 else getConfigListEntry(text,))
			self.helps.append("")

		def header(text):
			textLine("------  {}  ------".format(text))

		def entry(text, element, help=""):
			self.liste.append(getConfigListEntry(text, element))
			self.helps.append(help)

		header(_("Filter of the picon list"))
		if len(server_choices) > 1:
			entry(_("Select Server:"), pm.server, _("The server the list of the picon sets comes from."))
		entry(_("Show group: "), pm.selected, _("Show only the picon sets of this group (satellite, cable, terrestrial)."))
		entry(_("Size"), pm.size, _("Show only the picon sets of this picon size."))
		entry(_("Creator"), pm.creator, _("Show only the picon sets of this creator."))
		entry(_("Color depth: "), pm.bit, _("Show only the picon sets of this color depth."))
		entry(_("Not older than X days:"), pm.alter, _("Show only the picon sets updated within the last X days (0: all)."))
		entry(_("Remember permanently?"), pm.saving, _("Yes: the filters above are kept for the next start. No: they apply until the plugin is closed."))

		header(_("Download"))
		files = [bouquetFile(x[0]) for x in allBouquets() if x and x[0]]  # the radio setting below changes them
		used = len(set(files) - skippedBouquets())
		bouquets = _("All") if used == len(files) else _("%d of %d") % (used, len(files))
		textLine(_("Bouquets:") + " {}   (".format(bouquets) + _("yellow button") + ")")
		self.helps[-1] = _("The bouquets whose channels get picons. The yellow button chooses them.")
		entry(_("Exclude IPTV channels:"), pm.exclude_iptv, _("Stream (IPTV) channels get no picons, and removing unused picons leaves theirs alone."))
		entry(_("Exclude radio channels:"), pm.exclude_radio, _("The radio bouquets get no picons."))
		entry(_("Skip the bouquet \"Last Scanned\":"), pm.skip_lastscanned, _("The channels found by the last scan get no picons."))
		entry(_("Include channels hidden by parental control:"), pm.protected, _("Channels the parental control hides in the channel list get picons too."))
		entry(_("Download all picons of the set (not only the bouquet channels):"), pm.whole_set, _("Every picon of the set, also for channels that are in no bouquet."))
		entry(_("Download only new and changed picons:"), pm.only_changed, _("When the same set is in the folder already, unchanged picons are only checked with the server, not loaded again."))
		entry(_("Save service name picons (SNP) as:"), pm.snpsave, _("The file names picons of sets by channel name are saved under. The service reference works with every image."))
		entry(_("Save a picon several channels share once (symlinks):"), pm.symlinks, _("Channels sharing a picon get a link to one file instead of a copy each."))
		entry(_("Streamrelay channels: picon of the relayed channel:"), pm.streamrelay, _("Channels relayed by the stream relay get the picon of the channel they relay."))

		header(_("Remove unused picons"))
		entry(_("Keep the picons of the channels of:"), pm.unused_scope, _("The picons of these channels count as used when removing unused picons."))
		entry(_("Move removed picons to the subfolder \"removed\":"), pm.move_unused, _("Removed picons are moved to the subfolder \"removed\" of the picon folder instead of deleted."))

		header(_("Other"))
		entry(_("Debug log:"), pm.logfile, _("A log of the downloads with times: into the enigma2 log or into a file."))
		if pm.logfile.value not in ("", CONSOLE):
			# bigger: the file becomes <file>.1
			entry("    " + _("Maximum log file size"), pm.logsize, _("A bigger log file is renamed to <file>.1 and a new one is started."))
		self["config"].setList(self.liste)
		self.showDescription()
		if not hasattr(self, "initialValues"):  # for cancel(): the values of this session, not the saved ones
			self.initialValues = [(x[1], x[1].value) for x in self.liste if len(x) >= 2]
			self.initialValues += [(x, x.value) for x in (pm.skipped_bouquets, pm.logsize)]

	def selectBouquets(self):
		self.session.openWithCallback(lambda *args: self.load_list(), PiconManagerBouquetScreen)

	def save(self):
		try:
			self.size = config.plugins.piconmanager.size.value
			self.creator = config.plugins.piconmanager.creator.value
			self.bit = config.plugins.piconmanager.bit.value
			self.alter = config.plugins.piconmanager.alter.value
			reload_picons = False

			if len(server_choices) > 1 and self.server != config.plugins.piconmanager.server.value:
				reload_picons = True
				self.server = config.plugins.piconmanager.server.value

			config.plugins.piconmanager.saving.save()

			# "Remember permanently" is about the filters: without it they stay set (not saved) for this session,
			# the options are always saved
			filters = (config.plugins.piconmanager.server, config.plugins.piconmanager.selected, config.plugins.piconmanager.size,
				config.plugins.piconmanager.creator, config.plugins.piconmanager.bit, config.plugins.piconmanager.alter)
			for x in self.liste:
				if len(x) >= 2 and (config.plugins.piconmanager.saving.value or not any(x[1] is f for f in filters)):
					x[1].save()
			config.plugins.piconmanager.skipped_bouquets.save()

			self.close(
				self.creator,
				self.size,
				self.bit,
				self.server,
				True,
				reload_picons,
				self.alter
			)

		except Exception as e:
			print("[PiconManager] Error saving piconmanager configuration: {}".format(e))
			logError("saving the settings")

	def cancel(self):
		for element, value in getattr(self, "initialValues", []):
			element.value = value
		self.close(self.creator, self.size, self.bit, self.server, False, False)


def main(session, **kwargs):
	session.open(PiconManagerScreen)


def Plugins(**kwargs):
	return PluginDescriptor(name=pname, description=pdesc, where=PluginDescriptor.WHERE_PLUGINMENU, icon="plugin.png", fnc=main)
