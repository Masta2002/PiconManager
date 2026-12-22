#######################################################################
# maintainer: einfall & schomi (schomi@vuplus-support.org)
#######################################################################
# This plugin is free software, you are allowed to
# modify it (if you keep the license),
# but you are not allowed to distribute/publish
# it without source code (this version and your modifications).
# This means you also have to distribute
# source code of your modifications.
#######################################################################
# this version is complete modified by shadowrider and NaseDC
# v2.5 Oberhesse - piconnames.py
# python3 fix by jbleyel
# v2.5-r4 MrServo
# 20250328 recode by @lululla
#######################################################################
#  Thanks to vuplus-support.org for the webspace
#######################################################################

# Built-in
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from csv import writer as csvWriter
from datetime import date
from difflib import SequenceMatcher
from io import StringIO
from json import dumps as jsonDumps, load as jsonLoad, loads
from platform import python_version
from email.utils import formatdate, parsedate_to_datetime
from os import access, listdir, makedirs, readlink, remove, rename, replace, rmdir, scandir, stat, statvfs, symlink, utime, W_OK
from os.path import basename, dirname, exists, getmtime, getsize, isdir, isfile, islink, ismount, join, lexists, realpath
from random import choice
from re import search, sub
from shutil import copy2, rmtree, which
from unicodedata import normalize
from urllib.parse import quote, unquote, urlsplit
from threading import Lock, get_ident, local
from time import localtime, monotonic, sleep, strftime, thread_time, time
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from twisted.internet import defer, reactor, threads
from twisted.python.failure import Failure
import requests

# Enigma2
import enigma
from enigma import (
	eListboxPythonMultiContent, eServiceCenter, eServiceReference, getDesktop, gFont, iServiceInformation,
	RT_HALIGN_CENTER, RT_HALIGN_LEFT, RT_HALIGN_RIGHT, RT_VALIGN_CENTER
)
from Screens.ChannelSelection import SimpleChannelSelection, service_types_radio, service_types_tv
from Screens.ChoiceBox import ChoiceBox
from Screens.Console import Console
from Screens.LocationBox import LocationBox
from Screens.HelpMenu import HelpableScreen
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ActionMap import ActionMap, HelpableActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import (
	ConfigInteger, ConfigNothing, ConfigSelection, ConfigSubsection, ConfigText,
	ConfigYesNo, NoSave, config, configfile, getConfigListEntry
)
from Components.FileList import FileList
from Components.Label import Label
from Components.Language import language
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.ProgressBar import ProgressBar
from Components.ScrollLabel import ScrollLabel
from Components.SelectionList import SelectionEntryComponent, SelectionList
from Plugins.Plugin import PluginDescriptor
from Tools.Directories import resolveFilename, SCOPE_CONFIG, SCOPE_FONTS, SCOPE_PLUGINS

# Local/project-specific
from ServiceReference import ServiceReference
from skin import parameters

from . import _, __version__, PICON_PATHS, DEFAULT_PICON_PATH
from .log import CONSOLE, LOG_FILES, log, logError, logTarget
from .logosources import (
	MAX_AGE, PB_CREATOR, PB_GROUP, PB_INDEX, PB_REPOS, PB_SAMPLE, PU_COMMITS, PU_CREATOR, PU_GROUP, PU_SAMPLE, PU_URL,
	OP_COMMITS, OP_CREATOR, OP_GROUP, OP_SAMPLE, OP_URL,
	logoNames, opNames, pbNames, puNames, pbIndexUrl, pbSetsFromIndex, pbSetsFromRepos, pbVariants, pngSize
)
from .piconnames import correctedFileName, getInteroperableNames, interoperableName, reducedName, VTiName
from .iptvlogos import accountLabel, apiUrl, logoPicon, parseStreams, wikimediaThumb, xtreamStream
from .archives import EXTRACT_PART, ArchiveError, MissingTool, downloadName, extractPicons, isArchiveName, pngFileProblem, readPicons
from .datapaths import DATA_ROOT, atomicWrite, dataPath, moveData, removeData
from .diagnosis import (
	BAD_NAME, BROKEN_FILE, BROKEN_LINK, MISSING as DIAG_MISSING, MOVED, NO_NAME, NOT_SEARCHED, OK as DIAG_OK, OTHER_FOLDER, OTHER_FORMAT,
	REMOVED as DIAG_REMOVED, REMOVED_FOLDER, FolderIndex, applyRenames, diagnoseChannel, fixedName, scanBadNames
)
from .picondirs import (
	DISPLAY_NAME, KIND_DISPLAY, KIND_PICON, RULE_NEWER, RULE_TARGET, backupBytes, deleteBackups, findFolders, folderKind, isNetwork,
	misnamedRenames, mountPoints, newStamp, piconCount, planMerge, readRecords, removeEmptyParent, runMerge, undoMerge, writeRecord
)
from .foldersets import SETS_FILE, addSet, ownedChannels, readSets, remainingSets, sameSet, writeSets
from .setindex import MANIFEST_FILE, Manifest, listingDate, parseListing, removeManifest
from .tvlogo import FRAMES as TV_FRAMES, available as tvPictureAvailable, findLogos, grabCorners
from .overviewtools import (
	cleanLeftovers, downloadProtected, fitPicon, lastChange, loadProtected, oddPicons, ownPicon, piconChecks, pngHeader, pngInfo, protectedTargets, pruneProtected, readJournal, recordChange,
	relabelLast, saveProtected, setProtected, undoLast, PNG_MAGIC, PROTECTED_FILE
)
from .piconstyle import (
	BACKGROUNDS, GLASSES, GRAPHIC_DIRS, NO_STYLE, SIZES, Style, applyStyle, backgroundDark, isTransparent, logoOnlyParts, logoStyled, mirrorToken, ownGraphics,
	parseStyleTag, pixelSize, reduceTool, shaped, styleActive, styleAvailable, styleFailed, styleTag
)
from .setbackground import GROUP_MAX, NoBackground, backgroundName, extractBackground, groupPicons, samplePicons, spreadFiles
from .textpicons import DARK, FONT_DIRS, LIGHT, MAX_LINES, MAX_TEXT, Look, findFont, listFonts, textLogo
from .piconeffects import FINISHES_COLOR2, SHAPES_ROUND, rgb


# constants
pname = _("PiconManager")
pdesc = _("Manage your Picons")
pversion = __version__

picon_tmp_dir = "/tmp/piconmanager/"
# the file time of a text picon and of a picon the style failed for: older than every picon of a server (a download
# replaces it), a real date (time 0 shows no date in the Windows file manager)
OLD_FILE_TIME = 946684800  # 2000-01-01 00:00 UTC
picon_info_file = "picons/picon_info.txt"
picon_list_file = "zz_picon_list.txt"
USER_DEFINED = "user_defined"  # old savetopath value of a folder chosen by the user
PROTECTED_PICONS = ("picon_default.png",)
MODE_REF, MODE_NAME, MODE_SNP, MODE_LOGO = "ref", "name", "snp", "logo"  # logo: a set of logosources.py
NOT_MODIFIED = "not modified"  # fetchFile(): the local picon is up to date
FETCH_FAILED = None  # fetchFile(): no connection, a server error or the file could not be written (not "not found")
DOWNLOAD_FAILED = "download failed"  # PiconDownloadEngine.downloadJob(): a download failed, see FETCH_FAILED
SET_FILES_MAX_AGE = 600  # seconds the preview uses the picon names of a set it loaded
SET_MARKER = ".piconmanager_set"  # data folder of the picon folder (datapaths): the set downloaded last (url), "only changed picons" needs the same set
INSTALLED_COLOR = 0x0000d000  # list text color of the picon set the picon folder holds
MISSING_FILE = "missing_picons.txt"  # data folder of the picon folder: the channels the last complete download found no picon for
MISSING_COLOR = 0x00ff6060  # list text color of a channel without picon
HEADER_COLOR = 0x00fba207  # bouquet picon editor: the bouquet lines
OWN_COLOR = 0x0060d0ff  # bouquet picon editor: an own picon


def rendererPiconPath():
	"""The picon folder the picon renderer shows the picons from when no path is set ("" when there is none or it
	is not writable): openATV's renderer searches the picon folders with picons of the flash and the drives
	(searchPaths, network shares not) and keeps the one it found the picon of a channel in (lastPiconPath). Before
	it showed a picon (just after the start of enigma2) the folder of searchPaths with the most picons: the first one
	is the flash folder, also when it holds a few picons only and the picons are on a drive."""
	try:
		from Components.Renderer import Picon as piconRenderer
	except Exception:
		return ""

	def usable(path):
		return bool(path) and not isNetwork(path) and isdir(path) and access(path, W_OK)
	last = getattr(piconRenderer, "lastPiconPath", None) or ""
	if usable(last):
		return last.rstrip("/")
	paths = [x for x in getattr(piconRenderer, "searchPaths", None) or [] if usable(x)]
	if not paths:
		with suppress(Exception):
			default = piconRenderer.getDefaultPiconPath() or ""
			if usable(default):
				return default.rstrip("/")
		return ""
	return max(paths, key=lambda x: piconCount(x)[0]).rstrip("/")  # max: the first of the same count


def imagePiconPath():
	"""The picon folder of the image ("" when there is none): openATV's multi-path mode uses the path set for the
	infobar, its single-path mode none of the paths (the renderer searches the picon folders, see
	rendererPiconPath); VTi and others config.usage.picon_dir."""
	with suppress(Exception):
		picon = config.picon
		if picon.mode.value:
			path = getattr(picon, f"set{picon.infobar.value}").path.value
			if path and path.strip("/"):
				return path.rstrip("/")
		return rendererPiconPath()
	with suppress(Exception):
		path = config.usage.picon_dir.value
		if path and path.strip("/"):
			return path.rstrip("/")
	return rendererPiconPath()


def chosenPiconFolder():
	"""The picon folder the user chose ("": none, the plugin takes the one of the image)."""
	value = config.plugins.piconmanager.savetopath.value.rstrip("/")
	return "" if value == USER_DEFINED else value


def piconFolder():
	"""The picon folder of the plugin: the one the user chose, else the one the image shows its picons from (asked
	every time: a drive mounted after the start of enigma2 and the folder the renderer found the picons in count)."""
	return chosenPiconFolder() or imagePiconPath() or DEFAULT_PICON_PATH


def displayPiconPaths():
	"""The picon folders of the front display: openATV's multi-path display path when the infobar and the channel
	list use another one."""
	paths = []
	with suppress(Exception):
		picon = config.picon
		if picon.mode.value and picon.display.value not in (picon.infobar.value, picon.channelselection.value):
			path = getattr(picon, f"set{picon.display.value}").path.value.rstrip("/")
			if path:
				paths.append(path)
	return paths


def rendererSearchPaths():
	"""The folders openATV's picon renderers (channels and front display) found picons in."""
	paths = []
	for name in ("Picon", "LcdPicon"):
		with suppress(Exception):
			module = __import__(f"Components.Renderer.{name}", fromlist=[name])
			paths += [x.rstrip("/") for x in getattr(module, "searchPaths", None) or []]
	return paths


def piconFolders(keep=()):
	"""The picon folders of the receiver (picondirs.findFolders): of the image, of the renderers, the usual ones,
	the folders with a set of the plugin and the usual folders on every drive; keep: also without picons."""
	candidates = imagePiconPaths() + displayPiconPaths() + rendererSearchPaths() + list(PICON_PATHS) + updateFolders()
	return findFolders(candidates, mountPoints(), displayPiconPaths(), keep)


def resetRenderers(removed=(), added=()):
	"""Folders were renamed or merged: the picon renderers forget the removed folders, know the added ones (a folder
	of picons the renderer looks for) and search the picon of a channel again (they keep the folder they found the
	picons in). searchPaths is changed in place, not built again: skins add their own folders to it."""
	removedReal = {realpath(x.rstrip("/")) for x in removed}
	for name, reset, wanted in (("Picon", "resetPiconPath", ("picon",)), ("LcdPicon", "resetLcdPiconPath", ("picon", DISPLAY_NAME))):
		with suppress(Exception):
			module = __import__(f"Components.Renderer.{name}", fromlist=[name])
			paths = getattr(module, "searchPaths", None)
			if isinstance(paths, list):
				for path in [x for x in paths if realpath(x.rstrip("/")) in removedReal or x.rstrip("/") in removed]:
					paths.remove(path)
				for path in added:
					entry = join(path.rstrip("/"), "")
					if basename(path.rstrip("/")) in wanted and entry not in paths and isdir(path):
						paths.append(entry)
			if hasattr(module, reset):
				getattr(module, reset)()


# http: the TLS handshake of the server often hangs ~10 s and gets reset (checked 2026-10), http answers at once
server_choices = [("http://picons.vuplus-support.org/", "VTi: vuplus-support.org"), ]
agents = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.10 Safari/605.1.1'}

# config declare
config.plugins.piconmanager = ConfigSubsection()
config.plugins.piconmanager.alter = ConfigInteger(default=0, limits=(0, 1000))
config.plugins.piconmanager.debug = ConfigYesNo(default=False)  # old "debug logging" switch, see logfile
config.plugins.piconmanager.logfile = ConfigSelection(default="", choices=[("", _("No")), (CONSOLE, _("Yes, to the enigma2 log"))] + [(x, _("Yes, to file %s") % x) for x in LOG_FILES])
config.plugins.piconmanager.logsize = ConfigSelection(default="2", choices=[(x, f"{x} MB") for x in ("1", "2", "5", "10")])
if config.plugins.piconmanager.debug.value:  # the old switch on: the log goes to the image log folder
	config.plugins.piconmanager.logfile.value = LOG_FILES[0]
	config.plugins.piconmanager.logfile.save()
	config.plugins.piconmanager.debug.value = False
	config.plugins.piconmanager.debug.save()
# the picon folder the user chose; "": the folder the image shows its picons from, found when it is needed (piconFolder)
config.plugins.piconmanager.savetopath = ConfigText(default="", fixed_size=False)
# the chosen picon folder (empty) the question "picons found in another folder" was answered with no for
config.plugins.piconmanager.folder_hint = ConfigText(default="", fixed_size=False)
config.plugins.piconmanager.saving = ConfigYesNo(default=True)
config.plugins.piconmanager.selected = ConfigText(default="All", fixed_size=False)
config.plugins.piconmanager.server = ConfigSelection(default=server_choices[0][0], choices=server_choices)
config.plugins.piconmanager.spicon = ConfigText(default="", fixed_size=False)
config.plugins.piconmanager.snpsave = ConfigSelection(default="ref", choices=[("ref", _("Service reference (all images)")), ("snp", _("Service name (SNP)")), ("utf8", _("Service name UTF-8 (utf8snp)")), ("vti", _("VTi name"))])
config.plugins.piconmanager.exclude_iptv = ConfigYesNo(default=False)
config.plugins.piconmanager.iptv_loose = ConfigYesNo(default=False)
config.plugins.piconmanager.protected = ConfigYesNo(default=True)
config.plugins.piconmanager.exclude_radio = ConfigYesNo(default=False)
config.plugins.piconmanager.only_changed = ConfigYesNo(default=True)
config.plugins.piconmanager.move_unused = ConfigYesNo(default=False)
# unused picons: "all" counts the channels of every bouquet (IPTV and radio too), "download" those the download uses
config.plugins.piconmanager.unused_scope = ConfigSelection(default="all", choices=[("all", _("all bouquets")), ("download", _("as for the download"))])
config.plugins.piconmanager.whole_set = ConfigYesNo(default=False)
config.plugins.piconmanager.skip_lastscanned = ConfigYesNo(default=False)  # download: leave out the bouquet "Last Scanned"
# download / bouquet picon editor: a picon several channels share is saved once, the other channels get a symlink to it
config.plugins.piconmanager.symlinks = ConfigYesNo(default=True)
config.plugins.piconmanager.notify_missing = ConfigYesNo(default=True)  # a note of new channels without picon (MissingPiconWatch)
# picon style, text picons: all: a download makes a set of text picons (the channel names) instead of loading the
# picons of the set; missing: text picons for the channels a download found no picon for
config.plugins.piconmanager.text_picons = ConfigSelection(default="", choices=[("", _("No")), ("all", _("Yes")), ("missing", _("only for missing picons"))])
config.plugins.piconmanager.overview_groups = ConfigYesNo(default=False)  # bouquet picon editor grouped by bouquets (EPG key)
# the bouquet picon editor also in the menu of the channel list (at the marked channel) / the extensions menu (at the
# playing channel)
config.plugins.piconmanager.menu_entry = ConfigSelection(default="", choices=[("", _("No")), ("channel", _("Channel list menu")), ("extensions", _("Extensions menu")),
	("both", _("Channel list menu and extensions menu"))])
config.plugins.piconmanager.overview_zap = ConfigYesNo(default=False)  # bouquet picon editor: the channel under the cursor plays
# back up the picons (More): a ZIP file or a folder, the file names ("": as in the picon folder, else a name format:
# the picons of the channels of the bouquets), which picons, CSV lists of the channels, where; only the lists: of which
# channels and in which format
config.plugins.piconmanager.backup_kind = ConfigSelection(default="zip", choices=[("zip", _("ZIP file")), ("folder", _("Folder")), ("lists", _("only lists of the channels"))])
config.plugins.piconmanager.backup_names = ConfigSelection(default="", choices=[("", _("as in the picon folder"))] + list(config.plugins.piconmanager.snpsave.choices.choices))
config.plugins.piconmanager.backup_scope = ConfigSelection(default="all", choices=[("all", _("all picons of the folder")), ("channels", _("the picons of the channels of the bouquets"))])
config.plugins.piconmanager.backup_lists = ConfigYesNo(default=False)
config.plugins.piconmanager.backup_channels = ConfigSelection(default="bouquets", choices=[("bouquets", _("Channels of the bouquets")), ("all", _("all channels of the channel list"))])
config.plugins.piconmanager.backup_listformat = ConfigSelection(default="text", choices=[("text", _("Text (aligned columns)")), ("csv", _("CSV (spreadsheet)"))])
config.plugins.piconmanager.backup_path = ConfigText(default="/media/hdd/backup/", fixed_size=False)
config.plugins.piconmanager.lastdownload = ConfigText(default="", fixed_size=False)  # date of the last complete download
config.plugins.piconmanager.lastdownloadset = ConfigText(default="", fixed_size=False)  # and the picon set it loaded
# bouquet files left out (| separated, e.g. userbouquet.iptv.tv): new bouquets are used without a change of the settings
config.plugins.piconmanager.skipped_bouquets = ConfigText(default="", fixed_size=False)
# picon style after the download (piconstyle.py): background, mirror effect, fewer colours
config.plugins.piconmanager.style_enabled = ConfigYesNo(default=True)  # off: no style, the options keep their values


def backgroundChoices():
	"""No background, the templates, a colour and a graphic of your own (chosen in its own line)."""
	return [("", _("No"))] + [(x, x.replace("_", " ")) for x in BACKGROUNDS] + [("color", _("Colour")), ("file", _("Graphic of your own"))]


def glassChoices():
	return [("", _("as the background")), ("none", _("No"))] + [(x, x.replace("_", " ")) for x in GLASSES] + [("file", _("Graphic of your own"))]


def graphicChoices(kind):
	"""The graphics of your own (piconstyle.GRAPHIC_DIRS) of "backgrounds" / "glass"."""
	return [(x, x[:-4]) for x in ownGraphics(kind)] or [("", _("none found"))]


def graphicSetting(kind):
	"""The setting of a graphic of your own: the first one by default, always saved (another one may be first later)."""
	choices = graphicChoices(kind)
	element = ConfigSelection(default=choices[0][0], choices=choices)
	element.save_forced = True
	return element


COLORS = (("000000", _("Black")), ("2E2E2E", _("Dark grey")), ("383E42", _("Anthracite")), ("6E6E6E", _("Grey")),
	("BDBDBD", _("Light grey")), ("D9DDE2", _("Silver")), ("F3E9D2", _("Cream")), ("FFFFFF", _("White")),
	("0A173A", _("Midnight blue")), ("000080", _("Navy")), ("27408B", _("Royal blue")), ("4682B4", _("Steel blue")),
	("3A8FD9", _("Sky blue")), ("A9D3F0", _("Ice blue")), ("00B7EB", _("Cyan")), ("005F6A", _("Petrol")), ("149BAF", _("Teal")),
	("2EC4B6", _("Turquoise")), ("98E2C6", _("Mint")),
	("14401F", _("Dark green")), ("1E8C5A", _("Emerald")), ("008A00", _("Green")), ("7CB82F", _("Lime")), ("6D8764", _("Olive")),
	("5C0A0A", _("Dark red")), ("6E0F2B", _("Burgundy")), ("7A3B3F", _("Wine red")), ("E51400", _("Red")), ("FF6F59", _("Coral")),
	("C3461B", _("Orange")), ("FFB000", _("Amber")),
	("5D3A1F", _("Brown")), ("B87333", _("Copper")), ("A0652B", _("Bronze")), ("D9C9A8", _("Beige")), ("C9A227", _("Gold")),
	("D8C100", _("Yellow")),
	("4B1B4F", _("Plum")), ("6C0AAB", _("Violet")), ("A68ADB", _("Lavender")), ("C2187A", _("Magenta")), ("F472D0", _("Pink")))


config.plugins.piconmanager.background = ConfigSelection(default="", choices=backgroundChoices())
config.plugins.piconmanager.bg_color = ConfigSelection(default="000000", choices=list(COLORS))
OPACITIES = [(str(x), f"{x} %") for x in range(100, 0, -10)]
config.plugins.piconmanager.bg_opacity = ConfigSelection(default="100", choices=OPACITIES)
config.plugins.piconmanager.mirror = ConfigYesNo(default=False)
config.plugins.piconmanager.mirror_strength = ConfigSelection(default="2", choices=[("1", _("weak")), ("2", _("medium")), ("3", _("strong"))])
config.plugins.piconmanager.mirror_size = ConfigSelection(default="33", choices=[(x, f"{x} %") for x in ("20", "33", "50", "75", "100")])
config.plugins.piconmanager.glass = ConfigSelection(default="", choices=glassChoices())
config.plugins.piconmanager.padding = ConfigSelection(default="", choices=[("", _("as the background"))] + [(str(x), f"{x} %") for x in range(0, 22, 2)])
config.plugins.piconmanager.offset = ConfigSelection(default="0", choices=[(str(x), f"{x:+d} %" if x else "0") for x in range(-20, 22, 2)])
config.plugins.piconmanager.nowhite = ConfigYesNo(default=False)
config.plugins.piconmanager.brighten = ConfigYesNo(default=False)  # 2.7.5, now contrast "light" (migrateStyleSettings)
config.plugins.piconmanager.corners = ConfigSelection(default="0", choices=[("0", _("No"))] + [(str(x), f"{x} %") for x in range(5, 55, 5)])  # 2.7.5, now shape
config.plugins.piconmanager.reduce_colors = ConfigYesNo(default=False)
config.plugins.piconmanager.style_size = ConfigSelection(default="", choices=[("", _("as the set"))] + [(x, x) for x in SIZES])

# 2.7.7: the generated effects (piconeffects.py)
FINISH_CHOICES = [("", _("None")), ("satin", _("Satin")), ("gloss", _("High gloss")), ("metallic", _("Metallic")), ("chrome", _("Chrome")),
	("linear", _("Linear gradient")), ("radial", _("Radial gradient")), ("pearl", _("Mother of pearl")), ("holo", _("Holographic")),
	("chameleon", _("Chameleon"))]
TEXTURE_CHOICES = [("", _("None")), ("brushed", _("Brushed")), ("linen", _("Linen")), ("leather", _("Leather")), ("hammered", _("Hammered")),
	("mosaic", _("Mosaic")), ("honeycomb", _("Honeycomb")), ("dots", _("Dots")), ("stripes", _("Stripes")), ("checker", _("Checkered")),
	("glitter", _("Glitter")), ("rust", _("Rust")), ("patina", _("Patina"))]
SHAPE_CHOICES = [("", _("Square")), ("rounded", _("Rounded")), ("chamfer", _("Chamfered")), ("notch", _("Notched")), ("pillow", _("Pillow")),
	("barrel", _("Barrel")), ("squircle", _("Squircle")), ("tab", _("Two corners")), ("hexagon", _("Hexagon")), ("slant", _("Slanted"))]
SECOND_COLORS = [("", _("automatic"))] + list(COLORS)
# text picons: fonts of your own first, then the skin fonts and those of the image
TEXT_FONT_DIRS = ("/etc/enigma2/PiconManager/fonts", resolveFilename(SCOPE_FONTS)) + FONT_DIRS
config.plugins.piconmanager.text_font = ConfigSelection(default="", choices=[("", _("automatic"))] + listFonts(TEXT_FONT_DIRS))
config.plugins.piconmanager.text_color = ConfigSelection(default="", choices=SECOND_COLORS)  # automatic: light or dark for the background
config.plugins.piconmanager.text_weight = ConfigSelection(default="", choices=[("", _("normal")), ("bold", _("bold")), ("italic", _("italic")), ("bold_italic", _("bold italic"))])
config.plugins.piconmanager.text_underline = ConfigYesNo(default=False)
config.plugins.piconmanager.text_outline = ConfigYesNo(default=True)
config.plugins.piconmanager.text_shadow = ConfigYesNo(default=False)
config.plugins.piconmanager.text_case = ConfigSelection(default="", choices=[("", _("as in the channel list")), ("upper", _("upper case"))])
config.plugins.piconmanager.text_lines = ConfigSelection(default=str(MAX_LINES), choices=[(str(x), str(x)) for x in range(1, MAX_LINES + 1)])
config.plugins.piconmanager.text_size = ConfigSelection(default=str(int(MAX_TEXT * 100)), choices=[(x, f"{x} %") for x in ("24", "30", "36", "44", "52", "60")])
TEXT_SETTINGS = ("text_picons", "text_font", "text_color", "text_weight", "text_underline", "text_outline", "text_shadow", "text_case",
	"text_lines", "text_size")  # options of the picon style, the look of the text picons
config.plugins.piconmanager.bg_file = graphicSetting("backgrounds")
config.plugins.piconmanager.bg_finish = ConfigSelection(default="", choices=FINISH_CHOICES)
config.plugins.piconmanager.bg_color2 = ConfigSelection(default="", choices=SECOND_COLORS)
config.plugins.piconmanager.bg_texture = ConfigSelection(default="", choices=TEXTURE_CHOICES)
config.plugins.piconmanager.vignette = ConfigYesNo(default=False)
config.plugins.piconmanager.logo_effect = ConfigSelection(default="", choices=[("", _("None")), ("shadow", _("Shadow")), ("glow", _("Glow (neon)")), ("relief", _("Relief"))])
config.plugins.piconmanager.glow_color = ConfigSelection(default="3A8FD9", choices=list(COLORS))
config.plugins.piconmanager.logo_mono = ConfigSelection(default="", choices=[("", _("No")), ("auto", _("automatic"))] + list(COLORS))
config.plugins.piconmanager.contrast = ConfigSelection(default="", choices=[("", _("No")), ("light", _("Dark parts light")), ("dark", _("Light parts dark")),
	("auto", _("automatic"))])
config.plugins.piconmanager.mirror_all = ConfigYesNo(default=False)
config.plugins.piconmanager.glass_file = graphicSetting("glass")
config.plugins.piconmanager.shape = ConfigSelection(default="", choices=SHAPE_CHOICES)
config.plugins.piconmanager.shape_strength = ConfigSelection(default="20", choices=[(str(x), f"{x} %") for x in range(10, 110, 10)])
config.plugins.piconmanager.shape_round = ConfigYesNo(default=False)
config.plugins.piconmanager.frame = ConfigSelection(default="", choices=[("", _("No")), ("line", _("Line")), ("bevel", _("3D edge"))])
config.plugins.piconmanager.frame_width = ConfigSelection(default="3", choices=[(str(x), f"{x} %") for x in range(1, 11)])
config.plugins.piconmanager.frame_color = ConfigSelection(default="C9A227", choices=list(COLORS))
config.plugins.piconmanager.frame_finish = ConfigSelection(default="metallic", choices=FINISH_CHOICES)
config.plugins.piconmanager.frame_color2 = ConfigSelection(default="", choices=SECOND_COLORS)
config.plugins.piconmanager.frame_opacity = ConfigSelection(default="100", choices=OPACITIES)


def migrateStyleSettings():
	"""The style settings of 2.7.5 / 2.7.6 in the options of 2.7.7 (once): a graphic of your own was a value of the
	background / glass ("file_<name>"), the rounded corners and "dark logo parts light" were options of their own.
	The style stays the same (the same style tag: the sets are not loaded again)."""
	pm = config.plugins.piconmanager
	changed = []
	for element, fileElement in ((pm.background, pm.bg_file), (pm.glass, pm.glass_file)):
		saved = element.saved_value or ""
		if saved.startswith("file_"):
			name = saved[5:]
			element.value = "file" if name in [x[0] for x in fileElement.choices.choices] else ""
			if element.value:
				fileElement.value = name
			changed += [element, fileElement]
	if pm.shape.saved_value is None and pm.corners.value != "0":
		pm.shape.value = "rounded"
		pm.shape_strength.value = str(int(pm.corners.value) * 2)
		pm.corners.value = "0"
		changed += [pm.shape, pm.shape_strength, pm.corners]
	if pm.contrast.saved_value is None and pm.brighten.value:
		pm.contrast.value = "light"
		pm.brighten.value = False
		changed += [pm.contrast, pm.brighten]
	for element in changed:
		element.save()
	if changed:
		configfile.save()


migrateStyleSettings()

RT_ELLIPSIS = getattr(enigma, "RT_ELLIPSIS", 0)  # "..." at the end of a cut text (openATV), else just cut
PLUGIN_PIC = resolveFilename(SCOPE_PLUGINS, "Extensions/PiconManager/pic/")


def uiScale():
	"""The desktop size to the 1280x720 the skins of the plugin are made for. Asked every time: openATV changes the
	resolution of the GUI without a restart, a factor of the start would draw every screen in the old size."""
	try:
		return getDesktop(0).size().width() / 1280.0
	except Exception:
		return 1.0


def listItemHeight():
	return int(30 * uiScale())


def scaledSkin(skin, scale):
	skin = skin.replace("{pic}", PLUGIN_PIC)
	if abs(scale - 1.0) < 0.01:
		return skin

	def scaleNumbers(match):
		values = (str(round(int(x) * scale)) if x.strip().isdigit() else x for x in match.group(2).split(","))
		return f'{match.group(1)}{",".join(values)}"'

	skin = sub(r'((?:position|size|itemHeight)=")([^"]+)"', scaleNumbers, skin)
	return sub(r'(font="[^;"]+;)(\d+)"', scaleNumbers, skin)


class ScaledSkin:
	"""The skin of a screen class (designed for 1280x720), scaled to the desktop size when the screen is opened: the
	skin attribute reads as the skin text for the resolution of the moment (one text per resolution)."""

	def __init__(self, skin):
		self.raw = skin
		self.scaled = {}

	def __get__(self, instance, owner=None):
		scale = uiScale()
		if scale not in self.scaled:
			self.scaled[scale] = scaledSkin(self.raw, scale)
		return self.scaled[scale]


def colorButtons(y, colors, x=20, step=245, widths=(200,), font=22, gap=None, widgets=()):
	"""Skin snippet of the color buttons: the round button picture (scaled with the skin) centered to its key_xxx label.
	With gap the buttons follow each other (label width + gap) instead of a fixed step. The labels do not wrap: a
	second line was cut off and moved the first one up. The colors in widgets get the ring as widget ring_xxx (a
	Pixmap the screen hides while the key does nothing)."""
	parts = []
	left = x
	for i, color in enumerate(colors):
		width = widths[min(i, len(widths) - 1)]
		kind = f'widget name="ring_{color}"' if color in widgets else "ePixmap"
		parts.append(f'<{kind} position="{left},{y + 3}" size="25,25" zPosition="3" pixmap="{{pic}}button_{color}.png" scale="1" transparent="1" alphatest="blend" />')
		parts.append(f'<widget name="key_{color}" position="{left + 32},{y}" size="{width},31" font="Regular;{font}" transparent="1" zPosition="3" valign="center" noWrap="1" />')
		left += 32 + width + gap if gap is not None else step
	return "\n".join(parts)


def percent(done, total):
	"""done of total in percent (0-100) for a progress bar."""
	return min(100, int(done * 100 / total)) if total > 0 else 0


def formatGroup(value):
	"""The display text of a picon group ("All" translated, "+" / "_" of old group names as space / comma)."""
	return _("All") if value == "All" else str(value).replace("_", ", ").replace("+", " ")


def ensure_str(s):
	if isinstance(s, bytes):
		return s.decode("utf-8", errors="replace")
	return s


def widgetWidth(widget):
	"""The width of a shown widget, 0 before it exists."""
	instance = getattr(widget, "instance", None)
	return instance.size().width() if instance else 0


def ListEntry(entry, installed=False, listWidth=0):
	"""A list line with the text entry[0]; installed: the picon set the picon folder holds (green, "installed" note).
	listWidth: the width of the list (a skin parameter for the screen of another skin must not reach beyond it)."""
	x, y, w, h = parameters.get("PiconManagerList", (int(5 * uiScale()), 0, int(1120 * uiScale()), listItemHeight()))
	if listWidth:
		w = min(w, listWidth - x)
	color = (INSTALLED_COLOR, INSTALLED_COLOR) if installed else ()
	if len(entry) <= 8:  # a message line
		return [entry, (eListboxPythonMultiContent.TYPE_TEXT, x, y, w, h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER, entry[0]) + color]
	# a picon set: the name left (shortened with "..." where the image can), size / bit / date / uploader in
	# a column of their own on the right, always visible
	setName, setData = entry[8]
	if installed:
		setName = f"• {setName}"  # the bullet is in the usual skin fonts, the green colour says the rest
	gap = int(10 * uiScale())
	w -= int(30 * uiScale())  # room for the scrollbar (drawn inside the list, VTi too)
	dataWidth = int(w * 0.36)
	return [entry,
		(eListboxPythonMultiContent.TYPE_TEXT, x, y, w - dataWidth - gap, h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER | RT_ELLIPSIS, setName) + color,
		(eListboxPythonMultiContent.TYPE_TEXT, x + w - dataWidth, y, dataWidth, h, 0, RT_HALIGN_RIGHT | RT_VALIGN_CENTER | RT_ELLIPSIS, setData) + color]


def createPiconMenuList():
	menuList = MenuList([], enableWrapAround=True, content=eListboxPythonMultiContent)
	font, size = parameters.get("PiconManagerListFont", ('Regular', int(22 * uiScale())))
	menuList.l.setFont(0, gFont(font, size))
	menuList.l.setItemHeight(listItemHeight())
	return menuList


def showPiconPixmap(widget, path):
	"""Show the picon file path in the Pixmap widget, hide the widget when that fails; True when it is shown."""
	if path and exists(path):
		try:
			instance = widget.instance
			instance.setPixmapFromFile(path)
			if hasattr(instance, "setPixmapScale") and hasattr(enigma, "BT_SCALE"):
				instance.setPixmapScale(enigma.BT_SCALE)
			else:  # images without the scale flags (setScale is deprecated where they exist)
				instance.setScale(1)
			widget.show()
			return True
		except Exception as e:
			print(f"[PiconManager] Error loading picon {path}: {e}")
			logError(f"Failed to load {path}")
	widget.hide()
	return False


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


_revalidated = {}  # url: (ETag, content) of the lists fetchRevalidated() loaded


def fetchRevalidated(url):
	"""fetchData() for lists that are loaded again and again (logo lists, GitHub tree): with the ETag of the last
	load the server answers 304 when the list did not change, only a changed list is transferred (runs in a thread)."""
	cached = _revalidated.get(url)
	headers = {"If-None-Match": cached[0]} if cached else {}
	response = httpSession().get(url, timeout=(3.05, 10), headers=headers)
	if response.status_code == 304 and cached:
		log(f"unchanged  {url} (304)")
		return cached[1]
	response.raise_for_status()
	if etag := response.headers.get("ETag"):
		_revalidated[url] = (etag, response.content)
	return response.content


def loadSetFiles(mode, dirUrl, listUrl, listFile="", withReduced=False):
	"""The picon names of a set, their reduced names and the file index of the set (see setindex) with one request:
	(names, reduced names, index); index None when the server gives none (the picon list and one request per
	picon then) (runs in a thread). Logo sets: ([], [], index), their names are in logoNames()."""
	if mode == MODE_LOGO:
		names = logoNames(dirUrl)
		if not names.load(dirUrl, fetchRevalidated, maxAge=0):
			raise RuntimeError("no logo names in the lists of the logo set")
		return [], [], dict(names.versions)
	try:
		index = parseListing(fetchData(f"{dirUrl}/").decode("utf-8", "replace"))
	except Exception as e:
		log(f"no file listing of {dirUrl}/: {e}")
		index = {}
	if not index:
		nameList, reducedList = loadPiconNames(listUrl, listFile, withReduced)
		return nameList, reducedList, None
	nameList = sorted(x[:-4] for x in index)
	log(f"file listing {dirUrl}/: {len(index)} picons")
	return nameList, [reducedName(x) for x in nameList] if withReduced else [], index


def fetchFile(url, path, png=False, conditional=False):
	"""Download url to path (runs in a thread).

	The data goes to a temporary file first, so a failed or aborted download never leaves a broken
	picon behind and an existing symlink gets replaced instead of overwriting the shared target.
	With png=True everything that is not a whole PNG (error pages, a picon that broke off, no picture size) is
	rejected (archives.pngFileProblem). With conditional=True an existing file is only replaced when the server
	has a newer one (If-Modified-Since), else NOT_MODIFIED is returned. The file gets the Last-Modified time of the server. Returns True, False (the server
	has no such PNG) or FETCH_FAILED (no connection, a server error, the file could not be written).
	"""
	headers = {}
	if conditional and isfile(path) and not islink(path):
		# the exact time of the file (it got the Last-Modified time of the server): nginx (picon server) answers 304
		# only for exactly that time ("if_modified_since exact"), a second more was a 200 for every picon. On FAT
		# (2 second steps) an odd server time does not match: the picon is loaded again, the manifest (setindex)
		# keeps it from then on.
		headers["If-Modified-Since"] = formatdate(int(getmtime(path)), usegmt=True)
	tmp = f"{path}.{get_ident()}.part"  # per thread: two downloads of the same file never share it
	# log: the file name (the download logs the set url and the folder once), the saved name when it differs
	fileName, savedName = unquote(url.rsplit("/", 1)[-1]), basename(path)
	if path.startswith(picon_tmp_dir):
		name = f"(preview) {fileName}"
	else:
		name = fileName if savedName == fileName else f"{fileName} -> {savedName}"
	try:
		with httpSession().get(url, stream=True, timeout=(10, 30), headers=headers) as response:
			if response.status_code == 304 and headers:
				log(f"unchanged  {name}")
				return NOT_MODIFIED
			lastModified = response.headers.get("Last-Modified")
			# the size the server announced: a connection that broke off gives less (only without compression)
			length = response.headers.get("Content-Length", "") if not response.headers.get("Content-Encoding") else ""
			if response.status_code != 200:
				log(f"HTTP {response.status_code}   {url}")  # the whole url: it can be opened in a browser
				return FETCH_FAILED if response.status_code >= 500 or response.status_code == 429 else False
			size = 0
			with open(tmp, "wb") as f:
				for chunk in response.iter_content(chunk_size=8192):
					if not chunk:
						continue
					if png and size == 0 and not chunk.startswith(PNG_MAGIC):
						log(f"not a PNG  {url}")  # mostly an error page of the server
						break
					f.write(chunk)
					size += len(chunk)
		if size and length.isdigit() and int(length) != size:
			log(f"incomplete {name} ({size} of {length} B)")
			size, result = 0, FETCH_FAILED
		elif size and png and (problem := pngFileProblem(tmp)):
			log(f"broken PNG {url}: {problem}")
			size, result = 0, False
		else:
			result = False
		if size:
			if lastModified:
				with suppress(Exception):
					mtime = parsedate_to_datetime(lastModified).timestamp()
					utime(tmp, (mtime, mtime))
			replace(tmp, path)
			log(f"loaded     {name} ({size} B)")
			return True
	except Exception as e:
		log(f"failed     {url}: {e}")
		result = FETCH_FAILED
	with suppress(OSError):
		remove(tmp)
	return result


def fetchLastModified(url):
	"""The Last-Modified date of url, None when the server does not tell it or can not be reached (runs in a thread)."""
	with suppress(Exception):
		response = httpSession().head(url, timeout=(3.05, 10), allow_redirects=True)
		if response.status_code == 200 and response.headers.get("Last-Modified"):
			return parsedate_to_datetime(response.headers["Last-Modified"]).date()
	return None


def fetchGithubDate(url):
	"""The date of the last commit of a GitHub API commits url, None on errors (runs in a thread)."""
	with suppress(Exception):
		return date.fromisoformat(loads(fetchData(url).decode("utf-8"))[0]["commit"]["committer"]["date"][:10])
	return None


def fetchSampleSize(url):
	"""The "WIDTHxHEIGHT" of a PNG by its first bytes, "" on errors (runs in a thread)."""
	with suppress(Exception):
		response = httpSession().get(url, timeout=(3.05, 10), headers={"Range": "bytes=0-63"})
		if response.status_code in (200, 206):
			return pngSize(response.content[:64])
	return ""


_pbSets = [None, []]  # monotonic() of the last load of the PiconBrowser sets that worked, the sets


def loadPbSets():
	"""[(name, folder url, size, date)] of the PiconBrowser sets: their list sets.json and the 9 known variants it
	does not list (yet) as long as it does not retire them, else the repositories of their GitHub organisation (new
	sets without a plugin update), else the 9 known variants. Loaded again after MAX_AGE, the ETag makes an
	unchanged list cheap (an answer 304 without the list) (runs in a thread)."""
	if _pbSets[0] is not None and monotonic() - _pbSets[0] < MAX_AGE:
		return _pbSets[1]
	sets, source, retired = [], "", []
	try:
		sets, retired = pbSetsFromIndex(fetchRevalidated(PB_INDEX))
		source = "sets.json"
	except Exception as e:
		log(f"PiconBrowser sets: no sets.json: {e}")
	if not sets:
		try:
			sets = pbSetsFromRepos(fetchRevalidated(PB_REPOS))
			source = "GitHub repositories"
		except Exception as e:
			log(f"PiconBrowser sets: no GitHub repositories: {e}")
	known = {x[1] for x in pbVariants()}
	if sets and source == "sets.json":
		listed = {x[1] for x in sets}
		missing = [x for x in pbVariants() if x[1] not in listed and x[1] not in retired]
		if missing:  # sets without an info/set.json (yet): they are there all the same
			pbDate = fetchLastModified(pbIndexUrl(missing[0][1]))
			sets = sets + [(name, dirUrl, size, pbDate) for name, dirUrl, size in missing]
	usable = []
	for name, dirUrl, size, setDate in sets:
		if not size or (source != "sets.json" and dirUrl not in known):
			# a new repository: the width is only a guess (220 may be 220x132 or 220x88), its sample picon tells
			size = fetchSampleSize(f"{dirUrl}/{PB_SAMPLE}") or size
		if size:
			usable.append((name, dirUrl, size, setDate))
		else:
			log(f"PiconBrowser set {dirUrl}: size unknown, left out")
	if not usable:
		pbDate = fetchLastModified(pbIndexUrl(pbVariants()[0][1]))
		log("PiconBrowser sets: the 9 known variants")
		return [(name, dirUrl, size, pbDate) for name, dirUrl, size in pbVariants()]
	new = ", ".join(x[1].rsplit("/", 1)[-1] for x in usable if x[1] not in known)
	log(f"PiconBrowser sets: {len(usable)} from {source}{f' (new: {new})' if new else ''}{f' (retired: {len(retired)})' if retired else ''}")
	_pbSets[:] = [monotonic(), usable]
	return usable


def fetchPiconList(url):
	"""The picon list of the server, the PiconBrowser sets and the dates of the PiconsUpdater and OwnerPlugins sets
	(runs in a thread)."""
	return fetchData(url), loadPbSets(), fetchGithubDate(PU_COMMITS), fetchGithubDate(OP_COMMITS)


def currentStyle():
	"""The piconstyle.Style of the settings; all but fewer colours only with Pillow. Values of options that do
	nothing in this style (padding without a logo style ...) are left out: they would load the set again."""
	pm = config.plugins.piconmanager
	reduce = pm.reduce_colors.value and bool(reduceTool())
	if not pm.style_enabled.value:
		return NO_STYLE
	if not styleAvailable():
		return NO_STYLE._replace(reduce=reduce)
	background = pm.background.value
	finish = color2 = texture = ""
	if background == "color":
		background = "color_{}{:02X}".format(pm.bg_color.value, round(int(pm.bg_opacity.value) * 255 / 100))
		finish, texture = pm.bg_finish.value, pm.bg_texture.value
		color2 = pm.bg_color2.value if finish in FINISHES_COLOR2 else ""
	elif background == "file":
		background = f"file_{pm.bg_file.value}" if pm.bg_file.value else ""
	glass = pm.glass.value
	if glass == "file":
		glass = f"file_{pm.glass_file.value}" if pm.glass_file.value else ""
	mirror = mirrorToken(pm.mirror_strength.value, pm.mirror_size.value) if pm.mirror.value else ""
	logofx = {"shadow": "shadow", "relief": "relief", "glow": f"glow_{pm.glow_color.value}"}.get(pm.logo_effect.value, "")
	shape = pm.shape.value
	frame = ""
	if pm.frame.value:
		frameFinish = pm.frame_finish.value
		frameColor2 = pm.frame_color2.value if frameFinish in FINISHES_COLOR2 and pm.frame_color2.value else "auto"
		frame = "{}_{}_{}{:02X}_{}_{}".format(pm.frame.value, pm.frame_width.value, pm.frame_color.value,
			round(int(pm.frame_opacity.value) * 255 / 100), frameFinish or "flat", frameColor2)
	style = Style(background, mirror, reduce, pm.style_size.value, int(pm.shape_strength.value) // 2 if shape else 0, "", 0, glass,
		pm.nowhite.value, pm.contrast.value, finish=finish, color2=color2, texture=texture, vignette=pm.vignette.value and bool(background),
		logofx=logofx, mirrorall=pm.mirror_all.value and bool(mirror), shape="" if shape == "rounded" else shape,
		shaperound=pm.shape_round.value and shape in SHAPES_ROUND, frame=frame, mono=pm.logo_mono.value)
	if style.mono:  # the logo in one colour in the place of the contrast
		style = style._replace(brighten="")
	if logoStyled(style):
		style = style._replace(padding=pm.padding.value, offset=int(pm.offset.value))
	elif style.glass == "none":
		style = style._replace(glass="")
	return style


def styleSummary(style=None):
	"""The picon style in words ("carbon + mirror effect + round corners + 256 colors", "off")."""
	style = style or currentStyle()
	parts = [style.size] if style.size else []
	if style.background.startswith("color_"):
		parts.append(_("Colour"))
	elif style.background:
		parts.append(style.background.replace("file_", "").replace(".png", "").replace("_", " "))
	if style.finish:
		parts.append(dict(FINISH_CHOICES).get(style.finish, style.finish))
	if style.texture:
		parts.append(dict(TEXTURE_CHOICES).get(style.texture, style.texture))
	if style.vignette:
		parts.append(_("Vignette"))
	if style.logofx:
		parts.append({"shadow": _("Shadow"), "relief": _("Relief")}.get(style.logofx, _("Glow (neon)")))
	if style.mirror:
		parts.append(_("mirror effect"))
	if style.glass and style.glass != "none":
		parts.append(_("glass effect"))
	if style.corners:
		parts.append(dict(SHAPE_CHOICES).get(style.shape, style.shape) if style.shape else _("rounded corners"))
	if style.frame:
		parts.append(_("Frame"))
	if style.nowhite:
		parts.append(_("without white background"))
	if style.mono:
		parts.append(_("logo in one colour"))
	if style.brighten:
		parts.append({"light": _("Dark parts light"), "dark": _("Light parts dark")}.get(style.brighten, _("Logo contrast")))
	if style.reduce:
		parts.append(_("256 colors"))
	return " + ".join(parts) if parts else _("off")


def previewJob(url, path, style):
	"""Download a preview picon and give it the picon style: (ok, transparent before the style) (runs in a thread)."""
	if not fetchFile(url, path, png=True):
		return False, None
	transparent = isTransparent(path)
	if styleActive(style):
		applyStyle(path, style, fetchData)
	return True, transparent


def askPngquant(session, callback):
	"""Fewer colors need pngquant: offer to install it (openATV feed), then callback(); the setting goes off when
	pngquant is still missing."""
	pm = config.plugins.piconmanager
	if not (pm.style_enabled.value and pm.reduce_colors.value) or reduceTool():
		callback()
		return

	def answer(install):
		if not install:
			config.plugins.piconmanager.reduce_colors.value = False
			callback()
			return

		def done(*args):
			if reduceTool():
				log("pngquant installed")
			else:  # the install failed
				log("pngquant could not be installed, fewer colors off")
				config.plugins.piconmanager.reduce_colors.value = False
			callback()
		session.openWithCallback(done, Console, title="opkg install pngquant", cmdlist=["opkg update; opkg install pngquant"], closeOnSuccess=True)
	session.openWithCallback(answer, MessageBox, _("pngquant is needed to reduce the colors. Install it now?"), MessageBox.TYPE_YESNO)


def fetchStyled(url, path, style, png=True, conditional=False):
	"""fetchFile() and the picon style for a downloaded picon (runs in a thread). A picon that could not get the
	style (template not loaded ...) gets the file time OLD_FILE_TIME: the next "only changed picons" download loads it
	again and gives it the style (the server time would keep it as it is)."""
	result = fetchFile(url, path, png=png, conditional=conditional)
	if result is True and styleActive(style):
		start = monotonic()
		done = applyStyle(path, style, fetchData)
		log(f"style      {basename(path)}: {done or 'unchanged'} ({monotonic() - start:.1f} s)")
		if styleFailed(done):
			with suppress(OSError):
				utime(path, (OLD_FILE_TIME, OLD_FILE_TIME))
	return result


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
	return (name or "").replace('\x80', '').replace('\x86', '').replace('\x87', '')


def validName(servicename):
	"""The cleaned name of a channel, "" when it has none (enigma2 gives "<n/a>" or "SID 0x..." then)."""
	name = cleanServiceName(servicename)
	return "" if not name.strip() or name == "<n/a>" or "SID 0x" in name else name


def _snpNames(name):
	name = validName(name)
	if not name:
		return "", ""
	utf8Name = normalize("NFKD", "".join(c for c in name if c not in '\\/:*?"<>|' and ord(c) > 31)).strip().rstrip(". ").lower()  # like sanitizeFilename
	legacyName = sub("[^a-z0-9]", "", utf8Name.replace("&", "and").replace("+", "plus").replace("*", "star"))
	return utf8Name, legacyName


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
	names += [normalize("NFC", utf8Name), normalize("NFC", stripQuality(utf8Name))]  # utf8 names as files usually store them ("ü", not "u" + diaeresis)
	return list(dict.fromkeys(x for x in names if x))


SNP_REGIONS = ("oesterreich", "osterreich", "austria", "deutschland", "germany", "schweiz")
SNP_COUNTRIES = ("germany", "deutschland")  # sets for several countries name the German channel "comedycentralhdgermany"
SNP_WORDS = (("zwei", "2"), ("eins", "1"), ("drei", "3"), ("pro7", "prosieben"))


def snpFallbackNames(name):
	"""Other SNP names a set may give the picon of a channel when it has none of piconSnpNames() (only names of the
	set list are taken): with the country ("axnblackgermany"), with "hd" ("13thstreethd"), without the region
	("servustvhdoesterreich" -> "servustvhd"), numbers as digits ("rtlzweihd" -> "rtl2hd", "pro7maxxhd" ->
	"prosiebenmaxxhd")."""
	legacyName = _snpNames(name)[1]
	if not legacyName:
		return []
	bases = [legacyName]
	for region in SNP_REGIONS:
		if legacyName.endswith(region) and len(legacyName) > len(region):
			bases.append(legacyName[:-len(region)])
	for old, new in SNP_WORDS:
		bases += [x.replace(old, new) for x in bases if old in x]
	names = []
	for base in bases:
		core = stripQuality(base)
		for x in (base, core, core + "hd"):
			names += [x] + [x + country for country in SNP_COUNTRIES]
	return list(dict.fromkeys(x for x in names if x))


# IPTV channel names: country in front, quality and stream tags ("DE | Das Erste HD RAW", "|FR| M6 HEVC")
IPTV_COUNTRIES = ("AL", "AR", "AT", "AU", "BA", "BE", "BG", "BR", "CA", "CH", "CY", "CZ", "DE", "DK", "EE", "ES", "EU", "FI",
	"FR", "GR", "HR", "HU", "IE", "IL", "IN", "IS", "IT", "LT", "LU", "LV", "MK", "MT", "MX", "NL", "NO", "PL", "PT", "RO", "RS",
	"RU", "SE", "SI", "SK", "TR", "UA", "UK", "US", "USA", "EX-YU", "EXYU", "GER", "AUT", "SUI", "FRA", "ITA", "ESP", "POR", "POL",
	"NED", "SWE", "NOR", "DEN", "FIN", "TUR", "ARAB", "LATAM")
_IPTV_COUNTRY = "(?:" + "|".join(IPTV_COUNTRIES) + ")"
IPTV_PREFIX = r"^\s*(?:[|\[(]\s*" + _IPTV_COUNTRY + r"\s*[|\])]|" + _IPTV_COUNTRY + r"\s*[|:\-]|" + _IPTV_COUNTRY + r"(?=\s+\S))\s*"
IPTV_TAG = r"(?i)\bhd\s?\+(?!\w)|\b(?:raw|hevc|h\.?26[45]|fhd|uhd|hd|sd|lq|hq|4k|8k|hdr|50\s*fps|60\s*fps|web|backup|vip|1080[pi]?|720p?|2160p?)\b|[ʰ-˿ᴀ-ᶿ⁰-₟]+"
EVENT_NAME = (r"(?i)\b\d{1,2}[:.]\d{2}\b(?!\s*fps)|\b[012]\d[0-5]\d\s*(?:cet|cest|gmt|utc|et|uk)\b|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b"
	r"|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{4}\b|\s(?:vs\.?|@)\s|\bi dag\b")


def looseIptvName(name):
	"""An IPTV channel name without the country in front and the quality / stream tags ("DE | Sky Sport 2 FHD RAW"
	-> "Sky Sport 2"); brackets go when they hold only tags or a country ("(WEB)", "(DK)")."""
	def bracket(match):
		inner = (match.group(1) or match.group(2) or "").strip()
		return "" if inner.upper() in IPTV_COUNTRIES or not sub(IPTV_TAG, "", inner).strip(" -+.,") else match.group(0)

	loose = sub(IPTV_PREFIX, "", name)
	loose = sub(r"\(([^()]*)\)|\[([^\[\]]*)\]", bracket, loose)
	loose = sub(IPTV_TAG, " ", loose)
	return sub(r"\s+", " ", loose).strip(" -:|.")


def iptvNames(name):
	"""The SNP names a set may have the logo of an IPTV channel under, from its loose name (looseIptvName)."""
	loose = looseIptvName(validName(name))
	if not loose or loose == name.strip():
		return []
	return list(dict.fromkeys(piconSnpNames(loose) + snpFallbackNames(loose)))


def isEventName(name):
	"""True for an IPTV entry of one event (a game with date or time: "Texans @ Steelers - NFL - 07 Dec 2026 0220
	CET", "Innebandy-VM (I dag 1550)"): no set has a logo for it, it gets no text picon either."""
	return bool(search(EVENT_NAME, name or ""))


def iptvEvent(serviceref, servicename):
	"""An IPTV channel that is one event (isEventName)."""
	return isIptvService(serviceref) and isEventName(servicename)


def piconLegacyNames(name):
	"""The legacy SNP names (a-z0-9 only) of a service name, with and without HD/UHD/... suffix
	("ZDF HD": zdfhd, zdf - and zd like the picon renderer strips "fhd" from "zdfhd")."""
	utf8Name, legacyName = _snpNames(name)
	return list(dict.fromkeys(x for x in (legacyName, _snpNames(stripQuality(utf8Name))[1], stripQuality(legacyName)) if x))


def getServiceList(ref):
	try:
		root = eServiceReference(str(ref))
		serviceHandler = eServiceCenter.getInstance()
		if serviceHandler is None:
			print("[PiconManager] Error: Cannot get service handler instance")
			return []
		return serviceHandler.list(root).getContent("SN", True) or []
	except Exception as e:
		print(f"[PiconManager] Error getting service list: {e}")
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
				yield from iterBouquetServices(serviceref, allAlternatives, depth + 1)
		elif servicename:
			yield serviceref, servicename


def isIptvService(serviceref):
	"""True for a stream (IPTV) service: a service type other than DVB (4097, 5001, 5002 ...) or a URL in the path
	field. IPTV bouquets often reuse the satellite reference of a channel, so the reference alone is no hint.
	HDMI-IN (8192) is a local input, not a stream."""
	fields = str(serviceref).split(":", 10)
	return fields[0] not in ("1", "8192") or (len(fields) > 10 and "%3a" in fields[10].lower())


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


def downloadBouquets():
	"""The bouquet files a download uses: None for all of them (or the whole set), else the chosen ones; the
	picon folder keeps the set of the other bouquets (foldersets)."""
	if config.plugins.piconmanager.whole_set.value:
		return None
	files = {bouquetFile(x[0]) for x in allBouquets() if x and x[0]}
	used = files - skippedBouquets()
	return None if used == files else sorted(used)


def bouquetNames(files):
	"""The names of the bouquets of these files, for the screen and the log; "All" for None."""
	if files is None:
		return _("All bouquets")
	names = {bouquetFile(x[0]): str(x[1] or "") for x in allBouquets(True) if x and x[0]}
	return ", ".join(names.get(x) or x for x in files) or "-"


def bouquetState():
	"""The bouquets used for the download in words: "All" or "3 of 12"."""
	files = [bouquetFile(x[0]) for x in allBouquets() if x and x[0]]
	used = len(set(files) - skippedBouquets())
	return _("All") if used == len(files) else _("%d of %d") % (used, len(files))


def isLastScanned(bouquet):
	"""True for the bouquet of the channels found by the last scan (userbouquet.LastScanned.tv, "Last Scanned" /
	"Zuletzt gescannt")."""
	name = str(bouquet[1] or "").lower().replace(" ", "")
	return "lastscanned" in bouquetFile(bouquet[0]).lower() or name in ("lastscanned", "zuletztgescannt")


def fileId(path):
	"""(device, inode) of the file at path (a symlink: its target), None when there is none: two names of one file
	(a symlink and its target, two spellings on a FAT drive that ignores the case) give the same id."""
	try:
		info = stat(path)
	except OSError:
		return None
	return info.st_dev, info.st_ino


def copyPicon(source, path):
	"""Copy the picon file source to path (a symlink at path gets replaced, not its target). True when written."""
	tmp = f"{path}.{get_ident()}.part"
	try:
		copy2(source, tmp)  # follows a symlink source, keeps the time (only changed picons)
		replace(tmp, path)
		return True
	except OSError as e:
		print(f"[PiconManager] Error copying {source} to {path}: {e}")
		logError(f"copying {source} to {path}")
		with suppress(OSError):
			remove(tmp)
	return False


def linkPicon(target, path):
	"""Make path a symlink to the picon file target of the same folder (relative link, the folder may be moved).
	A file system without symlinks (FAT) gets a copy instead. True when path was changed."""
	link = basename(target) if dirname(target) == dirname(path) else target
	if islink(path) and readlink(path) == link:
		return False
	tmp = f"{path}.{get_ident()}.link"
	with suppress(OSError):
		remove(tmp)
	try:
		symlink(link, tmp)
		replace(tmp, path)
		log(f"linked     {basename(path)} -> {link}")
		return True
	except OSError:
		with suppress(OSError):
			remove(tmp)
	if samePicon(path, target):
		return False  # the copy of an earlier download
	if copyPicon(target, path):
		log(f"copied     {basename(path)} <- {basename(target)} (no symlinks on this drive)")
		return True
	return False


def samePicon(path, source):
	"""True when path is already a copy of source (linkPicon on a drive without symlinks leaves it as it is)."""
	try:
		return not islink(path) and getsize(path) == getsize(source) and int(getmtime(path)) == int(getmtime(source))
	except OSError:
		return False


def channelPiconNames(serviceref, servicename):
	"""The picon file names (without .png) the picon renderers look for, in their order: service reference names
	with the fallbacks, service name (SNP) names, the VTi by-name name."""
	names = piconRefNames(serviceref)
	name = cleanServiceName(servicename)
	if name and name != "<n/a>":
		names += piconSnpNames(name) + [VTiName(name)[:-4]]
	return list(dict.fromkeys(x for x in names if x))


def rendererNames(serviceref, servicename, nameNames=None):
	"""The picon file names (with .png) the picon renderer of the image tries for a channel, exactly in its order
	(Components/Renderer/Picon.py getPiconName): service reference names with the fallbacks, then the utf8 and legacy
	service name names (lower case NFKD), each also without HD/UHD/... at the end. Not the NFC names and VTi names
	channelPiconNames() also knows: the renderer does not find those. nameNames: rendererNameNames(servicename)
	when known."""
	names = piconRefNames(serviceref) + (rendererNameNames(servicename) if nameNames is None else nameNames)
	return [f"{x}.png" for x in dict.fromkeys(x for x in names if x)]


def rendererNameNames(servicename):
	"""The service name picon names (without .png) the picon renderer tries, in its order."""
	name = validName(servicename)
	if name:
		utf8Name, legacyName = _snpNames(name)
		if utf8Name and utf8Name != "__":
			return [utf8Name, legacyName, stripQuality(utf8Name), stripQuality(legacyName)]
	return []


def rendererState():
	"""(the folders the picon renderer of the image searches in its order, the folder it stays with - it shows the
	picons only from the folder it found the first picon in - or "" before it found one). The multi-path setting of
	openATV names one folder for the infobar."""
	with suppress(Exception):
		picon = config.picon
		if picon.mode.value:
			path = getattr(picon, f"set{picon.infobar.value}").path.value.rstrip("/")
			if path and isdir(path):
				return [path], path
	searched, locked = [], ""
	with suppress(Exception):
		module = __import__("Components.Renderer.Picon", fromlist=["Picon"])
		searched = [x.rstrip("/") for x in getattr(module, "searchPaths", None) or [] if not x.startswith("/media/net") and isdir(x)]
		cache = getattr(module, "piconPathCache", None) or {}
		locked = (cache.get(None) or getattr(module, "lastPiconPath", None) or "").rstrip("/")
	return list(dict.fromkeys(searched)), locked


def diagnoseChannels(channels, folders, progress=None, cancelled=None, allChannels=None):
	"""Why the image shows no picon for the channels [(serviceref, servicename, bouquet)]; folders: the picon folders
	of the receiver (the renderer may not look into all). Returns {"searched", "locked", "others", "results":
	[(serviceref, servicename, bouquet, reason, folder, file)], "vti": VTi names of the channels}. allChannels: the
	channels that tell which folder the renderer will stay with, if it did not show a picon yet (default channels)."""
	started, cpu = monotonic(), thread_time()
	searched, locked = rendererState()
	indexes = {x: FolderIndex(x) for x in searched}
	known = {realpath(x) for x in searched + ([locked] if locked else [])}
	notSearched = [FolderIndex(x) for x in dict.fromkeys(folders) if realpath(x) not in known]
	if locked and locked not in indexes:
		indexes[locked] = FolderIndex(locked)
	# the name picon names (NFKD, regular expressions: slow on a receiver) only when a folder has files by name;
	# sets with service reference names only (the usual) never need them
	byName = any(x.byName for x in list(indexes.values()) + notSearched)
	nameCache = {}

	def names(serviceref, name):
		if not byName:
			return [f"{x}.png" for x in piconRefNames(serviceref)]
		if name not in nameCache:
			nameCache[name] = rendererNameNames(name)
		return rendererNames(serviceref, name, nameCache[name])
	everyChannel = allChannels or channels
	if not locked:  # it stays with the folder of the first picon it shows
		for serviceref, name, _bouquet in everyChannel:
			channelNames = names(serviceref, name)
			locked = next((x for x in searched if any(indexes[x].has(y) for y in channelNames)), "")
			if locked:
				break
	if locked:
		shown = [indexes[locked]]
		others = [indexes[x] for x in searched if x != locked]
	else:
		shown, others = [indexes[x] for x in searched], []
	taken = {f"{x}.png".upper() for serviceref, _name, _bouquet in everyChannel for x in piconRefNames(serviceref)}
	results, vti = [], set()
	for done, (serviceref, name, bouquet) in enumerate(channels):
		if cancelled and cancelled():
			break
		valid = validName(name) if byName else ""
		vtiName = VTiName(valid) if valid else ""
		if vtiName:
			vti.add(vtiName)
		reason, folder, fileName = diagnoseChannel(names(serviceref, name), piconFields(serviceref), vtiName, shown, others, notSearched,
			bool(valid if byName else validName(name)), taken=taken)
		results.append((serviceref, name, bouquet, reason, folder, fileName))
		if done % 100 == 0:
			if progress:
				progress(done)
			sleep(0.001)  # the GUI gets its turn (this runs in a thread)
	return {"searched": searched, "locked": locked, "others": [x.folder for x in notSearched], "results": results, "vti": vti,
		"seconds": monotonic() - started, "cpu": thread_time() - cpu, "byName": byName}


def reasonLabel(reason):
	"""The short text of a reason of the picon check."""
	return {
		DIAG_OK: _("Shown"),
		BROKEN_FILE: _("Broken picture"),
		BROKEN_LINK: _("Link to a file that is gone"),
		OTHER_FOLDER: _("In another folder than the one the image shows"),
		NOT_SEARCHED: _("In a folder the image does not look into"),
		BAD_NAME: _("File name the image can not find"),
		OTHER_FORMAT: _("VTi name format"),
		MOVED: _("Under an older service reference"),
		DIAG_REMOVED: _("In the subfolder \"removed\""),
		NO_NAME: _("IPTV channel without name"),
		DIAG_MISSING: _("No picon anywhere"),
	}.get(reason, reason)


def reasonText(reason, folder, fileName, locked, wanted=""):
	"""Why the image shows (or does not show) the picon of a channel, in words."""
	values = {"file": fileName, "folder": folder, "shown": locked or "-", "name": wanted}
	return {
		DIAG_OK: _("The image shows the picon %(file)s from %(folder)s."),
		BROKEN_FILE: _("The image finds %(file)s in %(folder)s, but the file is no proper PNG picture: load the picon again."),
		BROKEN_LINK: _("%(file)s in %(folder)s is a link to a file that is gone."),
		OTHER_FOLDER: _("The picon %(file)s is in %(folder)s, but the image shows the picons only from %(shown)s (the first folder it found a picon in). Merge the folders: More > Tidy up the picon folders."),
		NOT_SEARCHED: _("The picon %(file)s is in %(folder)s, a folder the image does not look into. Merge or move the folder: More > Tidy up the picon folders."),
		BAD_NAME: _("The picon is there as %(file)s in %(folder)s, but under this name the image can not find it (it looks for %(name)s). More > Check the picons repairs the file names."),
		OTHER_FORMAT: _("The picon is there as %(file)s in %(folder)s, in the VTi name format the image does not look for: More > Rename the picons into another name format."),
		MOVED: _("There is a picon of this channel under an older service reference: %(file)s in %(folder)s (the channel moved to another transponder or satellite). More > Check the picons copies it to the new name."),
		DIAG_REMOVED: _("The picon %(file)s was moved to %(folder)s when unused picons were removed."),
		NO_NAME: _("This channel has no service reference of its own and no name to look for a picon by."),
		DIAG_MISSING: _("No picon folder has a picon of this channel: download a set or choose a picon in the bouquet picon editor."),
	}.get(reason, reason) % values


def isRefPicon(fileName):
	"""True for a service reference picon name (1_0_19_2B66_3F3_1_C00000_0_0_0.png)."""
	return bool(search(r"^[0-9A-Fa-f]+(_[0-9A-Fa-f]+){9}", fileName))


def positionText(serviceref, translated=True):
	"""Where a channel comes from: the orbital position (19.2°E), cable, terrestrial or IPTV."""
	if isIptvService(serviceref):
		return "IPTV"
	fields = piconFields(serviceref)
	try:
		namespace = int(fields[6], 16) >> 16 if fields else 0
	except ValueError:
		return ""
	if namespace == 0xFFFF:
		return _("Cable") if translated else "Cable"
	if namespace == 0xEEEE:
		return _("Terrestrial") if translated else "Terrestrial"
	if not namespace or namespace > 3600:
		return ""
	west = namespace > 1800
	position = 3600 - namespace if west else namespace
	return f"{position // 10}.{position % 10}\u00b0{'W' if west else 'E'}"


def providerName(serviceref):
	"""The provider of a channel (lamedb), "" when unknown."""
	try:
		ref = eServiceReference(str(serviceref))
		info = eServiceCenter.getInstance().info(ref)
		name = info.getInfoString(ref, iServiceInformation.sProvider) if info else ""
		return name if isinstance(name, str) else ""
	except Exception:
		return ""


def sharedRef(serviceref):
	"""True for a service reference without service id, transport stream, network and namespace (IPTV bouquets made
	from m3u lists: 4097:0:1:0:0:0:0:0:0:0:URL): every such channel has the same service reference picon name, a
	picon saved under it would be the picon of all of them."""
	fields = piconFields(serviceref)
	try:
		return bool(fields) and not any(int(x or "0", 16) for x in fields[3:7])
	except ValueError:
		return False


def nameFormat():
	"""The name format for a channel whose service reference picon name is shared (sharedRef): the format of the
	setting, the SNP name instead of the service reference."""
	fmt = config.plugins.piconmanager.snpsave.value
	return "snp" if fmt == "ref" else fmt


def piconTargetName(fmt, serviceref, servicename):
	"""The picon file name of a channel in a name format ("ref", "snp", "utf8", "vti"); "" when the channel has
	none. A channel with a shared service reference (sharedRef) gets a name instead of the service reference."""
	if fmt == "ref":
		if sharedRef(serviceref):
			return piconTargetName(nameFormat(), serviceref, servicename)
		names = piconRefNames(serviceref)
		return f"{names[0]}.png" if names else ""
	name = validName(servicename)
	if not name:
		return ""
	if fmt == "vti":
		return VTiName(name)
	if fmt == "utf8":
		utf8Name = _snpNames(name)[0]
		return f"{utf8Name}.png" if utf8Name else ""
	snpName = snpFileName(name)
	return f"{snpName}.png" if snpName else ""


def allBouquets(withRadio=None):
	"""(bouquetref, name) of the TV bouquets and, unless the settings exclude radio, the radio bouquets."""
	if withRadio is None:
		withRadio = not config.plugins.piconmanager.exclude_radio.value
	return getTVBouquets() + (getRadioBouquets() if withRadio else [])


def bouquetFileRefs(extensions, skipped=(), only=None):
	"""refKey() of every service a bouquet file (extensions: ".tv", ".radio") of the config folder holds (hidden
	ones included), without the bouquet files skipped; only: just these bouquet files."""
	folder = resolveFilename(SCOPE_CONFIG)
	refs = set()
	for name in listdir(folder):
		if name.startswith(("userbouquet.", "subbouquet.")) and name.endswith(extensions) and name not in skipped and (only is None or name in only):
			with suppress(OSError), open(join(folder, name), encoding="utf-8", errors="replace") as f:
				refs.update(refKey(line[9:]) for line in f if line.startswith("#SERVICE "))
	return refs


def protectedServices(extensions, skipped=(), only=None):
	"""(serviceref, servicename) of the parental control blacklist services a bouquet holds: with "hide
	blacklisted services" the service lists leave them out, their picons are needed all the same."""
	try:
		with open(resolveFilename(SCOPE_CONFIG, "blacklist"), encoding="utf-8", errors="replace") as f:
			refs = [x.strip() for x in f if x.strip() and "FROM BOUQUET" not in x]
	except OSError:
		return []
	if not refs:
		return []
	inBouquets = bouquetFileRefs(extensions, skipped, only)
	return [(ref, cleanServiceName(ServiceReference(ref).getServiceName())) for ref in refs if refKey(ref) in inBouquets]


LOGGED_SETTINGS = ("savetopath", "server", "selected", "creator", "size", "bit", "alter", "saving", "skipped_bouquets",
	"exclude_iptv", "iptv_loose", "exclude_radio", "skip_lastscanned", "protected", "whole_set", "only_changed", "snpsave", "symlinks", "notify_missing", *TEXT_SETTINGS, "unused_scope", "move_unused",
	"menu_entry", "overview_zap", "backup_kind", "backup_names", "backup_scope", "backup_lists", "backup_channels", "backup_listformat", "backup_path", "style_enabled", "background", "bg_color", "bg_opacity", "mirror", "mirror_strength", "mirror_size", "glass", "padding", "offset", "corners",
	"nowhite", "brighten", "reduce_colors", "style_size", "spicon", "lastdownload", "logsize")


def imageInfo():
	"""Image name, version, build and box of /etc/image-version (OE-A images), else the version line of /etc/issue."""
	with suppress(OSError), open("/etc/image-version", encoding="utf-8", errors="replace") as f:
		values = dict(line.strip().split("=", 1) for line in f if "=" in line)
		if values:
			return " ".join(values.get(x, "") for x in ("distro", "imageversion", "imagebuild", "box_type")).strip()
	with suppress(OSError), open("/etc/issue", encoding="utf-8", errors="replace") as f:
		lines = [x.replace("\\n", "").replace("\\l", "").strip() for x in f if x.strip()]
		if lines:
			return lines[1] if len(lines) > 1 else lines[0]
	return "unknown image"


def logSettings(channels):
	"""Log the settings and the channel count."""
	if not logTarget():
		return
	items = config.plugins.piconmanager.content.items  # the filter settings exist once the picon list was loaded
	names = dict.fromkeys(LOGGED_SETTINGS + STYLE_SETTINGS)  # all style options (shape, frame, finish ...), each once
	log("settings: " + ", ".join(f"{x}={items[x].value!r}" for x in names if x in items))
	log(f"{channels} channels in the bouquets the download uses")


def logStart(channels):
	"""Log header of a plugin start: versions, settings, channels."""
	if logTarget():
		log(f"===== PiconManager {pversion} | {imageInfo()} | Python {python_version()} =====")
		logSettings(channels)


def buildChannellist(allAlternatives=False, asDownload=True, bouquets=None):
	"""(serviceref, servicename) of the services of the bouquets chosen in the settings, without the IPTV / radio
	services when the settings exclude them; with asDownload=False the services of every bouquet. bouquets: only
	the bouquets of these files (a set of the picon folder, foldersets)."""
	channellist = []
	seen = set()
	excludeIptv = asDownload and config.plugins.piconmanager.exclude_iptv.value
	withRadio = not (asDownload and config.plugins.piconmanager.exclude_radio.value)
	skipped = skippedBouquets() if asDownload else set()
	try:
		only = None if bouquets is None else set(bouquets)
		bouquets = [x for x in allBouquets(withRadio) if x and x[0]]
		if asDownload and config.plugins.piconmanager.skip_lastscanned.value:
			skipped |= {bouquetFile(x[0]) for x in bouquets if isLastScanned(x)}
		bouquets = [x for x in bouquets if bouquetFile(x[0]) not in skipped and (only is None or bouquetFile(x[0]) in only)]
		print(f"[PiconManager] Using {len(bouquets)} bouquets")
		services = []
		for bouquet in bouquets:
			services.extend(iterBouquetServices(bouquet[0], allAlternatives))
		# the hidden channels of parental control: for the downloads by the setting, the picons of all bouquets
		# (picon remover) always keep them (the bouquets list them only while they are not hidden)
		if config.plugins.piconmanager.protected.value or not asDownload:
			services.extend(protectedServices((".tv", ".radio") if withRadio else (".tv",), skipped, only))
		for serviceref, servicename in services:
			if excludeIptv and isIptvService(serviceref):
				continue
			if refKey(serviceref) not in seen:
				seen.add(refKey(serviceref))
				channellist.append((serviceref, servicename))
		print("[PiconManager] Built channel list with", len(channellist), "entries")
	except Exception as e:
		print(f"[PiconManager] Critical error building channel list: {e}")
		logError("building the channel list")
	return channellist


def detectSetMode(groupName, creator, folder):
	"""MODE_NAME for VTi by-name sets (group "by Name"), MODE_SNP for service name picon sets ("SNP" as a word
	in creator or folder), else MODE_REF."""
	if "by name" in groupName.lower():
		return MODE_NAME
	if search(r"(?<![a-z])snp(?![a-z])", f"{creator} {folder}".lower()):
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
			with open(list_file, encoding="utf-8", errors="replace") as f:
				content = f.read()
		else:
			content = ensure_str(fetchData(listUrl))
		for line in content.splitlines():
			if name := listPiconName(line):
				nameList.append(name)
				if withReduced:
					reducedList.append(reducedName(name))
	except Exception as e:
		print(f"[PiconManager] Error loading picon list: {e}")
		logError("loading the picon name list")
	return nameList, reducedList


def imagePiconPaths():
	"""Every picon folder of the image: up to 4 in openATV's multi-path mode (config.picon.set0..3), else the one of
	imagePiconPath()."""
	paths = []
	with suppress(Exception):
		picon = config.picon
		if picon.mode.value:
			for index in range(4):
				with suppress(Exception):
					path = getattr(picon, f"set{index}").path.value.rstrip("/")
					if path and path not in paths:
						paths.append(path)
	if not paths and (path := imagePiconPath()):
		paths.append(path)
	return paths


def drivePresent(path):
	"""False if the folder is on a drive (/media/xxx) that is not mounted."""
	parts = path.split("/")
	if len(parts) > 2 and parts[1] == "media":
		return ismount("/".join(parts[:3]))
	return True


def drivePiconPaths():
	"""The picon folders on the drives (YELLOW, new folder): those of the image and PICON_PATHS, only on mounted drives and only
	folders that exist or can be made in a folder that exists (/media/hdd/picon yes, /media/hdd/XPicons/picon only
	with /media/hdd/XPicons); the download makes a folder that does not exist yet."""
	paths = []
	for path in imagePiconPaths() + list(PICON_PATHS):
		path = path.rstrip("/")
		if path and path not in paths and drivePresent(path) and (isdir(path) or isdir(dirname(path))):
			paths.append(path)
	return paths


def readMarker(folder):
	"""The set marker of a picon folder: {"url": set url with the style, "loaded": date of the download, "mode", "list",
	"id", "size", "name"}; {} without a marker (older versions wrote only the url: "loaded" is the date of the file)."""
	path = dataPath(folder, SET_MARKER)
	try:
		with open(path, encoding="utf-8", errors="replace") as f:  # a broken file is no marker, never an error
			lines = f.read().splitlines()
		mtime = getmtime(path)
	except OSError:
		return {}
	if not lines or not lines[0].strip():
		return {}
	marker = {"url": lines[0].strip()}
	for line in lines[1:]:
		key, sep, value = line.partition("=")
		if sep:
			marker[key.strip()] = value.strip()
	try:
		marker["loaded"] = date.fromisoformat(marker.get("loaded", ""))
	except ValueError:
		marker["loaded"] = date.fromtimestamp(mtime)
	return marker


def writeMarker(folder, setUrl, mode, listUrl, setId, setSize, setName, loaded=None):
	"""The set marker after a complete download: the set url with the style on the first line (as older versions
	wrote it), then what the update without the plugin screen needs."""
	with suppress(OSError), open(dataPath(folder, SET_MARKER, True), "w", encoding="utf-8") as f:
		f.write(f"{setUrl}\nloaded={loaded or date.today().isoformat()}\nmode={mode}\nlist={listUrl}\nid={setId}\nsize={setSize}\nname={setName}\n")


def folderSets(folder):
	return readSets(folder, readMarker(folder))


def saveFolderSets(folder, sets):
	"""The sets of a picon folder (foldersets) and the marker of the newest one; no sets: no marker."""
	try:
		writeSets(folder, sets)
	except OSError as e:
		log(f"ERROR writing {dataPath(folder, SETS_FILE)}: {e}")
	if sets:
		x = sets[-1]
		writeMarker(folder, x["url"], x["mode"], x["list"], x["id"], x["size"], x["name"], x["loaded"])
	else:
		with suppress(OSError):
			remove(dataPath(folder, SET_MARKER))


def newSetEntry(setUrl, mode, listUrl, setId, setSize, setName, bouquets):
	return {"url": setUrl, "mode": mode, "list": listUrl, "id": setId, "size": setSize, "name": setName,
		"loaded": date.today().isoformat(), "bouquets": bouquets}


def freeBytes(path):
	"""The free space of the drive of path (a folder not created yet: of the drive it will be on), None on errors."""
	try:
		fs = statvfs(existingFolder(path))
		return fs.f_frsize * fs.f_bavail
	except OSError:
		return None


def piconBytes(setSize, style):
	"""About the size of one picon: the pixels of the picon size, compressed to ~0.6 bytes a pixel (~0.25 with fewer
	colors)."""
	width, height = pixelSize(style.size) or pixelSize(setSize) or (220, 132)
	return width * height * (0.25 if style.reduce else 0.6)


def neededBytes(jobs, setSize, style):
	"""About the space the new picons of a download need (a replaced picon needs about the space it frees), 1 MB to
	spare."""
	new = sum(1 for job in jobs if job[0] and not exists(job[0][0][1]))
	return int(new * piconBytes(setSize, style)) + 1024 ** 2


# openATV's opkg picon guard (oe-alliance-core 0009-protect-picon-storage.patch) refuses picon packages into the
# internal flash above these limits; PiconManager warns with the same limits and the user may save there anyway
FLASH_MAX_FILES = 8000
FLASH_MAX_BYTES = 10 * 1024 ** 2
FLASH_RESERVE = 32 * 1024 ** 2  # free space that stays in the flash
FLASH_INODE_RESERVE = 2048  # free file entries that stay in the flash (at least, or a tenth of all)
NO_FLASH_TYPES = ("nfs", "nfs4", "cifs", "smb3", "smbfs", "fuse.sshfs", "tmpfs", "ramfs")  # network shares, RAM


def existingFolder(path):
	"""The folder itself or, not created yet, the folder it will be created in."""
	while not exists(path):
		parent = dirname(path)
		if parent == path:
			break
		path = parent
	return path


def diskDevice(device):
	"""True if the block device is a USB, SATA/IDE or NVMe drive or an SD card (as picon_disk() of the opkg guard);
	the internal flash (ubifs, eMMC) and devices without a block device are not."""
	from os import major, minor  # not on Windows (PC tests of the module)
	path = f"/sys/dev/block/{major(device)}:{minor(device)}"
	if not exists(path):
		return False
	path = realpath(path)
	while path.startswith("/sys/devices/"):
		with suppress(OSError):
			subsystem = basename(readlink(join(path, "subsystem")))
			if subsystem == "mmc":
				try:
					with open(join(path, "type")) as f:
						return f.read().strip() in ("SD", "SDcombo")
				except OSError:
					return False
			if subsystem in ("usb", "ata_port", "ide", "nvme"):
				return True
		if isdir(join(path, "ata_port")):  # libata: ata_port below ataN, not as an ancestor
			return True
		path = dirname(path)
	return False


def mountType(path):
	"""The file system type of the mount that holds path ("" unknown)."""
	path = realpath(path)
	best = ("", "")
	with suppress(OSError):
		with open("/proc/mounts") as f:
			for line in f:
				parts = line.split()
				if len(parts) < 3:
					continue
				point = parts[1].replace("\\040", " ")
				if (path == point or path.startswith(point.rstrip("/") + "/")) and len(point) > len(best[0]):
					best = (point, parts[2])
	return best[1]


def onFlash(path):
	"""True if the folder (not created yet: the folder it will be created in) is in the internal flash of the
	receiver: not on a drive or SD card, not a network share or in RAM."""
	path = existingFolder(path)
	try:
		device = stat(path).st_dev
	except OSError:
		return False
	kind = mountType(path)
	return not diskDevice(device) and kind not in NO_FLASH_TYPES and not kind.startswith("fuse")  # fuseblk: NTFS (ntfs-3g), exFAT


def flashWarning(path, files, totalBytes, newBytes):
	"""The question for a download of files picons (totalBytes, newBytes of them new) into the internal flash when
	it goes beyond the limits of openATV's opkg picon guard, "" when the folder is not in the flash or it does not."""
	if not onFlash(path):
		return ""
	reasons = []
	if files > FLASH_MAX_FILES:
		reasons.append(_("About %(count)d picon files, the image allows %(max)d in the flash.") % {"count": files, "max": FLASH_MAX_FILES})
	if totalBytes > FLASH_MAX_BYTES:
		reasons.append(_("About %(size)s, the image allows %(max)s in the flash.") % {"size": formatBytes(totalBytes), "max": formatBytes(FLASH_MAX_BYTES)})
	free = freeBytes(path)
	if free is not None and free - newBytes < FLASH_RESERVE:
		reasons.append(_("Less than %s would stay free in the flash.") % formatBytes(FLASH_RESERVE))
	with suppress(OSError):
		fs = statvfs(existingFolder(path))
		if fs.f_files and fs.f_favail < files + max(FLASH_INODE_RESERVE, fs.f_files // 10):
			reasons.append(_("Not enough free file entries (inodes) in the flash."))
	if not reasons:
		return ""
	log(f"flash warning for {path}: {files} files, {formatBytes(totalBytes)}, {newBytes} bytes new: {len(reasons)} limits")
	return (_("The picon folder %s is in the internal flash of the receiver.") % path + "\n" + "\n".join(reasons) + "\n\n"
		+ _("Recommended: a picon folder on a HDD or USB stick (YELLOW).") + "\n" + _("Save the picons in the flash anyway?"))


def formatBytes(value):
	if value < 1024 ** 2:
		return "{:.0f} KB".format(value / 1024.0)  # a few picons: not "0.0 MB"
	return "{:.1f} GB".format(value / 1024.0 ** 3) if value >= 1024 ** 3 else "{:.1f} MB".format(value / 1024.0 ** 2)


def folderBytes(folder):
	"""The bytes of the picon files of a folder (symlinks not)."""
	total = 0
	with suppress(OSError):
		with scandir(folder) as entries:
			for entry in entries:
				with suppress(OSError):
					if not entry.is_symlink() and entry.name.lower().endswith(".png"):
						total += entry.stat().st_size
	return total


def driveLabel(path):
	"""Where a folder is: the drive below /media (USB, HDD ...), the internal flash or another drive."""
	parts = path.split("/")
	if len(parts) > 2 and parts[1] == "media" and parts[2]:
		return parts[2].upper() if len(parts[2]) <= 6 else parts[2]
	return _("Flash") if onFlash(path) else _("Drive")


def moveTargets(source, kind):
	"""The folders a picon folder can move to: <drive>/picon (piconlcd for the front display) on the other drives, in
	the flash /usr/share/enigma2/picon; never on the drive of the folder, never a folder that has picons (merge those
	with the tidy-up), only where the plugin can write."""
	name = DISPLAY_NAME if kind == KIND_DISPLAY else "picon"
	try:
		sourceDevice = stat(realpath(source)).st_dev
	except OSError:
		return []
	result, seen = [], set()
	for point in mountPoints():
		if point != "/" and not point.startswith("/media/"):
			continue
		path = join("/usr/share/enigma2", name) if point == "/" else join(point, name)
		with suppress(OSError):
			parent = existingFolder(path)
			real = realpath(path)
			if real in seen or stat(parent).st_dev == sourceDevice or not access(parent, W_OK) or (isdir(path) and piconCount(path)[0]):
				continue
			seen.add(real)
			result.append(path)
	return result


def stampText(stamp):
	"""The time of a merge ("20261220-153000") as "2026-12-20 15:30:00" (with the seconds: one tidy-up merges the
	picon and the display folders in the same minute)."""
	return f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]} {stamp[9:11]}:{stamp[11:13]}:{stamp[13:15]}" if len(stamp) >= 15 else stamp


def manifestTime(folder):
	"""The time of the manifest of a picon folder, 0 without one."""
	try:
		return getmtime(dataPath(folder, MANIFEST_FILE))
	except OSError:
		return 0


def updateFolders():
	"""The picon folders the update loads into: the folders of the image, the folder of the plugin and the usual
	folders, each once, when the plugin of this version downloaded a set into it (a set marker with the details) and
	the folder is there (not on a drive that is not mounted, not renamed by a merge: the data of a folder stays)."""
	result = []
	seen = set()
	for path in imagePiconPaths() + [chosenPiconFolder()] + list(PICON_PATHS):
		real = realpath(path) if path else ""
		if real and real not in seen and isdir(path) and readMarker(path).get("mode"):
			seen.add(real)
			result.append(path)
	return result


def screenHeader(name, title, showTitle=True):
	"""Start of a borderless screen; showTitle: the screen title top right (a borderless window has no title bar,
	so in every skin without its own layout of the screen the title was missing)."""
	header = f'<screen name="{name}" title="{title}" position="center,center" size="1160,700" flags="wfNoBorder">'
	if showTitle:
		header += '\n\t\t<widget source="Title" render="Label" position="740,8" size="400,45" font="Regular;28" foregroundColor="#00fba207" halign="center" valign="center" transparent="1" zPosition="3" />'
	return header


class PiconDownloadEngine:
	"""The download of a picon set into self.piconfolder, used by the main screen and by the update without a screen
	(PiconFolderUpdate): the job list, the downloads in threads, the counters, removing doubles and the symlinks."""
	closed = False
	cancelled = False
	index = None  # the file index of the set (setindex), None: one request per picon
	manifest = None
	setKey = ""  # the set loaded (url without the style): the manifest notes it for every picon
	scope = None  # the file names this download can write; None: the whole folder (its only set)
	protected = frozenset()  # lower case names of the own picons of the folder (overviewtools.downloadProtected)
	countprotected = 0

	def resetCounters(self):
		self.countload = 0
		self.counterrors = 0
		self.countfailed = 0  # failed downloads (network, server, drive): the download is not complete
		self.countskipped = 0
		self.countunchanged = 0
		self.countlinked = 0
		self.countprotected = 0  # channels whose own picon the download keeps
		self.notFound = []
		self.labelRefs = {}  # job label: the service references of its channels (buildJobs)
		self.notFoundRefs = set()  # refKey of the channels the set has no picon for
		self.fetchTotal = None  # picons the download loads (fetchCount), None: unknown
		self.fetched = 0  # picons loaded (or checked on the server) so far
		self.fetchLock = Lock()
		self.fetchStart = monotonic()

	def updateProgress(self, label=""):
		"""The screen shows the progress (nothing without a screen)."""

	def buildJobs(self, mode, baseUrl, available, protected=frozenset(), wholeSet=True, others=()):
		"""The downloads of a set for self.chlist: (jobs, channels linked to the picon of another job, the names of the set);
		wholeSet=False: only the channels of the bouquets also with the setting "whole set" (the style preview).
		protected: overviewtools.downloadProtected() of the folder; a job that would write or remove one of them, or a
		picon of a channel with an own picon in another name format (it would hide it), is left out (the channel keeps
		its own picon), counted in self.countprotected. others: the channels of the other sets of the folder (the whole
		set leaves their picons alone). Sets self.scope to the file names the jobs can write."""
		# job: [(url, path) candidates tried in order, picons to remove after a download, label, linked jobs]
		jobs = []
		linkedCount = 0
		if mode == MODE_LOGO:
			self.logoNames = logoNames(baseUrl.rstrip("/"))
			available = self.logoNames.files

		def ownChannel(channel):
			return any(f"{x}.png".lower() in protected for x in channelPiconNames(channel[0], channel[1]))

		if config.plugins.piconmanager.whole_set.value and available and wholeSet:
			# every picon of the set with its own name, whatever the bouquets hold (new channels of a scan have
			# their picon at once); not the names of a channel with an own picon
			blocked = set(protected)
			if protected:
				for channel in self.chlist:
					if ownChannel(channel):
						blocked.update(f"{x}.png".lower() for x in channelPiconNames(channel[0], channel[1]))
			otherNames = {f"{x}.png".lower() for channel in others for x in channelPiconNames(channel[0], channel[1])}
			for name in sorted(available):
				if name and f"{name}.png".lower() in otherNames:
					continue
				if name and f"{name}.png".lower() in blocked:
					self.countprotected += 1
				elif name and "/" not in name:
					jobs.append(([(baseUrl + quote(f"{name}.png"), join(self.piconfolder, f"{name}.png"))], None, name, []))
		else:
			if config.plugins.piconmanager.whole_set.value:
				print("[PiconManager] no picon list of the set, only the picons of the bouquets get loaded")
			targets = set()
			written = set()  # the files of the jobs so far
			# name picons several channels share ("WDR" for the regional WDR channels, a by-name picon saved with the
			# service reference of each channel): loaded once, the other channels get a symlink to it
			byUrls = {} if mode != MODE_REF and config.plugins.piconmanager.symlinks.value else None
			channelJobs = [(channel, self.getDownloadPaths(channel, mode, baseUrl, available)) for channel in self.chlist]
			# one download per target file: IPTV bouquets reuse the satellite reference of a channel under another name
			# ("Motorvision TV" / "Motorvision+"), both would load another logo into the same file. The channels with a
			# picon of the set go first, a DVB channel before IPTV ones (its name is the clean one), else bouquet order.
			channelJobs.sort(key=lambda x: (not (x[1] and x[1][0]), isIptvService(x[0][0])))
			for channel, job in channelJobs:
				if not job:
					continue
				if protected and (protectedTargets(protected, [path for _url, path in job[0]] + list(job[1] or ())) or ownChannel(channel)):
					self.countprotected += 1
					continue
				paths = {path for _url, path in job[0]}
				if not paths and join(self.piconfolder, f"{piconRefName(channel[0])}.png") in written:
					continue  # no logo, but the picon another channel loads into its service reference file
				target = tuple(sorted(paths)) or (job[2],)  # without a candidate: the channel
				if target in targets:
					continue
				targets.add(target)
				written.update(paths)
				self.labelRefs.setdefault(job[2], []).append(channel[0])
				job = (*job, [])
				urls = tuple(url for url, path in job[0])
				if byUrls is not None and urls and urls in byUrls:
					byUrls[urls][3].append(job[:3])
					linkedCount += 1
					continue
				if byUrls is not None and urls:
					byUrls[urls] = job
				jobs.append(job)

		self.scope = set()
		for candidates, otherPaths, _label, linked in jobs:
			self.scope.update(basename(path) for _url, path in candidates)
			self.scope.update(basename(path) for path in otherPaths or ())
			for linkCandidates, linkOtherPaths, _linkLabel in linked:
				self.scope.update(basename(path) for _url, path in linkCandidates)
				self.scope.update(basename(path) for path in linkOtherPaths or ())
		return jobs, linkedCount, available

	def setPiconNames(self, nameList, reducedList):
		"""Index the picon names of a set for comparableChannelName()."""
		self.nameSet = set(nameList)
		fullList = [interoperableName(x) for x in nameList]
		self.fullNames = nameIndex(zip(fullList, nameList))
		# only base logos ("WDR", not "BBC One HD") stand in for the reduced name of another channel
		self.reducedNames = nameIndex((reduced, name) for reduced, full, name in zip(reducedList, fullList, nameList) if reduced == full)

	def comparableChannelName(self, channelName: str):
		"""The picon name of the set for a channel: the same name, else the same name in other spelling
		("RTL Nitro HD" / "RTL NITRO HD", "SAT.1 HH/SH" / "SAT.1 HH_SH"), else the base logo of the reduced
		name (regional variants: "WDR Köln" -> "WDR"). Without a match the channel name itself."""
		if channelName in self.nameSet:
			return channelName
		return (pickName(self.fullNames.get(interoperableName(channelName)), channelName)
			or pickName(self.reducedNames.get(reducedName(channelName)), channelName) or channelName)

	def downloadJob(self, candidates):
		"""Try the (url, path) candidates of a channel: the path of the downloaded picon, (path,) when the local
		picon is up to date, None when the set has no picon for it, False when the download was cancelled,
		DOWNLOAD_FAILED when a download failed (the other candidates are not tried: the server may have it)."""
		for url, path in candidates:
			if self.closed or self.cancelled:  # screen closed or download cancelled: skip the remaining downloads
				return False
			name = version = None
			if self.index is not None:  # the file index of the set: no request for missing and unchanged picons
				name = unquote(url.rsplit("/", 1)[-1])
				version = self.index.get(name)
				if version is None:
					continue  # the set has no such file
				if self.conditional and self.manifest.unchanged(path, name, version):
					return (path,)
			# If-Modified-Since only for a picon without manifest entry (downloaded by an older version or without
			# file index): a picon with an entry whose version differs is loaded at once
			conditional = self.conditional and not (self.manifest is not None and version is not None and self.manifest.known(path))
			result = fetchStyled(url, path, self.style, conditional=conditional)
			with self.fetchLock:
				self.fetched += 1  # for the time left
			if result is FETCH_FAILED:
				return DOWNLOAD_FAILED
			if result and version is not None:
				if int(getmtime(path)) <= OLD_FILE_TIME:  # the style failed (fetchStyled): loaded and styled again next time
					self.manifest.forget(path)
				else:
					self.manifest.record(path, name, version)
			if result == NOT_MODIFIED:
				return (path,)
			if result:
				return path
		return None

	def fetchCount(self, jobs):
		"""How many jobs will load a picon (downloadJob: the first candidate in the file index of the set that is not
		unchanged); None without a file index (every candidate is tried on the server, the number is unknown)."""
		if self.index is None:
			return None
		count = 0
		for candidates, _otherPaths, _label, _linked in jobs:
			for _url, path in candidates:
				name = unquote(_url.rsplit("/", 1)[-1])
				version = self.index.get(name)
				if version is None:
					continue
				if not (self.conditional and self.manifest.unchanged(path, name, version)):
					count += 1
				break
		return count

	def timeLeft(self):
		"""Seconds the download still takes, from the time per loaded picon so far (most jobs are no download: not in
		the set or unchanged); None while it is too early or without a file index."""
		elapsed = monotonic() - self.fetchStart
		fetched = self.fetched
		if not self.fetchTotal or fetched < 3 or elapsed < 5 or fetched >= self.fetchTotal:
			return None
		return elapsed / fetched * (self.fetchTotal - fetched)

	def startManifest(self, index):
		"""The file index of the set and the manifest of the folder for downloadJob(); without "only changed picons"
		(another set or style) its entries are not used for these picons; set self.setKey and self.scope before."""
		self.index = index
		if index is None:
			self.manifest = None
			return
		# another set or style of the whole folder: the manifest starts empty; of some bouquets: the other sets stay
		self.manifest = Manifest(self.piconfolder, load=self.conditional or self.scope is not None, setKey=self.setKey)
		log(f"file index: {len(index)} picons in the set, {len(self.manifest)} picons in the manifest of the folder")

	def saveManifest(self, complete):
		if self.manifest is None:
			if complete and self.scope is None:
				removeManifest(self.piconfolder)  # downloaded without index: the old versions are no longer true
			elif complete:  # only the entries of these picons
				manifest = Manifest(self.piconfolder)
				for name in self.scope:
					manifest.forget(name)
				with suppress(OSError):
					manifest.save(False)
			return
		try:
			self.manifest.save(complete, self.scope)
		except OSError as e:
			log(f"ERROR writing the manifest of {self.piconfolder}: {e}")

	def downloadDone(self, result, otherPaths, label, candidates=(), linked=()):
		if self.closed and "notFound" not in vars(self):  # a download that ended after the screen was destroyed
			return
		if isinstance(result, Failure) or result == DOWNLOAD_FAILED:
			self.countfailed += 1
			if isinstance(result, Failure):  # an error in the thread: its traceback, not a silent "not found"
				log(f"ERROR download of {label}: {result.getTraceback()}")
		elif isinstance(result, str):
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
				self.notFoundRefs.update(refKey(ref) for ref in self.labelRefs.get(x, ()))
				# no log line each: thousands (IPTV) wrote the log in the GUI thread (spinner), the list follows at the end
		if not self.closed:
			self.updateProgress(label)

	def linkChannels(self, path, candidates, linked):
		"""The channels sharing the picon just loaded to path get a symlink to it (same candidate as the download)."""
		index = next((i for i, x in enumerate(candidates) if x[1] == path), None)
		if index is None:
			return
		for linkCandidates, linkOtherPaths, _linkLabel in linked:
			linkPath = linkCandidates[index][1]
			if linkPath != path and basename(linkPath).lower() not in self.protected:
				if linkPicon(path, linkPath):
					self.countlinked += 1
				self.removeDouble(linkPath, linkOtherPaths)

	def writeMissing(self):
		"""List the channels without picon of a complete download in missing_picons.txt of the data folder of the picon folder
		(one "channel (picon name)" a line), remove the list of an earlier download when nothing is missing."""
		path = dataPath(self.piconfolder, MISSING_FILE, bool(self.notFound))
		try:
			if self.notFound:
				with open(path, "w", encoding="utf-8") as f:
					f.write("".join(f"{x}\n" for x in sorted(set(self.notFound), key=str.lower)))
			elif exists(path):
				remove(path)
		except OSError as e:
			print(f"[PiconManager] Error writing {path}: {e}")
			logError(f"writing {path}")

	def getDownloadPaths(self, channel, mode, baseUrl, available=None):
		"""Download job of a channel: ([(url, path), ...] tried in order, picon to remove after a download, label).

		MODE_REF: the service reference picon.
		MODE_NAME: the by-name picon of the channel name (in other spelling or the base logo when the set has it so).
		MODE_SNP: the service name picon (SNP) like the picon renderer looks it up, picked from the picon list of
		the set (without list: the SNP name with and without HD suffix are tried).
		Name picons are saved as the setting says: with the service reference name (every image finds it), the
		SNP name, the utf8snp name or the VTi name; with a name the service reference picon gets removed, it is
		found first.
		"""
		try:
			if not channel or len(channel) < 2 or not channel[1] or channel[1] == '<n/a>':
				return None
			refName = piconRefName(channel[0])
			if not refName:
				return None
			refPath = join(self.piconfolder, f"{refName}.png")
			channelName = cleanServiceName(channel[1])
			label = f"{channelName} ({refName})"
			shared = sharedRef(channel[0])  # IPTV without ids: the service reference picon would be the picon of all of them
			if mode == MODE_REF:
				return ([], None, label) if shared else ([(baseUrl + f"{refName}.png", refPath)], None, label)

			saveAs = config.plugins.piconmanager.snpsave.value
			if shared and saveAs == "ref":
				saveAs = nameFormat()
			utf8Name = _snpNames(channelName)[0]
			vtiPath = join(self.piconfolder, VTiName(channelName))
			utf8Path = join(self.piconfolder, f"{utf8Name}.png") if utf8Name else None
			# a service reference picon is found first: it goes for a name picon (a shared one: every variant of it)
			refPaths = [join(self.piconfolder, f"{x}.png") for x in piconRefNames(channel[0])] if shared else [refPath]

			def others(path, snpPath):
				"""The picon files of the channel in the other name formats: removed (they would be found first)."""
				return tuple(dict.fromkeys(x for x in refPaths + [snpPath, vtiPath, utf8Path] if x and x != path))
			# IPTV names with country and stream tags: the loose name as a last try (setting)
			loose = config.plugins.piconmanager.iptv_loose.value and isIptvService(channel[0])
			if mode == MODE_LOGO:  # a logo by service reference, else by name; the picon is saved as the setting says
				logo = (self.logoNames.byRef(refName) or self.logoNames.byName(piconSnpNames(channelName))
					or self.logoNames.byName(snpFallbackNames(channelName)) or (loose and self.logoNames.byName(iptvNames(channelName))))
				if not logo:
					return [], None, label
				url = baseUrl + quote(f"{logo}.png")
				if saveAs == "ref":
					return [(url, refPath)], None, label
				snpPath = join(self.piconfolder, f"{snpFileName(channelName) or logo}.png")
				path = {"vti": vtiPath, "utf8": utf8Path}.get(saveAs) or snpPath
				return [(url, path)], others(path, snpPath), label
			if mode == MODE_NAME:
				name = self.comparableChannelName(channelName)
				if loose and name not in self.nameSet:  # IPTV: the name without country and tags (setting)
					looseName = looseIptvName(channelName)
					other = self.comparableChannelName(looseName) if looseName and looseName != channelName.strip() else None
					name = other if other in self.nameSet else name
				names = [name]
				snpName = snpFileName(channelName)  # the set has VTi names, the renderers look for this one
			elif available:
				if refName in available:  # some SNP sets contain service reference picons too
					return [(baseUrl + f"{refName}.png", refPath)], None, label
				names = [x for x in piconSnpNames(channelName) if x in available][:1]
				snpName = None  # the name of the set
				if not names:  # another name in the set: saved with the SNP name of the channel, the renderers look for it
					names = [x for x in snpFallbackNames(channelName) + (iptvNames(channelName) if loose else []) if x in available][:1]
					snpName = snpFileName(channelName) if names else None
			else:
				names = piconLegacyNames(channelName)
				snpName = None
			if saveAs == "ref":
				return [(baseUrl + quote(f"{x}.png"), refPath) for x in names], None, label
			# the picon of the channel in the other formats goes (a switch of the setting leaves no doubles)
			snpPath = join(self.piconfolder, f"{snpFileName(channelName)}.png")
			if saveAs in ("vti", "utf8"):
				path = vtiPath if saveAs == "vti" else utf8Path
				if not path:
					return None  # no UTF-8 name for this channel name
				return [(baseUrl + quote(f"{x}.png"), path) for x in names], others(path, snpPath), label
			if mode == MODE_NAME and not snpName:
				return None  # no SNP name for this channel name
			# with the SNP name of the channel or the name of the set (the renderers look for both)
			return [(baseUrl + quote(f"{x}.png"), join(self.piconfolder, f"{snpName or x}.png")) for x in names], others(join(self.piconfolder, f"{snpName or names[0]}.png") if names else None, snpPath), label

		except Exception as e:
			print(f"[PiconManager] Error in getDownloadPaths: {e}")
			logError(f"download paths of {channel}")
			return None

	def removeDouble(self, path, otherPaths):
		"""A service reference picon is found before a by-name / SNP one: remove it (and the picon of the channel
		in the other name format) for a freshly downloaded by-name / SNP picon, so the downloaded one gets shown."""
		for otherPath in otherPaths or ():
			# on FAT "ProSieben.png" (VTi) and "prosieben.png" (SNP) are one file: the downloaded picon stays
			if basename(otherPath or "").lower() in self.protected:
				continue
			if otherPath != path and (islink(otherPath) or (exists(otherPath) and fileId(otherPath) != fileId(path))):
				try:
					remove(otherPath)
					log(f"removed    {otherPath} (other name format)")
				except OSError as e:
					print(f"[PiconManager] Error removing {otherPath}: {e}")
					logError(f"removing {otherPath}")


class PiconManagerScreen(Screen, HelpableScreen, PiconDownloadEngine):
	instance = None  # the open screen (the update without it waits for its download)
	# closing clears the attributes of a screen (Screen.doClose): a late callback then finds this one
	closed = True
	# the plugin name and version top left (showTitle(), also the window title); the preview picon fills the top right
	# corner; the download progress below the filters (with the percent it reached, also of a cancelled download)
	skin = ScaledSkin(screenHeader("PiconManagerMain", "PiconManager", showTitle=False) + """
		<widget name="pmtitle" position="20,4" size="690,36" font="Regular;26" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" valign="center" noWrap="1" />
		<widget name="piconpath" position="20,44" size="190,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="piconpath2" position="210,44" size="500,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="piconspace" position="20,72" size="350,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="piconcount" position="380,72" size="335,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="picondownload" position="20,100" size="350,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="piconerror" position="380,100" size="335,28" font="Regular;20" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="left" />
		<widget name="lastdownload" position="740,258" size="400,54" font="Regular;18" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" noWrap="1" />
		<widget name="spiconname" position="20,128" size="190,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="spicon" position="210,128" size="180,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="bouquetsname" position="390,128" size="220,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="bouquets" position="615,128" size="100,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="selectedname" position="20,158" size="160,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="selected" position="180,158" size="210,28" noWrap="1" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="sizename" position="390,158" size="220,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="size" position="615,158" size="100,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="creatorname" position="20,188" size="160,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="left" />
		<widget name="creator" position="180,188" size="210,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="bitname" position="390,188" size="220,28" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="bit" position="615,188" size="100,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconslider" position="20,224" size="330,24" borderWidth="1" borderColor="#00f8f2e6" foregroundColor="#00fba207" transparent="1" zPosition="3" />
		<widget name="piconpercent" position="20,224" size="330,24" font="Regular;18" foregroundColor="#00ffffff" transparent="1" zPosition="5" halign="center" valign="center" />
		<widget name="altername" position="360,220" size="250,30" font="Regular;20" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="alter" position="615,220" size="100,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconslidername" position="20,254" size="690,28" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<eLabel position="736,6" size="408,2" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="736,252" size="408,2" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="736,6" size="2,248" backgroundColor="#00f8f2e6" zPosition="4" />
		<eLabel position="1142,6" size="2,248" backgroundColor="#00f8f2e6" zPosition="4" />
		<widget name="picon" position="740,10" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#00000000" alphatest="blend" />
		<widget name="previewinfo" position="750,90" size="380,80" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="2" halign="center" valign="center" />
		<widget name="list" position="10,315" size="1130,330" zPosition="3" foregroundColor="#00ffffff" foregroundColorSelected="#00fff000" scrollbarMode="showOnDemand" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), x=10, widths=(230, 175, 165, 120), font=18, gap=8) + """
		<ePixmap position="896,653" size="47,30" zPosition="3" pixmap="{pic}button_epg.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="946,653" size="47,30" zPosition="3" pixmap="{pic}button_menu.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="996,653" size="47,30" zPosition="3" pixmap="{pic}button_channel.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="1046,653" size="47,30" zPosition="3" pixmap="{pic}button_info.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="1096,653" size="47,30" zPosition="3" pixmap="{pic}button_help.png" scale="1" transparent="1" alphatest="blend" />
	</screen>""")

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = "PiconManagerMain"  # skins (MetrixHD) have a screen of the class name without the widgets of this version
		HelpableScreen.__init__(self)
		self.server_url = config.plugins.piconmanager.server.value
		self.picondir = piconFolder()
		self.piconfolder = join(self.picondir, '')
		self.piconlist = []
		self.tried_mirrors = []
		self.group_list = []
		self.creator_list = []
		self.size_list = []
		self.bit_list = []
		self.setFilesCache = {}  # folder url of a set: (picon names, monotonic() of the load) for the preview
		self.setUpdate = None  # see checkSetUpdate()
		self.setUpdateKey = None
		self.setUpdateAt = 0
		self.selectedSetId = ""
		self.selectedDirUrl = ""
		self.downloadPiconPath = ""
		self.resetCounters()
		self.setUrl = ""
		self.conditional = False
		self.total_downloads = 0
		self.lastProgressUpdate = 0.0
		self.cancelled = False
		self.textsRunning = False  # the text picons after a download are made
		self.progressDialog = None
		self.finishedMessage = None
		self.nameSet = set()
		self.fullNames = {}
		self.reducedNames = {}
		self.downloading = False
		self.closed = False
		PiconManagerScreen.instance = self
		self.onClose.append(self.clearInstance)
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
		self['bouquetsname'] = Label(_("Bouquets:"))
		self['bouquets'] = Label(bouquetState())
		self.chlist = buildChannellist()
		logStart(len(self.chlist))
		self.getFreeSpace()
		self.countchlist = len(self.chlist)
		self.activityslider = ProgressBar()
		self["piconslider"] = self.activityslider
		self["piconslider"].hide()
		self['key_red'] = Label(_("Bouquet picon editor"))
		self['key_green'] = Label(_("Download picons"))
		self['key_yellow'] = Label(_("Select path"))
		self['key_blue'] = Label(_("More"))
		self['picon'] = Pixmap()
		self['previewinfo'] = Label(_("Please wait..."))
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

		self["EPGSelectActions"] = HelpableActionMap(
			self, "EPGSelectActions",
			{
				"menu": (self.settings, _("More selections")),
				"nextService": (self.sel_satpos_next, _("Next Group")),
				"prevService": (self.sel_satpos_back, _("Previous Group")),
				"nextBouquet": (self.sel_satpos_next, _("Next Group")),
				"prevBouquet": (self.sel_satpos_back, _("Previous Group")),
				# Vu+ remotes on openATV: the HELP key sends KEY_INFO and the EPG key KEY_EPG
				"info": (self.showHelp, _("Help")),
				"epg": (self.set_picon, _("Set / clear standard Picon")),
				"red": (self.showOverview, _("Bouquet picon editor")),
				"timerAdd": (self.downloadPicons, _("Download picons")),
				"yellow": (self.keyYellow, _("Select path")),
				"blue": (self.moreMenu, _("More: remove unused picons, picon style, bouquets, update the picon folders")),
			},
			-2
		)
		self.channelMenuList = createPiconMenuList()
		self.showTitle()
		self['list'] = self.channelMenuList
		self['list'].onSelectionChanged.append(self.showPic)
		self.keyLocked = True
		self.piconTempDir = picon_tmp_dir
		self.previewTransparent = {}  # preview file: its picon was transparent before the style (None: unknown)
		try:
			makedirs(self.piconTempDir, exist_ok=True)
		except OSError as e:
			print(f"[PiconManager] Error creating {self.piconTempDir}: {e}")
			logError(f"creating {self.piconTempDir}")
		self.onLayoutFinish.append(self.getPiconList)
		self.onLayoutFinish.append(self.laterFolderHint)  # a method: enigma2 runs other entries of onLayoutFinish with exec
		self.onClose.append(self.__onClose)

	def __onClose(self):
		self.closed = True

	def clearInstance(self):
		if PiconManagerScreen.instance is self:
			PiconManagerScreen.instance = None

	def selectedMediaFile(self, res):
		if res is not None:
			try:
				path = res.rstrip('/') or "/"
				makedirs(path, exist_ok=True)
				self.setPiconFolder(path)
			except Exception as e:
				print(f"[PiconManager] Path selection failed: {e}")
				self.session.open(
					MessageBox,
					_("Error selecting path:") + f"\n{e}",
					MessageBox.TYPE_ERROR
				)

	def moreMenu(self):
		if self.downloading or self.keyLocked:
			return
		# grouped: work on the picons | what the downloads load | back up and load | check, tidy up, move, update (None: a line between)
		choices = [
			(_("Bouquet picon editor"), self.showOverview,
				_("Every channel of the bouquets with its picon: without picon in red, own picons in blue (downloads keep them). Copy, insert and delete picons, undo the last changes. EPG: grouped by bouquet, CH+ / CH-: next bouquet. 0: grid view. Yellow: only without picon or only odd picons. OK: next channel without picon. MENU: search the picon in all sources, picon style for one picon, picture of your own, own mark, text picons, IPTV logos, go to bouquet, search channel.")),
			(_("Remove unused picons"), self.showPiconRemover,
				_("Lists the picons of the picon folder no channel uses and deletes them or moves them to the subfolder \"removed\".")),
		]
		if tvPictureAvailable():
			choices.append((_("Picon from the TV picture (experimental)"), self.tvPictureStart,
				_("Looks for the station logo in the picture of the channel playing now: about a minute of grabs of the top corners (the logo stands still while the picture moves). The bouquet picon editor then shows it as the picon of the channel, before / after like a picture of your own (BLUE: picon style, GREEN: save); LEFT / RIGHT: the other finds. Works best with solid logos in colour. Many channels show a white see-through logo: the picon gets its shape, not its colours. A score board or show logo that stands still can be taken for the logo.")))
		choices += [
			(_("Rename the picons into another name format ..."), self.askConvert,
				_("Renames the picons of the picon folder into another name format: the picon every channel of the bouquets shows is saved under its name in that format (service reference for every image, SNP, utf8snp or VTi name). Picon files no channel needs afterwards are deleted, own picons keep their mark.")),
			None,
			(_("Picon style:") + " " + styleSummary(), self.showPiconStyle,
				_("Background (colour with finish and texture, template or graphic of your own), logo effects, mirror and glass effect, shape and frame, picon size and fewer colors, with a before / after preview of the picons of the channels. The style is given to the picons while downloading.")),
			(_("Bouquets:") + " " + bouquetState(), self.showBouquets,
				_("The bouquets whose channels get picons: all or the ones you choose.")),
		]
		if len(folderSets(self.piconfolder)) > 1:
			choices.append((_("Sets of the picon folder"), self.showFolderSets,
				_("The picon folder has the picons of several sets, each for its bouquets (a download for some bouquets keeps the set and style of the others). The update of the picon folders loads each set for its bouquets; a channel in several of them gets the picon of the newest set.")))
		choices += [
			None,
			(_("Back up the picons"), self.showBackup,
				_("The picons of the picon folder into a ZIP file or a folder (e.g. on USB or the hard disk): as they are or under the names of another name format (for another image), optionally with lists of the channels with and without picon (CSV for a spreadsheet).") + " " + listsHelp()),
			(_("Load / restore picons ..."), self.showLoad,
				_("Picons out of a backup of the plugin (ZIP file or folder), an archive of another tool, a picon package or a source of your own (address or path): zip, tar.gz / .xz / .bz2 / .zst, ipk, 7z, rar. All picons or only those of the channels of the bouquets (saved as the setting \"Save as\" says); picons with the same name are replaced, own picons stay as they are. The bouquet picon editor can undo it. Own sources can also be written on the PC into /etc/enigma2/PiconManager/sources.txt, one per line (with a name for the list: Name | address).")),
			None,
			(_("Check the picons"), self.checkPiconsNow,
				_("Shows why the image shows no picon for channels of the bouquets: a broken picture, a link to a file that is gone, the picon in another folder than the one the image shows (it stays with the first folder it found a picon in) or in a folder it does not look into, a file name it can not find (capital letters, \".PNG\", characters like ? or :, a dot at the end, umlauts in another form), the VTi name format, a picon under an older service reference (the channel moved), a picon in the subfolder \"removed\". Then it repairs the file names, copies the picons of moved channels, deletes broken links or puts picons back. The list of all channels goes into a text file.")),
			(_("Tidy up the picon folders"), self.tidyFolders, self.tidyHelp()),
			(_("Move the picon folder to another drive"), self.moveStart,
				_("Moves a picon folder, e.g. out of the full internal flash, to another drive (USB stick, hard disk) - into the folder picon (piconlcd for the front display) the image finds there by itself. The settings and the set of the folder go with it. Then the old folder is renamed to <folder>.merged-<date and time>: delete it at once to free the space, or later (or undo the move) in More > Tidy up the picon folders.")),
			(_("Update the picon folders now"), self.updateFoldersNow,
				_("Every picon folder the plugin downloaded a set into gets the new and changed picons of its set, in its picon style (several picon folders of openATV each with its own set). The Scheduler (Menu > Timers > Scheduler) does it regularly: function \"PiconManager: update the picon folders\".")),
			None,
			(_("Info: plugin, system, reports"), self.showInfo,
				_("Version, license and source of the plugin; the receiver, the picon folders with their picons and free space and the settings; the reports: debug log, last picon check, channels without picon, changes and tidy-ups, sets and own sources. LEFT / RIGHT: the pages, YELLOW: another report, GREEN: all of it into one text file (for a forum post), next to the log file, else /tmp.")),
		]
		self.session.openWithCallback(lambda function=None: function and function(), PiconMoreScreen, choices)

	def showInfo(self):
		self.session.open(PiconInfoScreen)

	def showFolderSets(self):
		lines = []
		for entry in reversed(folderSets(self.piconfolder)):
			fields = entry["name"].split(" | ")
			style = parseStyleTag(entry["url"])[1]
			loaded = entry["loaded"]
			with suppress(ValueError):
				loaded = date.fromisoformat(loaded).strftime("%d.%m.%Y")
			lines.append(f"{bouquetNames(entry['bouquets'])}:\n  {fields[1] if len(fields) > 1 else fields[0]}"
				+ (f" | {fields[2]}" if len(fields) > 2 else "") + f"\n  {_('Picon style:')} {styleSummary(style)} | {loaded}")
		self.session.open(MessageBox, "\n\n".join(lines), MessageBox.TYPE_INFO)

	# picon from the TV picture (More, experimental)

	def tvPictureStart(self):
		"""About a minute of video grabs of the channel playing now, then the bouquet picon editor at that channel with
		the station logos found (tvlogo.py), the surest first."""
		if not self.folderReady():
			return
		service = self.session.nav.getCurrentlyPlayingServiceReference()
		ref = service.toString() if service else ""
		if not ref:
			self.session.open(MessageBox, _("No channel is playing."), MessageBox.TYPE_INFO, timeout=5)
			return
		name = ServiceReference(service).getServiceName() or ref
		log(f"----- TV picture: {name} ({ref}), {TV_FRAMES} grabs")

		def job(progress, cancelled):
			crops = grabCorners(lambda done: progress(done, _("Grabbing the TV picture: %s") % name), cancelled)
			if cancelled():
				return {"cancelled": True}
			grabs = max((len(x) for x in crops.values()), default=0)
			found = findLogos(crops)
			makedirs(picon_tmp_dir, exist_ok=True)
			paths = []
			for index, (score, corner, logo) in enumerate(found):
				path = join(picon_tmp_dir, f"tv_logo_{index}.png")
				logo.save(path, "PNG")
				paths.append(path)
				log(f"TV picture: {corner} corner, score {score}, {logo.size[0]}x{logo.size[1]}")
			log(f"TV picture: {grabs} grabs, {len(paths)} logos found")
			return {"names": [], "logos": paths} if paths else {"grabs": grabs}

		def finished(result):
			if result.get("cancelled"):
				return _("Picon from the TV picture") + ": " + _("cancelled")
			if not result.get("grabs"):
				return _("The receiver gave no TV picture (radio, no signal or an image without video grab).")
			return _("No station logo found in the TV picture. Try again later: a still picture or a logo that is hidden for a while gives none.")

		def then(result):
			if not self.closed:
				self.session.openWithCallback(self.afterRemoval, PiconOverviewScreen, self.piconfolder, startRef=ref, startPictures=result["logos"])
		self.runFolderJob(_("Picon from the TV picture"), TV_FRAMES, job, finished, then, tag="tv picture", label=name)

	# all picons of the picon folder in another name format (More)

	def folderReady(self):
		"""True when a job on the picon folder can start: no download or folder update runs and the folder is
		there (else with a message)."""
		if self.downloading or self.folderUpdateRuns():
			return False
		if not isdir(self.piconfolder):
			self.session.open(MessageBox, _("Drive not mounted"), MessageBox.TYPE_INFO, timeout=5)
			return False
		return True

	def askConvert(self):
		if not self.folderReady():
			return
		choices = [(text, fmt) for fmt, text in config.plugins.piconmanager.snpsave.choices.choices]
		self.session.openWithCallback(self.convertChosen, ChoiceBox, title=_("Rename the picons into the name format:"), list=choices)

	def convertChosen(self, answer):
		if not answer or self.closed:
			return
		# the channels from enigma2 here, their picon files looked up in a thread (thousands of channels)
		threads.deferToThread(folderChannelPicons, self.piconfolder, overviewChannels()).addCallbacks(
			lambda result: self.convertAsk(answer, [x for x in result[0] if x[3]]), lambda failure: logError(f"convert: {failure.getErrorMessage()}"))

	def convertAsk(self, answer, rows):
		if self.closed:
			return
		if not rows:
			self.session.open(MessageBox, _("No picons in %s.") % self.piconfolder, MessageBox.TYPE_INFO, timeout=5)
			return
		self.session.openWithCallback(
			lambda ok: ok and self.convert(answer[1], rows),
			MessageBox,
			_("Rename the picons of %(count)d channels into \"%(name)s\"?\nPicon files no channel needs afterwards are deleted.") % {"count": len(rows), "name": answer[0]},
			MessageBox.TYPE_YESNO,
			default=False
		)

	def convert(self, fmt, rows):
		if self.downloading or self.folderUpdateRuns():
			return
		folder = self.piconfolder
		log(f"----- save the picons of {folder} as {fmt}")
		protected = pruneProtected(folder)
		# the own picons keep the mark under their new names
		own = {piconTargetName(fmt, x[0], x[1]) or x[3] for x in rows if x[3] in protected}
		useLinks = config.plugins.piconmanager.symlinks.value

		def job(progress, cancelled):
			result = convertPicons(folder, rows, fmt, useLinks, progress, cancelled)
			saveProtected(folder, protected | own)
			pruneProtected(folder)  # the old names are gone
			return result

		def finished(result):
			return _("Picons saved: %d\nRemoved: %d\nErrors: %d") % result + ("\n" + _("cancelled") if self.cancelled else "")
		self.runFolderJob(_("Rename the picons into another name format ..."), len(rows), job, finished, tag="rename")

	# back up / restore the picons of the picon folder (More)

	def showBackup(self):
		if not self.folderReady():
			return
		self.session.openWithCallback(lambda start=False: start and self.startBackup(), PiconBackupScreen, self.piconfolder)

	def startBackup(self):
		pm = config.plugins.piconmanager
		folder = self.piconfolder
		target = pm.backup_path.value.rstrip("/") or "/"
		if pm.backup_kind.value == "lists":
			self.startLists(folder, target)
			return
		channels = overviewChannels()  # the bouquets are read here, the picon folder in the thread
		kind, names, scope, withLists = pm.backup_kind.value, pm.backup_names.value, pm.backup_scope.value, pm.backup_lists.value

		def job(progress, cancelled):
			rows, files = folderChannelPicons(folder, channels)
			plan, lists = backupPlan(rows, files, names, scope, "csv" if withLists else "")
			if not plan:
				return {"problem": _("No picons to back up.")}
			free = freeBytes(target)
			if free is not None and free < backupSize(folder, plan) + 1024 ** 2:
				return {"problem": _("Not enough free space in %s.") % target}
			log(f"backup of {len(plan)} picons of {folder} into {target} ({kind}, names {names or 'as they are'})")
			progress(0, None, len(plan))
			return backupPicons(folder, plan, lists, kind, target, progress, cancelled)

		def finished(result):
			if result.get("problem"):
				return result["problem"]
			if result["cancelled"]:
				return _("Back up the picons") + ": " + _("cancelled")
			return _("Picons backed up: %(saved)d\nErrors: %(failed)d") % result + "\n" + result["path"]
		self.runFolderJob(_("Back up the picons"), 0, job, finished, tag="backup")

	def startLists(self, folder, target):
		"""Only the lists of the channels with and without picon, no picons."""
		pm = config.plugins.piconmanager
		channels = allChannels() if pm.backup_channels.value == "all" else overviewChannels()
		names, listFormat = pm.backup_names.value, pm.backup_listformat.value

		def job(progress, cancelled):
			rows, files = folderChannelPicons(folder, channels)
			lists = backupPlan(rows, files, names, "channels", listFormat)[1]
			return {"path": writeLists(lists, target), "channels": len(rows), "missing": sum(1 for x in rows if not x[3])}

		def finished(result):
			return _("Channels: %d, without picon: %d") % (result["channels"], result["missing"]) + "\n" + result["path"]
		self.runFolderJob(_("Lists of the channels"), 0, job, finished, tag="channel lists")

	def showLoad(self):
		"""Load / restore: the backups and archives of the backup folder, the own sources, another folder, add or
		remove a source."""
		if not self.folderReady():
			return
		path = config.plugins.piconmanager.backup_path.value
		dropStaleSources((path, self.piconfolder, "/tmp"))
		choices = [(f"{name}  ({strftime('%d.%m.%Y %H:%M', localtime(mtime))})", ("file", source)) for source, name, mtime in findBackups(path)]
		ensureSourcesFile()
		own = sourceEntries()
		choices += [(name or sourceLabel(source), ("own", (source, name))) for source, name in own]
		choices.append((_("Other folder..."), ("folder", None)))
		choices.append((_("Add a source (address or path) ..."), ("add", None)))
		if own:
			choices.append((_("Remove a source ..."), ("remove", None)))
		title = _("Load / restore picons ...").rstrip(". ") + f"\n{path}"
		self.session.openWithCallback(self.loadChosen, ChoiceBox, title=title, list=choices)

	def backToLoad(self, *args):
		"""Cancelled or wrong input in a step of Load / restore: the list again."""
		if not self.closed:
			self.showLoad()

	def loadChosen(self, answer):
		if not answer or self.closed:
			return
		kind, source = answer[1]
		if kind == "file":
			self.openSource(source, restore=True)  # a backup goes back as a whole: "all" first
		elif kind == "own":
			self.openSource(source[0], label=source[1] or None)
		elif kind == "folder":
			start = config.plugins.piconmanager.backup_path.value
			self.session.openWithCallback(self.restoreFolderChosen, LocationBox, text=_("Folder with the backups"), currDir=start if isdir(start) else "/media/")
		elif kind == "add":
			self.session.openWithCallback(self.sourceEntered, VirtualKeyBoard, title=_("Address (http / https) or path of a picon archive or folder:"), text="https://")
		elif kind == "remove":
			choices = [(name or sourceLabel(source), source) for source, name in sourceEntries()]
			self.session.openWithCallback(self.removeSource, ChoiceBox, title=_("Remove a source ..."), list=choices)

	def restoreFolderChosen(self, folder):
		if folder and not self.closed:
			config.plugins.piconmanager.backup_path.value = folder
			config.plugins.piconmanager.backup_path.save()
		self.backToLoad()

	# own sources: addresses and paths of archives or folders (Load / restore)

	def sourceEntered(self, text):
		"""An address or path entered, as in the sources file optionally with a name: Name | address."""
		if self.closed:
			return
		source, name = parseSource(text or "") or ("", "")
		if not source or source.lower() in ("http://", "https://"):
			self.backToLoad()
			return
		if not isUrl(source) and not source.startswith("/"):
			self.session.openWithCallback(self.backToLoad, MessageBox, _("An address (http / https) or a path (/...) please."), MessageBox.TYPE_ERROR, timeout=10)
			return
		sources = loadSources()
		if source not in sources and not self.saveOwnSources(sources, [f"{name} | {source}" if name else source]):
			return
		self.openSource(source, label=name or None)

	def removeSource(self, choice):
		if choice and not self.closed and not self.saveOwnSources([x for x in loadSources() if x != choice[1]]):
			return
		self.backToLoad()

	def saveOwnSources(self, sources, new=()):
		"""False when the sources file could not be written (with a message, then the list again)."""
		try:
			saveSources(sources, new)
			return True
		except OSError:
			logError("saving the own picon sources")
			self.session.openWithCallback(self.backToLoad, MessageBox, _("The sources could not be saved: %s") % SOURCES_FILE, MessageBox.TYPE_ERROR, timeout=10)
			return False

	def openSource(self, source, label=None, restore=False, archive=None):
		"""Download (an address) and read a source, then ask which of its picons go into the picon folder. archive:
		the download of the address is there already (the retry after a program for it was installed)."""
		if self.downloading or self.folderUpdateRuns():
			self.dropSource({"path": archive, "source": source})
			return
		label = label or unquote(basename(source.rstrip("/").split("?", 1)[0])) or source
		folders = [config.plugins.piconmanager.backup_path.value, self.piconfolder, "/tmp"]
		log(f"----- picons of {source} for {self.piconfolder}")

		def job(progress, cancelled):
			path = archive or source
			try:
				if isUrl(source) and not archive:
					path = fetchArchive(source, folders, lambda done, text, total: progress(done, text, total, True), cancelled)
					if path is None:
						return {"cancelled": True}
				progress(0, _("Reading %s ...") % label, 0)
				names = readPicons(path, cancelled)
			except MissingTool as e:
				return {"path": path, "source": source, "names": {}, "missing": e.package}
			except Exception as e:  # a failed download, ArchiveError, also anything odd in an archive: the download is removed then
				log(f"ERROR reading {path}: {e}")
				return {"path": path, "source": source, "names": {}, "error": str(e) or type(e).__name__}
			log(f"{len(names)} picons in {path}")
			return {"path": path, "source": source, "names": names}

		def cancelled(result):
			self.dropSource(result)
			return _("cancelled")
		self.runFolderJob(label, 100, job, cancelled, lambda result: self.sourceRead(result, label, restore), tag="source")

	def dropSource(self, result):
		"""Remove the download of a source (not a file of the user)."""
		path = result.get("path") if isinstance(result, dict) else None
		if path and path != result.get("source") and basename(path).startswith(SOURCE_PART):
			with suppress(OSError):
				remove(path)

	def sourceRead(self, result, label, restore):
		if self.closed or self.cancelled:  # cancelled while the archive was read
			self.dropSource(result)
			return
		if result.get("missing"):
			self.askTool(result["missing"], lambda: self.openSource(result["source"], label, restore, result["path"]), lambda: self.dropSource(result))
			return
		if result.get("error") or not result.get("names"):
			self.dropSource(result)
			message = f"{label}: {result['error']}" if result.get("error") else _("No picons in %s.") % label
			self.session.open(MessageBox, message, MessageBox.TYPE_ERROR if result.get("error") else MessageBox.TYPE_INFO, timeout=10)
			return
		names = result["names"]
		folder = self.piconfolder
		protected = downloadProtected(folder)
		# the channels a download gives picons (bouquets of the settings, without IPTV / radio when they are excluded)
		channels = [(serviceref, servicename, "") for serviceref, servicename in buildChannellist()]
		wanted, removals = sourcePlan(channels, names, config.plugins.piconmanager.snpsave.value, protected)
		allWanted = {x: y for x, y in names.items() if x.lower() not in protected}
		choices = []
		if wanted:
			choices.append((_("The picons of the channels of the bouquets: %d") % len(wanted), (wanted, removals)))
		choices.append((_("All picons: %d") % len(allWanted), (allWanted, [])))
		if restore and len(choices) > 1:
			choices.reverse()  # a backup goes back as a whole

		def chosen(choice):
			if not choice or self.closed:
				self.dropSource(result)
				return
			self.importChecks(result, label, *choice[1])
		self.session.openWithCallback(chosen, ChoiceBox, title=f"{label}\n" + _("%(count)d picons into %(folder)s:") % {"count": len(names), "folder": folder}, list=choices)

	def importChecks(self, result, label, wanted, removals, flashOk=False):
		"""Enough space on the drive of the picon folder, the flash limits of the image (as for a download); then the import."""
		if self.closed:
			self.dropSource(result)
			return
		folder = self.piconfolder
		newBytes = max(0, importBytes(result["path"], result["names"], wanted, config.plugins.piconmanager.symlinks.value) - changeBytes(folder, wanted))
		free = freeBytes(folder)
		if free is not None and free < newBytes + 1024 ** 2:
			self.dropSource(result)
			log(f"import of {label}: {newBytes} bytes needed, {free} free")
			self.session.open(MessageBox, _("Not enough free space in %(folder)s: %(needed)s needed, %(free)s free.")
				% {"folder": folder, "needed": formatBytes(newBytes), "free": formatBytes(free)}, MessageBox.TYPE_ERROR)
			return
		if not flashOk and onFlash(folder):
			files = piconCount(folder)[0] + sum(1 for name in wanted if not exists(join(folder, name)))
			question = flashWarning(folder, files, folderBytes(folder) + newBytes, newBytes)
			if question:
				self.session.openWithCallback(lambda save: self.importChecks(result, label, wanted, removals, True) if save else self.dropSource(result),
					MessageBox, question, MessageBox.TYPE_YESNO, default=False)
				return
		self.startImport(result, label, wanted, removals)

	def startImport(self, result, label, wanted, removals):
		if self.downloading or self.folderUpdateRuns() or not wanted:
			self.dropSource(result)
			return
		folder = self.piconfolder
		useLinks = config.plugins.piconmanager.symlinks.value

		def share(first, target):
			"""True when target has the picon first: linked or copied now, or it had it before."""
			if useLinks:
				return linkPicon(first, target) or islink(target) or samePicon(target, first)
			return copyPicon(first, target)
		log(f"import of {len(wanted)} picons of {result['path']} into {folder}, {len(removals)} picons in other name formats go")

		def job(progress, cancelled):
			try:
				names = list(wanted) + removals
				# the undo keeps copies in the flash: not for a change of very many picons
				undo = changeBytes(folder, names) <= UNDO_LIMIT and recordChange(folder, _("Restore: %s") % label, names)
				done = extractPicons(result["path"], wanted, folder, share, progress, cancelled)
				for problem in done["broken"]:
					log(f"broken PNG {problem}")
				removed = 0
				if done["cancelled"] or done["failed"]:
					# not every channel has its new picon: the ones in the other name formats stay
					log(f"{len(removals)} picons in other name formats stay (import not complete)")
				else:
					for name in removals:
						with suppress(OSError):
							remove(join(folder, name))
							removed += 1
							log(f"removed    {name}")
				if undo and not done["restored"] and not removed:
					undoLast(folder)  # nothing changed: no undo entry
				done["undo"] = bool(undo) or not (done["restored"] or removed)
				return done
			finally:
				self.dropSource(result)

		def finished(done):
			message = _("Picons restored: %(restored)d\nErrors: %(failed)d") % done
			message += "\n" + _("cancelled") if done["cancelled"] else ""
			return message + ("" if done["undo"] else "\n" + _("Too many picons for the undo: this change can not be undone."))
		self.runFolderJob(label, len(wanted), job, finished, tag="import")

	def askTool(self, package, retry, declined):
		"""An archive needs a program of the feed (7zip, unrar): offer to install it, then retry() (declined() when
		it is not wanted). Asked once per package: a failed installation does not ask again and again."""
		tried = self.__dict__.setdefault("toolsTried", set())
		if package in tried:
			self.session.open(MessageBox, _("%s could not be installed.") % package, MessageBox.TYPE_ERROR)
			declined()
			return

		def answer(install):
			if not install or self.closed:
				declined()
				return
			tried.add(package)
			self.session.openWithCallback(lambda *args: declined() if self.closed else retry(), Console, title=f"opkg install {package}",
				cmdlist=[f"opkg update; opkg install {package}"], closeOnSuccess=True)
		self.session.openWithCallback(answer, MessageBox, _("%s is needed for this archive. Install it now?") % package, MessageBox.TYPE_YESNO)

	def runFolderJob(self, title, total, job, finished, then=None, tag="", label=None):
		"""A job on picon files (backup, restore, rename, merge, move and their undo, the picon check) in a thread with the progress window: job(progress, cancelled)
		returns its result, finished(result) the message; with then: then(result) after the window closed instead
		(a result without "names": the message). progress(done, text, total, plain) can change the text and the
		total (plain: done is no count of picons, no "3 / 100"). tag: the name of the job in the log; label: the
		line below the title (the picon folder)."""
		self.downloading = True
		self.cancelled = False
		self.keyLocked = True
		self.finishedMessage = None
		self.progressDialog = self.session.openWithCallback(self.progressDialogClosed, PiconDownloadScreen, label or self.piconfolder, total, title=title)

		def progress(done, text=None, total=None, plain=False):
			def show():
				dialog = self.progressDialog
				if not self.closed and dialog:
					if total is not None:
						dialog.total = total
					dialog.plain = plain
					dialog.update(done, done, 0, text or "")
			reactor.callFromThread(show)
		d = threads.deferToThread(job, progress, lambda: self.closed or self.cancelled)
		d.addBoth(self.folderJobDone, title, tag or title, finished, then)

	def folderJobDone(self, result, title, tag, finished, then=None):
		dialog = self.progressDialog
		self.progressDialog = None
		self.downloading = False
		self.keyLocked = False
		if isinstance(result, Failure):
			log(f"ERROR {tag}: {result.getTraceback()}")
			message = title + ": " + (result.getErrorMessage() or _("Error"))
			self.moving, self.mergeQueue = False, []  # a failed merge or move: no next step
		elif then and "names" in result:
			if self.closed:
				if dialog:
					dialog.close()
				then(result)  # it only cleans up
			elif dialog:
				self.finishedMessage = lambda: then(result)  # no modal screen while the progress window closes
				dialog.close()
			else:
				then(result)
			return
		else:
			log(f"{tag}: {({x: y for x, y in result.items() if x != 'names'} if isinstance(result, dict) else result)}")
			message = finished(result)
		if self.closed:
			if dialog:
				dialog.close()
			return
		self.getFreeSpace()
		self.finishDownload(message, False, dialog)

	def showPiconStyle(self):
		self.styleBefore = currentStyle()
		current = self['list'].getCurrent()
		item = current[0] if current and self.piconlist and len(current[0]) >= 6 else None
		channels = (lambda: self.previewChannels(item)) if item else None
		self.session.openWithCallback(self.styleClosed, PiconStyleScreen, getattr(self, "previewUrls", None), self.piconTempDir, channels)

	def previewChannels(self, item):
		"""(label, [url, ...]) of the picons of the channels in the set of the list item, in the order of the bouquets
		and with the names the download takes: the paged preview of the picon style (runs in a thread)."""
		mode = piconSetMode(item)
		cached = self.setFilesCache.get(item[1])
		if cached and mode not in (MODE_LOGO, MODE_NAME):
			nameList, reducedList, index = cached[0], [], None
		else:
			nameList, reducedList, index = loadSetFiles(mode, item[1], item[5], "", mode == MODE_NAME)
		engine = PiconDownloadEngine()  # its own names and counters: a download may run meanwhile
		engine.piconfolder = self.piconfolder
		engine.chlist = self.chlist
		engine.resetCounters()
		engine.setPiconNames(nameList, reducedList)
		jobs, _linked, _available = engine.buildJobs(mode, f"{item[1]}/", engine.nameSet, wholeSet=False)
		# only the picons the set has (file index or names of the set): no request for a picon of another
		# satellite / cable network, a set without the channels shows "No picons of the channels"
		known = set(index) if index else {f"{x}.png" for x in nameList} | set(nameList)
		items = []
		for job in jobs:
			urls = [url for url, _path in job[0] if not known or unquote(url.rsplit("/", 1)[-1]) in known]
			if urls:
				# the label of a job is "name (picon name)": the preview shows the channel name only
				label = job[2].rpartition(" (")[0] if job[2].endswith(")") and " (" in job[2] else job[2]
				items.append((label, urls))
		return items

	def styleClosed(self, *args):
		if currentStyle() != self.styleBefore:  # the cached previews show the old style
			log("picon style saved: " + (styleTag(currentStyle()) or "off"))
			self.clearPreviews()
			self.showPic()

	def clearPreviews(self):
		"""Forget the previews of the picons (made with another style or standard picon)."""
		with suppress(OSError):
			rmtree(self.piconTempDir)
		with suppress(OSError):
			makedirs(self.piconTempDir, exist_ok=True)
		self.previewTransparent = {}

	def showBouquets(self):
		self.session.openWithCallback(self.bouquetsClosed, PiconManagerBouquetScreen)

	def bouquetsClosed(self, *args):
		config.plugins.piconmanager.skipped_bouquets.save()
		self.reloadChannels()
		logSettings(self.countchlist)

	def reloadChannels(self):
		"""The channels of the download bouquets again (bouquets or settings changed)."""
		self.chlist = buildChannellist()
		self.countchlist = len(self.chlist)
		self['piconcount'].setText(f"{_('Channels:')} {self.countchlist}")
		self['bouquets'].setText(bouquetState())

	# tidy up the picon folders: merge the folders of a kind into one (picondirs.py)

	def tidyFolders(self):
		if self.downloading or self.folderUpdateRuns():
			return
		records = readRecords()
		if not records:
			self.mergeStart()
			return
		choices = [(_("Merge the picon folders ..."), self.mergeStart, self.tidyHelp())]
		for record in records[:3]:
			when = stampText(record["stamp"])
			# the folder first: a long path does not hide what tells the merges apart; the whole entry with the
			# backup folders on the right (a long path is cut in the list)
			texts = {"time": when, "folder": record["target"]}
			backups = "\n".join(x[1] for x in record.get("sources", []))
			if record.get("move"):
				entries = (_("Undo: %(folder)s (move of %(time)s)"), _("Delete the old folder: %(folder)s (move of %(time)s)"))
			else:
				entries = (_("Undo: %(folder)s (merge of %(time)s)"), _("Delete the backup folders: %(folder)s (merge of %(time)s)"))
			for text, function in zip(entries, (self.askUndoMerge, self.askDeleteBackups)):
				choices.append((text % texts, lambda record=record, function=function: function(record), text % texts + ("\n\n" + backups if backups else "")))
		self.session.openWithCallback(lambda function=None: function and function(), PiconMoreScreen, choices, _("Tidy up the picon folders"))

	def tidyHelp(self):
		"""The explanation of "Tidy up the picon folders" of the More menu."""
		return _("Shows the picon folders of the receiver and merges several folders with picons of the channels (or for the front display) into one: the picons the chosen folder does not have are copied into it; for a picon with the same name but another picture you choose which one is kept. Then the other folders are renamed to <folder>.merged-<date and time>, so the image does not find them any more. Undo or delete these backup folders later in this menu. Folders for the front display (piconlcd) are never mixed with the others; a folder picon_lcd, which openATV does not look for, can be renamed to piconlcd.")

	def mergeStart(self):
		self.moving = False
		configured = {realpath(x) for x in imagePiconPaths() + displayPiconPaths()}
		# a picon_lcd folder the image settings name works: no rename
		self.mergeFolders = piconFolders(keep=[self.picondir])  # mergeKinds() uses them unless a folder is renamed
		renames = [x for x in misnamedRenames(self.mergeFolders) if realpath(x[0]) not in configured]
		self.askRename(renames, 0)

	def askRename(self, renames, index):
		if self.closed:
			return
		if index >= len(renames):
			self.mergeKinds()
			return
		old, new = renames[index]

		def answer(yes):
			if self.closed:
				return
			if yes:
				try:
					rename(old, new)
				except OSError as e:
					log(f"ERROR rename {old} -> {new}: {e}")
					self.session.openWithCallback(lambda *args: self.askRename(renames, index + 1), MessageBox,
						_("Error renaming:") + f"\n{old}\n{e}", MessageBox.TYPE_ERROR)
					return
				log(f"renamed {old} -> {new}")
				self.mergeFolders = None  # read the folders again
				moveData(old, new)
				resetRenderers(removed=[old], added=[new])
				if realpath(chosenPiconFolder() or "/nonexistent") == realpath(old) or chosenPiconFolder() == old:
					self.setPiconFolder(new)
			self.askRename(renames, index + 1)
		self.session.openWithCallback(answer, MessageBox, _("The folder %(old)s holds picons for the front display under a name the image does not look for (openATV looks for piconlcd).\n\nRename it to %(new)s?")
			% {"old": old, "new": new}, MessageBox.TYPE_YESNO)

	def mergeKinds(self):
		folders = getattr(self, "mergeFolders", None) or piconFolders(keep=[self.picondir])
		self.mergeFolders = None
		groups = [(kind, [x for x in folders if x.kind == kind and x.count]) for kind in (KIND_PICON, KIND_DISPLAY)]
		self.mergeQueue = [(kind, items) for kind, items in groups if len(items) > 1]
		if not self.mergeQueue:
			lines = [f"{x.path} ({x.count})" for x in folders if x.count]
			self.session.open(MessageBox, _("Every kind of picon folder is there once: nothing to merge.") + ("\n\n" + "\n".join(lines) if lines else ""),
				MessageBox.TYPE_INFO)
			return
		self.mergeNext()

	def mergeNext(self, *args):
		if self.closed or not getattr(self, "mergeQueue", None):
			self.mergeQueue = []
			return
		kind, folders = self.mergeQueue.pop(0)
		preferred = self.picondir if kind == KIND_PICON else (displayPiconPaths() or [""])[0]
		index = next((i for i, x in enumerate(folders) if preferred and realpath(x.path) == realpath(preferred)), 0)
		choices = [(f"{x.path}  ({_('%(count)d picons, %(drive)s') % {'count': x.count, 'drive': driveLabel(x.path)}})", x) for x in folders]
		choices.append((_("Leave these folders as they are"), None))
		title = _("Merge the folders with the picons of the channels into:") if kind == KIND_PICON else _("Merge the folders with the front display picons into:")
		# the first line is the window title (openATV), the question below it
		self.session.openWithCallback(lambda choice: self.mergeTarget(kind, folders, choice), ChoiceBox, title=_("Tidy up the picon folders") + "\n" + title,
			list=choices, selection=index)

	def mergeTarget(self, kind, folders, choice):
		if self.closed:
			return
		if not choice:  # cancelled: no other kind either
			self.mergeQueue = []
			return
		if choice[1] is None:  # these folders stay
			self.mergeNext()
			return
		target = choice[1].path
		sources = [x.path for x in folders if realpath(x.path) != realpath(target)]
		self.keyLocked = True
		self["piconslidername"].setText(_("Comparing the picon folders..."))
		d = threads.deferToThread(planMerge, target, sources, lambda: self.closed)
		d.addCallbacks(lambda plan: self.mergePlanned(kind, plan, folders), self.mergeFailed)

	def mergeFailed(self, failure):
		log(f"ERROR merge: {failure.getTraceback()}")
		if not self.closed:
			self.keyLocked = False
			self["piconslidername"].setText("")
			self.session.openWithCallback(self.mergeNext, MessageBox, _("Error: %s") % failure.getErrorMessage(), MessageBox.TYPE_ERROR)

	def mergePlanned(self, kind, plan, folders):
		if self.closed or plan is None:
			return
		self.keyLocked = False
		self["piconslidername"].setText("")
		counts = {realpath(x.path): x.count for x in folders}
		lines = [_("Merge into %s:") % plan.target]
		lines += [f"  {x} ({counts.get(realpath(x), 0)})" for x in plan.sources]
		lines += ["", _("New in the target folder: %d") % (len(plan.copies) + len(plan.links)),
			_("Same picon in both folders: %d") % plan.same,
			_("Other picon with the same name: %d") % len(plan.conflicts), "",
			_("Then the other folders are renamed to <folder>.merged-<date and time>: the image does not find them any more, nothing is lost. Undo or delete them in this menu.")]
		log(f"merge plan {plan.target} <- {', '.join(plan.sources)}: {len(plan.copies)} new, {len(plan.links)} links, {plan.same} same, {len(plan.conflicts)} different")
		self.session.openWithCallback(lambda yes: self.mergeConfirmed(kind, plan) if yes else self.mergeNext(), MessageBox, "\n".join(lines), MessageBox.TYPE_YESNO)

	def mergeConfirmed(self, kind, plan):
		if self.closed:
			return
		if not plan.conflicts:
			self.mergeChecks(kind, plan, RULE_TARGET)
			return
		choices = [(_("Keep the picon of the target folder"), RULE_TARGET), (_("Keep the newer picon"), RULE_NEWER), (_("Choose each one ..."), "each")]

		def chosen(choice):
			if self.closed or not choice:
				self.mergeNext()
			elif choice[1] == "each":
				self.session.openWithCallback(lambda rule: self.mergeChecks(kind, plan, rule) if rule else self.mergeNext(), PiconPairScreen, plan)
			else:
				self.mergeChecks(kind, plan, choice[1])
		title = "\n".join((_("Tidy up the picon folders"), _("Other picon with the same name: %d") % len(plan.conflicts), _("Which one is kept?")))
		self.session.openWithCallback(chosen, ChoiceBox, title=title, list=choices)

	def mergeChecks(self, kind, plan, rule, flashOk=False):
		"""Enough space on the drive of the target folder, the flash limits of the image; then the merge."""
		if self.closed:
			return
		newBytes = plan.newBytes(rule)
		free = freeBytes(plan.target)
		if free is not None and free < newBytes + 1024 ** 2:
			self.session.openWithCallback(self.mergeNext, MessageBox, _("Not enough free space in %(folder)s: %(needed)s needed, %(free)s free.")
				% {"folder": plan.target, "needed": formatBytes(newBytes), "free": formatBytes(free)}, MessageBox.TYPE_ERROR)
			return
		if not flashOk and onFlash(plan.target):  # the count and the bytes of the target only for the flash (a stat per picon)
			files = piconCount(plan.target)[0] + len(plan.copies) + len(plan.links) + sum(1 for x in plan.conflicts if not x.inTarget)
			question = flashWarning(plan.target, files, folderBytes(plan.target) + newBytes, newBytes)
			if question:
				self.session.openWithCallback(lambda save: self.mergeChecks(kind, plan, rule, True) if save else self.mergeNext(), MessageBox,
					question, MessageBox.TYPE_YESNO, default=False)
				return
		self.runMergeJob(kind, plan, rule)

	def runMergeJob(self, kind, plan, rule):
		stamp = newStamp()
		hasSet = bool(readMarker(plan.target))
		move = getattr(self, "moving", False)
		log(f"----- {'move' if move else 'merge'} {plan.target} <- {', '.join(plan.sources)} (duplicates: {rule})")

		def onRename(old, new):
			# a move: the data of the folder (set, manifest, own picons) goes to the new folder, back with the undo
			if not move:
				moveData(old, new)
			elif realpath(new) == realpath(plan.sources[0]):
				moveData(plan.target, new)
			else:
				moveData(old, plan.target)

		def job(progress, cancelled):
			record = runMerge(plan, rule, stamp, cancelled, lambda done, total: progress(done, None, total), onRename, {"kind": kind, "move": move})
			if record and hasSet:
				# picons of the other folders: own picons of the target, the update of its set keeps them
				protected = loadProtected(plan.target)  # once, not per picon
				own = [x for x in record["copied"] + record["links"] + record["replaced"] if x not in protected]
				if own and saveProtected(plan.target, protected | set(own)):
					record["own"] = own
					writeRecord(record)
			return {"names": [], "record": record}
		total = len(plan.copies) + len(plan.links) + len(plan.conflicts)
		self.runFolderJob(_("Tidy up the picon folders"), total, job, None, then=lambda result: self.merged(plan, result["record"]), tag="merge", label=plan.target)

	def merged(self, plan, record):
		if record is None:  # cancelled: everything as before
			log("merge cancelled, everything put back")
			if not self.closed:
				self.session.openWithCallback(self.mergeNext, MessageBox, _("Cancelled: the picon folders are as before."), MessageBox.TYPE_INFO, timeout=10)
			return
		sources = [x[0] for x in record["sources"]]
		log(f"merge done: {len(record['copied'])} copied, {len(record['links'])} links, {len(record['replaced'])} replaced, renamed: "
			+ ", ".join(f"{x[0]} -> {x[1]}" for x in record["sources"]))
		sourceReals = {realpath(x) for x in sources} | set(sources)
		# the renderers get the target only for a source they searched, the undo gives back only what they had
		searched = {realpath(x) for x in rendererSearchPaths()}
		record["renderer"] = {"sources": [x for x in sources if realpath(x) in searched], "target": realpath(plan.target) in searched}
		writeRecord(record)
		resetRenderers(removed=sources, added=[plan.target] if record["renderer"]["sources"] else [])
		if chosenPiconFolder() in sourceReals or realpath(chosenPiconFolder() or "/nonexistent") in sourceReals:
			record["config"].append(["savetopath", chosenPiconFolder()])
			writeRecord(record)
			self.setPiconFolder(plan.target)
		elif realpath(self.picondir) in sourceReals or self.picondir in sourceReals:
			self.setPiconFolder("")  # the folder of the image (the target now)
		if self.closed:
			return
		self.getFreeSpace()
		self.refreshList()
		self.askImagePaths(plan, record, self.imagePathsToChange(sourceReals), 0)

	def imagePathsToChange(self, sourceReals):
		"""The picon paths of openATV's multi-path settings that name a merged folder: index of set0..set3."""
		result = []
		with suppress(Exception):
			for index in range(4):
				path = getattr(config.picon, f"set{index}").path.value.rstrip("/")
				if path and (path in sourceReals or realpath(path) in sourceReals):
					result.append(index)
		return result

	def askImagePaths(self, plan, record, indexes, position):
		if self.closed:
			return
		if position >= len(indexes):
			self.mergeDone(plan, record)
			return
		element = getattr(config.picon, f"set{indexes[position]}").path

		def answer(yes):
			if yes and not self.closed:
				record["config"].append([f"picon.set{indexes[position]}.path", element.value])
				writeRecord(record)
				element.value = join(plan.target, "")
				element.save()
				configfile.save()
				log(f"picon path {indexes[position] + 1} of the image: {plan.target}")
				resetRenderers()
			self.askImagePaths(plan, record, indexes, position + 1)
		self.session.openWithCallback(answer, MessageBox, _("Picon path %(index)d of the image settings is %(old)s (merged, renamed).\nChange it to %(new)s?")
			% {"index": indexes[position] + 1, "old": element.value, "new": plan.target}, MessageBox.TYPE_YESNO)

	def mergeDone(self, plan, record):
		if record.get("move"):
			self.moving = False
			log(f"moved {record['sources'][0][0]} -> {plan.target}")
			text = _("The picons are in %(target)s now. Delete the old folder %(folder)s now (frees %(size)s)? The move can not be undone then; "
				"otherwise later: More > Tidy up the picon folders.") % {"target": plan.target, "folder": record["sources"][0][1], "size": formatBytes(backupBytes(record))}
			self.askDeleteBackups(record, text)
			return
		lines = [_("Merged into %s:") % plan.target, _("Picons copied: %d") % (len(record["copied"]) + len(record["links"]))]
		if record["replaced"]:
			lines.append(_("Picons replaced: %d") % len(record["replaced"]))
		lines += ["", _("Renamed (backup):")] + [f"  {x[1]}" for x in record["sources"]]
		lines += ["", _("Undo or delete the backup folders: More > Tidy up the picon folders.")]
		self.session.openWithCallback(self.mergeNext, MessageBox, "\n".join(lines), MessageBox.TYPE_INFO)

	def askUndoMerge(self, record):
		if record.get("move"):
			text = _("Undo the move of %(time)s?\nThe picons go back to %(folder)s, %(target)s is removed.") \
				% {"time": stampText(record["stamp"]), "folder": record["sources"][0][0], "target": record["target"]}
			self.session.openWithCallback(lambda yes: yes and self.undoMergeNow(record), MessageBox, text, MessageBox.TYPE_YESNO, default=False)
			return
		text = _("Undo the merge of %(time)s?\nThe renamed folders get their names back, the picons the merge copied into %(folder)s are removed.") \
			% {"time": stampText(record["stamp"]), "folder": record["target"]}
		self.session.openWithCallback(lambda yes: yes and self.undoMergeNow(record), MessageBox, text, MessageBox.TYPE_YESNO, default=False)

	def undoMergeNow(self, record):
		if self.downloading or self.closed:
			return

		def job(progress, cancelled):
			own = record.get("own") or []
			if record.get("move"):
				moveData(record["target"], record["sources"][0][0])  # the data of the moved folder goes back with it
			problems = undoMerge(record, moveData)
			if record.get("move") and not problems:
				with suppress(OSError):
					if not listdir(record["target"]):
						rmdir(record["target"])  # the folder the move made
						removeEmptyParent(record["target"])
			if own:
				saveProtected(record["target"], loadProtected(record["target"]) - set(own))
			return {"names": [], "problems": problems}

		def done(result):
			problems = result["problems"]
			log(f"merge {record['stamp']} undone" + (f", problems: {problems}" if problems else ""))
			sources = [x[0] for x in record.get("sources", [])]
			for key, value in record.get("config", []):
				with suppress(Exception):
					if key == "savetopath":
						self.setPiconFolder(value)
					elif key.startswith("picon.set"):
						element = getattr(config.picon, key.split(".")[1]).path
						element.value = value
						element.save()
						configfile.save()
			renderer = record.get("renderer") or {"sources": sources, "target": True}  # a record of an older version: as before
			resetRenderers(removed=[] if renderer.get("target") else [record["target"]], added=renderer.get("sources") or [])
			if self.closed:
				return
			self.getFreeSpace()
			self.refreshList()
			if problems:
				self.session.open(MessageBox, _("Not everything could be put back:") + "\n" + "\n".join(problems), MessageBox.TYPE_ERROR)
			else:
				self.session.open(MessageBox, _("The move is undone.") if record.get("move") else _("The merge is undone."), MessageBox.TYPE_INFO, timeout=10)
		self.runFolderJob(_("Tidy up the picon folders"), 0, job, None, then=done, tag="merge undo", label=record["target"])

	def moveStart(self):
		"""More: move a picon folder (e.g. out of the full flash) to another drive - a merge into a new, empty folder
		(the same undo and backup as the tidy-up)."""
		if self.downloading or self.folderUpdateRuns():
			return
		self.moving = False
		self.mergeQueue = []
		folders = [x for x in piconFolders(keep=[self.picondir]) if x.count]
		if not folders:
			self.session.open(MessageBox, _("There is no picon folder with picons."), MessageBox.TYPE_INFO)
			return
		if len(folders) == 1:
			self.moveFolder(folders[0])
			return
		index = next((i for i, x in enumerate(folders) if realpath(x.path) == realpath(self.picondir)), 0)
		choices = [(f"{x.path}  ({x.count}, {driveLabel(x.path)})", x) for x in folders]  # as in the list of YELLOW
		self.session.openWithCallback(lambda choice: choice and self.moveFolder(choice[1]), ChoiceBox,
			title=_("Move the picon folder") + "\n" + _("Which picon folder?"), list=choices, selection=index)

	def moveFolder(self, folder):
		if self.closed:
			return
		targets = moveTargets(folder.path, folder.kind)
		if not targets:
			self.session.open(MessageBox, _("There is no other drive for %s (a picon folder on a drive that already has picons: merge them with More > Tidy up the picon folders).")
				% folder.path, MessageBox.TYPE_INFO)
			return
		choices = []
		for path in targets:
			free = freeBytes(path)
			choices.append((f"{path}  ({driveLabel(path)}" + (", " + _("free: %s") % formatBytes(free) if free is not None else "") + ")", path))
		title = _("Move %(folder)s (%(size)s) to:") % {"folder": folder.path, "size": formatBytes(folderBytes(folder.path))}
		self.session.openWithCallback(lambda choice: choice and self.moveTarget(folder, choice[1]), ChoiceBox,
			title=_("Move the picon folder") + "\n" + title, list=choices)

	def moveTarget(self, folder, target):
		if self.closed:
			return
		self.keyLocked = True
		self["piconslidername"].setText(_("Comparing the picon folders..."))
		d = threads.deferToThread(planMerge, target, [folder.path], lambda: self.closed)
		d.addCallbacks(lambda plan: self.movePlanned(folder, plan), self.mergeFailed)

	def movePlanned(self, folder, plan):
		if self.closed or plan is None:
			return
		self.keyLocked = False
		self["piconslidername"].setText("")
		log(f"move plan {folder.path} -> {plan.target}: {len(plan.copies)} files, {len(plan.links)} links")
		text = _("Move %(count)d picons from %(folder)s to %(target)s?\n\nThe old folder is renamed to <folder>.merged-<date and time> then: "
			"deleting it frees the space, or undo the move in More > Tidy up the picon folders.") % {"count": folder.count, "folder": folder.path, "target": plan.target}

		def answer(yes):
			if yes and not self.closed and not self.downloading:
				self.moving = True
				self.mergeChecks(folder.kind, plan, RULE_TARGET)
		self.session.openWithCallback(answer, MessageBox, text, MessageBox.TYPE_YESNO)

	def askDeleteBackups(self, record, text=None):
		folders = [x[1] for x in record.get("sources", [])] + ([record["targetBackup"]] if record.get("targetBackup") else [])
		if text is None and record.get("move"):
			text = _("Delete the old folder of the move of %(time)s (%(size)s)? The move can not be undone then.") \
				% {"time": stampText(record["stamp"]), "size": formatBytes(backupBytes(record))} + "\n\n" + "\n".join(folders)
		if text is None:
			text = _("Delete the backup folders of the merge of %(time)s (%(size)s)? The merge can not be undone then.") \
				% {"time": stampText(record["stamp"]), "size": formatBytes(backupBytes(record))} + "\n\n" + "\n".join(folders)

		def done(result):
			problems = result["problems"]
			log(f"backups of merge {record['stamp']} deleted" + (f", problems: {problems}" if problems else ""))
			if self.closed:
				return
			self.getFreeSpace()
			if problems:
				self.session.open(MessageBox, _("Could not delete:") + "\n" + "\n".join(problems), MessageBox.TYPE_ERROR)
			else:
				self.session.open(MessageBox, _("The backup folders are deleted."), MessageBox.TYPE_INFO, timeout=10)

		def answer(yes):
			if yes and not self.closed and not self.downloading:
				self.runFolderJob(_("Tidy up the picon folders"), 0, lambda progress, cancelled: {"names": [], "problems": deleteBackups(record)}, None,
					then=done, tag="delete merge backups", label=record["target"])
		self.session.openWithCallback(answer, MessageBox, text, MessageBox.TYPE_YESNO, default=False)

	def checkPiconsNow(self):
		"""More: why the image shows no picon for channels of the bouquets (the picon renderer's view), with the
		repairs for what can be repaired."""
		if self.downloading or self.folderUpdateRuns():
			return
		channels = overviewChannels()
		folders = [x.path for x in piconFolders() if x.kind == KIND_PICON]
		log(f"----- picon check: {len(channels)} channels, picon folders: {', '.join(folders)}")

		def job(progress, cancelled):
			result = diagnoseChannels(channels, folders, lambda done: progress(done, None, len(channels)), cancelled)
			result["names"] = []
			result["counts"] = Counter(x[3] for x in result["results"])
			result["report"] = self.writeCheckReport(result, result["counts"])  # here, not in the GUI: 9000 lines
			result["badNames"] = self.badNamePlan(result, [x for x in result["results"] if x[3] == BAD_NAME])  # listdir of the folders
			return result
		self.runFolderJob(_("Check the picons"), len(channels), job, None, then=self.piconsChecked, tag="picon check", label=_("Channels of the bouquets"))

	def piconsChecked(self, result):
		if self.closed:
			return
		results = result["results"]
		counts = result["counts"]
		locked = result["locked"]
		report = result["report"]
		log(f"picon check: {dict(counts)} in {result['seconds']:.1f} s (cpu of the thread {result['cpu']:.1f} s, by name {result['byName']}), "
			f"image folder {locked or '-'}, searched {result['searched']}, report {report}")
		lines = [_("The image shows the picons of %(shown)d of %(total)d channels.") % {"shown": counts[DIAG_OK], "total": len(results)},
			(_("It shows the picons from %s.") % locked) if locked else _("It finds no picon folder.")]
		lines += [f"{reasonLabel(x)}: {counts[x]}" for x in (BROKEN_FILE, BROKEN_LINK, OTHER_FOLDER, NOT_SEARCHED, BAD_NAME, OTHER_FORMAT, MOVED, DIAG_REMOVED, NO_NAME, DIAG_MISSING) if counts[x]]
		if report:
			lines += ["", _("The list of all channels: %s") % report]
		byReason = {}
		for row in results:
			byReason.setdefault(row[3], []).append(row)
		choices = []
		badNames = result["badNames"]

		def files(rows):  # several channels can share a file (IPTV and DVB, several bouquets)
			return len({(x[4], x[5]) for x in rows})
		if badNames:
			choices.append((_("Repair the file names (%d)") % sum(len(x[1]) for x in badNames), lambda: self.askRepairNames(badNames)))
		if byReason.get(MOVED):
			choices.append((_("Copy the picons of moved channels to their new name (%d)") % len(byReason[MOVED]), lambda: self.copyMovedPicons(byReason[MOVED], locked)))
		if byReason.get(BROKEN_LINK):
			choices.append((_("Delete the links to files that are gone (%d)") % files(byReason[BROKEN_LINK]), lambda: self.deleteBrokenLinks(byReason[BROKEN_LINK])))
		if byReason.get(DIAG_REMOVED):
			choices.append((_("Put back the picons from \"removed\" (%d)") % files(byReason[DIAG_REMOVED]), lambda: self.putBackRemoved(byReason[DIAG_REMOVED])))
		if byReason.get(OTHER_FOLDER) or byReason.get(NOT_SEARCHED):
			choices.append((_("Tidy up the picon folders"), self.tidyFolders))
		if byReason.get(OTHER_FORMAT):
			choices.append((_("Rename the picons into another name format ..."), self.askConvert))
		if byReason.get(DIAG_MISSING) or byReason.get(BROKEN_FILE):
			folder = locked or self.piconfolder
			choices.append((_("Show the channels without picon in the bouquet picon editor"),
				lambda: self.session.openWithCallback(self.afterRemoval, PiconOverviewScreen, folder, "missing")))
		choices.append((_("Close"), None))
		# a MessageBox with the choices: it grows with its text (the text field of a ChoiceBox clipped the lines)
		self.session.openWithCallback(lambda function: callable(function) and function(), MessageBox, "\n".join(lines), MessageBox.TYPE_YESNO,
			list=choices, default=0, typeIcon=MessageBox.TYPE_INFO, windowTitle=_("Check the picons"))

	def writeCheckReport(self, result, counts):
		"""The result of the picon check, channel by channel, into a text file (next to the log file, else /tmp)."""
		path = join(reportFolder(), CHECK_FILE)
		lines = [f"PiconManager {__version__} - {strftime('%Y-%m-%d %H:%M')}", f"searched: {', '.join(result['searched']) or '-'}",
			f"shown from: {result['locked'] or '-'}", f"not searched: {', '.join(result['others']) or '-'}", ""]
		lines += [f"{reasonLabel(x)}: {y}" for x, y in counts.most_common()] + [""]
		labels = {x: reasonLabel(x) for x in counts}
		for serviceref, name, bouquet, reason, folder_, fileName in sorted(result["results"], key=lambda x: (x[3] == DIAG_OK, x[3], x[2])):
			lines.append(" | ".join((bouquet, name or "?", ":".join(str(serviceref).split(":")[:10]), labels[reason], join(folder_, fileName) if folder_ else "")))
		try:
			with open(path, "w", encoding="utf-8") as f:
				f.write("\n".join(lines) + "\n")
			return path
		except OSError as e:
			log(f"picon check: report not written: {e}")
			return ""

	def badNamePlan(self, result, badRows):
		"""[(folder, renames, conflicts)] of the picon files the image can never find under their names: in the folder
		the image shows and in the folders of the channels found with such a name; VTi names of channels stay."""
		folders = [result["locked"]] if result["locked"] else list(result["searched"])
		folders += [x[4] for x in badRows if x[4] not in folders]
		plan = []
		for folder in folders:
			renames, conflicts = scanBadNames(folder, result["vti"])
			if renames:
				plan.append((folder, renames, conflicts))
		return plan

	def askRepairNames(self, plan):
		renames = [(folder, old, new) for folder, items, _conflicts in plan for old, new in items]
		conflicts = sum(len(x[2]) for x in plan)
		lines = [_("Rename %d picon files the image can not find under their names?") % len(renames), ""]
		lines += [f"{old}  ->  {new}" for _folder, old, new in renames[:8]] + (["..."] if len(renames) > 8 else [])
		if conflicts:
			lines += ["", _("%d files keep their name: another file has the new name already.") % conflicts]

		def job(progress, cancelled):
			done, problems = [], []
			for folder, items, _conflicts in plan:
				protected = loadProtected(folder)
				before = set(protected)
				renamed, failed = applyRenames(folder, items, protected)
				if protected != before:
					saveProtected(folder, protected)
				done += [(folder, old, new) for old, new in renamed]
				problems += failed
				log(f"picon check: renamed in {folder}: " + ", ".join(f"{old} -> {new}" for old, new in renamed))
			return {"names": [], "done": done, "problems": problems}

		def finished(result):
			if self.closed:
				return
			self.getFreeSpace()
			text = _("Picon files renamed: %d") % len(result["done"])
			if result["problems"]:
				text += "\n" + _("Could not rename:") + "\n" + "\n".join(result["problems"][:10])
			self.session.open(MessageBox, text, MessageBox.TYPE_INFO)
		self.session.openWithCallback(lambda yes: yes and not self.closed and self.runFolderJob(_("Check the picons"), 0, job, None, then=finished, tag="repair names"),
			MessageBox, "\n".join(lines), MessageBox.TYPE_YESNO)

	def copyMovedPicons(self, rows, locked):
		"""The picon of a channel under its old service reference: a copy under the name the image looks for first."""
		def job(progress, cancelled):
			copied = 0
			for serviceref, name, _bouquet, _reason, folder, fileName in rows:
				names = rendererNames(serviceref, name)
				target = join(locked or folder, names[0]) if names else ""
				if target and not lexists(target):
					try:
						copy2(join(folder, fileName), target)
						copied += 1
						log(f"picon check: {join(folder, fileName)} -> {target}")
					except OSError as e:
						log(f"picon check: {target} not copied: {e}")
			return {"names": [], "count": copied}
		self.checkRepair(job, "copy moved picons", _("Picons copied: %d"))

	def deleteBrokenLinks(self, rows):
		def job(progress, cancelled):
			deleted = 0
			for path in sorted({join(x[4], x[5]) for x in rows}):
				if islink(path) and not exists(path):
					with suppress(OSError):
						remove(path)
						deleted += 1
			log(f"picon check: {deleted} broken links deleted")
			return {"names": [], "count": deleted}
		self.checkRepair(job, "delete broken links", _("Links deleted: %d"))

	def putBackRemoved(self, rows):
		def job(progress, cancelled):
			moved = 0
			for folder, fileName in sorted({(x[4], x[5]) for x in rows}):
				target = join(dirname(folder.rstrip("/")), fileName)
				if not lexists(target):
					with suppress(OSError):
						rename(join(folder, fileName), target)
						moved += 1
			log(f"picon check: {moved} picons put back from removed")
			return {"names": [], "count": moved}
		self.checkRepair(job, "put back removed", _("Picons put back: %d"))

	def checkRepair(self, job, tag, message):
		"""A repair of the picon check in a thread (file work of many channels), then message % count."""
		def finished(result):
			if self.closed:
				return
			self.getFreeSpace()
			self.refreshList()
			self.session.open(MessageBox, message % result["count"], MessageBox.TYPE_INFO)
		if not self.downloading and not self.folderUpdateRuns():
			self.runFolderJob(_("Check the picons"), 0, job, None, then=finished, tag=tag)

	def updateFoldersNow(self):
		folders = updateFolders()
		if not folders:
			self.session.open(MessageBox, _("No picon folder holds a set downloaded with this version of the plugin."), MessageBox.TYPE_INFO)
			return
		d = PiconFolderUpdate().start()
		if d is None:
			self.session.open(MessageBox, _("A download runs already."), MessageBox.TYPE_INFO, timeout=5)
			return
		self['piconslidername'].setText(_("Updating the picon folders..."))

		def done(results):
			if self.closed:
				return
			text = "\n\n".join(f"{folder}\n{result}" for folder, result in results) if isinstance(results, list) else _("error")
			self['piconslidername'].setText("")
			self.getFreeSpace()
			self.refreshList()
			self.session.open(MessageBox, _("Picon folders updated") + "\n\n" + text, MessageBox.TYPE_INFO, timeout=15)
		d.addBoth(done)

	def folderUpdateRuns(self):
		"""True (and a message) while the picon folders are updated in the background: no picon changes meanwhile."""
		if PiconFolderUpdate.running:
			self.session.open(MessageBox, _("The picon folders are being updated in the background. Please try again later."), MessageBox.TYPE_INFO, timeout=5)
			return True
		return False

	def showPiconRemover(self):
		if self.downloading or self.folderUpdateRuns():
			return
		self.session.openWithCallback(
			self.afterRemoval,
			PicRemoverScreen,
			self.piconfolder
		)

	def afterRemoval(self, result=None):
		self.getFreeSpace()

	def showOverview(self):
		if self.folderReady():
			self.session.openWithCallback(self.afterRemoval, PiconOverviewScreen, self.piconfolder)

	def settings(self):
		if self.piconlist and self.group_list and not self.keyLocked:
			self.session.openWithCallback(self.settingsClosed, pm_conf)

	def settingsClosed(self, *args):
		"""Rebuild the channel list (the IPTV setting may have changed), then filter the picon list."""
		self.reloadChannels()
		if args and args[4]:  # saved
			logSettings(self.countchlist)
		self.makeList(*args)
		self.showPic()

	def set_picon(self):
		if self.keyLocked:
			return
		if config.plugins.piconmanager.spicon.value == "":
			self.session.openWithCallback(self.got_picon, SimpleChannelSelection, _("Select service for preferred picon"))
		else:
			self.got_picon()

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
			config.plugins.piconmanager.spicon.value = f"{piconRefName(service2)}.png|{service_name}"
		else:
			config.plugins.piconmanager.spicon.value = ""

		config.plugins.piconmanager.spicon.save()
		self["spicon"].setText(service_name)
		self.clearPreviews()  # the cached previews show the old standard picon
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

	def change_filter_mode(self, direction: int, filter_type: int):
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
		if not self.drivePresent():  # /media/usb without a stick: not the space of /media (a small tmpfs)
			self['piconspace'].setText(_("Drive not mounted"))
			return
		path = existingFolder(self.picondir)  # not created yet: the space of the drive it will be created on
		if not access(path, W_OK):
			self['piconspace'].setText(_("No Write Permissions!"))
			return
		try:
			fs = statvfs(path)
			self['piconspace'].setText(_("Free space:") + " " + formatBytes(fs.f_frsize * fs.f_bavail))
		except OSError as e:
			self['piconspace'].setText(_("Free space: error - {error}").format(error=e))

	def showPic(self, namesFailed=False):
		self["picon"].hide()

		current_item = self['list'].getCurrent()
		if not self.piconlist or not current_item or len(current_item[0]) < 6:
			self["previewinfo"].setText("")
			return
		self["previewinfo"].setText(_("Please wait..."))

		sampleUrl = current_item[0][2]
		previewUrl = sampleUrl
		parts = config.plugins.piconmanager.spicon.value.split('|')
		mode = piconSetMode(current_item[0])
		names = logoNames(current_item[0][1]) if mode == MODE_LOGO else None
		if parts[0] and names is not None and not namesFailed and (names.dirUrl != current_item[0][1] or names.loadedAt is None):
			# the logo of the standard picon channel needs the name lists of the logo source (once a session)
			def loaded(result):
				if isinstance(result, Failure):
					log(f"ERROR logo names of {current_item[0][1]}: {result.getErrorMessage()}")
				current = None if self.closed else self['list'].getCurrent()
				if current and len(current[0]) > 4 and current[0][4] == current_item[0][4]:
					self.showPic(namesFailed=isinstance(result, Failure))  # without the names: the sample picon
			threads.deferToThread(names.load, current_item[0][1], fetchRevalidated).addBoth(loaded)
			return
		if parts[0]:  # standard picon set: show it instead of the sample picon of the set
			if names is not None:  # MODE_LOGO
				logo = names.byRef(parts[0][:-4]) or names.byName(piconSnpNames(parts[1]) if len(parts) > 1 else [])
				name = f"{logo}.png" if logo else ""
			elif mode == MODE_NAME and len(parts) > 1:
				name = VTiName(parts[1])
			elif mode == MODE_SNP and len(parts) > 1:
				legacyNames = piconLegacyNames(parts[1])
				name = f"{legacyNames[0]}.png" if legacyNames else ""
			else:
				name = parts[0]
			if name:
				previewUrl = f"{current_item[0][1]}/{quote(name)}"

		self.downloadPiconPath = join(self.piconTempDir, f"{current_item[0][4]}.png")
		self.previewUrls = (previewUrl, sampleUrl, current_item[0][8][0] if len(current_item[0]) > 8 else "")
		if exists(self.downloadPiconPath):
			self.showPiconFile(self.downloadPiconPath)
			self.showStyleStatus()
		else:
			self.downloadPreview(previewUrl, self.downloadPiconPath, sampleUrl if previewUrl != sampleUrl else None)

	def downloadPreview(self, url, path, fallbackUrl=None):
		"""Download and show a preview picon, fallbackUrl (the sample picon) when the set does not have url."""
		def done(result):
			# the selection may have changed while downloading
			if self.closed or path != self.downloadPiconPath:
				return
			ok, transparent = result
			if ok:
				self.previewTransparent[path] = transparent
				self.showPiconFile(path)
				self.showStyleStatus()
			elif fallbackUrl:
				self.downloadPreview(fallbackUrl, path)
			else:
				self.dataError(url)

		threads.deferToThread(previewJob, url, path, currentStyle()).addCallback(done)

	def showStyleStatus(self):
		"""The picon style below the progress bar (not while downloading): whether the selected set gets it."""
		if self.downloading:
			return
		style = currentStyle()
		suffix = ""
		if config.plugins.piconmanager.text_picons.value == "all":  # the download makes text picons, the set does not matter
			suffix = " - " + _("Text picons")
		elif self.previewTransparent.get(self.downloadPiconPath) is False and logoOnlyParts(style):
			# a picon with a background of its own gets the shape, frame, size, fewer colours and (mirrorall) the mirror
			partly = shaped(style) or (style.mirror and style.mirrorall) or style.size in SIZES or style.reduce
			suffix = " - " + (_("partly for this set (background of its own)") if partly else _("not for this set (background of its own)"))
		# one line of about 78 characters: the parts of a long style are cut ("+ ..."), the note on the set stays
		parts = styleSummary(style).split(" + ")
		head = _("Picon style:") + " "
		while len(head + " + ".join(parts) + suffix) > 76:
			if parts[-1] != "..." and len(parts) > 1:
				parts = parts[:-1] + ["..."]
			elif parts[-1] == "..." and len(parts) > 2:
				parts = parts[:-2] + ["..."]
			else:
				break
		text = head + " + ".join(parts) + suffix
		hint = "   (" + _("blue button") + ")"
		self["piconslidername"].setText(text + hint if len(text + hint) <= 78 else text)

	def getPiconList(self):
		print("[PiconManager] Started fetching picon list...")
		self.keyLocked = True

		self['piconcount'].setText(f"{_('Channels:')} {self.countchlist}")

		self['selected'].setText(formatGroup(config.plugins.piconmanager.selected.value))

		spicon_value = config.plugins.piconmanager.spicon.value
		if spicon_value:
			parts = spicon_value.split('|')
			display_text = parts[1] if len(parts) > 1 else parts[0]
		else:
			display_text = ""
		self['spicon'].setText(display_text)

		url = f"{self.server_url}{picon_info_file}"
		print(f"[PiconManager] Server: {self.server_url}")
		log(f"picon list: {url}")
		self.listStart = monotonic()

		loading_entry = ListEntry((_("Loading, please wait..."),))
		self.channelMenuList.setList([loading_entry])

		d = threads.deferToThread(fetchPiconList, url)
		d.addCallback(self.parsePiconList)
		d.addErrback(self.dataError2)

	def parsePiconList(self, result):
		if self.closed:
			return
		data, pbSets, puDate, opDate = result
		print("[PiconManager] Parsing picon list...")

		self.size_list = ["All"]
		self.bit_list = ["All"]
		self.creator_list = ["All"]
		self.piconlist = []
		self.group_list = ["All"]

		data = ensure_str(data).replace("\x86", "").replace("\x87", "")
		picon_data = [line for line in data.splitlines() if line and not line.startswith('<meta')]

		for picon_info in picon_data:
			info_list = picon_info.split(';')
			if len(info_list) < 9:
				continue

			# Extract picon info: folder;sample picon;date;name;group;creator;color depth;size;uploader
			dirUrl = self.server_url + quote(info_list[0].strip().strip("/"), safe="/")
			picUrl = f"{dirUrl}/{quote(info_list[1].strip())}"
			listUrl = f"{dirUrl}/{picon_list_file}"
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

			setName = f"{p_pos} | {p_creator} - {info_list[3]}"
			setData = f"{p_size} | {p_bit} | {info_list[2]} | {info_list[8]}"
			# entry: (text, folder URL, sample picon URL, filter values, id, picon list URL, date, mode,
			# (list columns: name, size / bit / date / uploader))
			self.piconlist.append((
				f"{setName} | {setData}", dirUrl, picUrl,
				(p_creator, p_size, p_bit, p_pos),
				str(uuid4()), listUrl, p_date, detectSetMode(p_pos, p_creator, info_list[0]),
				(setName, setData)
			))

		# the sets of the PiconBrowser (built daily from picons/picons), a group of their own
		# and the logos of the PiconsUpdater and of OwnerPlugins (transparent, for the picon style)
		logoSets = [(PB_GROUP, PB_CREATOR, name, dirUrl, f"{dirUrl}/{PB_SAMPLE}", size, setDate, "github.io") for name, dirUrl, size, setDate in pbSets]
		logoSets.append((PU_GROUP, PU_CREATOR, "220 transparent", PU_URL, f"{PU_URL}/{PU_SAMPLE}", "220x132", puDate, "github.com"))
		logoSets.append((OP_GROUP, OP_CREATOR, "SNP transparent", OP_URL, f"{OP_URL}/{OP_SAMPLE}", "220x132", opDate, "github.com"))
		for group, creator, name, dirUrl, sampleUrl, p_size, p_date, host in logoSets:
			p_bit = "32 bit"
			for item, target_list in ((p_size, self.size_list), (p_bit, self.bit_list), (creator, self.creator_list), (group, self.group_list)):
				if item not in target_list:
					target_list.append(item)
			setName = f"{group} | {creator} - {name}"
			setData = f"{p_size} | {p_bit} | {p_date.strftime('%d.%m.%Y') if p_date else ''} | {host}"
			self.piconlist.append((
				f"{setName} | {setData}", dirUrl, sampleUrl,
				(creator, p_size, p_bit, group),
				str(uuid4()), dirUrl, p_date, MODE_LOGO,
				(setName, setData)
			))

		if not self.piconlist:
			self.dataError2(None)
			return

		for lst in [self.size_list, self.bit_list, self.creator_list, self.group_list]:
			lst[1:] = sorted(lst[1:])  # "All" stays first
		self.piconlist.sort(key=lambda x: x[0].lower())
		log(f"picon list: {len(self.piconlist)} sets, {len(data)} characters in {monotonic() - self.listStart:.1f} s")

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

	def checkSetUpdate(self, marker, installed):
		"""Did the set of the picon folder change since the download? The file index of the set against the manifest
		of the folder: one request, again when the folder, its set or its manifest changed or after SET_FILES_MAX_AGE.
		self.setUpdate: None unknown (no manifest or index), else (changed picons, date of the newest one or None)."""
		key = (self.piconfolder, marker.get("url"), manifestTime(self.piconfolder))
		if key == self.setUpdateKey and monotonic() - self.setUpdateAt < SET_FILES_MAX_AGE:
			return
		self.setUpdateKey, self.setUpdateAt = key, monotonic()
		self.setUpdate = None
		entry = next((x for x in self.piconlist if len(x) > 7 and f"{x[1]}/" == installed), None)
		if not entry or not key[2]:
			return
		folder = self.piconfolder

		def check():
			index = loadSetFiles(piconSetMode(entry), entry[1], entry[5])[2]
			if index is None:
				return None
			manifest = Manifest(folder)
			changed = manifest.changed(index, installed.rstrip("/"))
			dates = [x for x in (listingDate(index[manifest.entries[saved][0]]) for saved in changed) if x]
			return len(changed), max(dates) if dates else None

		def done(result):
			if isinstance(result, Failure):
				log(f"update check of {installed} failed: {result.getErrorMessage()}")
				return
			if self.closed or self.setUpdateKey != key:
				return
			self.setUpdate = result
			if result and result[0]:
				log(f"update available: {result[0]} picons of {installed} changed on the server" + (f", newest {result[1]}" if result[1] else ""))
			self.showTitle()
		threads.deferToThread(check).addBoth(done)

	def showTitle(self):
		"""Plugin name and version, with the date of the last complete picon download; the date and the set also
		below the preview picon (the plugin skin has no title bar)."""
		title = f"{pname}   {_('V')} {pversion}"
		lastDate = config.plugins.piconmanager.lastdownload.value
		if lastDate:
			title += "   (" + _("Last download:") + f" {lastDate})"
		self.setTitle(title)
		self["pmtitle"].setText("{}   {} {}".format(pname, _("V"), pversion))
		# the set: "satellites | creator - name | size | bit | date | uploader": the date of the download and the size
		# on the first line, only the set name on the second (the whole entry needs three lines)
		marker = readMarker(self.piconfolder)
		if marker.get("name"):  # the set of this picon folder (older versions: the last download of any folder)
			fields = marker["name"].split(" | ")
			lastDate = marker["loaded"].strftime("%d.%m.%Y")
		else:
			fields = config.plugins.piconmanager.lastdownloadset.value.split(" | ")
		first = _("Last download:") + " {}".format(lastDate) if lastDate else ""
		if first and len(fields) > 2:
			first += " | {}".format(fields[2])
		setName = fields[1] if len(fields) > 1 else fields[0]
		updateDate = getattr(self, "updateDate", None)
		setUpdate = getattr(self, "setUpdate", None)
		if setUpdate and setUpdate[0]:  # picons of the set of the folder changed on the server
			first = _("Update available: %d picons") % setUpdate[0] + (setUpdate[1].strftime(" (%d.%m.%Y)") if setUpdate[1] else "")
		elif updateDate:  # the set of the picon folder has a newer version in the list
			first = _("Update available:") + " " + updateDate.strftime("%d.%m.%Y")
		count = len(folderSets(self.piconfolder)) if marker.get("name") else 0
		if count > 1:  # sets for some bouquets: More (BLUE) > Sets of the picon folder
			setName += "  " + _("(+%d sets)") % (count - 1)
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
			if alter > 0 and item[7] != MODE_LOGO:  # logo collections change seldom, they are kept up to date anyway
				item_date = item[6]
				if item_date is None or (today - item_date).days > alter:
					continue

			p_creator, p_size, p_bit, p_group = item[3]
			if group not in ("All", p_group) or creator not in ("All", p_creator) or size not in ("All", p_size) or bit not in ("All", p_bit):
				continue

			new_list.append(item)

		marker = readMarker(self.piconfolder)
		installed = marker.get("url", "").split("#")[0]
		self.checkSetUpdate(marker, installed)
		self.updateDate = None
		# without manifest (downloaded by an older version, no file index): the date the uploader wrote into the list
		for item in self.piconlist if self.setUpdate is None else ():
			if len(item) > 6 and f"{item[1]}/" == installed and item[6] and item[6] > marker["loaded"]:
				self.updateDate = item[6]
				log(f"update available: {item[0]} of {item[6]}, downloaded {marker['loaded']}")
		self.showTitle()
		if new_list:
			index = next((i for i, x in enumerate(new_list) if f"{x[1]}/" == installed), None)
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
		if piconSetMode(current[0]) == MODE_LOGO:
			names = logoNames(current[0][1])

			def loaded(result):
				if isinstance(result, Failure):
					log(f"ERROR logo names of {current[0][1]}: {result.getErrorMessage()}")
				if not self.closed and self.selectedDirUrl == current[0][1]:
					if isinstance(result, Failure):
						self.dataError(current[0][1])
					else:
						self.showRandomPicon(sorted(names.files))
			threads.deferToThread(names.load, current[0][1], fetchRevalidated).addBoth(loaded)
			return
		dirUrl = current[0][1]
		cached = self.setFilesCache.get(dirUrl)
		if cached and monotonic() - cached[1] < SET_FILES_MAX_AGE:
			self.showRandomPicon(cached[0])
			return

		def done(result):
			if isinstance(result, Failure):
				if not self.closed and self.selectedDirUrl == dirUrl:
					self.dataError(dirUrl)
				return
			self.setFilesCache[dirUrl] = (result[0], monotonic())
			if not self.closed and self.selectedDirUrl == dirUrl:
				self.showRandomPicon(result[0])
		# the file listing of the set (all picons of the server, not only those of the picon list the uploader writes)
		threads.deferToThread(loadSetFiles, piconSetMode(current[0]), dirUrl, current[0][5]).addBoth(done)

	def showRandomPicon(self, names):
		"""A random picon of the names of the set as preview."""
		if names:
			# its own file: the preview of the set (of the chosen channel) stays for the next time the set is selected
			self.downloadPiconPath = f"{self.piconTempDir}{self.selectedSetId}_random.png"
			self.downloadPreview(f"{self.selectedDirUrl}/{quote(choice(names))}.png", self.downloadPiconPath)
		else:
			log(f"no picons in the list of {self.selectedDirUrl}")
			self["picon"].hide()
			self["previewinfo"].setText(_("No picons available in selected list"))

	def keyCancel(self):
		self.closed = True
		self.channelMenuList.setList([])
		with suppress(OSError):
			rmtree(self.piconTempDir)
		self.close()

	def keyYellow(self):
		if self.downloading:  # not keyLocked: it stays set when the picon list could not be loaded (offline)
			return
		self.session.openWithCallback(self.folderChoice, PiconFolderChoiceScreen, self.picondir, self.setNames())

	def setNames(self):
		return {f"{x[1]}/": x[0] for x in self.piconlist if len(x) > 1}  # the set marker holds the url of a set

	def folderChoice(self, choice=None):
		"""YELLOW: ("auto",) the folder of the image, ("folder", path), ("other",) the folder browser."""
		if not choice or self.closed:
			return
		if choice[0] == "other":
			self.session.openWithCallback(self.selectedMediaFile, PiconManagerFolderScreen, self.picondir, self.setNames())
		elif choice[0] == "auto":
			self.setPiconFolder("")
		else:
			self.setPiconFolder(choice[1])

	def setPiconFolder(self, path):
		"""The picon folder of the plugin ("": the one of the image, found every time) - saved."""
		pm = config.plugins.piconmanager
		pm.savetopath.value = path.rstrip("/") if path else ""
		pm.savetopath.save()
		configfile.save()
		if self.closed:  # a merge that ended after the screen closed: only the setting
			return
		self.picondir = piconFolder()
		self.piconfolder = join(self.picondir, "")
		self["piconpath2"].setText(self.piconfolder)
		log(f"picon folder: {self.picondir}" + ("" if path else " (the one of the image)"))
		self.getFreeSpace()
		self.refreshList()  # the set the new folder holds

	def laterFolderHint(self):
		reactor.callLater(0.5, self.checkFolderHint)  # the main screen is shown first

	def checkFolderHint(self):
		"""A chosen picon folder without picons while one other folder holds picons of the channels (e.g. a folder of
		an older version and the picons on the USB stick): the question to use that one (once a chosen folder)."""
		if self.closed:
			return
		pm = config.plugins.piconmanager
		chosen = chosenPiconFolder()
		if not chosen or pm.folder_hint.value == chosen or piconCount(chosen)[0]:
			return
		others = [x for x in piconFolders() if x.kind == KIND_PICON and x.count and realpath(x.path) != realpath(chosen)]
		if len(others) != 1:
			return
		found = others[0]

		def answer(use):
			if self.closed:
				return
			if use:
				auto = imagePiconPath()
				self.setPiconFolder("" if auto and realpath(auto) == realpath(found.path) else found.path)
			else:
				pm.folder_hint.value = chosen
				pm.folder_hint.save()
				configfile.save()
		self.session.openWithCallback(answer, MessageBox, _("The picon folder %(chosen)s holds no picons.\n%(count)d picons were found in %(found)s.\n\nUse this folder?")
			% {"chosen": chosen, "count": found.count, "found": found.path}, MessageBox.TYPE_YESNO)

	def drivePresent(self):
		"""False if the picon folder is on a drive (/media/xxx) that is not mounted."""
		return drivePresent(self.picondir)

	def downloadPicons(self, result=None):
		if self.keyLocked or self.downloading or self.folderUpdateRuns():
			return
		textSet = config.plugins.piconmanager.text_picons.value == "all"  # picon style: a set of text picons, nothing is loaded
		current_item = self['list'].getCurrent()
		if not textSet and (not current_item or len(current_item[0]) < 6):
			return
		if not (self.countchlist or (config.plugins.piconmanager.whole_set.value and not textSet)):
			self.session.open(MessageBox, _("No channels found in the bouquets.\nCreate a bouquet with your channels or check the bouquets, IPTV and radio in the settings (MENU)."), MessageBox.TYPE_INFO)
			return

		if result is None:
			question = _("Text picons (the channel name in the picon style) for the %(count)d channels of the bouquets in %(folder)s?\nThe picons of the set are not loaded (picon style: create text picons).") \
				% {"count": self.countchlist, "folder": self.piconfolder} if textSet else _("Do you want to download the selected picons?")
			self.session.openWithCallback(self.downloadPicons, MessageBox, question, MessageBox.TYPE_YESNO, default=not textSet)
			return

		if not result:
			return

		if not self.drivePresent():
			self.session.open(MessageBox, _("Drive not mounted") + f"\n{self.picondir}", MessageBox.TYPE_INFO, timeout=3)
			return
		self.prepareDownload(textSet, current_item)

	def prepareDownload(self, textSet, current_item, folderOk=False, flashOk=False, displayOk=False):
		"""The questions before a download: the first set for a folder of the front display (a picon style for its
		display?), a picon folder that does not exist yet is created, a set of text picons beyond the flash limits goes
		into the flash (a set download asks in jobsBuilt(), with the picons it loads)."""
		if self.closed or self.keyLocked or self.downloading:
			return
		if not displayOk and folderKind(self.picondir, displayPiconPaths()) == KIND_DISPLAY and not readMarker(self.picondir):
			def chosen(choice):
				if not choice or self.closed:
					return
				if choice[1] == "style":
					self.showPiconStyle()
				else:
					self.prepareDownload(textSet, current_item, folderOk, flashOk, True)
			self.session.openWithCallback(chosen, ChoiceBox, title=_("%s is a folder for the picons of the front display. A small black and white display shows white logos without a background best (picon style: logo in one colour, white; picon size of the display).")
				% self.picondir, list=[(_("Download with the picon style as it is"), "download"), (_("Set the picon style first"), "style")])
			return
		if not folderOk and not isdir(self.picondir):
			self.session.openWithCallback(lambda create: create and self.prepareDownload(textSet, current_item, True, flashOk, True), MessageBox,
				_("The picon folder %s does not exist yet.\nCreate it?") % self.picondir, MessageBox.TYPE_YESNO)
			return
		if textSet and not flashOk:
			total = int(self.countchlist * piconBytes("", currentStyle()))
			question = flashWarning(self.picondir, self.countchlist, total, total + 1024 ** 2)
			if question:
				self.session.openWithCallback(lambda save: save and self.prepareDownload(textSet, current_item, True, True, True), MessageBox,
					question, MessageBox.TYPE_YESNO, default=False)
				return

		try:
			makedirs(self.picondir, exist_ok=True)
		except OSError as e:
			self.session.open(MessageBox, _("Error creating folder:") + f"\n{e}", MessageBox.TYPE_ERROR)
			return

		self.downloading = True
		self.keyLocked = True
		self.cancelled = False
		self.resetCounters()
		self['piconslidername'].setText("")
		self['piconpath2'].setText(_("loading"))
		self.downloadStart = monotonic()
		if textSet:
			self.makeTextSet()
			return
		log(f"----- download: {current_item[0][0]}")

		# the names and the file index of the set: always the current ones (not the cached list of the preview)
		mode = piconSetMode(current_item[0])
		d = threads.deferToThread(loadSetFiles, mode, current_item[0][1], current_item[0][5], "", mode == MODE_NAME)
		d.addCallback(self.startDownloads, current_item)
		d.addErrback(self.downloadFailed)

	def startDownloads(self, setFiles, current_item):
		if self.closed:
			self.downloading = False
			return
		nameList, reducedList, index = setFiles
		self.setPiconNames(nameList, reducedList)
		self.setFilesCache[current_item[0][1]] = (nameList, monotonic())
		mode = piconSetMode(current_item[0])
		baseUrl = f"{current_item[0][1]}/"
		available = self.nameSet
		folder = self.piconfolder

		def prepare():
			# in a thread: thousands of IPTV channels take seconds of name lookups (the GUI showed the spinner), the
			# leftovers and the own picons are a listdir and a stat per file
			cleaned = cleanLeftovers(folder)
			if cleaned:
				log(f"{folder}: {cleaned} files left by an interrupted write removed")
			self.protected = downloadProtected(folder)
			return self.buildJobs(mode, baseUrl, available, self.protected)

		d = threads.deferToThread(prepare)
		d.addCallback(self.jobsBuilt, current_item, mode, baseUrl, index)
		d.addErrback(self.downloadFailed)

	def jobsBuilt(self, result, current_item, mode, baseUrl, index):
		if self.closed:
			self.downloading = False
			return
		jobs, linkedCount, available = result
		self.bouquets = downloadBouquets()
		sets = folderSets(self.piconfolder)
		if self.bouquets is None:
			self.scope = None  # the set of all bouquets: the whole folder
		else:
			log(f"bouquets of this download: {bouquetNames(self.bouquets)}; sets in the folder before: {len(sets)}")

		self.total_downloads = len(jobs)
		modeNames = {MODE_REF: "service reference", MODE_NAME: "by name", MODE_SNP: "SNP", MODE_LOGO: "logo set"}
		log(f"set {baseUrl}, {modeNames.get(mode, mode)} picons, saved as {config.plugins.piconmanager.snpsave.value}, "
			f"{len(available)} names in the set list, {len(self.chlist)} channels -> {len(jobs)} downloads into {self.piconfolder}"
			+ (f" (+ {linkedCount} channels with a symlink to one of them)" if linkedCount else "")
			+ (f", {self.countprotected} own picons kept" if self.countprotected else ""))
		if not jobs:
			self.downloadFinished(None)
			return

		# only changed picons: the files of the folder must come from this set, a file of another set may be newer
		self.style = currentStyle()
		self.setUrl = baseUrl + styleTag(self.style)  # another style: every picon again
		self.setKey = baseUrl.rstrip("/")
		self.conditional = False
		if config.plugins.piconmanager.only_changed.value:
			# the channels of these bouquets have their picons from this set and style
			self.conditional = sameSet(sets, self.setUrl, self.bouquets) is not None
		log(("only new and changed picons (" + ("file index of the set)" if index is not None else "If-Modified-Since)")) if self.conditional
			else "all picons (another set or style in the folder or setting off)")
		self.startManifest(index)
		if styleActive(self.style):
			log(f"picon style: {styleTag(self.style)[1:]}" + ("" if not self.style.reduce or reduceTool() else " (no pngquant)"))
		# a stat per picon (manifest, new files): in a thread
		d = threads.deferToThread(lambda: (self.fetchCount(jobs), neededBytes(jobs, current_item[0][3][1], self.style)))
		d.addCallback(self.jobsCounted, jobs, linkedCount, current_item)
		d.addErrback(self.downloadFailed)

	def jobsCounted(self, counts, jobs, linkedCount, current_item):
		if self.closed:
			self.downloading = False
			return
		self.fetchTotal, needed = counts
		free = freeBytes(self.picondir)
		question = ""
		if free is not None and free < needed:
			log(f"not enough space: {formatBytes(free)} free, about {formatBytes(needed)} needed")
			question = _("Only %s free in the picon folder, the picons need about %s.\nDownload anyway?") % (formatBytes(free), formatBytes(needed))
		elif not self.conditional:  # an update of the set the folder holds: the user chose the flash before
			total = int(len(jobs) * piconBytes(current_item[0][3][1], self.style))
			question = flashWarning(self.picondir, len(jobs) + linkedCount, total, needed)
		if question:
			def answer(start):
				if start and not self.closed:
					self.runDownloads(jobs, current_item)
				else:
					self.cancelled = True
					self.downloadFinished(None)
			self.session.openWithCallback(answer, MessageBox, question, MessageBox.TYPE_YESNO, default=False)
			return
		self.runDownloads(jobs, current_item)

	def runDownloads(self, jobs, current_item):
		if not self.conditional:
			# the sets it replaces are gone (written again when the download of this set is complete); for the whole
			# folder the manifest too (the picons of this download get their entries)
			saveFolderSets(self.piconfolder, remainingSets(folderSets(self.piconfolder), self.bouquets))
			if self.scope is None:
				removeManifest(self.piconfolder)
		self.setProgress(0)
		self['piconslidername'].setText(_("Download Progress"))
		self["piconslider"].show()
		self.setName = current_item[0][0]
		self.setEntry = current_item[0]
		self.progressDialog = self.session.openWithCallback(self.progressDialogClosed, PiconDownloadScreen, current_item[0][0], self.total_downloads)
		self.fetchStart = monotonic()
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
		if cancelled and (self.downloading or self.textsRunning):
			self.cancelled = True
		finished, self.finishedMessage = self.finishedMessage, None
		if callable(finished):
			finished()  # the next step of a job (it cleans up when the screen is closed)
		elif finished and not self.closed:
			self.showFinished(*finished)

	def showFinished(self, message, offerEditor):
		"""The result of a download; offerEditor (channels without picon): yes opens the bouquet picon editor with them."""
		if offerEditor:
			self.session.openWithCallback(self.finishedAnswer, MessageBox, message + "\n\n" + _("Open the bouquet picon editor?"), MessageBox.TYPE_YESNO, default=False)
		else:
			self.session.open(MessageBox, message, MessageBox.TYPE_INFO, timeout=10)

	def finishedAnswer(self, answer):
		if answer and not self.closed and not self.downloading and isdir(self.piconfolder):
			# the channels the set had no picon for (the whole set without channels: those without picon)
			self.session.openWithCallback(self.afterRemoval, PiconOverviewScreen, self.piconfolder, "download" if self.notFoundRefs else "missing", self.notFoundRefs)

	def updateProgress(self, label=""):
		done = self.countload + self.countunchanged + self.counterrors + self.countfailed + self.countskipped
		now = monotonic()
		if done < self.total_downloads and now - self.lastProgressUpdate < 0.2:  # at most 5 redraws a second
			return
		self.lastProgressUpdate = now
		self.setProgress(percent(done - self.countskipped, self.total_downloads))  # skipped: cancelled, not done
		self["picondownload"].setText(_("Picons loaded: ").rstrip() + f" {self.countload}")
		self["piconerror"].setText(_("Picons not found: ").rstrip() + f" {self.counterrors}")
		if self.progressDialog:
			self.progressDialog.update(done, self.countload, self.counterrors, label, self.countunchanged, self.timeLeft())

	def setProgress(self, value):
		"""The progress bar below the filters and its percent (percent, see PiconDownloadScreen)."""
		self.activityslider.setValue(value)
		self["piconpercent"].setText("{} %".format(value))

	def downloadFinished(self, result):
		dialog = getattr(self, "progressDialog", None)  # the attributes of a destroyed screen are gone
		self.downloading = False
		self.progressDialog = None
		if self.closed:
			if dialog:
				dialog.close()
			return
		self.keyLocked = False
		self['piconslidername'].setText(_("Download cancelled") if self.cancelled else _("Download Completed"))
		self["piconpath2"].setText(self.piconfolder)
		done = self.countload + self.countunchanged + self.counterrors + self.countfailed
		self.setProgress(percent(done, self.total_downloads) if self.cancelled else 100)  # how far a cancelled one came
		if self.total_downloads:
			self.saveManifest(not self.cancelled and not self.countfailed)
		# failed downloads: not complete, no marker (the update hint stays, the next download loads them again)
		if not self.cancelled and self.total_downloads and not self.countfailed:
			entry = self.setEntry
			new = newSetEntry(self.setUrl, piconSetMode(entry), entry[5], entry[4], entry[3][1], entry[0], self.bouquets)
			sets = addSet(folderSets(self.piconfolder), new)
			saveFolderSets(self.piconfolder, sets)
			if len(sets) > 1:
				log("sets of the folder now: " + "; ".join(f"{bouquetNames(x['bouquets'])}: {x['name']}" for x in sets))
			self.writeMissing()
			if self.manifest is not None:  # just loaded: up to date, no update check request for it
				self.setUpdateKey = (self.piconfolder, self.setUrl, manifestTime(self.piconfolder))
				self.setUpdateAt = monotonic()
				self.setUpdate = (0, None)
			config.plugins.piconmanager.lastdownload.value = date.today().strftime("%d.%m.%Y")  # the date format of the picon list
			config.plugins.piconmanager.lastdownload.save()
			config.plugins.piconmanager.lastdownloadset.value = self.setName
			config.plugins.piconmanager.lastdownloadset.save()
			self.showTitle()
			self.refreshList()  # mark the set as installed
		self.getFreeSpace()
		# what the channels got: picons of the set (loaded, unchanged, symlinks), none in the set (then text picons and
		# the channels left without any picon, downloadTextsMade)
		message = (_("Download cancelled") if self.cancelled else _("Downloads completed")) + "\n" + _("Picons loaded: %d") % self.countload
		if self.countunchanged:
			message += "\n" + _("Unchanged: %d") % self.countunchanged
		if self.countfailed:
			message += "\n" + _("Download failed (network or drive): %d") % self.countfailed
		if self.countskipped:
			message += "\n" + _("Skipped: %d") % self.countskipped
		if self.countlinked:
			message += "\n" + _("Symlinks: %d") % self.countlinked
		if self.countprotected:
			message += "\n" + _("Own picons kept: %d") % self.countprotected
		if self.counterrors:
			message += "\n" + _("No picon in the set: %d") % self.counterrors
		note = "\n\n" + _("The channels without picon are listed in %s") % dataPath(self.piconfolder, MISSING_FILE) if self.notFound and not self.cancelled else ""
		log(f"----- download {'cancelled' if self.cancelled else 'done'} in {monotonic() - self.downloadStart:.1f} s: "
			f"loaded {self.countload}, unchanged {self.countunchanged}, not found {self.counterrors}, failed {self.countfailed}, "
			f"skipped {self.countskipped}, new symlinks {self.countlinked}" + (" - not complete, no set marker" if self.countfailed else ""))
		if self.notFound:
			log(f"not found ({len(self.notFound)}):\n" + "\n".join(f"  {x}" for x in sorted(self.notFound, key=str.lower)))
		offerEditor = bool(self.notFound) and not self.cancelled
		if offerEditor:
			# in a thread: the text picons ("only for missing picons") and the channels left without picon
			self.keyLocked = True  # no other download meanwhile
			self.textsRunning = True  # RED in the progress window cancels the text picons
			self.progressDialog = dialog  # still open: when it is closed meanwhile progressDialogClosed takes it away
			d = threads.deferToThread(self.textsJob, config.plugins.piconmanager.text_picons.value == "missing")
			d.addBoth(self.downloadTextsMade, message, note, offerEditor)
			return
		self.finishDownload(message + note, offerEditor, dialog)

	def textProgress(self, done, total):
		"""Progress of makeTextPicons() (called in its thread): on the bar and in the download window."""
		def show():
			if not self.closed:
				self.setProgress(percent(done, total))
				if self.progressDialog:
					self.progressDialog.total = total
					self.progressDialog.update(done, done, 0)
		reactor.callFromThread(show)

	def textsJob(self, texts):
		"""After a download (runs in a thread): text picons for the channels the set had no picon for that have none in
		the folder (texts; no IPTV events). Returns (result of makeTextPicons or None, channels still without picon)."""
		folder = self.piconfolder
		channels = [(x[0], x[1]) for x in self.chlist if refKey(x[0]) in self.notFoundRefs]
		missing = channelsWithoutPicon(folder, channels)
		rows = [x for x in channels if refKey(x[0]) in missing and not iptvEvent(x[0], x[1])] if texts else []
		if not rows:
			return None, len(missing)

		def started():
			if not self.closed:
				if self.progressDialog:
					self.progressDialog.startTexts(len(rows))
				self['piconslidername'].setText(_("Text picons"))
				self.setProgress(0)

		reactor.callFromThread(started)
		result = makeTextPicons(folder, rows, self.style, self.textProgress, lambda: self.closed or self.cancelled)
		return result, len(channelsWithoutPicon(folder, channels))

	def makeTextSet(self):
		"""Picon style "create text picons: yes": text picons for all channels of the download bouquets instead of the
		picons of a set; own picons are kept, the change can be undone in the bouquet picon editor."""
		folder = self.piconfolder
		channels = [(row[0], row[1]) for row in self.chlist if not iptvEvent(row[0], row[1])]
		style = currentStyle()
		bouquets = downloadBouquets()
		state = {"undo": False, "kept": 0}  # what the job did before the text picons (it may fail later)
		self.total_downloads = len(channels)
		self.setProgress(0)
		self['piconslidername'].setText(_("Text picons"))
		self["piconslider"].show()
		self.progressDialog = self.session.openWithCallback(self.progressDialogClosed, PiconDownloadScreen, folder, len(channels), True)

		def job():
			cleanLeftovers(folder)
			protected = downloadProtected(folder)
			rows = []
			for row in channels:
				if any(f"{x}.png".lower() in protected for x in channelPiconNames(row[0], row[1])):
					state["kept"] += 1
				else:
					rows.append(row)
			targets = list(dict.fromkeys(x for x in (piconTargetName("ref", row[0], row[1]) for row in rows) if x))
			log(f"----- text picon set: {len(targets)} text picons for {len(channels)} channels into {folder}"
				+ (f", {state['kept']} own picons kept" if state["kept"] else "") + f", style {styleTag(style)[1:] or 'off'}")
			# the undo keeps copies in the flash: not for a change of very many picons
			state["undo"] = changeBytes(folder, targets) <= UNDO_LIMIT and bool(recordChange(folder, _("Text picons: %d") % len(targets), targets))
			# the sets of these bouquets are gone: the next download of a set loads every picon again
			saveFolderSets(folder, remainingSets(folderSets(folder), bouquets))
			if bouquets is None:
				removeManifest(folder)
			return makeTextPicons(folder, rows, style, self.textProgress, lambda: self.closed or self.cancelled)

		d = threads.deferToThread(job)
		d.addBoth(self.textSetMade, state)

	def textSetMade(self, result, state):
		dialog = getattr(self, "progressDialog", None)
		self.downloading = False
		self.progressDialog = None
		self.countprotected = state["kept"]
		if isinstance(result, Failure):
			log(f"ERROR text picon set: {result.getTraceback()}")
			result = {"made": 0, "failed": self.total_downloads, "skipped": 0}
		else:
			log(f"----- text picon set {'cancelled' if self.cancelled else 'done'} in {monotonic() - self.downloadStart:.1f} s: {result}")
		if state["undo"] and not result["made"]:
			undoLast(self.piconfolder)  # nothing changed: no undo entry
		elif state["undo"]:
			relabelLast(self.piconfolder, _("Text picons: %d") % result["made"])  # fewer when it was stopped
		if self.closed:
			if dialog:
				dialog.close()
			return
		self.keyLocked = False
		self['piconslidername'].setText(_("Download cancelled") if self.cancelled else _("Download Completed"))
		self["piconpath2"].setText(self.piconfolder)
		self.setProgress(100)
		self.getFreeSpace()
		self.refreshList()  # the set marks of these bouquets are gone
		message = _("Text picons made: %(made)d\nErrors: %(failed)d") % result
		if self.countprotected:
			message += "\n" + _("Own picons kept: %d") % self.countprotected
		if result["skipped"] or self.cancelled:
			message += "\n" + _("cancelled")
		if result["made"] and not state["undo"]:
			message += "\n" + _("Too many picons for the undo: this change can not be undone.")
		self.finishDownload(message, False, dialog)

	def downloadTextsMade(self, result, message, note, offerEditor):
		dialog = getattr(self, "progressDialog", None)
		self.progressDialog = None
		self.keyLocked = False
		self.textsRunning = False
		if isinstance(result, Failure):
			log(f"ERROR text picons: {result.getTraceback()}")
		else:
			texts, still = result
			if texts is not None:
				log(f"text picons after the download{' (cancelled)' if self.cancelled else ''}: {texts}")
				message += "\n" + _("Text picons: %d") % texts["made"]
				if self.cancelled:
					message += " (" + _("cancelled") + ")"
			log(f"channels without picon after the download: {still}")
			message += "\n" + _("Channels without picon: %d") % still
		if self.closed:
			if dialog:
				dialog.close()
			return
		self['piconslidername'].setText(_("Download Completed"))
		self.setProgress(100)
		self.finishDownload(message + note, offerEditor, dialog)

	def finishDownload(self, message, offerEditor, dialog):
		if dialog:
			# no modal screen can be opened while the progress dialog closes: progressDialogClosed shows the result
			self.finishedMessage = (message, offerEditor)
			dialog.close()
		else:
			self.showFinished(message, offerEditor)

	def downloadFailed(self, failure):
		print(f"[PiconManager] Download error: {failure.getErrorMessage()}")
		log(f"ERROR download: {failure.getTraceback()}")
		self.downloading = False
		if self.progressDialog:
			self.progressDialog.close()
			self.progressDialog = None
		if not self.closed:
			self.keyLocked = False
			self["piconpath2"].setText(self.piconfolder)
			self.session.open(MessageBox, _("The download failed:") + "\n" + (failure.getErrorMessage() or _("Error")), MessageBox.TYPE_ERROR)

	def dataError2(self, error=None):
		if self.closed:
			return
		print(f"[PiconManager] Error loading picon list: {error}")
		log(f"ERROR picon list of {self.server_url}: " + (error.getTraceback() if hasattr(error, "getTraceback") else "no picon sets in the list"))
		self.tried_mirrors.append(self.server_url)
		for x in server_choices:
			if x[0] not in self.tried_mirrors:
				self.server_url = x[0]
				self.getPiconList()
				return
		self.channelMenuList.setList(list(map(ListEntry, [(_("Sorry, service is temporarily unavailable"),)])))

	def dataError(self, url):
		print(f"[PiconManager] ERROR: download failed {url}")
		log(f"ERROR preview download failed: {url}")
		if not self.closed:
			self["picon"].hide()
			self["previewinfo"].setText(_("No preview picon of this set."))
			self.showStyleStatus()  # not the note on the set before: without preview it is not known

	def showPiconFile(self, picPath):
		shown = showPiconPixmap(self["picon"], picPath)
		self["previewinfo"].setText("" if shown else _("No preview picon of this set."))


def leftText(seconds):
	"""The time still to go, rounded ("about 12 min left")."""
	left = int(seconds)
	if left < 60:
		text = f"{left} s"
	elif (minutes := (left + 30) // 60) < 60:  # rounded: 59:40 is "1:00 h", not "60 min"
		text = f"{minutes} min"
	else:
		text = f"{minutes // 60}:{minutes % 60:02d} h"
	return _("about %s left") % text


class PiconDownloadScreen(Screen):
	"""Progress of a picon download: bar, counters, last channel; RED / EXIT cancels the download, GREEN hides the
	window (the TV picture, the download goes on; the session already hides the screen that opened it), any key
	shows it again."""

	# borderless with a title of its own: the title bar of some skins (MetrixHD) cut the title of a small window
	# the set name takes up to two lines (the long names of the PiconBrowser sets wrap)
	skin = ScaledSkin("""<screen name="PiconDownloadScreen" title="Download picons" position="center,center" size="760,336" flags="wfNoBorder">
		<widget source="Title" render="Label" position="20,8" size="720,40" font="Regular;28" foregroundColor="#00fba207" valign="center" transparent="1" />
		<eLabel position="20,52" size="720,1" backgroundColor="#00808080" />
		<widget name="setname" position="20,58" size="720,64" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" valign="center" />
		<widget name="progress" position="20,136" size="720,22" borderWidth="1" borderColor="#00f8f2e6" foregroundColor="#00fba207" />
		<widget name="percent" position="20,136" size="720,22" font="Regular;18" foregroundColor="#00ffffff" transparent="1" zPosition="5" halign="center" valign="center" />
		<widget name="status" position="20,171" size="720,30" font="Regular;22" transparent="1" noWrap="1" />
		<widget name="channel" position="20,206" size="720,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" noWrap="1" />
""" + colorButtons(288, ("red", "green"), widths=(300, 300), step=370, font=20) + """
	</screen>""")

	def __init__(self, session, setName, total, texts=False, title=None):
		"""texts: the text picons of the picon style are made (nothing is loaded); title: another job of picon files
		(backup, restore, merge ...) with this title. plain (set later): the progress is no count of picons."""
		Screen.__init__(self, session)
		self.total = total
		self.texts = texts
		self.job = title
		self.plain = False
		self.hidden = False
		self.started = monotonic()  # of the text picons, for the time left
		self.setTitle(title or (_("Text picons") if texts else _("Download picons")))
		self["setname"] = Label(setName)
		# percent with the default range 0-100: VTi's ProgressBar.setRange() keeps no range before the widget
		# exists (the bar was full after 100 picons)
		self["progress"] = ProgressBar()
		self["percent"] = Label()
		self["status"] = Label()
		self["channel"] = Label()
		self["key_red"] = Label(_("Cancel") if texts or title else _("Cancel download"))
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

	def startTexts(self, total):
		"""The download is done, the text picons for the channels without picon follow in this window."""
		self.texts = True
		self.total = total
		self.started = monotonic()
		self.setTitle(_("Text picons"))
		self["key_red"].setText(_("Cancel"))
		self["channel"].setText("")
		self.update(0, 0, 0)

	def timeLeft(self, done):
		"""About the time the text picons still take (from the time per picon so far), "" while it is too early."""
		elapsed = monotonic() - self.started
		if not self.texts or done < 3 or elapsed < 5 or done >= self.total:
			return ""
		return leftText(elapsed / done * (self.total - done))

	def update(self, done, loaded, notFound, label="", unchanged=0, left=None):
		"""left: seconds the download still takes (PiconDownloadEngine.timeLeft), on the bar (the status line is full)."""
		self["progress"].setValue(percent(done, self.total))
		self["percent"].setText("{} %".format(percent(done, self.total)) + (f"  -  {leftText(left)}" if left is not None and not self.texts else ""))
		if self.job:
			status = "" if self.plain or not self.total else f"{done} / {self.total}"
		elif self.texts:
			status = _("Text picons: %(done)d of %(total)d") % {"done": done, "total": self.total}
			left = self.timeLeft(done)
			if left:
				status += ", " + left
		else:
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

	skin = ScaledSkin(screenHeader("PicRemoverScreen", "Picon Remover") + """
		<widget name="piconpath" position="21,14" size="220,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="piconpath2" position="244,14" size="500,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" />
		<widget name="piconcount" position="745,397" size="400,30" font="Regular;24" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" />
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#00000000" alphatest="blend" />
		<widget name="list" position="20,54" size="700,520" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="745,356" size="400,30" font="Regular;24" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), widths=(180, 180, 260, 280), gap=24) + """
	</screen>""")

	ASSIGN_CHOICES = 60  # channels offered for an unused picon (the most alike), more with "Search channel"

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
		self["key_blue"] = Label(_("Assign to a channel"))
		self.removing = False  # the files are deleted / moved in a thread: no keys meanwhile
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"red": self.keyClose,
			"green": lambda: self.removing or self.askRemoval(),
			"yellow": lambda: self.removing or self.askRemoveAll(),
			"blue": lambda: self.removing or self.askAssign(),
			"cancel": self.keyClose
		}, -1)

		self.channel_refs = set()
		self.channels = []  # (serviceref, servicename) of the bouquets (the picons of these count as used)
		self.missing = None  # {refKey: name} of the channels without picon (askAssign)
		self.onLayoutFinish.append(self.start_workflow)

	def keyClose(self):
		if not self.removing:
			self.close()

	def start_workflow(self):
		if not isdir(self.piconfolder):
			self['info'].setText(_("Invalid path!"))
			self['piconcount'].setText("")
			return

		# default all bouquets (IPTV and radio too): the download settings only limit the downloads, a bouquet
		# left out still needs its picons; "as for the download" keeps the picons of the downloaded channels only
		asDownload = config.plugins.piconmanager.unused_scope.value == "download"
		channel_list = buildChannellist(allAlternatives=True, asDownload=asDownload)
		self.channels = list(dict(channel_list).items())
		self.missing = None
		self.channel_refs = self.generate_picon_refs(channel_list)
		# without channels every picon would count as unused
		self.unused_picons_list = self.find_unused(self.piconfolder, self.channel_refs) if channel_list else []
		print(f"[PiconManager] unused picons: {len(self.unused_picons_list)}")
		log(f"----- picon remover: {self.piconfolder}, channels of {'the download' if asDownload else 'all bouquets'}: "
			f"{len(channel_list)}, {len(self.unused_picons_list)} unused picons")
		self._update_ui()

	@staticmethod
	def find_unused(folder, used_names):
		"""Picon file names of folder not in used_names (lower case). A file a used symlink points to
		is not listed, it is needed."""
		own = downloadProtected(folder)  # own picons of the bouquet picon editor (and what their symlinks point to)
		files = [f for f in listdir(folder) if f.lower().endswith('.png') and f.lower() not in PROTECTED_PICONS and f.lower() not in own]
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
				names.extend(f"{base}{suffix}" for suffix in ("~", "-hd", "_hd", "_fhd", "-4k", "_uhd"))
				names.extend(f"{base}~{i}" for i in range(5))
			name = cleanServiceName(servicename)
			if name:
				names.extend(piconSnpNames(name))
				names.append(VTiName(name)[:-4])
				names.append(correctedFileName(name))
				names.extend(getInteroperableNames(name))
				names.append(sub(r'[^\w\-]', '', name.replace(' ', '_')))
			refs.update(f"{x}.png".lower() for x in names if x)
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
			lambda answer: answer and self.executeRemoval(allPicons, wholeFolder=True),
			MessageBox,
			_("Move all %d picons to %s?") % (len(allPicons), join(self.piconfolder, REMOVED_FOLDER)) if config.plugins.piconmanager.move_unused.value else _("Delete all %d picons in %s?") % (len(allPicons), self.piconfolder),
			MessageBox.TYPE_YESNO,
			default=False
		)

	def executeRemoval(self, picons, wholeFolder=False):
		"""Delete the picons, or move them to the subfolder "removed" ("move instead of delete"; the picon
		renderers do not look into subfolders, and a move on the same drive is only a rename). wholeFolder: all
		picons, the folder holds no set any more (the update of the picon folders would load it again else). The files
		are deleted in a thread (thousands of picons on a slow USB stick)."""
		if self.removing:
			return
		movePath = join(self.piconfolder, REMOVED_FOLDER) if config.plugins.piconmanager.move_unused.value else None
		if movePath:
			try:
				makedirs(movePath, exist_ok=True)
			except OSError as e:
				self.session.open(MessageBox, _("Error creating folder:") + f"\n{e}", MessageBox.TYPE_ERROR)
				return
		self.removing = True
		self["info"].setText(_("Please wait..."))

		def done(result):
			self.removing = False
			self._show_result(*result, movePath)

		def failed(failure):
			self.removing = False
			logError(f"removing the picons of {self.piconfolder}: {failure.getErrorMessage()}")
			self.session.open(MessageBox, _("%s failed") % _("Delete") + f"\n{failure.getErrorMessage()}", MessageBox.TYPE_ERROR)

		threads.deferToThread(self.removeFiles, self.piconfolder, picons, movePath, wholeFolder).addCallbacks(done, failed)

	@staticmethod
	def removeFiles(folder, picons, movePath, wholeFolder):
		"""(deleted, errors) of executeRemoval() (runs in a thread)."""
		deleted = 0
		errors = 0
		for picon in picons:
			path = join(folder, picon)
			try:
				if movePath and not islink(path):
					replace(path, join(movePath, picon))
					log(f"moved      {path} -> {movePath}")
				else:
					remove(path)  # a symlink gets removed itself, not its target (moved, a relative link would break)
					log(f"deleted    {path}")
				deleted += 1
			except OSError as e:
				print(f"[PiconManager] Error deleting {path}: {e}")
				logError(f"removing {path}")
				errors += 1
		if wholeFolder and not errors:
			removeData(folder)
			log(f"deleted    the helper files of {folder} (no set in the folder any more)")
		log(f"----- picon remover done: {deleted} {'moved' if movePath else 'deleted'}, {errors} errors")
		return deleted, errors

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

	# an unused picon for a channel (a picon of a channel whose service reference changed ...)

	def currentPicon(self):
		index = self["list"].l.getCurrentSelectionIndex()
		return self.unused_picons_list[index] if 0 <= index < len(self.unused_picons_list) else None

	def askAssign(self, search=None):
		"""BLUE: the channels to save the marked unused picon for, those without picon first, the most alike names
		first; "Search channel" for another one."""
		picon = self.currentPicon()
		if not picon or not self.channels:
			return
		if self.missing is None:  # looked up once, assign() keeps it up to date
			self.missing = channelsWithoutPicon(self.piconfolder, self.channels)
		missing = self.missing
		label = piconLabel(picon)
		channels = self.channels
		if search:
			channels = [x for x in channels if search.lower() in (x[1] or "").lower()]
		# IPTV channels marked (an IPTV bouquet often has the same names), after the others when the downloads leave them out
		iptvLast = config.plugins.piconmanager.exclude_iptv.value
		ranked = sorted(channels, key=lambda x: (refKey(x[0]) not in missing, iptvLast and isIptvService(x[0]), -nameScore(label, x[1] or ""),
			(x[1] or "").lower()))
		choices = [(_("Search channel"), None)]
		choices += [((x[1] or x[0]) + ("  (IPTV)" if isIptvService(x[0]) else "") + ("" if refKey(x[0]) in missing else "  (" + _("has a picon") + ")"), x)
			for x in ranked[:self.ASSIGN_CHOICES]]
		self.session.openWithCallback(lambda choice: choice and self.assignChosen(picon, choice[1]), ChoiceBox,
			title=_("Save %s for the channel:") % picon, list=choices)

	def assignChosen(self, picon, channel):
		if channel is None:
			self.session.openWithCallback(lambda text: text and self.askAssign(text.strip()), VirtualKeyBoard, title=_("Search channel"),
				text=piconLabel(picon) if not isRefPicon(picon) else "")
			return
		target = piconTargetName("ref", channel[0], channel[1])
		if not target:
			return
		path = join(self.piconfolder, target)
		if exists(path):
			question = _("Replace the picon of %(channel)s with %(picon)s?") % {"channel": channel[1] or target, "picon": picon}
			if not islink(path):  # other channels may have a symlink to this file: they change too
				real = realpath(path)
				users = 1 + sum(1 for x in folderFiles(self.piconfolder)[1] if realpath(join(self.piconfolder, x)) == real)
				if users > 1:
					question += "\n" + _("%d channels use this picon") % users
			self.session.openWithCallback(lambda answer: answer and self.assign(picon, channel, target), MessageBox, question,
				MessageBox.TYPE_YESNO, default=False)
		else:
			self.assign(picon, channel, target)

	def assign(self, picon, channel, target):
		"""Rename the unused picon to the service reference name of the channel (noted for undo in the bouquet picon
		editor, an own picon afterwards)."""
		source, path = join(self.piconfolder, picon), join(self.piconfolder, target)
		recorded = recordChange(self.piconfolder, _("Assign picon") + f": {picon} -> {channel[1] or target}", [target, picon])
		try:
			replace(source, path)  # a symlink is moved as a link (relative links stay in the folder)
		except OSError as e:
			if recorded:
				undoLast(self.piconfolder)
			self.session.open(MessageBox, _("Error saving %s") % path + f"\n{e}", MessageBox.TYPE_ERROR)
			return
		setProtected(self.piconfolder, target)
		log(f"picon remover: {picon} -> {target} ({channel[1]})")
		if self.missing:
			self.missing.pop(refKey(channel[0]), None)
		self.unused_picons_list.remove(picon)
		self._update_ui()
		self.session.open(MessageBox, _("%(picon)s is the picon of %(channel)s now.") % {"picon": picon, "channel": channel[1] or target}, MessageBox.TYPE_INFO, timeout=3)

	def showPic(self):
		current_index = self["list"].l.getCurrentSelectionIndex()
		path = None
		if 0 <= current_index < len(self.unused_picons_list):
			path = join(self.piconfolder, self.unused_picons_list[current_index])
		showPiconPixmap(self["picon"], path)


def overviewBouquets():
	"""[(bouquet name, radio, [(serviceref, servicename)])] of the TV bouquets and then the radio bouquets, every
	channel once per bouquet (markers left out, sub bouquets and alternatives like the picon renderer)."""
	bouquets = []
	for radio, refs in ((False, getTVBouquets()), (True, getRadioBouquets())):
		for bouquet in refs:
			if not bouquet or not bouquet[0]:
				continue
			seen = set()
			services = []
			for serviceref, servicename in iterBouquetServices(bouquet[0], False):
				key = refKey(serviceref)
				if key not in seen:
					seen.add(key)
					services.append((serviceref, cleanServiceName(servicename)))
			bouquets.append((bouquet[1] or "?", radio, services))
	return bouquets


def overviewChannels(bouquets=None):
	"""(serviceref, servicename, bouquet name) of the channels of all TV and radio bouquets, each once (its first bouquet)."""
	channels = []
	seen = set()
	for name, _radio, services in overviewBouquets() if bouquets is None else bouquets:
		for serviceref, servicename in services:
			key = refKey(serviceref)
			if key not in seen:
				seen.add(key)
				channels.append((serviceref, servicename, name))
	return channels


def allChannels():
	"""overviewChannels() and after them every other TV and radio channel of the channel list (lamedb), those without a
	bouquet name."""
	channels = overviewChannels()
	seen = {refKey(x[0]) for x in channels}
	for types in (service_types_tv, service_types_radio):
		for serviceref, servicename in getServiceList(types + " ORDER BY name"):
			key = refKey(serviceref)
			if key not in seen:
				seen.add(key)
				channels.append((serviceref, cleanServiceName(servicename), ""))
	return channels


def folderFiles(folder):
	"""(names of the files of the folder, names of its symlinks); a symlink to a file that is gone counts as no file
	(the renderers show no picon for it)."""
	files, links = set(), set()
	if isdir(folder):
		with scandir(folder) as entries:
			for entry in entries:
				if entry.is_symlink():
					if not exists(entry.path):
						continue
					links.add(entry.name)
				files.add(entry.name)
	return files, links


def piconKind(fileName, servicename):
	"""The name format of a picon file for the bouquet picon editor."""
	if isRefPicon(fileName):
		return _("Service reference")
	name = cleanServiceName(servicename)
	if fileName == VTiName(name):
		return _("VTi name")
	utf8Name, legacyName = _snpNames(name)
	if fileName[:-4] == utf8Name and utf8Name != legacyName:
		return _("Service name UTF-8 (utf8snp)")
	return _("Service name (SNP)")


def convertPicons(folder, rows, fmt, useLinks, progress=None, cancelled=None):
	"""Save the picon every channel shows in the name format fmt ("ref", "snp", "utf8", "vti") and remove the picon
	files that are not needed any more: the old names and, for a name format, the service reference picons of
	the channels (the renderers look for them first). rows: (serviceref, servicename, bouquet, picon file).
	With useLinks a picon several channels share is copied once, the other channels get a symlink to it.
	Returns (picons written, files removed, errors) (runs in a thread; progress(done, None, total) now and then,
	cancelled() stops it: the picons not saved yet stay as they are)."""
	keep = set()  # picon files the channels show afterwards
	noop = set()  # files a channel already shows with the right name: never overwritten
	plan = []
	removeNames = set()
	for serviceref, servicename, _bouquet, picon in rows:
		if not picon:
			continue
		shared = sharedRef(serviceref)
		if shared and isRefPicon(picon):  # the picon of every IPTV channel without ids: not the picon of this one
			removeNames.add(picon)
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
		if fmt != "ref" or shared:
			removeNames.update(f"{x}.png" for x in piconRefNames(serviceref))
	count = errors = 0
	# a source that is the target of another channel too ("zdf.png" of ZDF HD, the new name of ZDF) would be
	# overwritten before it is copied: those are copied away first and read from there
	targets = {target for _source, target in plan}
	targetIds = {x for x in (fileId(join(folder, x)) for x in targets) if x}
	snapshotDir = join(picon_tmp_dir, "convert")
	snapshots = {}
	for source in sorted({source for source, _target in plan}):
		if source in targets or fileId(join(folder, source)) in targetIds:
			try:
				makedirs(snapshotDir, exist_ok=True)
				snapshots[source] = copy2(join(folder, source), join(snapshotDir, source))
			except OSError:
				logError(f"copying {source} away before the conversion")
				plan = [x for x in plan if x[0] != source]  # not converted, the picon stays
				keep.add(source)
				errors += 1
	written = {}  # source file -> the first file written from it
	done = set()
	for index, (source, target) in enumerate(plan):
		if cancelled and cancelled():
			# nothing is removed; a picon not renamed yet whose file got the picon of another channel comes back
			keep.update(removeNames)
			for name in sorted({x for x, _target in plan[index:] if x in done and x in snapshots}):
				try:
					copy2(snapshots[name], join(folder, name))
				except OSError:
					logError(f"restoring {name} after the cancelled conversion")
					errors += 1
			break
		if progress and index % 25 == 0:
			progress(index, None, len(plan))
		if target in done or target in noop:
			continue
		done.add(target)
		sourcePath, targetPath = snapshots.get(source, join(folder, source)), join(folder, target)
		if useLinks and source in written:
			ok = linkPicon(join(folder, written[source]), targetPath) or islink(targetPath) or samePicon(targetPath, sourcePath)
		else:
			ok = copyPicon(sourcePath, targetPath)
			if ok:
				written.setdefault(source, target)
				log(f"copied     {source} -> {target}")
		if ok:
			count += 1
		else:
			keep.add(source)  # not converted: the picon stays
			errors += 1
	# the files the kept names are (a kept symlink: its target): also the same file under another case on FAT
	keepIds = {x for x in (fileId(join(folder, name)) for name in keep) if x}
	removed = 0
	for name in sorted(removeNames - keep):
		path = join(folder, name)
		if not (exists(path) or islink(path)):
			continue
		if not islink(path) and fileId(path) in keepIds:  # a kept picon itself or the target of a kept symlink
			continue
		try:
			remove(path)
			removed += 1
			log(f"removed    {name} (renamed)")
		except OSError as e:
			print(f"[PiconManager] Error removing {path}: {e}")
			logError(f"removing {path}")
			errors += 1
	if snapshots:
		rmtree(snapshotDir, ignore_errors=True)
	log(f"----- picons saved as {fmt}: {count} written, {removed} removed, {errors} errors")
	return count, removed, errors


PNG_CHANNELS = {0: 1, 2: 3, 3: 0, 4: 2, 6: 4}  # PNG color type: channels (0: palette, the bit depth of its index)


def piconFileInfo(path):
	"""Size, color depth and file size of a PNG picon from its header ("220x132, 32 bit, 12.3 KB"), "" when it is no PNG."""
	info = pngInfo(path)
	try:
		size = getsize(path)
	except OSError:
		return ""
	if not info:
		return ""
	width, height, bits, colorType = info
	channels = PNG_CHANNELS.get(colorType)
	depth = "" if channels is None else f"{bits * channels if channels else bits} bit"  # palette: 1, 2, 4 or 8 bit
	return ", ".join(x for x in (f"{width}x{height}", depth, f"{size / 1024:.1f} KB") if x)


def folderPiconSize(folder):
	"""The size most picons of a folder have (PNG headers of up to 30 picons), None for a folder without picons."""
	sizes = Counter()
	with suppress(OSError):
		for name in listdir(folder):
			if len(sizes) > 30 or sum(sizes.values()) >= 30:
				break
			if name.endswith(".png") and not name.startswith("."):
				size = pngHeader(join(folder, name))
				if size:
					sizes[size] += 1
	return sizes.most_common(1)[0][0] if sizes else None


LOGO_DEADLINE = 15  # seconds for one channel logo in all
LOGO_MAX_BYTES = 2 * 1024 * 1024


class LogoCancelled(Exception):
	pass


class DownloadCancelled(Exception):
	pass


def fetchLogo(url, cancelled=None):
	"""fetchData() for a channel logo: at most LOGO_DEADLINE seconds and LOGO_MAX_BYTES in all (the timeouts of
	requests are per read: a server sending slowly held one logo, and so the end of all, for a minute); raises
	LogoCancelled when cancelled() gets true meanwhile (runs in a thread). read1() of urllib3 2 gives what one
	receive brought (iter_content() waits for a whole chunk: 1 byte a second never fills it), so the deadline and the
	cancel are checked after every receive, at most the read timeout apart."""
	deadline = monotonic() + LOGO_DEADLINE
	data = bytearray()
	with httpSession().get(url, timeout=(3.05, 5), stream=True) as response:
		response.raise_for_status()
		raw = response.raw
		chunks = iter(lambda: raw.read1(65536, decode_content=True), b"") if hasattr(raw, "read1") else response.iter_content(16384)
		for chunk in chunks:
			data += chunk
			if cancelled and cancelled():
				raise LogoCancelled()
			if len(data) > LOGO_MAX_BYTES:
				raise ValueError("more than 2 MB")
			if monotonic() > deadline:
				raise TimeoutError(f"more than {LOGO_DEADLINE} s")
	return bytes(data)


def loadIptvLogos(folder, rows, style, progress=None, cancelled=None, protected=frozenset()):
	"""Save the logos of the IPTV channels rows (serviceref, servicename, ...) of Xtream Codes providers as their
	service reference picons, in the picon style; other channels are skipped, and own picons (protected:
	overviewtools.downloadProtected). One request per provider account (the logos of all its streams), then 4 logos
	at a time. Returns {"channels", "accounts", "loaded", "nologo", "failed", "skipped"}; progress(done, total) is
	called from the worker threads, the logos left when cancelled() gets true are skipped (runs in a thread)."""
	accounts = {}  # account: [(row, stream id)]
	for row in rows:
		stream = xtreamStream(row[0])
		if stream:
			accounts.setdefault(stream[0], []).append((row, stream[1]))
	result = {"channels": sum(len(x) for x in accounts.values()), "accounts": len(accounts), "loaded": 0, "nologo": 0, "failed": 0, "skipped": 0}
	if not accounts:
		return result
	size = pixelSize(style.size) or folderPiconSize(folder) or (220, 132)
	tasks = []
	for account, channels in accounts.items():
		try:
			logos = parseStreams(fetchData(apiUrl(account)))
		except Exception as e:  # never the URL in the log: it holds the account
			log(f"iptv logos: {accountLabel(account)}: the stream list could not be loaded ({type(e).__name__})")
			result["failed"] += len(channels)
			continue
		log(f"iptv logos: {accountLabel(account)}: {len(logos)} streams with a logo, {len(channels)} channels")
		for row, streamId in channels:
			if streamId in logos:
				tasks.append((row, logos[streamId]))
			else:
				result["nologo"] += 1

	def load(task):
		row, icon = task
		if cancelled and cancelled():
			return "skipped"
		icon = wikimediaThumb(icon)
		target = piconTargetName("ref", row[0], row[1])
		if not target:
			return "failed"
		if target.lower() in protected:
			return "skipped"
		path = join(folder, target)
		tmp = f"{path}.{get_ident()}.iptv"
		try:
			picon, transparent = logoPicon(fetchLogo(icon, cancelled), size, style.nowhite)
			if picon is None:
				log(f"iptv logo  {row[1]}: no image ({urlsplit(icon).netloc})")
				return "nologo"
			picon.save(tmp, "PNG")
			done = applyStyle(tmp, style, fetchData, transparent) if styleActive(style) else ""
			replace(tmp, path)  # a symlink at path is replaced, not the picon it points to
			log(f"iptv logo  {target} ({row[1]}) from {urlsplit(icon).netloc}" + (f": {done}" if done else ""))
			return "loaded"
		except LogoCancelled:
			return "skipped"
		except Exception as e:
			with suppress(OSError):
				remove(tmp)
			log(f"iptv logo  {row[1]}: failed ({type(e).__name__}{f' {e}' if isinstance(e, (ValueError, TimeoutError)) else ''}: {urlsplit(icon).netloc})")
			return "failed"

	shown = 0  # monotonic() of the last progress: at most 2 a second (one per logo flooded the GUI after a cancel)
	with ThreadPoolExecutor(max_workers=4) as pool:
		for index, outcome in enumerate(pool.map(load, tasks), 1):
			result[outcome] += 1
			if progress and (index == len(tasks) or monotonic() - shown >= 0.5):
				shown = monotonic()
				progress(index, len(tasks))
	return result


def stepOver(index, last, count):
	"""The row for a cursor that came from row last to the line between groups at index (count rows): the next one
	in the direction it went; from the first row to the last one or back is the wrap of the list, the direction
	is the other one then."""
	step = 1 if index >= last else -1
	if count > 1 and abs(index - last) == count - 1:  # between the first and the last row
		step = -step
	return index + step if 0 <= index + step < count else index - step


def piconLabel(picon):
	"""The name of a picon file as words ("das_erste-hd.png": "das erste hd")."""
	return sub(r"[_\-]+", " ", picon[:-4])


def nameScore(a, b):
	"""How alike two names are (0 ... 1), case and spaces left out."""
	return SequenceMatcher(None, _scoreKey(a), _scoreKey(b)).ratio()


def _scoreKey(name):
	return sub(r"[\s_.\-]", "", name.lower())


def bestScore(names, b):
	"""The index of the first of names with the highest nameScore(name, b) (as max() of them), -1 without names: b
	analysed once, the cheap upper bounds of difflib skip most names (thousands of picons in the picker)."""
	matcher = SequenceMatcher(None, "", _scoreKey(b))
	best, score = -1, -1.0
	for i, name in enumerate(names):
		matcher.set_seq1(_scoreKey(name))
		if matcher.real_quick_ratio() <= score or matcher.quick_ratio() <= score:
			continue
		ratio = matcher.ratio()
		if ratio > score:
			best, score = i, ratio
	return best


class PiconPickerScreen(Screen):
	"""Choose a picon for a channel: every picon of a folder with a preview, service reference picons with the names
	of the channels they belong to; the list starts at the picon whose name is most like the channel name. YELLOW
	shows another picon folder (the picons of another set). Closes with the path of the chosen picon (None:
	cancelled)."""
	skin = ScaledSkin(screenHeader("PiconPickerScreen", "Choose a picon") + """
		<widget name="list" position="20,54" size="700,570" itemHeight="36" font="Regular;24" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="info" position="745,320" size="400,310" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
""" + colorButtons(652, ("red", "green", "yellow"), widths=(200, 200, 240)) + """
	</screen>""")

	def __init__(self, session, folder, channelName, rows):
		Screen.__init__(self, session)
		self.folder = folder.rstrip("/") or "/"
		self.channelName = channelName or ""
		self.setTitle(_("Choose a picon for %s") % (channelName or "?"))
		self.owners = {}  # service reference picon file: the channels it belongs to (the same in every folder)
		for row in rows:
			for name in piconRefNames(row[0]):
				users = self.owners.setdefault(f"{name}.png", [])
				if row[1] and row[1] not in users:
					users.append(row[1])
		self.pickList = []  # (shown text, file name); not self.items: a Screen is a dict, closing it calls self.items()
		self["list"] = MenuList([])
		self["list"].onSelectionChanged.append(self.showCurrent)
		self["picon"] = Pixmap()
		self["info"] = Label()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["key_yellow"] = Label(_("Other picon folder"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": self.choose,
			"green": self.choose,
			"yellow": self.chooseFolder,
			"cancel": self.cancel,
			"red": self.cancel,
			"left": self.pageUp,
			"right": self.pageDown,
		}, -1)
		self.onLayoutFinish.append(self.start)

	def start(self):
		self.loadFolder(self.folder)

	def loadFolder(self, folder):
		"""Show the picons of folder, the cursor at the name most like the channel name."""
		self.folder = folder.rstrip("/") or "/"
		names = sorted(x for x in listdir(self.folder) if x.endswith(".png") and not x.startswith(".")) if isdir(self.folder) else []
		self.pickList = []
		for name in names:
			users = self.owners.get(name)
			self.pickList.append((f"{', '.join(users[:3])}{' ...' if len(users) > 3 else ''}  ({name})" if users else name[:-4], name))
		self.pickList.sort(key=lambda x: x[0].lower())
		self["list"].setList([x[0] for x in self.pickList])
		if self.pickList and self.channelName:
			best = bestScore([x[0].split("  (")[0] for x in self.pickList], self.channelName)
			self["list"].moveToIndex(best)
		self.showCurrent()

	def chooseFolder(self):
		"""The picon folders of the image, the folders with a set and the usual folders that hold picons, or any folder."""
		folders = []
		for path in [self.folder] + imagePiconPaths() + updateFolders() + [piconFolder()] + list(PICON_PATHS):
			path = (path or "").rstrip("/")
			if path and isdir(path) and realpath(path) not in (realpath(x) for x in folders):
				folders.append(path)
		choices = []
		for path in folders:
			with suppress(OSError):
				count = sum(1 for x in listdir(path) if x.endswith(".png") and not x.startswith("."))
				if count or path == self.folder:
					choices.append((f"{path} ({count})", path))
		choices.append((_("Other folder ..."), None))
		self.session.openWithCallback(self.folderChosen, ChoiceBox, title=_("Picon folder"), list=choices)

	def folderChosen(self, answer):
		if not answer:
			return
		if answer[1]:
			self.loadFolder(answer[1])
		else:
			self.session.openWithCallback(lambda path: path and self.loadFolder(path), PiconManagerFolderScreen, self.folder)

	def pageUp(self):
		self["list"].pageUp()

	def pageDown(self):
		self["list"].pageDown()

	def current(self):
		index = self["list"].getSelectedIndex() if self.pickList else -1
		return self.pickList[index][1] if 0 <= index < len(self.pickList) else None

	def showCurrent(self):
		name = self.current()
		path = join(self.folder, name) if name else None
		lines = [_("Picon folder: ") + self.folder, ""]
		if name:
			lines.append(name)
			info = piconFileInfo(path)
			if info:
				lines.append(_("Size: ") + info)
			if islink(path):
				with suppress(OSError):
					lines.append(f"  -> {readlink(path)}")
		lines += ["", _("LEFT / RIGHT: page")]
		self["info"].setText("\n".join(lines))
		showPiconPixmap(self["picon"], path)

	def choose(self):
		name = self.current()
		if name:
			self.close(realpath(join(self.folder, name)))

	def cancel(self):
		self.close(None)


def sourceCandidates(folder, serviceref, servicename):
	"""(source, url) of the picon of a channel in the sources the plugin knows: the set of the picon folder (picon
	server), the PiconBrowser variants (the width of the folder first), PiconsUpdater and OwnerPlugins (runs in a thread)."""
	refName = piconRefName(serviceref)
	name = cleanServiceName(servicename)
	hasName = bool(validName(servicename))
	snpNames = piconSnpNames(name) if hasName else []
	candidates = []
	sets = folderSets(folder)[::-1]  # the sets of the picon folder, the newest first
	if len(sets) > 1:  # the set the channel gets its picon from first (the newest set with one of its bouquets)
		key = refKey(serviceref)
		owner = next((x for x in sets if x["bouquets"] is None or key in bouquetFileRefs((".tv", ".radio"), only=set(x["bouquets"]))), None)
		if owner is not None:
			sets.remove(owner)
			sets.insert(0, owner)
	for entry in sets:
		setUrl = entry["url"].partition("#")[0].rstrip("/")
		if setUrl and entry["mode"] != MODE_LOGO:
			names = [refName] if refName else []
			if entry["mode"] != MODE_REF and hasName:
				names += snpNames[:2] + [VTiName(name)[:-4]]
			label = entry["name"] or _("Set of the picon folder")
			candidates += [(label, f"{setUrl}/{quote(x)}.png") for x in dict.fromkeys(names) if x and (label, f"{setUrl}/{quote(x)}.png") not in candidates]
	folderSize = folderPiconSize(folder)
	try:
		pbSets = sorted(loadPbSets(), key=lambda x: not (folderSize and x[2].startswith(f"{folderSize[0]}x")))
	except Exception as e:
		log(f"sources: PiconBrowser sets: {e}")
		pbSets = []
	logoSources = [(pbNames, [(f"{PB_CREATOR} {x[0]}", x[1]) for x in pbSets]), (puNames, [(PU_GROUP, PU_URL)]), (opNames, [(f"{OP_GROUP} SNP", OP_URL)])]
	for names, sets in logoSources:
		if not sets:
			continue
		try:
			names.load(names.dirUrl if names.dirUrl in {x[1] for x in sets} else sets[0][1], fetchData)
		except Exception as e:
			log(f"sources: {sets[0][0]}: the names could not be loaded ({e})")
			continue
		logo = (names.byRef(refName) if refName else None) or names.byName(snpNames)
		if logo:
			candidates += [(label, f"{dirUrl}/{quote(logo)}.png") for label, dirUrl in sets]
	seen = set()
	return [(label, url) for label, url in candidates if not (url in seen or seen.add(url))]


def loadSourcePicons(folder, serviceref, servicename, style, tmpDir, cancelled=None):
	"""The picon of a channel in all sources, in the picon style and the picon size of the folder: [(source, url,
	file, original size or None)] in the order of sourceCandidates() (runs in a thread)."""
	candidates = sourceCandidates(folder, serviceref, servicename)
	size = pixelSize(style.size) or folderPiconSize(folder)
	makedirs(tmpDir, exist_ok=True)
	stamp = uuid4().hex[:8]  # new file names: the pixmaps are read again

	def load(item):
		index, (label, url) = item
		if cancelled and cancelled():
			return None
		path = join(tmpDir, f"source_{stamp}_{index}.png")
		try:
			ok = previewJob(url, path, style)[0]
		except Exception as e:
			log(f"sources: {url}: {e}")
			ok = False
		if not ok:
			return None
		original = fitPicon(path, size) if size else None  # the size in the source when it was scaled
		return label, url, path, original

	with ThreadPoolExecutor(max_workers=4) as pool:
		results = [x for x in pool.map(load, enumerate(candidates)) if x]
	log(f"sources: {servicename}: {len(results)} of {len(candidates)} picons found")
	return results


def ownPictureJob(source, path, size, style, styled):
	"""A picture of your own (PNG, JPG ...) as a picon of size at path, with the picon style when styled: a note for
	the screen, None when it is no picture (runs in a thread)."""
	with open(source, "rb") as f:
		data = f.read(LOGO_MAX_BYTES * 4 + 1)
	if len(data) > LOGO_MAX_BYTES * 4:
		raise ValueError("more than 8 MB")
	picon, transparent = ownPicon(data, size, style.nowhite)
	if picon is None:
		return None
	picon.save(path, "PNG")
	done = applyStyle(path, style, fetchData, transparent) if styled and styleActive(style) else ""
	return done


def restyleJob(source, path, style, size):
	"""The picon file source with the picon style at path (and in the picon size of the folder): a note (runs in a thread)."""
	copy2(source, path)
	done = applyStyle(path, style, fetchData)
	if size and style.size not in SIZES:
		fitPicon(path, size)
	return done


_textFont = []  # the font file of the text picons (looked up once)


def textFont():
	"""The font file of the text picons: the one of the settings, else a bold sans font of the image."""
	chosen = config.plugins.piconmanager.text_font.value
	if chosen and isfile(chosen):
		return chosen
	if not _textFont:
		_textFont.append(findFont((resolveFilename(SCOPE_FONTS),) + FONT_DIRS))
		log(f"text picons: font {_textFont[0] or 'of Pillow'}")
	return _textFont[0]


def textColor(style, size, styled=True):
	"""The colour of the text of a text picon: the one of the settings, else light on a dark background of the
	picon style (and on the skin), dark on a light one."""
	value = config.plugins.piconmanager.text_color.value
	if value:
		return rgb(value)
	return LIGHT if not (styled and styleActive(style)) or backgroundDark(style, size[0], size[1], fetchData) else DARK


def textPiconJob(name, path, size, style, styled=True, color=None):
	"""The channel name as a picon of size at path, with the picon style when styled, in color (None: textColor()):
	a note for the log, None without a name (runs in a thread).
	The file time is OLD_FILE_TIME: a download replaces the text picon when the set has a picon for the channel (an
	older file than the one of the server, see downloadJob; it is no own picon)."""
	pm = config.plugins.piconmanager
	styled = styled and styleActive(style)
	if color is None:
		color = textColor(style, size, styled)
	name = cleanServiceName(name)
	weight = pm.text_weight.value
	look = Look(pm.text_outline.value, "bold" in weight, "italic" in weight, pm.text_underline.value, pm.text_shadow.value)
	logo = textLogo(name.upper() if pm.text_case.value == "upper" else name, size, color, textFont(), look, int(pm.text_lines.value),
		int(pm.text_size.value) / 100.0)
	if logo is None:
		return None
	logo.save(path, "PNG")
	done = applyStyle(path, style, fetchData, True) if styled else ""
	utime(path, (OLD_FILE_TIME, OLD_FILE_TIME))
	return done


def makeTextPicons(folder, rows, style, progress=None, cancelled=None):
	"""Text picons (service reference names, in the picon style) for the channels rows (serviceref, servicename,
	...), one per picon name. Returns {"made", "failed", "skipped"}; progress(done, total) (runs in a thread)."""
	size = pixelSize(style.size) or folderPiconSize(folder) or (220, 132)
	result = {"made": 0, "failed": 0, "skipped": 0}
	color = textColor(style, size)  # the background is the same for all of them
	targets = {}
	for row in rows:
		target = piconTargetName("ref", row[0], row[1])
		if target and target not in targets and validName(row[1]):
			targets[target] = row[1]
	shown = 0
	for index, (target, name) in enumerate(sorted(targets.items()), 1):
		if cancelled and cancelled():
			result["skipped"] += 1
			continue
		path = join(folder, target)
		tmp = f"{path}.{get_ident()}.text"
		try:
			done = textPiconJob(name, tmp, size, style, color=color)
			if done is None:
				result["failed"] += 1
				continue
			replace(tmp, path)  # a symlink at path is replaced, not the picon it points to
			log(f"text picon {target} ({name})" + (f": {done}" if done else ""))
			result["made"] += 1
		except Exception as e:
			with suppress(OSError):
				remove(tmp)
			log(f"text picon {target} ({name}): failed ({e})")
			result["failed"] += 1
		if progress and (index == len(targets) or monotonic() - shown >= 0.5):
			shown = monotonic()
			progress(index, len(targets))
	return result


def setGroupsJob(folder, progress=None, cancelled=None):
	"""(size, picons of the set, groups) of the picons of folder: the groups of picons with the same colours along
	their edges (groupPicons), the largest first; raises NoBackground (runs in a thread)."""
	size, files, total = samplePicons(folder, GROUP_MAX)
	if not files:
		raise NoBackground(_("no picons"))
	groups = groupPicons(files, size, cancelled, progress)
	log(f"set background {folder}: {len(files)} of {total} picons, groups {[len(x[0]) for x in groups]}")
	return size, total, groups


def setBackgroundJob(folder, size, total, files, group=0, progress=None, cancelled=None):
	"""The background of the picon files of size (of a group, number group of a set with several) as a graphic of
	your own: (file name, picons of the set, picons looked at, share filled from the neighbours); raises NoBackground
	(runs in a thread)."""
	files = spreadFiles(files)
	image, filled = extractBackground(files, size, cancelled, progress)
	name = backgroundName(folder, size, group)
	target = GRAPHIC_DIRS["backgrounds"][0]
	makedirs(target, exist_ok=True)
	path = join(target, name)
	tmp = f"{path}.{get_ident()}.part"
	try:
		image.save(tmp, "PNG")
		replace(tmp, path)
	finally:
		with suppress(OSError):
			remove(tmp)
	log(f"set background {path} from {len(files)} of {total} picons of {folder} ({size[0]}x{size[1]}), {filled:.0%} filled from the neighbours")
	return name, total, len(files), filled


GROUP_TILES = ((740, 70), (944, 70), (740, 198), (944, 198))  # BackgroundGroupScreen: 4 picons of the marked group


class BackgroundGroupScreen(Screen):
	"""The picons of a set have different backgrounds: the groups of picons with the same colours along their edges
	(setGroupsJob), 4 picons of the marked one beside the list. Closes with the index of the chosen group (None:
	cancelled)."""
	skin = ScaledSkin(screenHeader("BackgroundGroupScreen", "Choose the background") + """
		<widget name="list" position="20,54" size="700,570" itemHeight="36" font="Regular;24" transparent="1" scrollbarMode="showOnDemand" />
		""" + "\n\t\t".join(f'<eLabel position="{x},{y}" size="196,118" backgroundColor="#00202020" zPosition="2" />\n\t\t'
			f'<widget name="tile{i}" position="{x},{y}" size="196,118" zPosition="3" transparent="1" alphatest="blend" />' for i, (x, y) in enumerate(GROUP_TILES)) + """
		<widget name="info" position="745,334" size="400,290" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	def __init__(self, session, groups):
		Screen.__init__(self, session)
		self.groups = groups
		self.setTitle(_("Choose the background"))
		self["list"] = MenuList([_("Group %(index)d: %(count)d picons") % {"index": i + 1, "count": len(files)} + "  #{:02X}{:02X}{:02X}".format(*colour[:3])
			for i, (files, colour) in enumerate(groups)])
		self["list"].onSelectionChanged.append(self.showGroup)
		for i in range(len(GROUP_TILES)):
			self[f"tile{i}"] = Pixmap()
		self["info"] = Label(_("The picons of the set have different backgrounds. Choose the group whose background is to be taken: the picons beside are examples of the marked group."))
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.choose,
			"green": self.choose,
			"cancel": self.cancel,
			"red": self.cancel,
		}, -1)
		self.onLayoutFinish.append(self.showGroup)

	def showGroup(self):
		index = self["list"].getSelectedIndex()
		files = spreadFiles(self.groups[index][0], len(GROUP_TILES)) if 0 <= index < len(self.groups) else []
		for i in range(len(GROUP_TILES)):
			showPiconPixmap(self[f"tile{i}"], files[i] if i < len(files) else None)

	def choose(self):
		self.close(self["list"].getSelectedIndex())

	def cancel(self):
		self.close(None)


piconClipboard = {}  # the picon the bouquet picon editor copied (RED): path, channel name; kept while enigma2 runs
pictureFolder = ["/media/"]  # the folder of the last picture of your own (kept while enigma2 runs)


SOURCE_GRIDS = (1, 4, 9, 16)  # PiconSourcesScreen, key 0: one picon, 2 x 2, 3 x 3 or 4 x 4 picons


def sourceTiles():
	"""Skin of the multi view of PiconSourcesScreen in the place of the big picon: per tile the frame of the marked
	one, the dark ground, the picon and the source below it."""
	parts = []
	for count, cols, w, h in ((4, 2, 280, 168), (9, 3, 184, 110), (16, 4, 138, 83)):
		gap = (600 - cols * w) // (cols - 1)
		font = 18 if cols < 4 else 16
		for i in range(count):
			x, y = 40 + (i % cols) * (w + gap), 84 + (i // cols) * (h + 44)
			parts.append(f'<widget name="tileframe{count}_{i}" position="{x - 4},{y - 4}" size="{w + 8},{h + 8}" backgroundColor="#00fba207" zPosition="1" />')
			parts.append(f'<widget name="tileback{count}_{i}" position="{x},{y}" size="{w},{h}" backgroundColor="#00202020" zPosition="2" />')
			parts.append(f'<widget name="tile{count}_{i}" position="{x},{y}" size="{w},{h}" zPosition="3" transparent="1" alphatest="blend" />')
			parts.append(f'<widget name="tilename{count}_{i}" position="{x - 4},{y + h + 6}" size="{w + 8},26" font="Regular;{font}" foregroundColor="#00f8f2e6" '
				'transparent="1" halign="center" noWrap="1" zPosition="3" />')
	return "\n\t\t".join(parts)


def tileLabel(label):
	"""The short name of a source under its tile: the set name of a picon list line, a PiconBrowser set without the
	creator (the info beside shows the whole name)."""
	parts = label.split(" | ")
	if len(parts) > 2:
		return parts[1]
	if label.startswith(f"{PB_CREATOR} "):
		return label[len(PB_CREATOR) + 1:]
	return label


class PiconSourcesScreen(Screen):
	"""The picon of a channel in every source the plugin knows (the set of the picon folder, the PiconBrowser variants,
	PiconsUpdater, OwnerPlugins), in the picon style: LEFT / RIGHT or YELLOW page through them, 0 shows 4, 9 or 16
	of them side by side (UP / DOWN: the row above / below), BLUE chooses a picon style for this picon only, GREEN takes
	the shown (marked) one. Closes with the path of the chosen picon (None: cancelled)."""
	skin = ScaledSkin(screenHeader("PiconSourcesScreen", "Picons of all sources") + """
		<widget name="channel" position="20,14" size="700,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" noWrap="1" />
		<widget name="frame" position="38,78" size="604,364" backgroundColor="#00f8f2e6" zPosition="1" />
		<widget name="back" position="40,80" size="600,360" backgroundColor="#00202020" zPosition="2" />
		<widget name="picon" position="40,80" size="600,360" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="count" position="40,450" size="600,36" font="Regular;26" foregroundColor="#00fba207" transparent="1" halign="center" zPosition="3" />
		<widget name="info" position="670,80" size="470,540" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
		""" + sourceTiles() + """
""" + colorButtons(652, ("red", "green", "yellow", "blue"), step=225) + """
		<ePixmap position="935,653" size="47,30" zPosition="3" pixmap="{pic}button_0.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_0" position="987,652" size="165,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
	</screen>""")

	def __init__(self, session, folder, row):
		Screen.__init__(self, session)
		self.folder = folder
		self.row = row
		self.closed = False
		self.onClose.append(self.setClosed)
		self.picons = None  # [(source, url, file, original size)], None while they load
		self.index = 0
		self.tmpDir = join(picon_tmp_dir, "sources")
		self.style = currentStyle()  # BLUE: another style for this picon
		self.styleValues = None  # PiconStyleScreen.lastValues of that style
		self.grid = 1  # key 0: picons side by side (SOURCE_GRIDS)
		self.setTitle(_("Picons of all sources"))
		self["channel"] = Label(row[1] or "")
		self["frame"] = Label("")
		self["back"] = Label("")
		self["picon"] = Pixmap()
		for count in SOURCE_GRIDS[1:]:
			for i in range(count):
				for kind in ("tileframe", "tileback", "tilename"):
					self[f"{kind}{count}_{i}"] = Label("")
				self[f"tile{count}_{i}"] = Pixmap()
		self["key_0"] = Label(_("Multi view"))
		self["count"] = Label(_("Please wait..."))
		self["info"] = Label(_("The picon of the channel is looked up in the set of the picon folder, the PiconBrowser sets, the PiconsUpdater and the OwnerPlugins logos."))
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Save"))
		self["key_yellow"] = Label(_("Next picon"))
		self["key_blue"] = Label(_("Picon style"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": self.choose,
			"green": self.choose,
			"cancel": self.cancel,
			"red": self.cancel,
			"yellow": lambda: self.page(1),
			"blue": self.chooseStyle,
			"left": lambda: self.page(-1),
			"right": lambda: self.page(1),
			"up": lambda: self.page(-self.columns()),
			"down": lambda: self.page(self.columns()),
		}, -1)
		self["gridActions"] = ActionMap(["NumberActions"], {"0": self.toggleGrid}, -1)
		self.onLayoutFinish.append(self.hideTiles)
		self.onLayoutFinish.append(self.start)

	def setClosed(self):
		self.closed = True
		rmtree(self.tmpDir, ignore_errors=True)

	def columns(self):
		return {4: 2, 9: 3, 16: 4}.get(self.grid, 1)

	def toggleGrid(self):
		self.grid = SOURCE_GRIDS[(SOURCE_GRIDS.index(self.grid) + 1) % len(SOURCE_GRIDS)]
		self["key_0"].setText(_("Single view") if self.grid > 1 else _("Multi view"))
		if self.picons is not None:
			self.showPicon()

	def hideTiles(self):
		for count in SOURCE_GRIDS[1:]:
			for i in range(count):
				for kind in ("tileframe", "tileback", "tilename", "tile"):
					self[f"{kind}{count}_{i}"].hide()

	def start(self):
		self["picon"].hide()
		self.picons = None
		rmtree(self.tmpDir, ignore_errors=True)
		d = threads.deferToThread(loadSourcePicons, self.folder, self.row[0], self.row[1], self.style, self.tmpDir, lambda: self.closed)
		d.addCallbacks(self.loaded, self.failed)

	def chooseStyle(self):
		"""BLUE: a picon style for this picon only (the settings stay as they are); the picons load again with it."""
		if self.picons is None:
			return
		url = self.picons[self.index][1] if self.picons else None
		self.session.openWithCallback(self.styleChosen, PiconStyleScreen, (url, None, ""), oneOff=True, startValues=self.styleValues)

	def styleChosen(self, style):
		if style is not None and not self.closed:
			self.style = style
			self.styleValues = PiconStyleScreen.lastValues
			self["count"].setText(_("Please wait..."))
			self.start()

	def failed(self, failure):
		log(f"ERROR sources: {failure.getTraceback()}")
		if not self.closed:
			self.picons = []
			self["count"].setText(_("No picon found for this channel."))

	def loaded(self, picons):
		if self.closed:
			return
		self.picons = picons
		self.index = 0
		self.showPicon()

	def page(self, step):
		if self.picons:
			self.index = (self.index + step) % len(self.picons)
			self.showPicon()

	def showPicon(self):
		self.hideTiles()
		single = self.grid == 1 or not self.picons
		for name in ("frame", "back", "count"):
			if single:
				self[name].show()
			else:
				self[name].hide()
		if not self.picons:
			self["count"].setText(_("No picon found for this channel."))
			self["picon"].hide()
			return
		source, url, path, original = self.picons[self.index]
		position = f"{self.index + 1} / {len(self.picons)}"
		self["count"].setText(position)
		lines = [_("Source:") + f" {source}", unquote(url.rsplit("/", 1)[-1])]
		if not single:
			lines.insert(0, position)
		info = piconFileInfo(path)
		if info:
			lines.append(_("Size: ") + info)
		if original:
			lines.append(_("Scaled from %s to the picon size of the folder") % f"{original[0]}x{original[1]}")
		lines += ["", _("Picon style:") + " " + styleSummary(self.style), "", _("GREEN saves this picon for the channel as your own picon: downloads do not replace it."), "",
			_("LEFT / RIGHT: page")]
		self["info"].setText("\n".join(lines))
		if single:
			showPiconPixmap(self["picon"], path)
			return
		self["picon"].hide()
		first = self.index - self.index % self.grid
		for i, item in enumerate(self.picons[first:first + self.grid]):
			self[f"tileback{self.grid}_{i}"].show()
			self[f"tilename{self.grid}_{i}"].setText(tileLabel(item[0]))
			self[f"tilename{self.grid}_{i}"].show()
			showPiconPixmap(self[f"tile{self.grid}_{i}"], item[2])
			if first + i == self.index:
				self[f"tileframe{self.grid}_{i}"].show()

	def choose(self):
		"""Close with the shown picon; a copy outside the temp folder of the screen (it goes when the screen closes,
		before the callback saves the picon)."""
		if self.picons:
			source, url, path, _original = self.picons[self.index]
			chosen = join(picon_tmp_dir, "source_chosen.png")
			try:
				copy2(path, chosen)
			except OSError as e:
				self.session.open(MessageBox, _("Error: %s") % e, MessageBox.TYPE_ERROR)
				return
			self.close((source, url, chosen))

	def cancel(self):
		self.close(None)


class PiconCompareScreen(Screen):
	"""A picon before and after a change (the picon style, a picture of your own as picon); make(style, styled, path)
	writes the new picon to path in a thread and returns a note (None: no picture). YELLOW: with or without the picon
	style (when the caller allows it and there is a style), BLUE: a picon style for this picon only (preview: the
	picon file styleSource). choices: several pictures [(make, hint, styleSource)] (picon from the TV picture): LEFT /
	RIGHT goes from one to the other, the title counts them, the style chosen stays. Closes with the path of the new
	picon (None: cancelled)."""
	skin = ScaledSkin(screenHeader("PiconCompareScreen", "Before / after") + """
		<widget name="channel" position="20,14" size="700,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" noWrap="1" />
		<widget name="beforelabel" position="40,64" size="520,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" halign="center" zPosition="3" />
		<widget name="afterlabel" position="600,64" size="520,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" halign="center" zPosition="3" />
		<eLabel position="38,98" size="524,316" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="40,100" size="520,312" backgroundColor="#00202020" zPosition="2" />
		<eLabel position="598,98" size="524,316" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="600,100" size="520,312" backgroundColor="#00202020" zPosition="2" />
		<widget name="before" position="40,100" size="520,312" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="after" position="600,100" size="520,312" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="beforeinfo" position="40,420" size="520,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" halign="center" zPosition="3" />
		<widget name="afterinfo" position="600,420" size="520,30" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" halign="center" zPosition="3" />
		<widget name="info" position="40,465" size="1080,170" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), step=225, widths=(180,), widgets=("yellow",)) + """
		<widget name="ring_leftright" position="920,653" size="47,30" zPosition="3" pixmap="{pic}button_leftright.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_leftright" position="972,652" size="178,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
	</screen>""")

	def __init__(self, session, title, channel, before, make, hint="", canToggle=False, style=None, styleSource=None, styleValues=None, choices=None):
		Screen.__init__(self, session)
		self.choices = choices or [(make, hint, styleSource)]
		self.choice = 0
		self.baseTitle = title
		make, hint, styleSource = self.choices[0]
		self.styleValues = styleValues  # PiconStyleScreen.lastValues of style (BLUE goes on from it)
		self.styleChanged = False  # BLUE chose another style (the caller may keep it for the next picon)
		self.make = make
		self.beforePath = before
		self.hint = hint
		self.canToggle = canToggle
		self.style = style or currentStyle()
		self.styleSource = styleSource
		self.styled = True
		self.result = None
		self.counter = 0
		self.closed = False
		self.busy = False
		self.onClose.append(self.setClosed)
		self.setTitle(self.choiceTitle())
		self["channel"] = Label(channel or "")
		self["beforelabel"] = Label(_("Before"))
		self["afterlabel"] = Label(_("After"))
		self["before"] = Pixmap()
		self["after"] = Pixmap()
		self["beforeinfo"] = Label()
		self["afterinfo"] = Label()
		self["info"] = Label()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Save"))
		self["key_yellow"] = Label()
		self["ring_yellow"] = Pixmap()
		self["key_blue"] = Label(_("Picon style"))
		self["key_leftright"] = Label()
		self["ring_leftright"] = Pixmap()
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": self.save,
			"green": self.save,
			"cancel": self.cancel,
			"red": self.cancel,
			"yellow": self.toggle,
			"blue": self.chooseStyle,
			"left": lambda: self.otherChoice(-1),
			"right": lambda: self.otherChoice(1),
		}, -1)
		self.onLayoutFinish.append(self.start)

	def setClosed(self):
		self.closed = True

	def choiceTitle(self):
		count = len(self.choices)
		return f"{self.baseTitle} ({self.choice + 1}/{count})" if count > 1 else self.baseTitle

	def otherChoice(self, step):
		"""LEFT / RIGHT: the previous / next of several pictures (in a ring), with the style chosen so far."""
		if len(self.choices) < 2 or self.busy:
			return
		self.choice = (self.choice + step) % len(self.choices)
		self.make, self.hint, self.styleSource = self.choices[self.choice]
		self.setTitle(self.choiceTitle())
		self.update()

	def toggleable(self):
		return self.canToggle and styleActive(self.style)

	def showYellow(self):
		"""YELLOW only while it does something: with / without the style."""
		if self.toggleable():
			self["key_yellow"].setText(_("Without style") if self.styled else _("With style"))
			self["ring_yellow"].show()
		else:
			self["key_yellow"].setText("")
			self["ring_yellow"].hide()

	def showLeftRight(self):
		"""LEFT / RIGHT in the key bar only with several pictures."""
		several = len(self.choices) > 1
		self["key_leftright"].setText(_("Other finds") if several else "")
		(self["ring_leftright"].show if several else self["ring_leftright"].hide)()

	def start(self):
		self.showYellow()
		self.showLeftRight()
		if self.beforePath and showPiconPixmap(self["before"], self.beforePath):
			self["beforeinfo"].setText(piconFileInfo(self.beforePath))
		else:
			self["before"].hide()
			self["beforeinfo"].setText(_("no picon"))
		self.update()

	def update(self):
		self.busy = True
		self.counter += 1
		path = join(picon_tmp_dir, f"compare{self.counter % 2}.png")  # another file name: the pixmap is read again
		self["afterinfo"].setText(_("Please wait..."))
		self["after"].hide()
		with suppress(OSError):
			makedirs(picon_tmp_dir, exist_ok=True)
		d = threads.deferToThread(self.make, self.style, self.styled, path)
		d.addCallbacks(lambda note: self.made(path, note), self.failed)

	def made(self, path, note):
		if self.closed:
			return
		self.busy = False
		if note is None or not exists(path):
			self.result = None
			self["afterinfo"].setText(_("This file is no picture."))
			return
		self.result = path
		showPiconPixmap(self["after"], path)
		self["afterinfo"].setText(piconFileInfo(path))
		lines = [self.hint] if self.hint else []
		lines.append(_("Picon style:") + " " + (styleSummary(self.style) if self.styled else _("off")))
		if note:
			lines.append(note)
		self["info"].setText("\n".join(lines))

	def failed(self, failure):
		log(f"ERROR overview: {failure.getTraceback()}")
		if not self.closed:
			self.busy = False
			self.result = None
			self["afterinfo"].setText(_("Error: %s") % failure.getErrorMessage())

	def toggle(self):
		if self.toggleable() and not self.busy:
			self.styled = not self.styled
			self.showYellow()
			self.update()

	def chooseStyle(self):
		"""BLUE: a picon style for this picon only (the settings stay as they are)."""
		if not self.busy:
			self.session.openWithCallback(self.styleChosen, PiconStyleScreen, oneOff=True, previewFile=self.styleSource or self.beforePath,
				startValues=self.styleValues)

	def styleChosen(self, style):
		if style is not None and not self.closed:
			self.style = style
			self.styleValues = PiconStyleScreen.lastValues
			self.styleChanged = True
			self.styled = True
			self.showYellow()
			self.update()

	def save(self):
		if self.result and not self.busy:
			self.close(self.result)

	def cancel(self):
		self.close(None)


class PictureFileScreen(Screen):
	"""Choose a picture file of your own (PNG, JPG ...), e.g. on a USB stick, with a preview. Closes with its path
	(None: cancelled)."""
	skin = ScaledSkin(screenHeader("PictureFileScreen", "Picture of your own") + """
		<widget name="folder" position="20,14" size="700,30" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" noWrap="1" />
		<widget name="filelist" position="20,54" size="700,580" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="info" position="745,320" size="400,310" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	def __init__(self, session):
		Screen.__init__(self, session)
		self.setTitle(_("Picture of your own"))
		start = pictureFolder[0] if isdir(pictureFolder[0]) else "/media/"
		self["filelist"] = FileList(start, matchingPattern=r"(?i)^.*\.(png|jpe?g|gif|webp|bmp)$", inhibitMounts=False, showMountpoints=False)
		self["folder"] = Label()
		self["picon"] = Pixmap()
		self["info"] = Label()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": self.ok,
			"green": self.ok,
			"cancel": self.cancel,
			"red": self.cancel,
			"up": lambda: self.move("up"),
			"down": lambda: self.move("down"),
			"left": lambda: self.move("pageUp"),
			"right": lambda: self.move("pageDown"),
		}, -1)
		self.onLayoutFinish.append(self.showCurrent)

	def move(self, how):
		getattr(self["filelist"], how)()
		self.showCurrent()

	def selected(self):
		"""The path of the selected picture file, None for a folder."""
		filelist = self["filelist"]
		selection = filelist.getSelection()
		if not selection or not selection[0] or filelist.canDescent():
			return None
		name = selection[0]
		return name if name.startswith("/") else join(filelist.getCurrentDirectory() or "/", name)

	def showCurrent(self):
		filelist = self["filelist"]
		self["folder"].setText(filelist.getCurrentDirectory() or "")
		path = self.selected()
		lines = [_("Choose a picture (PNG, JPG ...), e.g. on a USB stick. It is scaled to the picon size of the folder.")]
		if path:
			lines += ["", basename(path)]
			info = piconFileInfo(path)
			if info:
				lines.append(_("Size: ") + info)
			elif isfile(path):
				lines.append(f"{getsize(path) / 1024:.1f} KB")
		self["info"].setText("\n".join(lines))
		if not (path and path.lower().endswith(".png") and showPiconPixmap(self["picon"], path)):
			self["picon"].hide()

	def ok(self):
		filelist = self["filelist"]
		if filelist.canDescent():
			filelist.descent()
			self.showCurrent()
			return
		path = self.selected()
		if path:
			pictureFolder[0] = dirname(path)
			self.close(path)

	def cancel(self):
		self.close(None)


class OverviewHeader:
	"""A bouquet line of the bouquet picon editor grouped by bouquets."""
	__slots__ = ("count", "missing", "name", "radio")

	def __init__(self, name, count, missing, radio):
		self.name, self.count, self.missing, self.radio = name, count, missing, radio


GRID_COLS, GRID_ROWS = 4, 3
GRID_TILES = GRID_COLS * GRID_ROWS


def overviewGrid():
	"""Skin of the grid view of the bouquet picon editor: 4 x 3 tiles (picon, name) and a frame around the selected one."""
	parts = []
	for i in range(GRID_TILES):
		x, y = 20 + (i % GRID_COLS) * 175, 58 + (i // GRID_COLS) * 192
		parts.append(f'<widget name="gtile{i}" position="{x + 7},{y + 14}" size="160,96" zPosition="3" transparent="1" alphatest="blend" />')
		parts.append(f'<widget name="gname{i}" position="{x + 4},{y + 114}" size="167,50" font="Regular;18" foregroundColor="#00f8f2e6" '
			'transparent="1" halign="center" valign="top" zPosition="3" />')
		for side, (fx, fy, fw, fh) in (("t", (1, 4, 173, 3)), ("b", (1, 167, 173, 3)), ("l", (1, 4, 3, 166)), ("r", (171, 4, 3, 166))):
			parts.append(f'<widget name="gframe{i}{side}" position="{x + fx},{y + fy}" size="{fw},{fh}" backgroundColor="#00fba207" zPosition="2" />')
	return "\n\t\t".join(parts)


class PiconOverviewScreen(Screen, HelpableScreen):
	"""The channels of all bouquets with the picon a picon renderer shows for them (service reference names with
	their fallbacks, service name / SNP names, VTi names), channels without picon in red; grouped by bouquets
	(EPG, setting) or as one list, as list or as grid of picons (0). A picon can be copied (RED) and saved for another
	channel (GREEN), also from another picon folder; BLUE deletes the picon of a channel; YELLOW: all channels, only
	those without picon, only odd picons. MENU: choose a picon of the folder, search the picon in all sources, the picon
	style for one picon, a picture of your own, own picons, undo, go to a bouquet, search a channel, IPTV logos, text
	picons (all picons in another name format: More of the main screen). Picons saved here are own picons: the downloads keep them (overviewtools)."""
	instance = None  # the open editor (no update of the picon folders meanwhile)
	closed = True  # see PiconManagerScreen.closed

	INFO_LINES = 9  # the lines the info field has room for
	skin = ScaledSkin(screenHeader("PiconOverviewScreen", "Bouquet picon editor") + """
		<widget name="piconpath" position="21,14" size="220,30" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="right" />
		<widget name="piconpath2" position="244,14" size="480,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" halign="left" noWrap="1" />
		<widget name="list" position="20,54" size="700,570" transparent="1" scrollbarMode="showOnDemand" />
		""" + overviewGrid() + """
		<widget name="picon" position="740,67" size="400,240" zPosition="3" transparent="1" borderWidth="0" borderColor="#00000000" alphatest="blend" />
		<widget name="info" position="745,320" size="400,250" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
		<widget name="count" position="745,575" size="400,60" font="Regular;22" foregroundColor="#00fff000" transparent="1" zPosition="3" halign="center" valign="center" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), x=10, step=217, widths=(180, 180, 180, 200), font=20) + """
		<ePixmap position="880,653" size="47,30" zPosition="3" pixmap="{pic}button_channel.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="935,653" size="47,30" zPosition="3" pixmap="{pic}button_0.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="990,653" size="47,30" zPosition="3" pixmap="{pic}button_epg.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="1045,653" size="47,30" zPosition="3" pixmap="{pic}button_menu.png" scale="1" transparent="1" alphatest="blend" />
		<ePixmap position="1100,653" size="47,30" zPosition="3" pixmap="{pic}button_help.png" scale="1" transparent="1" alphatest="blend" />
	</screen>""")

	FILTERS = ("all", "missing", "odd")

	def __init__(self, session, folder, startFilter="all", downloadMissing=None, startRef=None, startPictures=None):
		"""startFilter "download": only the channels of downloadMissing (refKeys: the download found no picon for
		them, they may still have an old one); YELLOW goes on with the other filters. startRef: the cursor starts at
		this channel (menu of the channel list, extensions menu). startPictures: logo files (picon from the TV picture)
		offered for the channel of startRef one after the other, like a picture of your own."""
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		self.closed = False
		self.onClose.append(self.setClosed)
		self.startKey = refKey(startRef) if startRef else None
		self.startPictures = list(startPictures or []) if startRef else []
		# switch to the channel under the cursor (setting): after a second of rest, the channel of before on exit
		self.zapTimer = enigma.eTimer()
		self.zapTimer.callback.append(self.zapNow)
		self.zapped = False
		self.serviceBefore = session.nav.getCurrentlyPlayingServiceOrGroup()
		self.folder = join(folder, "")
		self.bouquets = []  # (bouquet name, radio, [(serviceref, servicename)])
		self.channels = []
		self.rows = []  # (serviceref, servicename, bouquet, picon file or ""), every channel once
		self.rowByKey = {}  # refKey: row
		self.bouquetCount = {}  # refKey: the number of bouquets the channel is in
		self.listedRows = []  # rows and OverviewHeader lines of the list
		self.groupOf = []  # index of listedRows: index of the bouquet line above it (-1: none)
		self.downloadMissing = set(downloadMissing or ())
		self.filter = startFilter if startFilter in self.FILTERS or (startFilter == "download" and self.downloadMissing) else "all"
		self.grouped = config.plugins.piconmanager.overview_groups.value
		self.grid = False
		self.gridPage = -1  # the page the tiles show
		self.protected = set()  # own picons of the folder
		PiconOverviewScreen.instance = self  # no update of the picon folders while it is open
		self.checks = {}  # picon file: ((size, mtime), check of overviewtools.piconChecks)
		self.odd = {}  # picon file: why it is odd
		self.checking = False
		self.checkAgain = False  # files changed while the check ran
		self.links = set()  # the symlinks of the folder (scan())
		self.piconNames = {}  # (serviceref, name, name picons in the folder): the file names the renderers look for
		self.kinds = {}  # (picon, name): piconKind() (computed once per scan: thousands of lines)
		self.gridRows = []  # the list indexes of the channels (not the bouquet lines)
		self.lastIndex = 0
		self.lastSearch = ""
		self.setTitle(_("Bouquet picon editor"))
		self["list"] = createPiconMenuList()
		self["list"].onSelectionChanged.append(self.selectionChanged)
		self["piconpath"] = Label(_("Picon folder: "))
		self["piconpath2"] = Label(self.folder)
		self["picon"] = Pixmap()
		self["info"] = Label()
		self["count"] = Label(_("Reading Channels..."))
		self["key_red"] = Label(_("Copy picon"))
		self["key_green"] = Label(_("Insert picon"))
		self["key_yellow"] = Label(_("Only without picon"))
		self["key_blue"] = Label(_("Delete picon"))
		for i in range(GRID_TILES):
			self[f"gtile{i}"] = Pixmap()
			self[f"gname{i}"] = Label()
			for side in "tblr":
				self[f"gframe{i}{side}"] = Label()
		self["actions"] = HelpableActionMap(self, "OkCancelActions", {
			"ok": (self.nextMissing, _("Next channel without picon")),
			"cancel": (self.close, _("Exit")),
		}, -1)
		self["colorActions"] = HelpableActionMap(self, "ColorActions", {
			"red": (self.copyPicon, _("Copy the picon of the channel")),
			"green": (self.insertPicon, _("Save the copied picon for the channel")),
			"yellow": (self.toggleFilter, _("All channels / only without picon / only odd picons")),
			"blue": (self.deletePicon, _("Delete the picon of the channel")),
		}, -1)
		self["moreActions"] = HelpableActionMap(self, "EPGSelectActions", {
			"menu": (self.showMenu, _("More: choose or search a picon, picon style, picture of your own, undo, bouquets, search")),
			"epg": (self.toggleGroups, _("Group by bouquets on / off")),
			# Vu+ remotes on openATV: the HELP key sends KEY_INFO
			"info": (self.showKeys, _("Help")),
		}, -1)
		self["bouquetActions"] = HelpableActionMap(self, "ChannelSelectBaseActions", {  # EPGSelectActions has CH+ as nextService
			"nextBouquet": (lambda: self.jumpBouquet(1), _("Next bouquet")),
			"prevBouquet": (lambda: self.jumpBouquet(-1), _("Previous bouquet")),
		}, -1)
		self["gridActions"] = HelpableActionMap(self, "NumberActions", {
			"0": (self.toggleGrid, _("Grid view / list view")),
		}, -1)
		self["gridMove"] = ActionMap(["DirectionActions"], {
			"left": lambda: self.gridMove(-1),
			"right": lambda: self.gridMove(1),
			"up": lambda: self.gridMove(-GRID_COLS),
			"down": lambda: self.gridMove(GRID_COLS),
		}, -2)  # before the list
		self["gridMove"].setEnabled(False)
		self.editActions = ("actions", "colorActions", "moreActions", "bouquetActions", "gridActions")
		self["logoActions"] = ActionMap(["OkCancelActions"], {"cancel": self.stopLogos}, -2)  # while IPTV logos load
		self["logoActions"].setEnabled(False)
		self.logosCancelled = False
		self.textStyle = None  # (style, PiconStyleScreen.lastValues): chosen with BLUE for the text picon saved last
		self.onLayoutFinish.append(self.load)

	def setClosed(self):
		self.closed = True
		if PiconOverviewScreen.instance is self:
			PiconOverviewScreen.instance = None
		self.zapTimer.stop()
		if self.zapped:
			if self.serviceBefore:
				self.session.nav.playService(self.serviceBefore)
			else:
				self.session.nav.stopService()  # nothing played before

	def zapNow(self):
		"""Setting "switch to the channel": the channel under the cursor plays."""
		row = self.currentRow()
		if self.closed or not row:
			return
		playing = self.session.nav.getCurrentlyPlayingServiceOrGroup()
		if playing and refKey(playing.toString()) == refKey(row[0]):
			return
		self.zapped = True
		self.session.nav.playService(eServiceReference(row[0]))

	def setEditing(self, enabled):
		"""enabled=False while a job runs in a thread (IPTV logos, text picons): only EXIT works then."""
		for name in self.editActions:
			self[name].setEnabled(enabled)
		self["gridMove"].setEnabled(enabled and self.grid)

	def showKeys(self):
		"""The help screen of enigma2 with the keys of the editor (the action of the HELP key: calling
		HelpableScreen.showHelp() directly opened nothing on openATV 8.1)."""
		helpActions = self.get("helpActions")
		action = getattr(helpActions, "actions", {}).get("displayHelp") if helpActions else None
		if action:
			action()

	# channels and list

	def load(self):
		start = monotonic()
		self.showGrid()
		self.bouquets = overviewBouquets()
		self.channels = overviewChannels(self.bouquets)
		self.piconNames = {}
		self.bouquetCount = Counter(refKey(serviceref) for _name, _radio, services in self.bouquets for serviceref, _servicename in services)
		log(f"----- overview: {self.folder}, {len(self.channels)} channels of {len(self.bouquets)} bouquets read in {monotonic() - start:.1f} s")
		cleaned = cleanLeftovers(self.folder)
		if cleaned:
			log(f"overview: {cleaned} files left by an interrupted write removed")
		self.scan()

	def scan(self):
		"""Look up the picon of every channel in the folder again and show the list (the cursor stays)."""
		start = monotonic()
		files, self.links = folderFiles(self.folder)
		listed = monotonic()
		nameFiles = any(x.endswith(".png") and not isRefPicon(x) for x in files)
		self.kinds = {}

		def picon(serviceref, name):
			key = (serviceref, name, nameFiles)
			names = self.piconNames.get(key)
			if names is None:
				names = self.piconNames[key] = [f"{x}.png" for x in (channelPiconNames(serviceref, name) if nameFiles else piconRefNames(serviceref))]
			return next((x for x in names if x in files), "")
		self.rows = [(serviceref, name, bouquet, picon(serviceref, name)) for serviceref, name, bouquet in self.channels]
		self.rowByKey = {refKey(x[0]): x for x in self.rows}
		self.protected = pruneProtected(self.folder)
		found = monotonic()
		if self.filter == "odd":
			self.checkPicons()
		self.showList()
		log(f"overview: {len(files)} files listed in {listed - start:.1f} s, picons of the channels looked up in {found - listed:.1f} s"
			f"{'' if nameFiles else ' (only service reference picons)'}, list shown in {monotonic() - found:.1f} s")

	def rowShown(self, row):
		if self.filter == "download":
			return refKey(row[0]) in self.downloadMissing
		if self.filter == "missing":
			return not row[3]
		if self.filter == "odd":
			return bool(row[3]) and row[3] in self.odd
		return True

	def showList(self):
		current = self.currentRow()
		group = self.currentGroup()
		oldIndex = self["list"].getSelectedIndex() if self.listedRows else 0
		listed = []
		groupOf = []
		if self.grouped:
			for name, radio, services in self.bouquets:
				rows = [self.rowByKey[refKey(serviceref)] for serviceref, _servicename in services]
				shown = [x for x in rows if self.rowShown(x)]
				if shown:
					header = len(listed)
					listed.append(OverviewHeader(name, len(rows), sum(1 for x in rows if not x[3]), radio))
					listed += shown
					groupOf += [header] * (len(shown) + 1)
		else:
			listed = [x for x in self.rows if self.rowShown(x)]
			groupOf = [-1] * len(listed)
		self.listedRows = listed
		self.groupOf = groupOf
		self.gridRows = [i for i, x in enumerate(listed) if not isinstance(x, OverviewHeader)]
		layout = self.entryLayout()
		self["list"].setList([self.entry(x, layout) for x in listed])
		# the same channel again (in the same bouquet); gone (it got a picon while only the channels without are shown): the next one
		index = None
		if current:
			matches = [i for i, x in enumerate(listed) if not isinstance(x, OverviewHeader) and x[0] == current[0]]
			index = next((i for i in matches if group is None or self.groupName(i) == group), matches[0] if matches else None)
		elif self.startKey:  # the first list: the channel of the channel list / the playing channel
			index = next((i for i, x in enumerate(listed) if not isinstance(x, OverviewHeader) and refKey(x[0]) == self.startKey), None)
			self.startKey = None
			if self.startPictures:
				pictures, self.startPictures = self.startPictures, []
				row = listed[index] if index is not None else None
				reactor.callLater(0, self.tvPictures, row, pictures)
		if listed:
			index = index if index is not None else min(oldIndex, len(listed) - 1)
			if isinstance(listed[index], OverviewHeader):
				index = index + 1 if index + 1 < len(listed) else index - 1
			self.lastIndex = index
			self["list"].moveToIndex(index)
		missing = sum(1 for x in self.rows if not x[3])
		text = _("Channels: %d, without picon: %d") % (len(self.rows), missing)
		if self.filter == "odd":
			text += "\n" + (_("Please wait...") if self.checking else _("Odd picons: %d") % len({x[3] for x in self.rows if x[3] in self.odd}))
		self["count"].setText(text)
		self["key_yellow"].setText({"all": _("Only without picon"), "missing": _("Only odd picons"), "odd": _("All channels"), "download": _("All channels")}[self.filter])
		self.gridPage = -1
		self.showCurrent()

	def groupName(self, index):
		header = self.groupOf[index] if 0 <= index < len(self.groupOf) else -1
		return self.listedRows[header].name if header >= 0 else None

	def currentGroup(self):
		index = self["list"].getSelectedIndex() if self.listedRows else -1
		return self.groupName(index)

	def entryLayout(self):
		"""The parts of the list lines that are the same for every channel (computed once: thousands of lines)."""
		x, y, w, h = parameters.get("PiconManagerList", (int(5 * uiScale()), 0, int(1120 * uiScale()), listItemHeight()))
		# the list width without the scrollbar (VTi draws the lines narrower than the widget while it shows one)
		w = min(w, self["list"].instance.size().width() if self["list"].instance else w) - x - int(30 * uiScale())
		statusWidth = int(w * 0.42)
		name = (eListboxPythonMultiContent.TYPE_TEXT, x, y, w - statusWidth - int(10 * uiScale()), h, 0, RT_HALIGN_LEFT | RT_VALIGN_CENTER | RT_ELLIPSIS)
		status = (eListboxPythonMultiContent.TYPE_TEXT, x + w - statusWidth, y, statusWidth, h, 0, RT_HALIGN_RIGHT | RT_VALIGN_CENTER | RT_ELLIPSIS)
		header = (eListboxPythonMultiContent.TYPE_TEXT, x, y, w, h, 0, RT_HALIGN_CENTER | RT_VALIGN_CENTER | RT_ELLIPSIS)
		return name, status, header, _("no picon"), " (" + _("symlink") + ")", ", " + _("own")

	def entry(self, row, layout=None):
		"""A list line: channel name left, the name format of its picon right (red without picon, the reason in the
		odd picon view); a bouquet line with its numbers."""
		nameText, statusText, headerText, noPicon, symlink, own = layout or self.entryLayout()
		if isinstance(row, OverviewHeader):
			text = _("%s (%d channels, %d without picon)") % (row.name + (" (" + _("Radio") + ")" if row.radio else ""), row.count, row.missing)
			return [row, headerText + (f"------  {text}  ------", HEADER_COLOR, HEADER_COLOR)]
		name, picon = row[1], row[3]
		if not picon:
			return [row, nameText + (name or "<n/a>", MISSING_COLOR, MISSING_COLOR), statusText + (noPicon, MISSING_COLOR, MISSING_COLOR)]
		if self.filter == "odd" and picon in self.odd:
			return [row, nameText + (name or "<n/a>",), statusText + (self.oddText(picon), MISSING_COLOR, MISSING_COLOR)]
		status = self.kinds.get((picon, name))
		if status is None:
			status = self.kinds[(picon, name)] = piconKind(picon, name)
		if picon in self.links:
			status += symlink
		if picon in self.protected:
			return [row, nameText + (name or "<n/a>",), statusText + (status + own, OWN_COLOR, OWN_COLOR)]
		return [row, nameText + (name or "<n/a>",), statusText + (status,)]

	def currentRow(self):
		"""The channel under the cursor (None on a bouquet line)."""
		index = self["list"].getSelectedIndex() if self.listedRows else -1
		row = self.listedRows[index] if 0 <= index < len(self.listedRows) else None
		return None if isinstance(row, OverviewHeader) else row

	def selectionChanged(self):
		"""The cursor does not stop on a bouquet line: it goes on in the direction it came from (a jump of more than
		line to the last one or back turns the direction)."""
		listed = self.listedRows
		index = self["list"].getSelectedIndex() if listed else -1
		if 0 <= index < len(listed) and isinstance(listed[index], OverviewHeader):
			index = stepOver(index, self.lastIndex, len(listed))
			if not 0 <= index < len(listed) or isinstance(listed[index], OverviewHeader):
				return
			self.lastIndex = index
			self["list"].moveToIndex(index)  # calls selectionChanged again
			return
		self.lastIndex = index
		self.showCurrent()

	def showCurrent(self):
		row = self.currentRow()
		lines = []
		path = None
		if row:
			serviceref, name, bouquet, picon = row
			key = refKey(serviceref)
			group = self.currentGroup() or bouquet
			lines += [name or "<n/a>", _("Bouquet:") + f" {group}"]
			if self.bouquetCount.get(key, 0) > 1:
				lines[-1] += " " + _("(in %d bouquets)") % self.bouquetCount[key]
			lines.append(":".join(str(serviceref).split(":")[:10]))
			origin = " | ".join(x for x in (positionText(serviceref), providerName(serviceref)) if x)
			if origin:
				lines.append(origin)
			if picon:
				path = join(self.folder, picon)
				lines.append(_("Picon:") + f" {picon}")
				size = piconFileInfo(path)
				if size:
					lines.append(_("Size: ") + size)
				if islink(path):
					with suppress(OSError):
						lines.append(f"  -> {readlink(path)}")
				if picon in self.odd:
					lines.append(_("Odd:") + f" {self.oddText(picon)}")
				if picon in self.protected:
					lines.append(_("Own picon: downloads keep it"))
				users = sum(1 for x in self.rows if x[3] == picon)
				if users > 1:
					lines.append(_("%d channels use this picon") % users)
			else:
				lines.append(_("no picon"))
		elif not self.listedRows and self.filter != "all":
			# the filter shows nothing: say why the list is empty
			if self.checking:
				lines.append(_("Please wait..."))
			elif self.filter in ("missing", "download"):
				lines.append(_("Every channel has a picon."))
			else:
				lines.append(_("No odd picons: every picon has the usual size and transparency, none is broken or very small."))
		if piconClipboard:  # always shown: the last line (with a blank line before it when there is room)
			lines = lines[:self.INFO_LINES - 1] + ([""] if len(lines) < self.INFO_LINES - 1 else []) + [_("Copied:") + f" {piconClipboard['name']}"]
		self["info"].setText("\n".join(lines[:self.INFO_LINES]))
		showPiconPixmap(self["picon"], path)
		if row and config.plugins.piconmanager.overview_zap.value:
			self.zapTimer.start(1000, True)
		if self.grid:
			self.showTiles()

	# grid view

	def gridIndexes(self):
		"""The list indexes of the channels (not the bouquet lines): the tiles of the grid in their order."""
		return self.gridRows

	def toggleGrid(self):
		self.grid = not self.grid
		self.gridPage = -1
		self["gridMove"].setEnabled(self.grid)
		self.showGrid()
		self.showCurrent()

	def showGrid(self):
		if self.grid:
			self["list"].hide()
		else:
			self["list"].show()
			self["piconpath"].setText(_("Picon folder: "))
			self["piconpath2"].setText(self.folder)
			for i in range(GRID_TILES):
				self[f"gtile{i}"].hide()
				self[f"gname{i}"].hide()
				for side in "tblr":
					self[f"gframe{i}{side}"].hide()

	def gridMove(self, step):
		indexes = self.gridIndexes()
		if not indexes:
			return
		index = self["list"].getSelectedIndex()
		position = indexes.index(index) if index in indexes else 0
		target = position + step
		if target < 0:
			target = len(indexes) - 1 if position == 0 else 0
		elif target >= len(indexes):
			target = 0 if position == len(indexes) - 1 else len(indexes) - 1
		self.lastIndex = indexes[target]
		self["list"].moveToIndex(indexes[target])

	def showTiles(self):
		"""The page of tiles with the selected channel; the frame around it (the picons only for another page)."""
		indexes = self.gridIndexes()
		index = self["list"].getSelectedIndex() if self.listedRows else -1
		position = indexes.index(index) if index in indexes else 0
		page = position // GRID_TILES
		if page != self.gridPage:
			self.gridPage = page
			for i in range(GRID_TILES):
				tile, label = self[f"gtile{i}"], self[f"gname{i}"]
				n = page * GRID_TILES + i
				if n >= len(indexes):
					tile.hide()
					label.hide()
					continue
				row = self.listedRows[indexes[n]]
				label.setText(row[1] or "<n/a>" if row[3] else f"{row[1] or '<n/a>'}\n({_('no picon')})")
				label.show()
				showPiconPixmap(tile, join(self.folder, row[3]) if row[3] else None)
		selected = position - page * GRID_TILES
		for i in range(GRID_TILES):
			for side in "tblr":
				frame = self[f"gframe{i}{side}"]
				if i == selected and indexes:
					frame.show()
				else:
					frame.hide()
		pages = (len(indexes) + GRID_TILES - 1) // GRID_TILES
		self["piconpath"].setText(f"{page + 1} / {pages}" if indexes else "")
		self["piconpath2"].setText(self.currentGroup() or "")

	# navigation

	def groupStarts(self):
		"""The list indexes where a bouquet starts (its first channel)."""
		listed = self.listedRows
		if self.grouped:
			return [i + 1 for i, x in enumerate(listed) if isinstance(x, OverviewHeader)]
		return [i for i, x in enumerate(listed) if i == 0 or x[2] != listed[i - 1][2]]

	def jumpBouquet(self, step):
		"""CH+ / CH-: the first channel of the next / previous bouquet (CH- in a bouquet: its first channel first)."""
		starts = self.groupStarts()
		if not starts:
			return
		index = self["list"].getSelectedIndex()
		if step > 0:
			target = next((x for x in starts if x > index), starts[0])
		else:
			before = [x for x in starts if x < index]
			target = before[-1] if before else starts[-1]
		self.lastIndex = target
		self["list"].moveToIndex(target)

	def chooseBouquet(self):
		choices = []
		for name, radio, services in self.bouquets:
			if services:
				missing = sum(1 for serviceref, _servicename in services if not self.rowByKey[refKey(serviceref)][3])
				choices.append((_("%s (%d channels, %d without picon)") % (name + (" (" + _("Radio") + ")" if radio else ""), len(services), missing), (name, services)))
		self.session.openWithCallback(self.bouquetChosen, ChoiceBox, title=_("Go to bouquet"), list=choices)

	def bouquetChosen(self, answer):
		if not answer:
			return
		name, services = answer[1]
		keys = {refKey(x[0]) for x in services}
		listed = self.listedRows
		if self.grouped:
			index = next((i + 1 for i, x in enumerate(listed) if isinstance(x, OverviewHeader) and x.name == name), None)
		else:
			index = next((i for i, x in enumerate(listed) if refKey(x[0]) in keys), None)
		if index is None:
			self.session.open(MessageBox, _("No channel of this bouquet is shown (filter)."), MessageBox.TYPE_INFO, timeout=5)
			return
		self.lastIndex = index
		self["list"].moveToIndex(index)

	def searchChannel(self):
		self.session.openWithCallback(self.searchDone, VirtualKeyBoard, title=_("Search channel"), text=self.lastSearch)

	def searchDone(self, text):
		if text is None:
			return
		self.lastSearch = text.strip()
		self.searchNext()

	def searchNext(self):
		"""The next channel (after the cursor, then from the start) whose name holds the search text."""
		text = self.lastSearch.lower()
		listed = self.listedRows
		if not text or not listed:
			return
		index = self["list"].getSelectedIndex()
		order = list(range(index + 1, len(listed))) + list(range(index + 1))
		found = next((i for i in order if not isinstance(listed[i], OverviewHeader) and text in (listed[i][1] or "").lower()), None)
		if found is None:
			self.session.open(MessageBox, _("No channel found: %s") % self.lastSearch, MessageBox.TYPE_INFO, timeout=5)
			return
		self.lastIndex = found
		self["list"].moveToIndex(found)

	def nextMissing(self):
		"""OK: the next channel without picon."""
		if not self.listedRows:
			return
		index = self["list"].getSelectedIndex()
		order = list(range(index + 1, len(self.listedRows))) + list(range(index + 1))
		nextIndex = next((i for i in order if not isinstance(self.listedRows[i], OverviewHeader) and not self.listedRows[i][3]), None)
		if nextIndex is not None:
			self.lastIndex = nextIndex
			self["list"].moveToIndex(nextIndex)

	def toggleGroups(self):
		self.grouped = not self.grouped
		config.plugins.piconmanager.overview_groups.value = self.grouped
		config.plugins.piconmanager.overview_groups.save()
		self.showList()

	def toggleFilter(self):
		"""YELLOW: all channels -> only without picon -> only odd picons -> all channels."""
		self.filter = "all" if self.filter not in self.FILTERS else self.FILTERS[(self.FILTERS.index(self.filter) + 1) % len(self.FILTERS)]
		if self.filter == "odd":
			self.checkPicons()
		self.showList()

	# odd picons

	def oddText(self, picon):
		why = self.odd.get(picon, "")
		check = self.checks.get(picon, (None, (None,)))[1]
		size = check[0] if check else None  # its own size (the info shows it next to the size of most picons)
		texts = {
			"broken": _("broken (no PNG picture)"),
			"small": _("very small"),
			"size": _("another size") + (f" ({size[0]}x{size[1]})" if size else ""),
			"opaque": _("not transparent"),
			"transparent": _("transparent"),
		}
		return texts.get(why, why)

	def checkPicons(self):
		"""Check the picon files that are new or changed since the last check in a thread (a stat per picon there
		too), then find the odd ones."""
		if self.checking:  # one check at a time: the changed files are checked after it
			self.checkAgain = True
			return
		self.checking = True
		start = monotonic()
		folder = self.folder
		picons = {x[3] for x in self.rows if x[3]}
		known = {x: y[0] for x, y in self.checks.items()}

		def work():
			stamps = {}
			todo = []
			for picon in picons:
				with suppress(OSError):
					info = stat(join(folder, picon))
					stamps[picon] = (info.st_size, int(info.st_mtime))
					if known.get(picon) != stamps[picon]:
						todo.append(picon)
			return stamps, piconChecks(folder, todo, lambda: self.closed) if todo else {}

		def done(result):
			stamps, checks = result
			self.checks = {x: y for x, y in self.checks.items() if x in stamps}
			for picon, check in checks.items():
				self.checks[picon] = (stamps.get(picon), check)
			if checks:
				log(f"overview: {len(checks)} picons checked in {monotonic() - start:.1f} s")
			finished()

		def failed(failure):
			log(f"ERROR overview: checking the picons: {failure.getTraceback()}")
			finished()

		def finished():
			self.checking = False
			if self.closed:
				return
			if self.checkAgain:
				self.checkAgain = False
				self.checkPicons()  # the files changed meanwhile; it finds the odd ones when it is done
			else:
				self.findOdd()
			self.showList()

		threads.deferToThread(work).addCallbacks(done, failed)

	def findOdd(self):
		self.odd = oddPicons({x: y[1] for x, y in self.checks.items()})[0]

	# picon changes (with undo, as own picon)

	def targetOf(self, row):
		return piconTargetName("ref", row[0], row[1])

	def savePicon(self, row, source, label, link=False, protect=True):
		"""Save source as the picon of the channel with its service reference name (the renderers look for it first),
		a symlink with link; noted for undo, an own picon afterwards (not with protect False: a text picon, a download
		replaces it). True when saved."""
		target = self.targetOf(row)
		if not target:
			return False
		path = join(self.folder, target)
		recorded = recordChange(self.folder, label, [target])
		if not recorded:
			log(f"overview: no undo for {target} (trash folder not writable)")
		ok = (linkPicon(source, path) or islink(path) or samePicon(path, source)) if link else copyPicon(source, path)
		log(f"overview: {source} -> {path} ({row[1]}): {'ok' if ok else 'failed'}")
		if ok:
			if not setProtected(self.folder, target, protect):
				self.session.open(MessageBox, _("Error saving %s") % dataPath(self.folder, PROTECTED_FILE), MessageBox.TYPE_ERROR)
		else:
			if recorded:
				undoLast(self.folder)  # nothing changed: no undo entry (only the one just noted)
			self.session.open(MessageBox, _("Error saving %s") % path, MessageBox.TYPE_ERROR)
		self.scan()
		return ok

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
			self.session.open(MessageBox, _("Copy a picon with the red button first (or choose one with MENU)."), MessageBox.TYPE_INFO, timeout=5)
			return
		target = self.targetOf(row)
		if not target or realpath(join(self.folder, target)) == piconClipboard["path"]:
			return
		question = _("Save the picon of %s for %s?") % (piconClipboard["name"], row[1] or target) + f"\n\n{join(self.folder, target)}"
		targetPath = join(self.folder, target)
		if exists(targetPath) and not islink(targetPath):  # other channels may have a symlink to this file: they change too
			users = len(self.piconUsers(target))
			if users > 1:
				question += "\n" + _("%d channels use this picon") % users
		self.session.openWithCallback(lambda answer: answer and self.doInsert(row), MessageBox, question, MessageBox.TYPE_YESNO)

	def doInsert(self, row, source=None):
		"""Save the copied (or chosen) picon for the channel: a symlink when it is a picon of this folder and the
		settings say so, else a copy."""
		source = source or piconClipboard["path"]
		link = config.plugins.piconmanager.symlinks.value and dirname(source) == realpath(self.folder.rstrip("/"))
		self.savePicon(row, source, _("Insert picon") + f": {row[1]}", link)

	def deletePicon(self):
		row = self.currentRow()
		if not row or not row[3]:
			return
		path = join(self.folder, row[3])
		users = self.piconUsers(row[3])
		question = _("Delete the picon %s?") % row[3]
		if len(users) > 1:
			question += "\n" + _("%d channels use this picon") % len(users)
		if row[3] in self.protected:
			question += "\n" + _("It is an own picon.")
		self.session.openWithCallback(lambda answer: answer and self.doDelete(row, path), MessageBox, question, MessageBox.TYPE_YESNO, default=False)

	def piconUsers(self, name):
		"""The channels showing the picon file name of the folder: with that name or a symlink to it (for a
		symlink only the channels with its name)."""
		if name in self.links:
			return [x for x in self.rows if x[3] == name]
		real = realpath(join(self.folder, name))
		return [x for x in self.rows if x[3] and (x[3] == name or (x[3] in self.links and realpath(join(self.folder, x[3])) == real))]

	def doDelete(self, row, path, noUndo=False):
		"""Delete a picon (a symlink itself, not its target); the symlinks to a deleted picon file go with it. Noted for
		undo; when that fails (no space ...) only after a question (noUndo: answered)."""
		try:
			wasLink = islink(path)
			real = realpath(path)
			# the symlinks to this picon, found before it is gone (dangling links into another drive stay)
			links = [] if wasLink else [x for x in (join(self.folder, name) for name in self.links) if islink(x) and realpath(x) == real]  # scan()
			if not noUndo and not recordChange(self.folder, _("Delete picon") + f": {row[1] or basename(path)}", [basename(x) for x in [path] + links]):
				self.session.openWithCallback(lambda answer: answer and self.doDelete(row, path, True), MessageBox,
					_("The picon can not be noted for undo (no space?). Delete it anyway?"), MessageBox.TYPE_YESNO, default=False)
				return
			remove(path)
			log(f"overview: deleted {path}")
			for linkPath in links:
				remove(linkPath)
				log(f"overview: deleted {linkPath} (symlink to the deleted picon)")
		except OSError as e:
			self.session.open(MessageBox, _("Error deleting %s") % path + f"\n{e}", MessageBox.TYPE_ERROR)
		self.scan()

	def toggleProtected(self):
		row = self.currentRow()
		if not row or not row[3]:
			return
		own = row[3] not in self.protected
		if not setProtected(self.folder, row[3], own):
			self.session.open(MessageBox, _("Error saving %s") % dataPath(self.folder, PROTECTED_FILE), MessageBox.TYPE_ERROR)
			return
		log(f"overview: {row[3]} {'is an own picon now' if own else 'is no own picon any more'}")
		self.scan()

	def undo(self):
		label, errors = undoLast(self.folder)
		if label is None:
			return
		log(f"overview: undone: {label}" + (f" ({errors} errors)" if errors else ""))
		self.scan()
		self.session.open(MessageBox, _("Undone: %s") % label + (("\n" + _("Errors: %d") % errors) if errors else ""), MessageBox.TYPE_INFO, timeout=5)

	def showMenu(self):
		"""MENU: picons for the channel, own picons, undo, navigation, IPTV logos, text picons."""
		row = self.currentRow()
		choices = []
		if row:
			name = row[1] or "?"
			choices.append((_("Choose a picon for %s") % name, self.pickPicon))
			choices.append((_("Search the picon of %s in all sources") % name, self.searchSources))
			if row[3]:
				choices.append((_("Give this picon the picon style"), self.restyle))
			choices.append((_("Picture of your own for %s (USB ...)") % name, self.ownPicture))
			if validName(row[1]) and styleAvailable():
				choices.append((_("Text picon for %s") % name, self.textPicon))
			if row[3]:
				choices.append((_("Own picon: remove the mark") if row[3] in self.protected else _("Mark as own picon (downloads keep it)"), self.toggleProtected))
			if xtreamStream(row[0]):
				choices.append((_("Load the logo of this IPTV channel"), lambda: self.askLogo(row)))
			choices.append((_("Does the image show the picon of %s?") % name, lambda: self.checkChannel(row)))
		last = lastChange(self.folder)
		if last is not None:
			choices.append((_("Undo: %s") % last, self.undo))
		choices.append((_("Go to bouquet"), self.chooseBouquet))
		choices.append((_("Search channel"), self.searchChannel))
		if self.lastSearch:
			choices.append((_("Search again: %s") % self.lastSearch, self.searchNext))
		choices.append((_("Group by bouquets: on") if self.grouped else _("Group by bouquets: off"), self.toggleGroups))
		choices.append((_("List view") if self.grid else _("Grid view"), self.toggleGrid))
		iptv = [x for x in self.rows if not x[3] and xtreamStream(x[0])]
		choices.append((_("Load the logos of the IPTV channels without picon (%d)") % len(iptv), lambda: self.askLogos(iptv)))
		# not the IPTV channels the downloads leave out (thousands of a provider; their logos: the line above)
		noIptv = config.plugins.piconmanager.exclude_iptv.value
		if styleAvailable():
			texts = [x for x in self.rows if not x[3] and validName(x[1]) and not (noIptv and isIptvService(x[0]))]
			choices.append((_("Text picons for the channels without picon (%d)") % len(texts), lambda: self.askTextPicons(texts)))
		self.session.openWithCallback(lambda answer: answer and answer[1](), ChoiceBox, title=_("Bouquet picon editor"), list=choices)

	def checkChannel(self, row):
		"""MENU: what the picon renderer of the image finds for the channel (it may differ from the editor: the editor
		also knows NFC and VTi names, the image shows the picons of one folder only)."""
		folders = [x.path for x in piconFolders(keep=[self.folder]) if x.kind == KIND_PICON]
		result = diagnoseChannels([(row[0], row[1], row[2])], folders, allChannels=[x[:3] for x in self.rows])
		_ref, _name, _bouquet, reason, folder, fileName = result["results"][0]
		wanted = (fixedName(fileName) or "") if reason == BAD_NAME else ""
		log(f"overview: check {row[1]}: {reason} {folder} {fileName}")
		self.session.open(MessageBox, reasonText(reason, folder, fileName, result["locked"], wanted), MessageBox.TYPE_INFO)

	def pickPicon(self):
		row = self.currentRow()
		if not row:
			return
		self.session.openWithCallback(lambda path: path and self.picked(row, path), PiconPickerScreen, self.folder, row[1], self.rows)

	def picked(self, row, source):
		target = self.targetOf(row)
		if not target or realpath(join(self.folder, target)) == source:
			return
		self.doInsert(row, source)

	def searchSources(self):
		row = self.currentRow()
		if row:
			self.session.openWithCallback(lambda chosen: chosen and self.sourceChosen(row, chosen), PiconSourcesScreen, self.folder, row)

	def sourceChosen(self, row, chosen):
		source, url, path = chosen
		log(f"overview: picon of {row[1]} from {source} ({url})")
		self.savePicon(row, path, _("Picon of all sources") + f": {row[1]}")

	def restyle(self, style=None, styleValues=None):
		"""A picon style for the picon of the channel, before / after; without a style in the settings the style of
		this picon is chosen first (BLUE in the before / after view changes it)."""
		row = self.currentRow()
		if not row or not row[3]:
			return
		before = join(self.folder, row[3])
		style = style or currentStyle()
		if not styleActive(style):
			self.session.openWithCallback(lambda chosen: chosen and styleActive(chosen) and self.restyle(chosen, PiconStyleScreen.lastValues), PiconStyleScreen,
				oneOff=True, previewFile=realpath(before))
			return
		size = folderPiconSize(self.folder)
		self.session.openWithCallback(lambda path: path and self.savePicon(row, path, _("Picon style") + f": {row[1]}"), PiconCompareScreen,
			_("Picon style for one picon"), row[1], before, lambda style, styled, path: restyleJob(realpath(before), path, style, size),
			_("A picon that has the picon style already gets it a second time."), style=style, styleValues=styleValues)

	def ownPicture(self):
		row = self.currentRow()
		if row:
			self.session.openWithCallback(lambda path: path and self.pictureChosen(row, path), PictureFileScreen)

	def tvPictures(self, row, pictures):
		"""The station logos found in the TV picture for the channel row (LEFT / RIGHT: the other finds)."""
		if self.closed or not pictures:
			return
		if row is None:
			self.session.open(MessageBox, _("The channel playing now is not in the bouquets."), MessageBox.TYPE_INFO, timeout=10)
			return
		self.pictureChosen(row, pictures, _("Picon from the TV picture"))

	def pictureChosen(self, row, sources, title=None):
		"""A picture of your own as picon of the channel row, before / after; sources: its file or several files (LEFT /
		RIGHT, picon from the TV picture); title: the window title and the name of the change for the undo, else
		"Picture of your own"."""
		folderSize = folderPiconSize(self.folder) or (220, 132)
		before = join(self.folder, row[3]) if row[3] else None
		sources = [sources] if isinstance(sources, str) else list(sources)
		title = title or _("Picture of your own")

		def choice(index, source):
			preview = join(picon_tmp_dir, f"own_picture_{index}.png")  # the picture as picon without a style: the preview of BLUE
			with suppress(OSError):
				remove(preview)

			def make(style, styled, path):
				size = pixelSize(style.size) if styled else None
				note = ownPictureJob(source, path, size or folderSize, style, styled)
				if note is not None and not exists(preview):
					ownPictureJob(source, preview, folderSize, NO_STYLE, False)
				return note
			text = f"{basename(source)} -> {folderSize[0]}x{folderSize[1]}"
			return make, text, preview

		choices = [choice(index, source) for index, source in enumerate(sources)]
		make, text, preview = choices[0]
		self.session.openWithCallback(lambda path: path and self.savePicon(row, path, f"{title}: {row[1]}"), PiconCompareScreen,
			title, row[1], before, make, text, canToggle=True, styleSource=preview, choices=choices)

	def textPicon(self):
		"""The name of the channel as its picon, before / after (BLUE: another style for it, the next text picons start
		with the style saved last while the editor is open); no own picon: a download replaces it when the set has a
		picon for the channel."""
		row = self.currentRow()
		if not row:
			return
		folderSize = folderPiconSize(self.folder) or (220, 132)
		before = join(self.folder, row[3]) if row[3] else None
		preview = join(picon_tmp_dir, "text_picon.png")  # without a style: the preview of BLUE

		def make(style, styled, path):
			size = pixelSize(style.size) if styled else None
			note = textPiconJob(row[1], path, size or folderSize, style, styled)
			if note is not None and not exists(preview):
				textPiconJob(row[1], preview, folderSize, NO_STYLE, False)
			return note

		def saved(path):
			if not path:
				return
			if dialog.styleChanged:
				self.textStyle = (dialog.style, dialog.styleValues) if dialog.styled else None
			self.savePicon(row, path, _("Text picon") + f": {row[1]}", protect=False)

		with suppress(OSError):
			remove(preview)
		style, styleValues = self.textStyle or (None, None)
		dialog = self.session.openWithCallback(saved, PiconCompareScreen, _("Text picon"), row[1], before, make,
			f"{folderSize[0]}x{folderSize[1]}", canToggle=True, style=style, styleSource=preview, styleValues=styleValues)

	def askTextPicons(self, rows):
		if not rows:
			self.session.open(MessageBox, _("Every channel has a picon."), MessageBox.TYPE_INFO, timeout=5)
			return
		self.session.openWithCallback(lambda ok: ok and self.makeTexts(rows), MessageBox,
			_("Text picons (the channel name in the picon style) for %(count)d channels without picon in %(folder)s?\nA download replaces a text picon when the set has a picon for the channel.") % {"count": len(rows), "folder": self.folder},
			MessageBox.TYPE_YESNO, default=False)

	def makeTexts(self, rows):
		"""Text picons for the channels rows, noted for undo as one change (EXIT stops)."""
		self.setEditing(False)
		self["logoActions"].setEnabled(True)
		self.logosCancelled = False
		self["count"].setText(_("Please wait..."))
		log(f"----- overview: text picons of {len(rows)} channels into {self.folder}")
		targets = list(dict.fromkeys(x for x in (self.targetOf(row) for row in rows) if x))
		self.textUndo = recordChange(self.folder, _("Text picons: %d") % len(targets), targets)

		def progress(done, total):
			reactor.callFromThread(lambda: self.closed or self["count"].setText(_("Text picons: %(done)d of %(total)d") % {"done": done, "total": total}))

		d = threads.deferToThread(makeTextPicons, self.folder, list(rows), currentStyle(), progress, lambda: self.logosCancelled)
		d.addCallbacks(self.textsMade, self.textsFailed)

	def textsFailed(self, failure):
		if self.textUndo:
			undoLast(self.folder)  # the job failed before the first text picon: no undo entry
		self.logosFailed(failure, "text picons")

	def textsMade(self, result):
		log(f"----- overview: text picons: {result}")
		if self.textUndo and not result["made"]:
			undoLast(self.folder)  # nothing changed: no undo entry
		elif self.textUndo:
			relabelLast(self.folder, _("Text picons: %d") % result["made"])  # fewer when it was stopped
		if self.closed:
			return
		self.logosDone()
		self.scan()
		text = _("Text picons made: %(made)d\nErrors: %(failed)d") % result
		if result["skipped"]:
			text += "\n" + _("cancelled")
		self.session.open(MessageBox, text, MessageBox.TYPE_INFO, timeout=10)

	# IPTV logos

	def askLogos(self, rows):
		"""All IPTV channels without picon: often thousands (one logo each), so ask first."""
		if not rows:
			self.session.open(MessageBox, _("No IPTV channel of an Xtream Codes provider without picon."), MessageBox.TYPE_INFO, timeout=5)
			return
		self.session.openWithCallback(lambda ok: ok and self.loadLogos(rows), MessageBox,
			_("Load the logos of %d IPTV channels into %s?\nEXIT stops the download.") % (len(rows), self.folder), MessageBox.TYPE_YESNO, default=False)

	def askLogo(self, row):
		"""The logo of one IPTV channel: a picon it has is replaced only after a question."""
		if not row[3]:
			self.loadLogos([row], True)
			return
		question = _("Replace the picon of %s with the logo of the IPTV channel?") % (row[1] or row[3])
		if row[3] in self.protected:
			question += "\n" + _("It is an own picon.")
		self.session.openWithCallback(lambda answer: answer and self.loadLogos([row], True), MessageBox, question, MessageBox.TYPE_YESNO, default=False)

	def stopLogos(self):
		self.logosCancelled = True
		self["count"].setText(_("Stopping..."))

	def logosDone(self):
		self["logoActions"].setEnabled(False)
		self.setEditing(True)

	def loadLogos(self, rows, single=False):
		"""Load the logos of IPTV channels (noted for undo as one change); single: the logo of one channel, an own
		picon afterwards."""
		self.setEditing(False)  # no picon changes while the logos are saved, only EXIT (stops)
		self["logoActions"].setEnabled(True)
		self.logosCancelled = False
		self["count"].setText(_("Please wait..."))
		log(f"----- overview: logos of {len(rows)} IPTV channels into {self.folder}")
		targets = [x for x in (self.targetOf(row) for row in rows) if x]
		label = _("Load the logo of this IPTV channel") + f": {rows[0][1]}" if single else _("IPTV logos: %d of %d") % (len(targets), len(rows))
		self.logoUndo = recordChange(self.folder, label, targets)
		self.logoTarget = targets[0] if single and targets else None

		def progress(done, total):
			reactor.callFromThread(lambda: self.closed or self["count"].setText(_("IPTV logos: %d of %d") % (done, total)))

		protected = frozenset() if single else downloadProtected(self.folder)  # one channel: asked before
		d = threads.deferToThread(loadIptvLogos, self.folder, list(rows), currentStyle(), progress, lambda: self.logosCancelled, protected)
		d.addCallbacks(self.logosLoaded, self.logosFailed)

	def logosFailed(self, failure, job="IPTV logos"):
		log(f"ERROR overview: {job}: {failure.getTraceback()}")
		if not self.closed:
			self.logosDone()
			self.scan()
			self.session.open(MessageBox, _("Error: %s") % failure.getErrorMessage(), MessageBox.TYPE_ERROR, timeout=10)

	def logosLoaded(self, result):
		log(f"----- overview: IPTV logos: {result}")
		if self.logoUndo and not result["loaded"]:
			undoLast(self.folder)  # nothing changed: no undo entry
		elif self.logoUndo and not self.logoTarget and result["channels"] > 1:
			relabelLast(self.folder, _("IPTV logos: %d of %d") % (result["loaded"], result["channels"]))  # as loaded
		elif self.logoTarget and result["loaded"]:
			setProtected(self.folder, self.logoTarget)
		if self.closed:
			return
		self.logosDone()
		self.scan()
		text = _("IPTV logos loaded: %d\nWithout logo: %d\nErrors: %d") % (result["loaded"], result["nologo"], result["failed"])
		if result["skipped"]:
			text += "\n" + _("cancelled")
		self.session.open(MessageBox, text, MessageBox.TYPE_INFO, timeout=10)


def folderInfo(path, setNames, cache=None):
	"""Picons, symlinks, the set downloaded last and the free space of a folder (folder choice). cache: {path: text}
	of the screen, the folder is read once while moving through the list (a listdir and a stat per picon)."""
	if cache is not None:
		if path not in cache:
			cache[path] = folderInfo(path, setNames)
		return cache[path]
	lines = []
	try:
		pngs = [x for x in listdir(path) if x.lower().endswith(".png")]
	except OSError:
		pngs = []
	links = sum(1 for x in pngs if islink(join(path, x)))
	lines.append(_("Picons found: {}").format(len(pngs)))
	if links:
		lines.append(_("Symlinks: %d") % links)
	marker = readMarker(path)
	if marker:
		name = setNames.get(marker["url"].split("#")[0], "") or marker.get("name", "")
		if name:  # "satellites | creator - name | size | ...": the set name and the size
			fields = name.split(" | ")
			lines += ["", _("Last download:"), fields[1] if len(fields) > 1 else fields[0]]
			if len(fields) > 2:
				lines.append(fields[2])
		count = len(folderSets(path))
		if count > 1:
			lines.append(_("Sets of the picon folder: %d") % count)
	free = freeBytes(path)
	if free is not None:
		lines += ["", _("Free space:") + " " + formatBytes(free)]
	return "\n".join(lines)


class PiconManagerFolderScreen(Screen):
	skin = ScaledSkin(screenHeader("PiconManagerFolders", "Choose Picon folder") + """
		<widget name="media" position="21,9" size="700,40" font="Regular;24" foregroundColor="#00fba207" transparent="1" zPosition="3" halign="center" />
		<widget name="folderlist" position="20,54" size="700,520" itemHeight="32" font="Regular;24" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="750,74" size="390,500" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow"), widths=(200, 200, 300)) + """
	</screen>""")

	def __init__(self, session, initDir, setNames=None):
		Screen.__init__(self, session)
		self.skinName = "PiconManagerFolders"  # skins (MetrixHD) have a screen of the class name without the widgets of this version
		if not initDir or not isdir(initDir):
			initDir = "/usr/share/enigma2/"
		self.setNames = setNames or {}  # set url (as in the set marker): name of the set
		self.infos = {}  # folderInfo() cache
		self.setTitle(_("Choose Picon folder"))
		self["folderlist"] = FileList(initDir, inhibitMounts=False, inhibitDirs=False, showMountpoints=False, showFiles=False)
		self["media"] = Label()
		self["info"] = Label()
		self["key_green"] = Label(_("OK"))
		self["key_red"] = Label(_("Cancel"))
		self["key_yellow"] = Label(_("New folder"))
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
			makedirs(path, exist_ok=True)
		except OSError as e:
			self.session.open(MessageBox, _("Error creating folder:") + f"\n{e}", MessageBox.TYPE_ERROR)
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
		self["info"].setText(folderInfo(path, self.setNames, self.infos) if path and isdir(path) else "")


class PiconFolderChoiceScreen(Screen):
	"""YELLOW: the picon folder in one step - the folder of the image (automatic), the folders of the receiver with
	picons (of the channels, of the front display), the usual folders a mounted drive can get and the folder browser
	for any other folder. Closes with ("auto",), ("folder", path), ("other",) or None."""
	skin = ScaledSkin(screenHeader("PiconManagerFolderChoice", "Picon folder") + """
		<widget name="list" position="20,54" size="700,512" itemHeight="32" font="Regular;22" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="750,74" size="390,490" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" />
		<widget name="hint" position="20,576" size="1120,66" font="Regular;20" foregroundColor="#00fba207" transparent="1" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	def __init__(self, session, current, setNames=None):
		Screen.__init__(self, session)
		self.setTitle(_("Picon folder"))
		self.current = current.rstrip("/")
		self.setNames = setNames or {}
		self.infos = {}  # folderInfo() cache
		self.rows = []  # (text, value, info path); value None: a heading (never selected)
		self.lastIndex = 0
		self["list"] = MenuList([])
		self["info"] = Label()
		self["hint"] = Label()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.select,
			"green": self.select,
			"cancel": self.cancel,
			"red": self.cancel,
		}, -1)
		self["list"].onSelectionChanged.append(self.selectionChanged)
		self.onLayoutFinish.append(self.build)

	def cancel(self):
		self.close(None)  # the callback gets one argument

	def build(self):
		chosen = chosenPiconFolder()
		auto = imagePiconPath() or DEFAULT_PICON_PATH
		folders = piconFolders(keep=[self.current])
		known = {realpath(x.path) for x in folders}

		def marked(text, active):
			return f"\u2022 {text}" if active else f"   {text}"
		rows = [(marked(_("Automatic: %s") % auto, not chosen), ("auto",), auto)]
		for kind, heading in ((KIND_PICON, _("Picons of the channels")), (KIND_DISPLAY, _("Front display"))):
			items = [x for x in folders if x.kind == kind]
			if not items:
				continue
			rows.append((f"\u2014\u2014 {heading} \u2014\u2014", None, None))
			for x in items:
				active = bool(chosen) and realpath(x.path) == realpath(chosen)
				rows.append((marked(f"{x.path}  ({x.count}, {driveLabel(x.path)})", active), ("folder", x.path), x.path))
		new = [x for x in drivePiconPaths() if not isdir(x) and realpath(x) not in known]
		if new:
			rows.append((f"\u2014\u2014 {_('New folder')} \u2014\u2014", None, None))
			rows += [(marked(f"{x}  ({driveLabel(x)})", False), ("folder", x), x) for x in new]
		rows.append(("\u2014" * 14, None, None))
		rows.append((marked(_("Other folder ..."), False), ("other",), None))
		self.rows = rows
		self["list"].setList([x[0] for x in rows])
		start = 0 if not chosen else next((i for i, x in enumerate(rows) if x[1] and x[1][0] == "folder" and realpath(x[1][1]) == realpath(chosen)), 0)
		self.lastIndex = start
		self["list"].moveToIndex(start)
		count = sum(1 for x in folders if x.kind == KIND_PICON and x.count)
		if count > 1:
			self["hint"].setText(_("%d folders hold picons of the channels. More (BLUE) > Tidy up the picon folders merges them into one.") % count)
		self.showInfo()

	def selectionChanged(self):
		index = self["list"].getSelectedIndex()
		if 0 <= index < len(self.rows) and self.rows[index][1] is None:
			target = stepOver(index, self.lastIndex, len(self.rows))
			self.lastIndex = index
			self["list"].moveToIndex(target)  # calls this again
			return
		self.lastIndex = index
		self.showInfo()

	def showInfo(self):
		index = self["list"].getSelectedIndex()
		row = self.rows[index] if 0 <= index < len(self.rows) else None
		if not row or not row[1]:
			self["info"].setText("")
			return
		kind, path = row[1][0], row[2]
		if kind == "other":
			text = _("Choose any folder or create a new one.")
		elif not path or not isdir(path):
			text = _("The folder does not exist yet: the download creates it.")
		else:
			text = folderInfo(path, self.setNames, self.infos)
			if folderKind(path, displayPiconPaths()) == KIND_DISPLAY:
				text = _("Picons of the front display") + "\n\n" + text
		if kind == "auto":
			text = _("The folder the image shows its picons from (found again every time the plugin opens).") + "\n\n" + text
		self["info"].setText(text)

	def select(self):
		index = self["list"].getSelectedIndex()
		if 0 <= index < len(self.rows) and self.rows[index][1]:
			self.close(self.rows[index][1])


class PiconPairScreen(Screen):
	"""Merge of picon folders: two pictures of a picon name side by side, LEFT / RIGHT keeps one of them (more than
	two: the kept one against the next one). YELLOW / BLUE: the rest as the rule says. Closes with the rule for the
	picons not chosen one by one (RULE_TARGET when all were chosen), None: cancelled."""
	skin = ScaledSkin(screenHeader("PiconManagerPair", "Same name, other picture") + """
		<widget name="name" position="20,14" size="700,30" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" noWrap="1" />
		<widget name="leftlabel" position="40,64" size="520,30" font="Regular;22" foregroundColor="#00fba207" transparent="1" halign="center" zPosition="3" noWrap="1" />
		<widget name="rightlabel" position="600,64" size="520,30" font="Regular;22" foregroundColor="#00fba207" transparent="1" halign="center" zPosition="3" noWrap="1" />
		<eLabel position="38,98" size="524,316" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="40,100" size="520,312" backgroundColor="#00202020" zPosition="2" />
		<eLabel position="598,98" size="524,316" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="600,100" size="520,312" backgroundColor="#00202020" zPosition="2" />
		<widget name="left" position="40,100" size="520,312" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="right" position="600,100" size="520,312" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="leftinfo" position="40,420" size="520,60" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" halign="center" zPosition="3" />
		<widget name="rightinfo" position="600,420" size="520,60" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" halign="center" zPosition="3" />
		<widget name="info" position="40,500" size="1080,130" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" zPosition="3" />
""" + colorButtons(652, ("red", "yellow", "blue"), widths=(200, 330, 330), step=300) + """
		<ePixmap position="995,653" size="47,30" zPosition="3" pixmap="{pic}button_leftright.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_leftright" position="1047,652" size="103,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
	</screen>""")

	def __init__(self, session, plan):
		Screen.__init__(self, session)
		self.conflicts = plan.conflicts
		self.index = 0  # the picon name
		self.kept = 0  # the version kept so far
		self.other = 1  # the version shown against it
		self.setTitle(_("Same name, other picture"))
		self["name"] = Label()
		self["leftlabel"] = Label()
		self["rightlabel"] = Label()
		self["left"] = Pixmap()
		self["right"] = Pixmap()
		self["leftinfo"] = Label()
		self["rightinfo"] = Label()
		self["info"] = Label(_("LEFT / RIGHT: keep this picon"))
		self["key_red"] = Label(_("Cancel"))
		self["key_yellow"] = Label(_("Rest: the target folder's"))
		self["key_blue"] = Label(_("Rest: the newer one"))
		self["key_leftright"] = Label(_("Keep"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"left": lambda: self.keep(False),
			"right": lambda: self.keep(True),
			"cancel": self.cancel,
			"red": self.cancel,
			"yellow": lambda: self.rest(RULE_TARGET),
			"blue": lambda: self.rest(RULE_NEWER),
		}, -1)
		self.onLayoutFinish.append(self.showPair)

	def label(self, conflict, index):
		return _("Target folder") if index == 0 and conflict.inTarget else conflict.versions[index].folder

	def showPair(self):
		conflict = self.conflicts[self.index]
		self["name"].setText(f"{self.index + 1} / {len(self.conflicts)}: {conflict.name}")
		for side, index in (("left", self.kept), ("right", self.other)):
			version = conflict.versions[index]
			self[f"{side}label"].setText(self.label(conflict, index))
			if not showPiconPixmap(self[side], version.path):
				self[side].hide()
			self[f"{side}info"].setText((piconFileInfo(version.path) or _("This file is no picture.")) + "\n" + strftime("%Y-%m-%d %H:%M", localtime(version.mtime)))

	def keep(self, right):
		conflict = self.conflicts[self.index]
		if right:
			self.kept = self.other
		self.other += 1
		if self.other < len(conflict.versions):
			self.showPair()
			return
		conflict.choice = self.kept
		self.index += 1
		if self.index >= len(self.conflicts):
			self.close(RULE_TARGET)
			return
		self.kept, self.other = 0, 1
		self.showPair()

	def rest(self, rule):
		self.close(rule)

	def cancel(self):
		for conflict in self.conflicts:
			conflict.choice = None
		self.close(None)


class PiconMoreScreen(Screen):
	"""The BLUE "More" menu like the settings: the functions on the left, the explanation of the selected one on the
	right; closes with the function to run."""
	skin = ScaledSkin(screenHeader("PiconManagerMore", "More") + """
		<widget name="list" position="20,54" size="600,544" itemHeight="32" font="Regular;22" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="help" position="640,74" size="500,520" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	SEPARATOR = "\u2014" * 14

	def __init__(self, session, choices, title=None):
		Screen.__init__(self, session)
		self.choices = choices  # (text, function, explanation); None: a line between the groups (never selected)
		self.lastIndex = 0
		self.setTitle(title or _("More"))
		self["list"] = MenuList([x[0] if x else self.SEPARATOR for x in choices])
		self["help"] = Label()
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("OK"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"], {
			"ok": self.select,
			"green": self.select,
			"cancel": self.close,
			"red": self.close,
		}, -1)
		self["list"].onSelectionChanged.append(self.selectionChanged)
		self.onLayoutFinish.append(self.showDescription)

	def selectionChanged(self):
		"""A line between the groups is passed over in the direction the cursor went."""
		index = self["list"].getSelectedIndex()
		if 0 <= index < len(self.choices) and self.choices[index] is None:
			target = stepOver(index, self.lastIndex, len(self.choices))
			self.lastIndex = index
			self["list"].moveToIndex(target)  # calls this again
			return
		self.lastIndex = index
		self.showDescription()

	def showDescription(self):
		index = self["list"].getSelectedIndex()
		choice = self.choices[index] if 0 <= index < len(self.choices) else None
		self["help"].setText(choice[2] if choice else "")

	def select(self):
		index = self["list"].getSelectedIndex()
		if 0 <= index < len(self.choices) and self.choices[index]:
			self.close(self.choices[index][1])


INFO_SOURCE = "https://github.com/oe-alliance-plugins/PiconManager"
INFO_LICENSE = "GNU General Public License v3 (GPLv3)"
INFO_HISTORY = "einfall & schomi, shadowrider & NaseDC, Oberhesse, jbleyel, MrServo, Lululla, Masta2002"
INFO_SETS = ("picons.vuplus-support.org", "picons/picons (PiconBrowser)", "PiconsUpdater", "OwnerPlugins/logos")
REPORT_TAIL = 96 * 1024  # bytes of a log or report file the info screen shows (the end of it)
SUPPORT_TAIL = 512 * 1024  # and the support file takes
SUPPORT_FILE = "piconmanager-info.txt"
CHECK_FILE = "piconmanager-check.txt"


def logFile():
	"""The log file, "" when the debug log is off or goes into the enigma2 log."""
	target = logTarget()
	return "" if target == CONSOLE else target


def reportFolder():
	"""The folder of the text files of the plugin (check report, support file): the one of the log file, else /tmp."""
	folder = dirname(logFile())
	return folder if folder and isdir(folder) else "/tmp"


def fileTail(path, size):
	"""The end of a text file (at most size bytes, from a whole line on), None when it can not be read."""
	try:
		with open(path, "rb") as f:
			total = f.seek(0, 2)
			f.seek(max(0, total - size))
			data = f.read()
	except OSError:
		return None
	if total > size:
		data = data.partition(b"\n")[2]
	return data.decode("utf-8", "replace")


def pillowVersion():
	try:
		from PIL import __version__ as version
		return version
	except ImportError:
		return _("not installed")


def folderLine(path):
	"""A picon folder for the system page: picons (links), free space of its drive. Read in a thread."""
	if not isdir(path):
		return f"{path}: {_('not found')}"
	count, links = piconCount(path)
	free = freeBytes(path)
	text = f"{path}: {_('Picons: %d') % count}"  # a label, no plural: "1 picons" / the plural forms of other languages
	if links:
		text += f", {_('Symlinks: %d') % links}"
	return text + (f", {_('free: %s') % formatBytes(free)}" if free is not None else "")


class PiconInfoScreen(Screen):
	"""More > Info: the plugin, the receiver and the picon folders, the reports (debug log, picon check, channels
	without picon, changes, sets and sources) on pages LEFT / RIGHT; GREEN writes them into one file for a forum post."""
	skin = ScaledSkin(screenHeader("PiconManagerInfo", "Info") + """
		<widget name="text" position="20,60" size="1120,580" font="Regular;20" foregroundColor="#00f8f2e6" transparent="1" scrollbarMode="showOnDemand" />
""" + colorButtons(652, ("red", "green", "yellow", "blue"), step=225, widths=(180,), widgets=("yellow", "blue")) + """
		<ePixmap position="920,653" size="47,30" zPosition="3" pixmap="{pic}button_leftright.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_leftright" position="972,652" size="178,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
	</screen>""")

	PAGES = 3

	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = "PiconManagerInfo"
		self.page = 0
		self.report = "log"
		self.systemText = ""
		self.closed = False
		self["text"] = ScrollLabel()
		self["key_red"] = Label(_("Close"))
		self["key_green"] = Label(_("Save"))
		self["key_yellow"] = Label()
		self["ring_yellow"] = Pixmap()
		self["key_blue"] = Label()
		self["ring_blue"] = Pixmap()
		self["key_leftright"] = Label(_("Page"))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "DirectionActions"], {
			"ok": self.close,
			"cancel": self.close,
			"red": self.close,
			"green": self.save,
			"yellow": self.chooseReport,
			"blue": self.clearLog,
			"up": self.pageUp,
			"down": self.pageDown,
			"left": self.previousPage,
			"right": self.nextPage,
		}, -1)
		self.onClose.append(self.setClosed)
		self.onLayoutFinish.append(self.start)

	def setClosed(self):
		self.closed = True

	def start(self):
		self.showPage()
		gui = self.systemGui()
		threads.deferToThread(self.systemFolders, gui["folders"]).addCallbacks(lambda lines: self.systemDone(gui, lines), lambda failure: self.systemDone(gui, [str(failure.value)]))

	# pages

	def pageNames(self):
		return (_("About"), _("System"), self.reportName(self.report))

	def nextPage(self):
		self.page = (self.page + 1) % self.PAGES
		self.showPage()

	def previousPage(self):
		self.page = (self.page - 1) % self.PAGES
		self.showPage()

	def pageUp(self):
		self["text"].pageUp()

	def pageDown(self):
		self["text"].pageDown()

	def showPage(self):
		self.setTitle(f"{self.pageNames()[self.page]} ({self.page + 1}/{self.PAGES})")
		reports = self.page == 2
		self["key_yellow"].setText(_("Reports") if reports else "")
		(self["ring_yellow"].show if reports else self["ring_yellow"].hide)()
		clear = reports and self.report == "log" and bool(logFile())
		self["key_blue"].setText(_("Clear log") if clear else "")
		(self["ring_blue"].show if clear else self["ring_blue"].hide)()
		if self.page == 0:
			self["text"].setText(self.aboutText())
		elif self.page == 1:
			self["text"].setText(self.systemText or _("Please wait..."))
		else:
			self.setText(self.reportText(self.report), self.report == "log")

	def setText(self, text, bottom=False):
		"""The text, with bottom its end in view (the newest lines of the log); images whose ScrollLabel has no
		showBottom go to the last page."""
		if not bottom:
			self["text"].setText(text)
			return
		try:
			self["text"].setText(text, showBottom=True)
		except TypeError:
			self["text"].setText(text)
			with suppress(Exception):
				self["text"].lastPage()

	# about

	def aboutText(self):
		lines = [f"{pname}   {_('V')} {pversion}", "", f"{_('License')}: {INFO_LICENSE}", f"{_('Source code')}: {INFO_SOURCE}", "",
			f"{_('Picon sets')}: {', '.join(INFO_SETS)}", _("Thanks to vuplus-support.org for the webspace of the picon sets."), "",
			f"{_('Made by')}: {INFO_HISTORY}"]
		return "\n".join(lines)

	# system

	def systemGui(self):
		"""What the system page reads from enigma2 (in the GUI thread): settings and the picon folders."""
		pm = config.plugins.piconmanager
		chosen = chosenPiconFolder()
		folders = [piconFolder()]
		for path in imagePiconPaths() + displayPiconPaths() + rendererSearchPaths():
			if path and path not in folders:
				folders.append(path)
		log_ = pm.logfile.getText() + (f" ({pm.logsize.getText()})" if logFile() else "")
		return {"folders": folders, "settings": [
			f"{_('Picon folder')}: {chosen or _('automatic')} -> {folders[0]}",
			f"{_('Save service name picons (SNP) as:')} {pm.snpsave.getText()}",
			f"{_('Bouquets:')} {bouquetState()}",
			f"{_('Picon style:')} {styleSummary()}",
			f"{_('Debug log:')} {log_}",
		]}

	@staticmethod
	def systemFolders(folders):
		"""The slow part of the system page (a thread): picons of the folders, free space, the programs."""
		lines = [folderLine(x) for x in folders]
		free = freeBytes("/")
		lines += ["", f"{_('Internal flash')}: {_('free: %s') % formatBytes(free) if free is not None else '?'}"]
		lines += ["", f"Python {python_version()}, Pillow {pillowVersion()}"]
		tools = (("7z", ("7za", "7z", "7zr"), _("Load / restore picons ...")), ("unrar", ("unrar",), _("Load / restore picons ...")),
			("grab", ("grab",), _("Picon from the TV picture (experimental)")))
		for name, programs, use in tools:
			path = next((x for x in (which(y) for y in programs) if x), None)
			lines.append(f"{name}: {path or _('not installed')} - {use}")
		return lines

	def systemDone(self, gui, lines):
		if self.closed:
			return
		self.systemText = "\n".join([f"{_('Image')}: {imageInfo()}", f"{pname} {pversion}", "", *gui["settings"], "",
			f"{_('Picon folders')}:", *lines])
		if self.page == 1:
			self["text"].setText(self.systemText)

	# reports

	REPORTS = ("log", "check", "missing", "changes", "sets")

	def reportName(self, key):
		return {"log": _("Debug log"), "check": _("Check the picons"), "missing": _("Channels without picon"),
			"changes": _("Changes"), "sets": _("Sets and sources")}[key]

	def chooseReport(self):
		if self.page != 2:
			return
		helps = {"log": _("The end of the debug log of the plugin (downloads with times, settings, errors). Switch it on in the settings (MENU): \"Debug log\"."),
			"check": _("The last result of More > Check the picons: for every channel why the image shows no picon."),
			"missing": _("The channels the last complete download found no picon for (picon folder of the plugin)."),
			"changes": _("The changes of the bouquet picon editor undo can take back, and the merges and moves of More > Tidy up the picon folders."),
			"sets": _("The sets of the picon folder with their bouquets and picon style, and the own sources of Load / restore picons.")}
		choices = [(self.reportName(x), lambda key=x: key, helps[x]) for x in self.REPORTS]
		self.session.openWithCallback(self.reportChosen, PiconMoreScreen, choices, _("Reports"))

	def reportChosen(self, function=None):
		if callable(function):
			self.report = function()
			self.showPage()

	def reportText(self, key):
		folder = piconFolder()
		if key == "log":
			target = logTarget()
			if not target:
				return _("The debug log is off. Switch it on in the settings (MENU): \"Debug log\".")
			if target == CONSOLE:
				return _("The debug log goes into the enigma2 log.")
			text = fileTail(target, REPORT_TAIL)
			return f"{target}\n\n{text}" if text else _("The debug log is empty.")
		if key == "check":
			path = join(reportFolder(), CHECK_FILE)
			text = fileTail(path, REPORT_TAIL)
			return f"{path}\n\n{text}" if text else _("No report yet: More > Check the picons writes it.")
		if key == "missing":
			path = dataPath(folder, MISSING_FILE)
			text = fileTail(path, REPORT_TAIL)
			return f"{path}\n\n{text}" if text else _("No list: the last complete download found a picon for every channel (or there was none yet).")
		if key == "changes":
			return self.changesText(folder)
		return self.setsText(folder)

	@staticmethod
	def changesText(folder):
		lines = [f"{_('Bouquet picon editor')} ({folder}):"]
		journal = readJournal(folder)
		for change in reversed(journal):
			with suppress(TypeError, ValueError, OSError, OverflowError):
				when = strftime("%Y-%m-%d %H:%M:%S", localtime(float(change.get("time", 0))))
				lines.append(f"  {when}  {change.get('label', '')}  ({_('Files: %d') % len(change.get('files', []))})")
		if not journal:
			lines.append(f"  {_('none')}")
		lines += ["", f"{_('Tidy up the picon folders')}:"]
		records = readRecords()
		for record in records:
			sources = ", ".join(f"{x[0]} -> {x[1]}" for x in record.get("sources", []))
			kind = _("Moved") if record.get("move") else _("Merged")
			lines.append(f"  {stampText(record['stamp'])}  {kind}: {record['target']}")
			lines.append(f"    {_('Picons copied: %d') % (len(record.get('copied', [])) + len(record.get('links', [])))}, {_('Picons replaced: %d') % len(record.get('replaced', []))}")
			if sources:
				lines.append(f"    {sources}")
		if not records:
			lines.append(f"  {_('none')}")
		return "\n".join(lines)

	@staticmethod
	def setsText(folder):
		lines = [f"{_('Sets of the picon folder')} ({folder}):"]
		sets = folderSets(folder)
		for entry in reversed(sets):
			fields = entry.get("name", "").split(" | ")
			style = parseStyleTag(entry.get("url", ""))[1]
			lines.append(f"  {entry.get('loaded', '')}  {' | '.join(fields[1:] or fields)}")
			lines.append(f"    {_('Bouquets:')} {bouquetNames(entry.get('bouquets', []))}")
			lines.append(f"    {_('Picon style:')} {styleSummary(style)}")
		if not sets:
			lines.append(f"  {_('none')}")
		lines += ["", f"{_('Own sources')} ({SOURCES_FILE}):"]
		entries = sourceEntries()
		lines += [f"  {name + ': ' if name else ''}{source}" for source, name in entries] or [f"  {_('none')}"]
		return "\n".join(lines)

	# keys

	def clearLog(self):
		target = logFile()
		if self.page != 2 or self.report != "log" or not target:
			return
		self.session.openWithCallback(self.clearLogNow, MessageBox, _("Clear the debug log?") + f"\n{target}", MessageBox.TYPE_YESNO, default=False)

	def clearLogNow(self, answer):
		target = logFile()
		if not answer or not target:
			return
		for path in (target, f"{target}.1"):
			with suppress(OSError):
				remove(path)
		log(f"===== PiconManager {pversion} | {imageInfo()} | Python {python_version()} =====")
		self.showPage()

	def save(self):
		"""About, system and every report into one text file (for a forum post)."""
		path = join(reportFolder(), SUPPORT_FILE)
		parts = [f"PiconManager {pversion} - {strftime('%Y-%m-%d %H:%M')}", self.aboutText(), self.systemText or ""]
		for key in self.REPORTS:
			text = self.reportText(key)
			if key == "log" and logFile():
				text = fileTail(logFile(), SUPPORT_TAIL) or text
			parts.append(f"===== {self.reportName(key)} =====\n{text}")
		try:
			with open(path, "w", encoding="utf-8") as f:
				f.write("\n\n".join(parts) + "\n")
		except OSError as e:
			self.session.open(MessageBox, _("Could not write %s") % path + f"\n{e}", MessageBox.TYPE_ERROR)
			return
		self.session.open(MessageBox, _("Saved: %s") % path, MessageBox.TYPE_INFO, timeout=10)


def listsHelp():
	return _("Only lists of the channels: no picons, just which channels have a picon and which have none, with the names of the picon files.")


class PiconBackupScreen(ConfigListScreen, Screen):
	"""The options of a backup of the picon folder (kept for the next one); GREEN closes with True: back up."""
	skin = ScaledSkin(screenHeader("PiconManagerBackup", "Back up the picons") + """
		<widget name="config" position="20,54" size="790,400" itemHeight="32" font="Regular;22" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="20,470" size="790,130" font="Regular;22" foregroundColor="#00fba207" transparent="1" />
		<widget name="settinghelp" position="830,74" size="310,520" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	def __init__(self, session, folder):
		Screen.__init__(self, session)
		self.folder = folder
		self.liste = []
		self.helps = []
		ConfigListScreen.__init__(self, self.liste, on_change=self.loadList)
		self.setTitle(_("Back up the picons"))
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Back up"))
		self["info"] = Label()
		self["settinghelp"] = Label()
		self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
			"ok": self.ok,
			"green": self.start,
			"cancel": self.cancel,
			"red": self.cancel,
		}, -1)
		pm = config.plugins.piconmanager
		self.elements = (pm.backup_kind, pm.backup_names, pm.backup_scope, pm.backup_lists, pm.backup_channels, pm.backup_listformat, pm.backup_path)
		self.initialValues = [(x, x.value) for x in self.elements]
		self["config"].onSelectionChanged.append(self.showDescription)
		self.onLayoutFinish.append(self.loadList)

	def loadList(self):
		pm = config.plugins.piconmanager
		self.liste = []
		self.helps = []

		def entry(text, element, description):
			self.liste.append(getConfigListEntry(text, element))
			self.helps.append(description)
		entry(_("Back up as:"), pm.backup_kind, _("A ZIP file (one file, also for a PC) or a folder with the picons.") + " " + listsHelp())
		if pm.backup_kind.value == "lists":
			entry(_("Channels:"), pm.backup_channels, _("The channels of the bouquets, or every TV and radio channel the receiver knows, also those in no bouquet (after a channel search easily thousands)."))
			entry(_("Format of the lists:"), pm.backup_listformat, _("Text: columns below each other, to read in any editor. CSV: for a spreadsheet, separated by semicolons or commas as usual in the language of the receiver."))
			entry(_("File names:"), pm.backup_names, _("The picon names in the lists: as in the picon folder (without picon: the service reference name) or in a name format."))
		else:
			self.picturesEntries(entry)
		entry(_("Back up to:"), pm.backup_path, _("The folder the lists are saved in (OK: choose it). They get a folder of their own: channel-lists_<date and time>.")
			if pm.backup_kind.value == "lists" else _("The folder the backup is saved in (OK: choose it). The backup gets the name picons_<folder>_<date and time>."))
		self["config"].setList(self.liste)
		self["info"].setText(_("Picon folder: ") + self.folder)
		self.showDescription()

	def picturesEntries(self, entry):
		"""The options of a backup with picons."""
		pm = config.plugins.piconmanager
		entry(_("File names:"), pm.backup_names, _("As in the picon folder, or the picon of every channel of the bouquets under its name in a name format: e.g. for another image or a set by channel name. Several channels with the same name: the picon of the first one."))
		if not pm.backup_names.value:
			entry(_("Picons:"), pm.backup_scope, _("Every picon of the picon folder, or only the picons the channels of the bouquets show."))
		entry(_("Lists of the channels (CSV):"), pm.backup_lists, _("picons-found.csv, picons-missing.csv and picons-no-name.csv with channel, picon, orbital position, bouquet and service reference: the channels with picon, without picon and without a file name in the name format."))

	def showDescription(self):
		index = self["config"].getCurrentIndex()
		self["settinghelp"].setText(self.helps[index] if 0 <= index < len(self.helps) else "")

	def ok(self):
		current = self["config"].getCurrent()
		if current and current[1] is config.plugins.piconmanager.backup_path:
			start = current[1].value
			self.session.openWithCallback(self.folderChosen, LocationBox, text=_("Back up to:"), currDir=start if isdir(start) else "/media/")
		elif hasattr(self, "keySelect"):  # openATV: OK opens the choices of an option
			self.keySelect()

	def folderChosen(self, folder):
		if folder:
			config.plugins.piconmanager.backup_path.value = folder
			self.loadList()

	def start(self):
		for element in self.elements:
			element.save()
		self.close(True)

	def cancel(self):
		for element, value in self.initialValues:
			element.value = value
		self.close(False)


class PiconManagerBouquetScreen(Screen):
	"""Choose the bouquets whose channels get picons (OK toggles a bouquet)."""
	skin = ScaledSkin(screenHeader("PiconManagerBouquetScreen", "Choose the bouquets") + """
		<widget name="list" position="20,54" size="700,520" itemHeight="32" font="Regular;24" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="info" position="750,74" size="390,500" font="Regular;24" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green", "yellow")) + """
	</screen>""")

	def __init__(self, session):
		Screen.__init__(self, session)
		self.setTitle(_("Choose the bouquets"))
		self["info"] = Label()
		self.channels = {}  # bouquet file: refKey() of its channels, as the download counts them
		self.totalKey, self.totalCount = None, 0  # the chosen bouquets and their channels (showInfo())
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
				self.channels[fileName] = {refKey(x[0]) for x in iterBouquetServices(ref, False) if not (excludeIptv and isIptvService(x[0]))}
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
		key = tuple(x[1] for x in chosen)
		if self.totalKey != key:  # the union of the channels only when the choice changed, not per cursor move
			total = set()
			for x in chosen:
				total |= self.channels.get(x[1], set())
			self.totalKey, self.totalCount = key, len(total)
		lines = []
		if current:
			lines += [_("Bouquet:") + " " + current[0][0], _("Channels:") + " {}".format(len(self.channels.get(current[0][1], ()))), ""]
		lines += [_("For the download:"), _("Bouquets:") + " {} / {}".format(len(chosen), len(entries)), _("Channels:") + " {}".format(self.totalCount)]
		self["info"].setText("\n".join(lines))

	def toggle(self):
		self["list"].toggleSelection()
		self.showInfo()

	def toggleAll(self):
		self["list"].toggleAllSelection()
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


STYLE_SETTINGS = ("style_enabled", "background", "bg_file", "bg_color", "bg_opacity", "bg_finish", "bg_color2", "bg_texture", "vignette",
	"logo_effect", "glow_color", "logo_mono", "contrast", "mirror", "mirror_strength", "mirror_size", "mirror_all", "glass", "glass_file", "padding", "offset",
	"nowhite", "shape", "shape_strength", "shape_round", "frame", "frame_width", "frame_color", "frame_finish", "frame_color2", "frame_opacity",
	"style_size", "reduce_colors", "corners", "brighten",  # corners / brighten: reset with the others (2.7.5, see migrateStyleSettings)
	) + TEXT_SETTINGS
STYLE_HEADERS = {x: NoSave(ConfigNothing()) for x in ("background", "logo", "shape", "text", "output")}  # the section lines of the style options
STYLE_FOLDER = "/etc/enigma2/PiconManager/styles"  # the saved styles, a JSON file each
STYLE_EXPORT_FOLDERS = ("/media/hdd", "/media/usb", "/tmp")  # export into the first one there is, import from all
STYLE_EXPORT_PREFIX = "piconmanager_style_"
STYLE_FORMAT = "piconmanager_style"


def styleFileName(name):
	"""A file name for a style name: letters, digits, space, - _ . (others as _)."""
	return "".join(c if c.isalnum() or c in " -_." else "_" for c in name).strip(" .") or "style"


def currentStyleValues():
	pm = config.plugins.piconmanager
	return {x: getattr(pm, x).value for x in STYLE_SETTINGS}


def writeStyleFile(path, name, values):
	"""A style file: the look of the picons (not whether text picons are created: that is how a download works)."""
	values = {x: y for x, y in values.items() if x != "text_picons"}
	atomicWrite(path, jsonDumps({STYLE_FORMAT: 1, "name": name, "plugin": pversion, "settings": values}, ensure_ascii=False, indent=1))


def readStyleFile(path):
	"""(name, settings) of a style file, None for another or broken file."""
	try:
		with open(path, encoding="utf-8") as f:
			data = jsonLoad(f)
	except (OSError, ValueError):
		return None
	if not isinstance(data, dict) or STYLE_FORMAT not in data or not isinstance(data.get("settings"), dict):
		return None
	name = data.get("name")
	return (name if isinstance(name, str) and name.strip() else basename(path)[:-5]), data["settings"]


def savedStyles():
	"""[(name, path)] of the saved styles, by name."""
	styles = []
	with suppress(OSError):
		for fileName in listdir(STYLE_FOLDER):
			if fileName.endswith(".json"):
				style = readStyleFile(join(STYLE_FOLDER, fileName))
				if style:
					styles.append((style[0], join(STYLE_FOLDER, fileName)))
	return sorted(styles, key=lambda x: x[0].lower())


def applyStyleValues(values):
	"""Set the style settings (not saved) to the values of a style file; an option the file lacks (an older version)
	gets its default, a value this receiver does not have (a graphic of your own that is not here) too. The
	options of the text picons a file lacks stay as they are (a style of a version before them; whether text
	picons are created is never in a style file). Returns the options of the file that were not used."""
	pm = config.plugins.piconmanager
	PiconStyleScreen.refreshGraphics()
	unused = []
	for key in STYLE_SETTINGS:
		if key in TEXT_SETTINGS and key not in values:
			continue
		element = getattr(pm, key)
		value = values.get(key, element.default)
		if isinstance(element, ConfigYesNo):
			ok = isinstance(value, bool)
		else:
			ok = isinstance(value, str) and value in [x[0] if isinstance(x, tuple) else x for x in element.choices.choices]
		if not ok:
			if key in values:
				unused.append(key)
			value = element.default
		element.value = value
	return unused


GRID_SIZES = (1, 4, 6)  # key 0: one picon before / after, 4 or 6 picons with the style


def textLines(text, width=50):
	"""About the lines a text takes in a field of width characters (word wrap; a little less than the field holds,
	the letters of the languages differ in width)."""
	lines = 0
	for paragraph in text.split("\n"):
		line = 0
		for word in paragraph.split():
			if line and line + 1 + len(word) > width:
				lines += 1
				line = len(word)
			else:
				line += len(word) + (1 if line else 0)
		lines += 1
	return lines


def styleTiles():
	"""Skin of the multi view below the before / after preview: 2 x 2 tiles (4) and 3 x 2 tiles (6)."""
	parts = []
	for count, cols, w, h in ((4, 2, 260, 156), (6, 3, 173, 104)):
		gap = (540 - cols * w) // (cols - 1)
		for i in range(count):
			x, y = 600 + (i % cols) * (w + gap), 268 + (i // cols) * (h + 28)
			parts.append(f'<widget name="tile{count}_{i}" position="{x},{y}" size="{w},{h}" zPosition="3" transparent="1" alphatest="blend" />')
			parts.append(f'<widget name="tilename{count}_{i}" position="{x},{y + h + 2}" size="{w},24" font="Regular;17" foregroundColor="#00f8f2e6" '
				'transparent="1" halign="center" noWrap="1" />')
	return "\n\t\t".join(parts)


class PiconStyleScreen(ConfigListScreen, Screen):
	"""The picon style with a live preview: the picon of the selected set before and after, and whether the set gets
	the style (background and mirror effect only for transparent picons). The picons of the channels of the bouquets
	can be paged (yellow / blue, CH- / CH+) and shown 4 or 6 at a time (key 0)."""
	closed = True  # see PiconManagerScreen.closed
	skin = ScaledSkin(screenHeader("PiconStyleScreen", "Picon style") + """
		<ePixmap position="600,16" size="47,30" zPosition="3" pixmap="{pic}button_menu.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_styles" position="652,15" size="86,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
		<widget name="config" position="20,54" size="560,576" itemHeight="32" font="Regular;22" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="description" position="600,412" size="540,230" font="Regular;19" foregroundColor="#00f8f2e6" transparent="1" />
		<widget name="separator" position="600,404" size="540,2" backgroundColor="#00808080" zPosition="2" />
		<widget name="beforename" position="600,60" size="260,30" font="Regular;20" foregroundColor="#00fba207" transparent="1" halign="center" noWrap="1" />
		<widget name="aftername" position="880,60" size="260,30" font="Regular;20" foregroundColor="#00fba207" transparent="1" halign="center" noWrap="1" />
		<eLabel position="598,92" size="264,160" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="600,94" size="260,156" backgroundColor="#00202020" zPosition="2" />
		<eLabel position="878,92" size="264,160" backgroundColor="#00f8f2e6" zPosition="1" />
		<eLabel position="880,94" size="260,156" backgroundColor="#00202020" zPosition="2" />
		<widget name="before" position="600,94" size="260,156" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="after" position="880,94" size="260,156" zPosition="3" transparent="1" alphatest="blend" />
		<widget name="setinfo" position="600,260" size="540,140" font="Regular;19" foregroundColor="#00fff000" transparent="1" />
		""" + styleTiles() + """
""" + colorButtons(652, ("red", "green", "yellow", "blue"), step=180, widths=(145,), font=20, widgets=("yellow", "blue")) + """
		<widget name="ring_channel" position="745,653" size="47,30" zPosition="3" pixmap="{pic}button_channel.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_channel" position="797,652" size="110,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
		<widget name="ring_0" position="915,653" size="47,30" zPosition="3" pixmap="{pic}button_0.png" scale="1" transparent="1" alphatest="blend" />
		<widget name="key_0" position="967,652" size="185,31" font="Regular;20" transparent="1" zPosition="3" valign="center" noWrap="1" />
	</screen>""")

	lastValues = None  # oneOff: the values of STYLE_SETTINGS saved last (startValues of the next one for that picon)
	DESCRIPTION_LINES = 9  # the lines of the description field (230 px, font 19)
	SETINFO_LINES = 5  # the lines of the set field (140 px, font 19)

	def __init__(self, session, previewUrls=None, tempDir=picon_tmp_dir, channelSource=None, oneOff=False, previewFile=None, startValues=None):
		"""oneOff: a style for one picon only (the bouquet picon editor): closes with the Style (None: cancelled) and
		puts the settings back; previewFile: a picon file of the receiver as the preview picon; startValues: the
		lastValues of the style chosen for this picon before (the editor goes on from it)."""
		Screen.__init__(self, session)
		self.closed = False  # see PiconManagerScreen.closed
		self.extracting = False  # the background of a picon set is made (MENU)
		pm = config.plugins.piconmanager
		self.oneOff = oneOff
		self.previewUrls = (previewFile, None, "") if previewFile else previewUrls or (None, None, "")
		previewUrl, sampleUrl, _setName = self.previewUrls
		# the picon the preview shows: the picons of the channels (paged), of the standard channel, the sample of the
		# set or a transparent logo
		sources = [("channels", _("Picons of the channels"))] if channelSource else []
		if previewUrl:
			sources.append(("channel", _("Picon of the channel")))
		if sampleUrl and sampleUrl != previewUrl:
			sources.append(("sample", _("Sample picon of the set")))
		sources.append(("demo", _("Transparent logo")))
		self.source = NoSave(ConfigSelection(default=sources[0][0], choices=sources))
		self.channelSource = channelSource
		self.pageItems = None  # (label, [url, ...]) of the channels, None while they load
		self.pageIndex = 0
		self.pageFiles = {}  # index: picon file, False when the set has no picon for the channel
		self.pageTransparent = {}  # index: transparent picon
		self.grid = 1
		self.pageCounter = 0
		self.pageLock = Lock()  # one download of a paged picon at a time (paging and preloading)
		self.refreshGraphics()
		self.styleElements = [getattr(pm, x) for x in STYLE_SETTINGS]  # not self.items: a Screen is a dict, closing it calls self.items()
		self.initialValues = [(x, x.value) for x in self.styleElements]
		for element, value in zip(self.styleElements, startValues or ()):
			element.value = value
		if oneOff:
			pm.style_enabled.value = True  # a style for this picon also when the downloads have none (put back on close)
		ConfigListScreen.__init__(self, self.configItems(), session=session, on_change=self.sourceChanged)
		self.setTitle(_("Picon style for this picon") if oneOff else _("Picon style"))
		self.tempDir = tempDir
		self.files = {x: join(tempDir, f"style_{x}.png") for x in ("channel", "sample", "demo")}
		self.transparent = {}  # source: transparent (None: not loaded)
		self.setTransparent = None  # the picons of the set: transparent
		self.setState = _("Please wait...")
		self.counter = 0
		self["before"] = Pixmap()
		self["after"] = Pixmap()
		for count in GRID_SIZES[1:]:
			for i in range(count):
				self[f"tile{count}_{i}"] = Pixmap()
				self[f"tilename{count}_{i}"] = Label()
		self["beforename"] = Label(_("Picon of the channel"))
		self["aftername"] = Label(_("With the style"))
		self["description"] = Label()
		self["separator"] = Label()  # the line between the preview with the set information and the description
		self.lastIndex = 0
		self.lastTextShown = False  # the preview shows a text picon (textSelection)
		self["config"].onSelectionChanged.append(self.skipHeader)
		self["config"].onSelectionChanged.append(self.showHelp)
		self["config"].onSelectionChanged.append(self.textSelection)
		self["setinfo"] = Label(self.setState)
		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Save"))
		paging = bool(channelSource)  # yellow / blue, CH+ / CH- and 0: only with the picons of the channels
		self["key_yellow"] = Label(_("Previous picon") if paging else "")
		self["key_blue"] = Label(_("Next picon") if paging else "")
		self["key_channel"] = Label(_("Page") if paging else "")
		self["key_0"] = Label(_("Multi view") if paging else "")
		self["key_styles"] = Label(_("Styles"))  # MENU: the bar is full, the key sits left of the title (key_menu: ConfigListScreen of openATV sets it to "MENU")
		for name in ("ring_yellow", "ring_blue", "ring_channel", "ring_0"):
			self[name] = Pixmap()
			if not paging:
				self.onLayoutFinish.append(self[name].hide)
		self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
			"cancel": self.cancel,
			"red": self.cancel,
			"ok": self.save,
			"green": self.save,
			"yellow": lambda: self.page(-1),
			"blue": lambda: self.page(1),
		}, -2)
		self["pageActions"] = ActionMap(["ChannelSelectBaseActions", "NumberActions"], {
			"prevBouquet": lambda: self.page(-1),
			"nextBouquet": lambda: self.page(1),
			"0": self.toggleGrid,
		}, -3)  # before the number keys of the config list
		self["menuActions"] = ActionMap(["MenuActions"], {"menu": self.styleMenu}, -2)
		self.onLayoutFinish.append(self.loadSamples)
		self.onLayoutFinish.append(self.loadChannels)
		self.onLayoutFinish.append(self.showHelp)
		self.onLayoutFinish.append(self.showGrid)

	@staticmethod
	def refreshGraphics():
		"""Graphics of your own added or removed since the plugin was loaded: the choices of their lines."""
		pm = config.plugins.piconmanager
		for element, choices in ((pm.bg_file, graphicChoices("backgrounds")), (pm.glass_file, graphicChoices("glass"))):
			keys = [x[0] for x in choices]
			if keys != [x[0] for x in element.choices.choices]:
				value = element.value
				element.setChoices(choices, default=keys[0])
				element.value = value if value in keys else keys[0]

	def styleEntries(self):
		"""(text, setting) of the style options shown, in sections: the options of a choice only when it is used
		(colour, finish, mirror effect, frame ...), padding and offset only for a logo style. The text picons also
		without a style (not for one picon: its text is made already)."""
		pm = config.plugins.piconmanager
		entries = [(_("Picon style:"), pm.style_enabled)]
		if not pm.style_enabled.value:
			return entries + self.textEntries()
		if styleAvailable():
			entries += [self.header("background", _("Background")), (_("Background:"), pm.background)]
			if pm.background.value == "file":
				entries.append((_("Graphic:"), pm.bg_file))
			if pm.background.value == "color":
				entries += [(_("Colour:"), pm.bg_color), (_("Opacity:"), pm.bg_opacity), (_("Finish:"), pm.bg_finish)]
				if pm.bg_finish.value in FINISHES_COLOR2:
					entries.append((_("Second colour:"), pm.bg_color2))
				entries.append((_("Texture:"), pm.bg_texture))
			if pm.background.value:
				entries.append((_("Vignette:"), pm.vignette))
			entries += [self.header("logo", _("Logo")), (_("Logo effect:"), pm.logo_effect)]
			if pm.logo_effect.value == "glow":
				entries.append((_("Glow colour:"), pm.glow_color))
			entries.append((_("Logo in one colour:"), pm.logo_mono))
			if not pm.logo_mono.value:  # the logo in one colour replaces the contrast
				entries.append((_("Logo contrast:"), pm.contrast))
			entries.append((_("Mirror effect:"), pm.mirror))
			if pm.mirror.value:
				entries += [(_("Reflection strength:"), pm.mirror_strength), (_("Reflection height:"), pm.mirror_size),
					(_("Also picons with a background of their own:"), pm.mirror_all)]
			entries.append((_("Glass effect:"), pm.glass))
			if pm.glass.value == "file":
				entries.append((_("Glass graphic:"), pm.glass_file))
			if logoStyled(currentStyle()):
				entries += [(_("Padding:"), pm.padding), (_("Logo up / down:"), pm.offset)]
			entries += [(_("Remove a white background:"), pm.nowhite), self.header("shape", _("Shape and frame")), (_("Shape:"), pm.shape)]
			if pm.shape.value:
				entries.append((_("Strength:"), pm.shape_strength))
			if pm.shape.value in SHAPES_ROUND:
				entries.append((_("Round the corners:"), pm.shape_round))
			entries.append((_("Frame:"), pm.frame))
			if pm.frame.value:
				entries += [(_("Frame width:"), pm.frame_width), (_("Frame colour:"), pm.frame_color), (_("Frame finish:"), pm.frame_finish)]
				if pm.frame_finish.value in FINISHES_COLOR2:
					entries.append((_("Second frame colour:"), pm.frame_color2))
				entries.append((_("Frame opacity:"), pm.frame_opacity))
			entries += self.textEntries() + [self.header("output", _("Output")), (_("Picon size:"), pm.style_size)]
		entries.append((_("Reduce colors (smaller files):"), pm.reduce_colors))
		return entries

	def textEntries(self):
		"""The text picons: whether a download makes them, and their look (also for those of the bouquet picon editor)."""
		pm = config.plugins.piconmanager
		if self.oneOff or not styleAvailable():
			return []
		return [self.header("text", _("Text picons")), (_("Create text picons:"), pm.text_picons), (_("Font:"), pm.text_font),
			(_("Text colour:"), pm.text_color), (_("Font style:"), pm.text_weight), (_("Underline:"), pm.text_underline),
			(_("Outline:"), pm.text_outline), (_("Shadow:"), pm.text_shadow), (_("Letters:"), pm.text_case),
			(_("Lines at most:"), pm.text_lines), (_("Text size at most:"), pm.text_size)]

	@staticmethod
	def header(key, text):
		return (f"-------- {text} --------", STYLE_HEADERS[key])

	def skipHeader(self):
		"""The cursor does not stop on a section line: it goes on in the direction it came from (stepOver())."""
		configList = self["config"]
		index, items = configList.getCurrentIndex(), configList.list
		if 0 <= index < len(items) and any(items[index][1] is x for x in STYLE_HEADERS.values()):
			index = stepOver(index, self.lastIndex, len(items))
			self.lastIndex = index
			configList.setCurrentIndex(index)
		else:
			self.lastIndex = index

	def showHelp(self):
		"""The description of the selected option and how the style is given."""
		pm = config.plugins.piconmanager
		current = self["config"].getCurrent()
		element = current[1] if current else None
		backgroundHelp = _("The background is for transparent picons (logos without a background of their own, e.g. the transparent sets of picons/picons and the PiconsUpdater). Picons with a background of their own keep it; shape and frame apply to them too.")
		finishHelp = _("Finish: the surface of the colour (satin, high gloss, metallic and chrome for gold, silver and bronze, gradients, mother of pearl, holographic, chameleon). Made on the receiver, for every colour and picon size.")
		frameHelp = _("A frame inside the edge of the picon, along its shape, with a colour, finish and opacity of its own; the logo is placed inside it. Also for picons with a background of their own.")
		graphicHelp = _("PNG files in /etc/enigma2/PiconManager/backgrounds and /etc/enigma2/PiconManager/glass (or those of E2Piconizer), scaled to the picon size.")
		helps = {
			self.source: _("The picon the preview shows.") if not self.channelSource else _("The picon the preview shows. Picons of the channels: the picons of the channels of your bouquets in this set, yellow / blue or CH- / CH+ page through them, key 0 shows 4 or 6 at a time."),
			pm.background: backgroundHelp + "\n\n" + _("Colour: a background in one colour, with a finish and a texture."),
			pm.bg_file: graphicHelp,
			pm.bg_color: _("The colour of the background and how opaque it is."),
			pm.bg_opacity: _("The colour of the background and how opaque it is."),
			pm.bg_finish: finishHelp + "\n\n" + _("High gloss and a glass effect together give a double gloss."),
			pm.bg_color2: _("The second colour of a gradient or of the chameleon; automatic: a lighter shade (another hue for the chameleon)."),
			pm.bg_texture: _("A texture or pattern on the colour: brushed, linen, leather, hammered, mosaic, honeycomb, dots, stripes, checkered, glitter, rust, patina. With fewer colors the picons get larger with a texture."),
			pm.vignette: _("The background darker to its edges (along the shape): the logo stands out."),
			pm.logo_effect: _("Shadow: a soft shadow below the logo. Glow: a neon light around the logo in a colour of its own. Relief: the logo raised, with light and shadow edges. These take some time for every picon."),
			pm.glow_color: _("The colour of the glow around the logo."),
			pm.logo_mono: _("The logo in one colour, like the white picon sets: white parts inside the coloured parts of the logo (white text in a red box) become holes, a thin gap keeps the parts apart. Automatic: white on a dark background, black on a light one. For transparent picons (logos without a background of their own); it replaces the logo contrast."),
			pm.contrast: _("Dark parts light: black and dark grey text and outlines of a logo get white on a dark background. Light parts dark: white and light grey text gets dark on a light background. Automatic: as the background is. Coloured parts stay as they are, also text in a coloured box of the logo."),
			pm.mirror: _("A reflection below the logo, for transparent picons (logos without a background of their own). Picons with a background of their own get it with \"Also picons with a background of their own\"."),
			pm.mirror_strength: _("How strong and how high the reflection below the logo is (of the logo height)."),
			pm.mirror_size: _("How strong and how high the reflection below the logo is (of the logo height)."),
			pm.mirror_all: _("Picons with a background of their own get the mirror effect too: the whole picon gets smaller and is reflected, on the background of the style (or transparent)."),
			pm.glass: _("A glass graphic over the picon; \"as the background\" uses the one of the template."),
			pm.glass_file: graphicHelp,
			pm.padding: _("The room around the logo, of the picon size; \"as the background\" uses the room of the template. The logo is placed without its transparent edges: every logo of the set fills the same room.") + "\n\n" + _("With a frame or a shape the room counts from the inside of the frame; the logo never gets cut by the shape."),
			pm.offset: _("Moves the logo up (-) or down (+), of the picon height."),
			pm.nowhite: _("Logos on a white background (often logos of IPTV providers) get a transparent background: then they get the background, mirror and glass of the style like transparent logos."),
			pm.shape: _("The shape of the picon: rounded, chamfered, notched corners, pillow (sides pressed in), barrel (sides bulging), squircle, two corners, hexagon, slanted. For picons on a background and for picons with a background of their own; outside the shape the picon is transparent (the skin shows there)."),
			pm.shape_strength: _("How strong the shape is: the radius or size of the corners, how far the sides bend."),
			pm.shape_round: _("The pointed corners of the pillow and the barrel rounded."),
			pm.frame: frameHelp + "\n\n" + _("Line: a flat frame. 3D edge: a raised frame, lit from the top left. The template \"transparent frame\" has a frame of its own."),
			pm.frame_width: frameHelp,
			pm.frame_color: frameHelp,
			pm.frame_finish: finishHelp,
			pm.frame_color2: _("The second colour of a gradient or of the chameleon; automatic: a lighter shade (another hue for the chameleon)."),
			pm.frame_opacity: frameHelp,
			pm.style_size: _("Picon size: the picons are scaled to this size (e.g. smaller picons for a small skin)."),
			pm.reduce_colors: _("Fewer colors: for every set, the picons need much less space (pngquant, it gets installed when needed).") + " " + _("Gradients can show slight steps then."),
			pm.text_picons: _("Yes: a download makes a set of text picons (the channel names in the picon style) for all channels instead of loading the picons of the set; own picons are kept. Only for missing picons: after a download the channels without picon get one."),
			pm.text_font: _("The font of the text picons: automatic takes a bold font of the image. Fonts of your own (.ttf, .otf) go into /etc/enigma2/PiconManager/fonts."),
			pm.text_color: _("Automatic: white text on a dark background, dark text on a light one."),
			pm.text_weight: _("Bold and italic for every font (bold: thicker letters, italic: slanted letters)."),
			pm.text_underline: _("A line under every line of the name."),
			pm.text_outline: _("A thin outline around the letters (dark around light text, light around dark text): readable on every part of the background."),
			pm.text_shadow: _("A soft shadow down to the right of the letters."),
			pm.text_case: _("The channel name as in the channel list or in upper case."),
			pm.text_lines: _("A long channel name is wrapped into up to this many lines."),
			pm.text_size: _("The largest letters, of the picon height: a short name is not shown as a huge block."),
		}
		parts = [helps.get(element, "")] if helps.get(element) else []
		notes = [_("This style is only for this picon: your picon style settings stay as they are.") if self.oneOff else
			_("The style is given to the picons when they are downloaded. Another style loads all picons of the set again."),
			_("MENU: save, load, export and import styles.")]
		# the notes only as far as they fit below the help of the option (the field has about 9 lines)
		for note in notes:
			if textLines("\n".join(parts + [note])) <= self.DESCRIPTION_LINES:
				parts.append(note)
		self["description"].setText("\n".join(parts))

	def loadSamples(self):
		previewUrl, sampleUrl, setName = self.previewUrls
		urls = {"channel": previewUrl, "sample": sampleUrl, "demo": f"{PU_URL}/{PU_SAMPLE}"}

		def load():
			with suppress(OSError):
				makedirs(self.tempDir, exist_ok=True)
			return {x: isTransparent(self.files[x]) if url and getFile(url, self.files[x]) else None for x, url in urls.items()}

		def getFile(url, path):
			if url.startswith("/"):  # a picon file of the receiver (one picon of the bouquet picon editor)
				try:
					copy2(url, path)
					return True
				except OSError:
					return False
			return fetchFile(url, path, png=True)

		def loaded(result):
			if self.closed:
				return
			self.transparent = result
			self.setTransparent = result["channel"] if result["channel"] is not None else result["sample"]
			if self.setTransparent is False:
				state = _("The picons of this set have a background of their own: they keep it. Shape, frame, size and fewer colours apply to them, the mirror effect with \"Also picons with a background of their own\".")
				if self.source.value not in ("demo", "channels") and "demo" in dict(self.source.choices.choices):
					self.setSource("demo")  # the style is shown on a transparent logo
			elif self.setTransparent:
				state = _("The picons of this set are transparent: they get the style.")
			else:
				state = _("No preview picon of this set.")
			self.setState = _("Set:") + f" {setName}\n{state}" if setName else state
			if self.oneOff:  # one picon, no set: the texts about the set do not fit
				self.setState = ""
			self.sourceChanged()
		threads.deferToThread(load).addCallback(loaded)

	def loadChannels(self):
		"""The picons of the channels of the bouquets in this set (the names as the download takes them)."""
		if not self.channelSource:
			return

		def loaded(result):
			if self.closed:
				return
			self.pageItems = [] if isinstance(result, Failure) else result
			if isinstance(result, Failure):
				log(f"preview channels: {result.getErrorMessage()}")
			standard = self.previewUrls[0]  # start at the standard channel when the set has it
			self.pageIndex = next((i for i, (_label, urls) in enumerate(self.pageItems) if standard in urls), 0)
			if self.source.value == "channels" and not self.pageItems:
				# the set has no picon of the channels (another satellite / cable network): its sample picon instead
				choices = [x[0] for x in self.source.choices.choices]
				self.setSource(next((x for x in ("sample", "channel", "demo") if x in choices), "channels"))
				self.sourceChanged()
			elif self.source.value == "channels":
				self.page(0)
		threads.deferToThread(self.channelSource).addBoth(loaded)

	def fetchPage(self, index):
		"""The picon file of a channel of the paged list, None when the set has none (runs in a thread)."""
		with self.pageLock:
			if index in self.pageFiles:
				return self.pageFiles[index] or None
			path = join(self.tempDir, f"style_page{index}.png")
			with suppress(OSError):
				makedirs(self.tempDir, exist_ok=True)
			found = next((path for url in self.pageItems[index][1] if fetchFile(url, path, png=True)), False)
			if found:
				self.pageTransparent[index] = isTransparent(path)
			self.pageFiles[index] = found
			return found or None

	def page(self, direction):
		"""Page through the picons of the channels (direction -1 / 1, 0: show the current one); a channel without a
		picon in the set is skipped. In the multi view a whole page of picons."""
		if "channels" not in dict(self.source.choices.choices):
			return
		if self.source.value != "channels":
			self.setSource("channels")  # yellow / blue: the picons of the channels
			direction = 0
		if self.pageItems is None:
			self["beforename"].setText(_("Please wait..."))
			return
		if not self.pageItems:
			self["beforename"].setText(_("No picons of the channels"))
			return
		count = len(self.pageItems)
		step = direction * self.grid
		self.pageCounter += 1
		counter = self.pageCounter

		def find():
			index = (self.pageIndex + step) % count
			for _i in range(count):  # the next channel the set has a picon for
				if self.closed or counter != self.pageCounter:
					return None
				if self.fetchPage(index):
					return index
				index = (index + (direction or 1)) % count
			return None

		def found(index):
			if self.closed or counter != self.pageCounter or isinstance(index, Failure):
				return
			if index is None:
				self["beforename"].setText(_("No picons of the channels"))
				return
			self.pageIndex = index
			self.sourceChanged()
			nextIndex = (index + (direction or 1) * self.grid) % count
			threads.deferToThread(self.fetchPage, nextIndex)  # preload the next one
		threads.deferToThread(find).addBoth(found)

	def toggleGrid(self):
		if "channels" not in dict(self.source.choices.choices):  # the multi view shows the picons of the channels
			return
		self.grid = GRID_SIZES[(GRID_SIZES.index(self.grid) + 1) % len(GRID_SIZES)]
		if self.grid > 1 and self.source.value != "channels":
			self.setSource("channels")
		self.showGrid()
		self.page(0)

	def setSource(self, value):
		"""The preview picon set by the code: the row shows the new value."""
		self.source.value = value
		index = self["config"].getCurrentIndex()
		self["config"].setList(self["config"].getList())  # set again: the list redraws the row
		self["config"].setCurrentIndex(index)

	def showGrid(self):
		"""Show the tiles of the multi view (or the set information)."""
		for count in GRID_SIZES[1:]:
			for i in range(count):
				for name in (f"tile{count}_{i}", f"tilename{count}_{i}"):
					self[name].hide()
		for name in ("setinfo", "separator", "description"):  # the tiles take their place
			if self.grid == 1:
				self[name].show()
			else:
				self[name].hide()
		if self.channelSource:
			self["key_0"].setText(_("Single view") if self.grid > 1 else _("Multi view"))

	def configItems(self):
		"""The preview picon, style on / off and, while it is on, the options."""
		return [getConfigListEntry(_("Preview picon:"), self.source)] + [getConfigListEntry(*x) for x in self.styleEntries()]

	def sourceFile(self):
		if self.source.value == "channels":
			return self.pageFiles.get(self.pageIndex) or ""
		return self.files.get(self.source.value, "")

	def sourceChanged(self, *args):
		"""Show the chosen preview picon (before) and the style on it (after)."""
		items = self.configItems()
		if [x[1] for x in items] != [x[1] for x in self["config"].list]:  # options shown / hidden
			current = self["config"].getCurrent()
			self["config"].list = items
			elements = [x[1] for x in items]
			self["config"].setCurrentIndex(elements.index(current[1]) if current and current[1] in elements else 0)
		source = self.source.value
		info = self.setState
		if source != "channels" and self.grid > 1:  # another preview picon: the single view
			self.grid = 1
			self.showGrid()
		if source == "channels" and self.pageItems and self.pageIndex not in self.pageFiles:  # back to the channels
			self.page(0)
			return
		if source == "channels" and self.pageItems:
			label = self.pageItems[self.pageIndex][0]
			self["beforename"].setText(f"{self.pageIndex + 1} / {len(self.pageItems)}  {label}")
			transparent = self.pageTransparent.get(self.pageIndex)
			if transparent is False and self.setTransparent is not False:  # the set text says it already
				info += "\n" + _("This picon has a background of its own: it gets only the shape, the frame and (when chosen) the mirror effect.")
		elif source == "channels":  # the channels still load, or the set has no picon for them
			self["beforename"].setText(_("Please wait...") if self.pageItems is None else _("No picons of the channels"))
			if self.pageItems is None:
				self.page(0)
		else:
			self["beforename"].setText(dict(self.source.choices.choices).get(source, ""))
		# about 5 lines: a long set name and the notes in a longer language do not fit, the set name goes first
		parts = info.split("\n")
		while len(parts) > 1 and textLines("\n".join(parts)) > self.SETINFO_LINES:
			parts.pop(0)
		self["setinfo"].setText("\n".join(parts))
		path = self.sourceFile()
		if path and exists(path):
			showPiconPixmap(self["before"], path)
		self.updatePreview()

	def textShown(self):
		"""The preview shows text picons: the picon style makes a set of them, or an option of the text picons is selected."""
		if self.oneOff:
			return False
		pm = config.plugins.piconmanager
		current = self["config"].getCurrent()
		return pm.text_picons.value == "all" or (bool(current) and any(current[1] is getattr(pm, x) for x in TEXT_SETTINGS))

	def previewName(self, index):
		"""The channel name of a text picon of the preview: the paged channel, else the channel shown on TV."""
		if self.pageItems and self.source.value == "channels":
			return self.pageItems[index][0]
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		return (ServiceReference(ref).getServiceName() if ref else "") or "PiconManager"

	def textSelection(self):
		"""The cursor goes into or out of the options of the text picons: the preview changes between logo and text."""
		shown = self.textShown()
		if shown != self.lastTextShown:
			self.lastTextShown = shown
			self.updatePreview()

	def updatePreview(self, *args):
		source = self.sourceFile()
		text = self.textShown()
		self.lastTextShown = text
		if not text and (not source or not exists(source)):
			return
		self.counter += 1
		counter = self.counter
		target = join(self.tempDir, f"style_after{counter % 2}.png")  # another file name: the pixmap is read again
		style = currentStyle()
		grid = self.grid if self.source.value == "channels" and self.pageItems else 1
		indexes = [(self.pageIndex + i) % len(self.pageItems) for i in range(grid)] if grid > 1 else []
		size = pixelSize(style.size) or pngHeader(source) or (220, 132)
		name = self.previewName(self.pageIndex) if text else ""

		def stale():
			"""Another change of the options came meanwhile: its preview is made, not this one (stepping through the
			options queued one job per step, the last one was shown after all the others)."""
			return self.closed or counter != self.counter

		def make():
			if stale():
				return []
			if text:
				textPiconJob(name, target, size, style)
			else:
				copy2(source, target)
				applyStyle(target, style, fetchData)
			tiles = []
			for i, index in enumerate(indexes):  # the multi view: the next picons with the style
				if stale():
					return []
				tile = join(self.tempDir, f"style_tile{i}_{counter % 2}.png")
				if text:
					textPiconJob(self.pageItems[index][0], tile, size, style)
				else:
					path = self.fetchPage(index)
					if path:
						copy2(path, tile)
						applyStyle(tile, style, fetchData)
					else:
						tile = None
				tiles.append((self.pageItems[index][0], tile))
			return tiles

		def made(result):
			if self.closed or counter != self.counter:
				return
			if isinstance(result, Failure):  # no "after" picture: it would be the one of an earlier run
				log(f"ERROR style preview: {result.getTraceback()}")
				self["after"].hide()
				return
			showPiconPixmap(self["after"], target)
			if grid == 1:
				return
			for i, (label, tile) in enumerate(result):
				self[f"tilename{grid}_{i}"].setText(label)
				self[f"tilename{grid}_{i}"].show()
				showPiconPixmap(self[f"tile{grid}_{i}"], tile)
		threads.deferToThread(make).addBoth(made)

	def save(self):
		if self.oneOff:  # the style of the settings shown, then the settings as they were
			style = currentStyle()
			PiconStyleScreen.lastValues = [x.value for x in self.styleElements]
			self.putBack()
			self.close(style)
			return
		askPngquant(self.session, self.saved)

	def saved(self):
		for x in self.styleElements:
			x.save()
		self.close(True)

	def putBack(self):
		for element, value in self.initialValues:
			element.value = value

	def cancel(self):
		self.putBack()
		self.close(None if self.oneOff else False)

	# saved styles: /etc/enigma2/PiconManager/styles, to pass on as a file

	def styleMenu(self):
		styles = savedStyles()
		choices = [(_("Save style as..."), self.askStyleName)]
		choices += [(_("Load style:") + f" {name}", lambda path=path: self.loadStyle(path)) for name, path in styles]
		if styles:
			choices.append((_("Delete a style..."), self.askDeleteStyle))
			choices.append((_("Export the styles"), self.exportStyles))
		choices.append((_("Import styles"), self.importStyles))
		if styleAvailable() and not self.extracting:
			choices.append((_("Background from the picons of a folder..."), self.askSetFolder))
		self.session.openWithCallback(lambda choice: choice and choice[1](), ChoiceBox, title=_("Picon styles"), list=choices)

	# the background of a picon set as a graphic of your own (setbackground.py)

	def askSetFolder(self):
		start = piconFolder()
		self.session.openWithCallback(self.setFolderChosen, LocationBox, text=_("Folder with the picons of a set (for its background)"),
			currDir=start if isdir(start) else "/media/")

	def setFolderChosen(self, folder):
		if not folder or self.closed:
			return
		self.extracting = True
		self["setinfo"].setText(_("Background of the picons: please wait..."))
		log(f"set background from {folder}")
		d = threads.deferToThread(setGroupsJob, folder, self.setProgress(0, 30), lambda: self.closed)
		d.addCallbacks(lambda result: self.setGroupsFound(folder, *result), self.setBackgroundFailed)

	def setProgress(self, start, end):
		"""The progress of a step of the background (from a thread), shown as start to end percent."""
		def progress(done, total):
			value = start + (end - start) * done // max(1, total)
			reactor.callFromThread(lambda: self.closed or self["setinfo"].setText(_("Background of the picons: %d %%") % value))
		return progress

	def setGroupsFound(self, folder, size, total, groups):
		"""One group: its background; several (different backgrounds in the set): the group is chosen first."""
		if self.closed:
			self.extracting = False
			return
		if len(groups) == 1:
			self.makeSetBackground(folder, size, total, groups, 0)
			return
		self.session.openWithCallback(lambda index: self.makeSetBackground(folder, size, total, groups, index), BackgroundGroupScreen, groups)

	def makeSetBackground(self, folder, size, total, groups, index):
		if index is None or self.closed:
			self.extracting = False
			if not self.closed:
				self["setinfo"].setText(self.setState)
			return
		number = index + 1 if len(groups) > 1 else 0
		log(f"set background {folder}: group {index + 1} of {len(groups)} ({len(groups[index][0])} picons)")
		d = threads.deferToThread(setBackgroundJob, folder, size, total, groups[index][0], number, self.setProgress(30, 100), lambda: self.closed)
		d.addCallbacks(self.setBackgroundMade, self.setBackgroundFailed)

	def setBackgroundMade(self, result):
		self.extracting = False
		if self.closed:
			return
		self["setinfo"].setText(self.setState)
		name, total, used, filled = result
		pm = config.plugins.piconmanager
		self.refreshGraphics()
		pm.style_enabled.value = True
		pm.background.value = "file"
		pm.bg_file.value = name
		self.sourceChanged()
		self.showHelp()
		self.session.open(MessageBox, _("Background %(name)s made of %(used)d of %(total)d picons and chosen as the graphic of your own.\nWhere the logos of the set cover it, it is filled from around (%(percent)d %%). The padding may need a change for it.") % {"name": name[:-4], "used": used, "total": total, "percent": round(filled * 100)}, MessageBox.TYPE_INFO)

	def setBackgroundFailed(self, failure):
		self.extracting = False
		if self.closed:
			return
		self["setinfo"].setText(self.setState)
		if failure.check(NoBackground):
			log(f"set background: {failure.getErrorMessage()}")
		else:
			log(f"ERROR set background: {failure.getTraceback()}")
		self.session.open(MessageBox, _("No background found: %s") % failure.getErrorMessage(), MessageBox.TYPE_ERROR)

	def askStyleName(self):
		self.session.openWithCallback(self.styleNamed, VirtualKeyBoard, title=_("Name of the style"), text=styleSummary())

	def styleNamed(self, name):
		name = (name or "").strip()
		if not name:
			return
		path = join(STYLE_FOLDER, styleFileName(name) + ".json")
		if exists(path):
			self.session.openWithCallback(lambda ok: ok and self.saveStyle(name, path), MessageBox,
				_("Replace the style \"%s\"?") % name, MessageBox.TYPE_YESNO, default=False)
		else:
			self.saveStyle(name, path)

	def saveStyle(self, name, path):
		try:
			makedirs(STYLE_FOLDER, exist_ok=True)
			writeStyleFile(path, name, currentStyleValues())
		except OSError as e:
			self.session.open(MessageBox, _("Error writing %s:") % path + f"\n{e}", MessageBox.TYPE_ERROR)
			return
		log(f"picon style saved as {path}: {styleTag(currentStyle())[1:] or 'off'}")
		self.session.open(MessageBox, _("Style \"%s\" saved.") % name, MessageBox.TYPE_INFO, timeout=3)

	def loadStyle(self, path):
		style = readStyleFile(path)
		if not style:
			self.session.open(MessageBox, _("%s is no style file.") % path, MessageBox.TYPE_ERROR)
			return
		unused = applyStyleValues(style[1])
		log(f"picon style loaded from {path}" + (f", not used: {', '.join(unused)}" if unused else ""))
		self.sourceChanged()
		self.showHelp()
		if unused:
			self.session.open(MessageBox, _("Not used (not on this receiver, the default instead): %s") % ", ".join(unused), MessageBox.TYPE_INFO)

	def askDeleteStyle(self):
		choices = [(name, path) for name, path in savedStyles()]
		self.session.openWithCallback(lambda choice: choice and self.session.openWithCallback(
			lambda ok: ok and self.deleteStyle(choice[1]), MessageBox, _("Delete the style \"%s\"?") % choice[0], MessageBox.TYPE_YESNO, default=False),
			ChoiceBox, title=_("Delete a style..."), list=choices)

	def deleteStyle(self, path):
		try:
			remove(path)
			log(f"picon style {path} deleted")
		except OSError as e:
			self.session.open(MessageBox, str(e), MessageBox.TYPE_ERROR)

	def exportStyles(self):
		folder = next((x for x in STYLE_EXPORT_FOLDERS if isdir(x) and access(x, W_OK)), None)
		if not folder:
			return
		count = 0
		for _name, path in savedStyles():
			style = readStyleFile(path)
			if style:  # gone or broken since it was listed
				with suppress(OSError):
					writeStyleFile(join(folder, STYLE_EXPORT_PREFIX + basename(path)), style[0], style[1])
					count += 1
		log(f"{count} picon styles exported to {folder}")
		self.session.open(MessageBox, _("%d styles exported to %s (%s...json).") % (count, folder, STYLE_EXPORT_PREFIX), MessageBox.TYPE_INFO)

	def importStyles(self):
		"""The style files (piconmanager_style_*.json) of the export folders into the saved styles; a style of the
		same name is replaced."""
		found = []
		for folder in STYLE_EXPORT_FOLDERS:
			with suppress(OSError):
				found += [join(folder, x) for x in sorted(listdir(folder)) if x.startswith(STYLE_EXPORT_PREFIX) and x.endswith(".json")]
		count = 0
		for path in found:
			style = readStyleFile(path)
			if style:
				with suppress(OSError):
					makedirs(STYLE_FOLDER, exist_ok=True)
					writeStyleFile(join(STYLE_FOLDER, styleFileName(style[0]) + ".json"), style[0], style[1])
					count += 1
		log(f"{count} picon styles imported of {len(found)} files")
		if count:
			text = _("%d styles imported.") % count
		else:
			text = _("No style files (%s...json) in %s.") % (STYLE_EXPORT_PREFIX, ", ".join(STYLE_EXPORT_FOLDERS))
		self.session.open(MessageBox, text, MessageBox.TYPE_INFO)


class pm_conf(ConfigListScreen, Screen, HelpableScreen):
	skin = ScaledSkin(screenHeader("PiconManagerSetup", "PiconManager - Settings") + """
		<widget name="config" position="20,54" size="790,544" itemHeight="32" font="Regular;22" transparent="1" scrollbarMode="showOnDemand" />
		<widget name="settinghelp" position="830,74" size="310,520" font="Regular;22" foregroundColor="#00f8f2e6" transparent="1" />
""" + colorButtons(652, ("red", "green")) + """
	</screen>""")

	def __init__(self, session):
		self.liste = []
		self.helps = []  # the explanation of each entry of self.liste
		self.size = config.plugins.piconmanager.size.value
		self.creator = config.plugins.piconmanager.creator.value
		self.bit = config.plugins.piconmanager.bit.value
		self.server = config.plugins.piconmanager.server.value
		self.alter = config.plugins.piconmanager.alter.value
		self.menuEntry = config.plugins.piconmanager.menu_entry.value
		Screen.__init__(self, session)
		self.skinName = "PiconManagerSetup"  # skins (MetrixHD) have a screen of the class name without the widgets of this version
		HelpableScreen.__init__(self)
		ConfigListScreen.__init__(self, self.liste, on_change=self.load_list)
		self.setTitle(_("PiconManager - Settings"))
		self["key_green"] = Label(_("OK"))
		self["key_red"] = Label(_("Cancel"))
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

		def header(text):
			self.liste.append(getConfigListEntry(f"------  {text}  ------",))
			self.helps.append("")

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
		entry(_("Not older than X days:"), pm.alter, _("Show only the picon sets updated within the last X days (0: all). The logo sets are always shown."))
		entry(_("Remember permanently?"), pm.saving, _("Yes: the filters above are kept for the next start. No: they apply until the plugin is closed."))

		header(_("Download"))
		entry(_("Exclude IPTV channels:"), pm.exclude_iptv, _("Stream (IPTV) channels get no picons, and removing unused picons leaves theirs alone."))
		entry(_("IPTV channels: find the logo without country and tags:"), pm.iptv_loose, _("An IPTV channel the set has no logo for is looked up once more without the country in front and tags like HD, FHD, RAW or HEVC (\"DE | Sky Sport 2 FHD RAW\" finds \"Sky Sport 2\"). Now and then it is the logo of a similar channel."))
		entry(_("Exclude radio channels:"), pm.exclude_radio, _("The radio bouquets get no picons."))
		entry(_("Skip the bouquet \"Last Scanned\":"), pm.skip_lastscanned, _("The channels found by the last scan get no picons."))
		entry(_("Include channels hidden by parental control:"), pm.protected, _("Channels the parental control hides in the channel list get picons too."))
		entry(_("Download all picons of the set (not only the bouquet channels):"), pm.whole_set, _("Every picon of the set, also for channels that are in no bouquet."))
		entry(_("Download only new and changed picons:"), pm.only_changed, _("When the same set is in the folder already, unchanged picons are only checked with the server, not loaded again."))
		entry(_("Save service name picons (SNP) as:"), pm.snpsave, _("The file names picons of sets by channel name are saved under. The service reference works with every image."))
		entry(_("Save a picon several channels share once (symlinks):"), pm.symlinks, _("Channels sharing a picon get a link to one file instead of a copy each."))
		entry(_("Note new channels without picon:"), pm.notify_missing, _("After a channel scan or a change of the bouquets a message names the new channels of the download bouquets that have no picon in the picon folder; yes opens the bouquet picon editor with the channels without picon."))
		entry(_("Bouquet picon editor grouped by bouquets:"), pm.overview_groups, _("The bouquet picon editor shows every bouquet with its channels (a channel in several bouquets in each of them). The EPG key of the editor switches it too."))
		entry(_("Bouquet picon editor also in:"), pm.menu_entry, _("The bouquet picon editor also opens from the menu of the channel list (at the channel marked there) or from the extensions menu (at the channel that plays)."))
		entry(_("Bouquet picon editor: switch to the channel:"), pm.overview_zap, _("The channel under the cursor plays (after a second); on exit the channel that played before comes back."))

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
			self.initialValues.append((pm.logsize, pm.logsize.value))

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
			if config.plugins.piconmanager.menu_entry.value != self.menuEntry:  # the menu entries of Plugins()
				from Components.PluginComponent import plugins
				plugins.reloadPlugins()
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
			print(f"[PiconManager] Error saving piconmanager configuration: {e}")
			logError("saving the settings")

	def cancel(self):
		for element, value in getattr(self, "initialValues", []):
			element.value = value
		self.close(self.creator, self.size, self.bit, self.server, False, False)


class PiconFolderUpdate(PiconDownloadEngine):
	"""Update the picon folders without the plugin screen (Scheduler function timer, settings): every folder the
	plugin downloaded a set into gets the new and changed picons of that set, in the style it was downloaded with."""
	running = None  # the update that runs

	def __init__(self):
		self.cancelled = False
		self.failed = False  # a folder failed: the Scheduler retries
		self.results = []  # (folder, text)
		self.logoNames = None
		self.nameSet = set()
		self.fullNames = {}
		self.reducedNames = {}
		self.resetCounters()

	def start(self):
		"""Deferred with the results; None when the screen of the plugin downloads or an update runs."""
		screen = PiconManagerScreen.instance
		if PiconFolderUpdate.running or (screen and screen.downloading):
			log("update of the picon folders: a download runs, not started")
			return None
		if PiconOverviewScreen.instance:  # it saves own picons the update has not seen
			log("update of the picon folders: the bouquet picon editor is open, not started")
			return None
		PiconFolderUpdate.running = self
		try:
			self.channelCache = {}  # bouquets: channels (the sets of the folders)
			folders = updateFolders()
		except Exception:
			PiconFolderUpdate.running = None  # else every later download would wait for it
			raise
		log(f"----- update of the picon folders: {', '.join(folders) or 'none with a set of this version'}")
		d = defer.succeed(None)
		for folder in folders:
			d.addCallback(lambda _result, folder=folder: self.updateFolder(folder))
		d.addBoth(self.finished)
		return d

	def finished(self, result):
		PiconFolderUpdate.running = None
		if isinstance(result, Failure):
			log(f"ERROR update of the picon folders: {result.getTraceback()}")
			return result
		log("----- update of the picon folders done: " + "; ".join(f"{folder}: {text}" for folder, text in self.results))
		return self.results

	def cancel(self):
		self.cancelled = True

	def updateFolder(self, folder):
		if self.cancelled:
			return None
		sets = folderSets(folder)
		if not sets:  # removed or broken since the update started (a new download into the folder ...)
			log(f"update {folder}: no set marker any more, skipped")
			self.results.append((folder, _("skipped")))
			return None
		self.piconfolder = join(folder, "")
		cleaned = cleanLeftovers(folder)
		if cleaned:
			log(f"update {folder}: {cleaned} files left by an interrupted write removed")
		# every set for the channels of its bouquets (a channel in several of them: the newest set)
		owned = ownedChannels(sets, self.channelsOf, lambda channel: refKey(channel[0]))
		if len(sets) > 1:
			log(f"update {folder}: {len(sets)} sets: " + "; ".join(f"{bouquetNames(x['bouquets'])}: {x['name']} ({len(y)} channels)" for x, y in owned))
		self.folderNotFound = []
		self.folderComplete = True
		d = defer.succeed(None)
		for entry, channels in owned:
			others = [c for x, y in owned if x is not entry for c in y] if entry["bouquets"] is None else ()
			d.addCallback(lambda _result, entry=entry, channels=channels, others=others: self.updateSet(folder, sets, entry, channels, others))
		d.addCallback(lambda _result: self.folderFinished(folder))
		return d

	def channelsOf(self, bouquets):
		key = None if bouquets is None else tuple(bouquets)
		if key not in self.channelCache:
			self.channelCache[key] = buildChannellist(bouquets=bouquets)
		return self.channelCache[key]

	def updateSet(self, folder, sets, entry, channels, others):
		if self.cancelled:
			return None
		self.chlist = channels
		baseUrl, self.style = parseStyleTag(entry["url"])
		self.setUrl = baseUrl + styleTag(self.style)
		self.setKey = baseUrl.rstrip("/")
		mode = entry["mode"]
		dirUrl = baseUrl.rstrip("/")
		# the same set in the folder: only new and changed picons; all again for a style of an older version (the
		# logo is placed without its transparent edges since 2.7.5)
		self.conditional = self.setUrl == entry["url"]
		label = f"{folder} ({bouquetNames(entry['bouquets'])})" if len(sets) > 1 else folder
		if not self.conditional:
			log(f"update {label}: style of an older version ({entry['url'].partition('#')[2]}), all picons again")
		self.resetCounters()
		self.start_time = monotonic()
		log(f"update {label}: {entry['name'] or dirUrl}, style {styleSummary(self.style)}")
		if not channels and not (entry["bouquets"] is None and config.plugins.piconmanager.whole_set.value):
			log(f"update {label}: no channels in its bouquets")
			return None
		d = threads.deferToThread(loadSetFiles, mode, dirUrl, entry["list"], "", mode == MODE_NAME)
		d.addCallback(self.downloadFolder, folder, sets, entry, baseUrl, mode, others, label)
		d.addErrback(self.folderFailed, label)
		return d

	def downloadFolder(self, setFiles, folder, sets, entry, baseUrl, mode, others, label):
		nameList, reducedList, index = setFiles
		self.setPiconNames(nameList, reducedList)
		self.protected = downloadProtected(folder)
		jobs, _linked, _available = self.buildJobs(mode, baseUrl, self.nameSet, self.protected, wholeSet=entry["bouquets"] is None, others=others)
		if len(sets) == 1:
			self.scope = None  # the only set: the whole folder
		self.startManifest(index)
		if self.countprotected:
			log(f"update {label}: {self.countprotected} own picons kept")
		if not jobs:
			self.results.append((label, _("no picons to load")))
			return None
		needed = neededBytes(jobs, entry["size"], self.style)
		free = freeBytes(folder)
		if free is not None and free < needed:
			log(f"update {label}: not enough space, {formatBytes(free)} free, about {formatBytes(needed)} needed")
			self.results.append((label, _("not enough space")))
			self.folderComplete = False
			return None
		self.total_downloads = len(jobs)
		semaphore = defer.DeferredSemaphore(tokens=4)  # gentle in the background
		downloads = []
		for candidates, otherPaths, jobLabel, linked in jobs:
			d = semaphore.run(threads.deferToThread, self.downloadJob, candidates)
			d.addBoth(self.downloadDone, otherPaths, jobLabel, candidates, linked)
			downloads.append(d)
		return defer.DeferredList(downloads).addCallback(self.folderDone, folder, sets, entry, label)

	def folderDone(self, _result, folder, sets, entry, label):
		self.saveManifest(not self.cancelled and not self.countfailed)
		if self.cancelled:
			self.results.append((label, _("cancelled")))
			self.folderComplete = False
			return
		if self.countfailed:  # the set keeps its old state (url, date) and gets the picons next time
			self.failed = True
			self.folderComplete = False
			log(f"update {label}: {self.countfailed} downloads failed, loaded {self.countload}, unchanged {self.countunchanged}, "
				f"not found {self.counterrors} - not complete")
			self.results.append((label, _("Download failed (network or drive): %d") % self.countfailed))
			return
		entry["url"] = self.setUrl
		entry["loaded"] = date.today().isoformat()
		saveFolderSets(folder, sets)
		self.folderNotFound += self.notFound
		log(f"update {label} done in {monotonic() - self.start_time:.1f} s: loaded {self.countload}, unchanged {self.countunchanged}, "
			f"not found {self.counterrors}, new symlinks {self.countlinked}")
		self.results.append((label, _("%d loaded, %d unchanged, %d not found") % (self.countload, self.countunchanged, self.counterrors)))

	def folderFinished(self, folder):
		"""The channels without picon of all sets of a completely updated folder in its list."""
		if self.folderComplete and not self.cancelled:
			self.notFound = self.folderNotFound
			self.writeMissing()

	def folderFailed(self, failure, folder):
		self.failed = True
		self.folderComplete = False
		log(f"ERROR update {folder}: {failure.getTraceback()}")
		self.results.append((folder, _("error")))


SCHEDULER_KEY = "PiconManagerUpdate"


def schedulerRun(callback, timerEntry):
	"""The function timer of the Scheduler: callback(success) when the update is done."""
	update = PiconFolderUpdate()
	d = update.start()
	if d is None:
		return False
	# never from within this call (nothing to load: the Deferred has fired already): the Scheduler moves the timer
	# on after this function returns, a callback before that moved it a second time (a done run became "failed")
	d.addCallbacks(lambda results: reactor.callLater(0, callback, not update.failed), lambda failure: reactor.callLater(0, callback, False))
	return True


def schedulerCancel():
	if PiconFolderUpdate.running:
		PiconFolderUpdate.running.cancel()


KNOWN_MISSING = ".piconmanager_missing_known"  # data folder of the picon folder: the channels without picon the last check knew (refKey a line)


def bouquetStamp():
	"""(newest time, number) of the bouquet files: changes with a scan or an edit of the bouquets."""
	times = []
	with suppress(OSError), scandir(resolveFilename(SCOPE_CONFIG)) as entries:
		for entry in entries:
			if entry.name.startswith(("bouquets.", "userbouquet.", "subbouquet.")) and entry.name.endswith((".tv", ".radio")):
				with suppress(OSError):
					times.append(entry.stat().st_mtime)
	return (max(times), len(times)) if times else None


def piconFinder(folder):
	"""(find, files): find(serviceref, servicename) gives the picon file of a channel in the folder ("" for none),
	looked up like the bouquet picon editor (a folder with only service reference picons: only those names);
	files the file names of the folder."""
	files, _links = folderFiles(folder)
	nameFiles = any(x.endswith(".png") and not isRefPicon(x) for x in files)

	def find(serviceref, servicename):
		names = channelPiconNames(serviceref, servicename) if nameFiles else piconRefNames(serviceref)
		return next((f"{x}.png" for x in names if f"{x}.png" in files), "")
	return find, files


def channelsWithoutPicon(folder, channels):
	"""{refKey: name} of the channels without a picon file in the folder."""
	find = piconFinder(folder)[0]
	return {refKey(serviceref): servicename for serviceref, servicename in channels if not find(serviceref, servicename)}


BACKUP_PREFIX = "picons_"
CSV_FOUND, CSV_MISSING, CSV_NONAME = "picons-found.csv", "picons-missing.csv", "picons-no-name.csv"


def folderChannelPicons(folder, channels):
	"""(rows, files): rows [(serviceref, servicename, bouquet, picon file or "")] of channels (overviewChannels())
	looked up in the folder (piconFinder()), files the file names of the folder."""
	find, files = piconFinder(folder)
	return [(serviceref, servicename, bouquet, find(serviceref, servicename)) for serviceref, servicename, bouquet in channels], files


def listDelimiter():
	"""The separator of a CSV file a spreadsheet in the language of the receiver opens by a double click: a semicolon
	where the comma is the decimal point."""
	return "," if (language.getLanguage() or "en")[:2] in ("en", "ar", "fa", "he", "ja", "ko", "th", "zh") else ";"


def listTable(header, lines, listFormat):
	"""The text of a list of channels sorted by name: "csv", or "text" with aligned columns (a longer value moves only
	its own line: IPTV names can have more than 100 letters)."""
	lines = [header] + sorted(lines, key=lambda x: x[0].lower())
	if listFormat == "text":
		widths = [min(45, max(len(x) for x in column)) for column in zip(*lines)]
		return "".join("  ".join(x.ljust(y) for x, y in zip(line, widths)).rstrip() + "\n" for line in lines)
	text = StringIO()
	csvWriter(text, delimiter=listDelimiter()).writerows(lines)
	return "\ufeff" + text.getvalue()  # with a BOM: spreadsheets read the umlauts right


def backupPlan(rows, files, fmt, scope, listFormat="csv"):
	"""What a backup copies: ({file name in the backup: picon file of the folder}, lists of the channels {file name:
	text}, {} without listFormat). fmt "": the file names of the folder (scope "all": every picon of the folder, else
	the picons of the channels); a name format ("ref", "snp", "utf8", "vti"): the picon of every channel under its
	name in that format. listFormat: "csv" or "text". The lists are in English as a whole (the position too)."""
	plan = {}
	if not fmt and scope == "all":
		plan.update((x, x) for x in sorted(files) if x.endswith(".png"))
	found, missing, noName = [], [], []
	for serviceref, servicename, bouquet, picon in rows:
		fields = str(serviceref).split(":")[:10]
		kind = "Radio" if len(fields) > 2 and fields[2].upper() in ("2", "A") else "TV"

		def line(name):
			return [servicename or "", name, positionText(serviceref, False), kind, bouquet, ":".join(fields)]
		if not picon:
			missing.append(line(piconTargetName(fmt or "ref", serviceref, servicename)))
			continue
		target = piconTargetName(fmt, serviceref, servicename) if fmt else picon
		if not target:
			noName.append(line(picon) + ["no file name in this name format"])
		elif plan.setdefault(target, picon) != picon:  # SNP names of two channels can be the same
			noName.append(line(picon) + [f"{target} is the picon of another channel"])
		else:
			found.append(line(target))
	if not listFormat:
		return plan, {}
	columns = ["position", "type", "bouquet", "service reference"]
	lists = {CSV_FOUND: listTable(["channel", "picon"] + columns, found, listFormat),
		CSV_MISSING: listTable(["channel", "expected picon"] + columns, missing, listFormat),
		CSV_NONAME: listTable(["channel", "picon"] + columns + ["note"], noName, listFormat)}
	if listFormat == "text":
		lists = {x.replace(".csv", ".txt"): y for x, y in lists.items()}
	return plan, lists


def writeLists(lists, target):
	"""Write lists ({file name: text}) into a new folder in target, returns its path (runs in a thread). Its name does
	not start with BACKUP_PREFIX: there are no picons to restore in it."""
	base = path = join(target, strftime("channel-lists_%Y-%m-%d_%H%M", localtime()))
	count = 1
	while lexists(path):
		count += 1
		path = f"{base}_{count}"
	makedirs(path)
	for name, text in lists.items():
		with open(join(path, name), "w", encoding="utf-8", newline="") as f:
			f.write(text)
	return path


def backupName(folder):
	"""picons_<the last two parts of the folder>_<date and time>, e.g. picons_enigma2_picon_2026-12-12_1430."""
	parts = [sub(r"[^\w.-]", "", x) for x in folder.replace("\\", "/").split("/")]
	parts = [x for x in parts if x][-2:]
	return BACKUP_PREFIX + "_".join(parts or ["picon"]) + strftime("_%Y-%m-%d_%H%M", localtime())


def backupPicons(folder, plan, lists, kind, target, progress=None, cancelled=None):
	"""Copy the picons of plan ({name in the backup: picon file}) of folder into a ZIP file or a new folder in
	target, with the CSV lists ({file name: text}, {} for none). Returns {"path", "saved", "failed", "cancelled"}
	(runs in a thread; a cancelled backup is removed)."""
	makedirs(target, exist_ok=True)
	base, count = join(target, backupName(folder)), 1
	while lexists(base) or lexists(f"{base}.zip"):  # a second backup in the same minute: an own name, never the first one
		count += 1
		base = join(target, f"{backupName(folder)}_{count}")
	result = {"path": "", "saved": 0, "failed": 0, "cancelled": False}
	items = sorted(plan.items())

	def stop():
		if cancelled and cancelled():
			result["cancelled"] = True
		return result["cancelled"]
	if kind == "zip":
		path = f"{base}.zip"
		tmp = f"{path}.part"
		try:
			# strict_timestamps: a ZIP file knows no time before 1980 (text picons of older versions have the time 0)
			with ZipFile(tmp, "w", strict_timestamps=False) as archive:
				for index, (name, picon) in enumerate(items):
					if stop():
						break
					try:
						archive.write(join(folder, picon), name, compress_type=ZIP_STORED)  # a PNG is compressed already
						result["saved"] += 1
					except (OSError, ValueError):
						logError(f"backup of {picon}")
						result["failed"] += 1
					if progress and index % 25 == 0:
						progress(index + 1)
				for name, text in lists.items():
					archive.writestr(name, text.encode("utf-8"), compress_type=ZIP_DEFLATED)
			if result["cancelled"]:
				remove(tmp)
			else:
				replace(tmp, path)
				result["path"] = path
		except BaseException:
			with suppress(OSError):
				remove(tmp)
			raise
	else:
		path = base
		makedirs(path)
		for index, (name, picon) in enumerate(items):
			if stop():
				break
			try:
				copy2(join(folder, picon), join(path, name))  # a copy of a symlinked picon: the backup may be on FAT
				result["saved"] += 1
			except OSError:
				logError(f"backup of {picon}")
				result["failed"] += 1
			if progress and index % 25 == 0:
				progress(index + 1)
		if result["cancelled"]:
			rmtree(path, ignore_errors=True)
		else:
			for name, text in lists.items():
				try:
					with open(join(path, name), "w", encoding="utf-8") as f:
						f.write(text)
				except OSError:  # the picons are saved, a list missing is no reason to lose them
					logError(f"backup list {name}")
			result["path"] = path
	if progress:
		progress(len(items))
	return result


def backupSize(folder, plan):
	"""The bytes of a backup of plan ({name in the backup: picon file}): a file once per name (names of a name format
	share a picon, a symlinked picon is copied as a file)."""
	sizes = {}
	for picon in set(plan.values()):
		with suppress(OSError):
			sizes[picon] = getsize(join(folder, picon))
	return sum(sizes.get(x, 0) for x in plan.values())


def findBackups(path):
	"""[(path, file name, modification time)] of the backups in path, newest first: picons_... folders and every
	archive (ZIP files of the plugin, also archives of other tools and picon packages: zip, tar.*, ipk, 7z, rar ...)."""
	found = []
	with suppress(OSError), scandir(path) as entries:
		for entry in entries:
			name = entry.name
			isArchive = isArchiveName(name) and not name.startswith(".") and entry.is_file()
			if isArchive or (name.startswith(BACKUP_PREFIX) and entry.is_dir()):
				with suppress(OSError):
					found.append((entry.path, name, entry.stat().st_mtime))
	return sorted(found, key=lambda x: -x[2])


SOURCES_FILE = join(dirname(DATA_ROOT), "sources.txt")  # the own picon sources (addresses and paths), one per line
SOURCE_PART = ".piconmanager_source_"  # the download of a source archive (removed after the import)


STALE_AFTER = 6 * 3600  # seconds: older downloads of sources are left over from a restart


def dropStaleSources(folders):
	"""Remove the downloads of sources and the temporary folders of an import a restart or crash left in folders."""
	limit = time() - STALE_AFTER
	for folder in dict.fromkeys(x for x in folders if x):
		with suppress(OSError), scandir(folder) as entries:
			for entry in entries:
				if not entry.name.startswith((SOURCE_PART, EXTRACT_PART)):
					continue
				with suppress(OSError):
					if entry.stat(follow_symlinks=False).st_mtime >= limit:
						continue
					log(f"removed    {entry.path} (left over)")
					if entry.is_dir(follow_symlinks=False):
						rmtree(entry.path, ignore_errors=True)
					else:
						remove(entry.path)


def isUrl(source):
	return source.lower().startswith(("http://", "https://"))


def sourceLabel(source):
	"""A source for a list: an address as file name (host), a path as it is."""
	if not isUrl(source):
		return source
	parts = urlsplit(source)
	name = unquote(parts.path.rstrip("/").rsplit("/", 1)[-1]) or parts.path
	return f"{name} ({parts.hostname})" if parts.hostname else source


SOURCES_TEMPLATE = """# PiconManager: your own picon sources, one per line (shown in "Load / restore picons ...").
# An address (http / https) of a picon archive or a path of an archive or folder on the box,
# optionally with a name for the list in front of it: Name | address
# https://example.org/picons/picons.tar.xz
# My picons | /media/hdd/picons/picons.zip
# Archives: zip, tar.gz / .xz / .bz2 / .zst, ipk, deb, 7z, rar. Lines starting with # are left out.
# The file is read each time the list opens: edit it on the PC (network share), no restart needed.
"""


def sourceLines():
	"""The lines of the sources file, or None when there is none (or it can not be read). A file saved on the PC in
	another encoding is read too: UTF-16 with its mark, else as Windows-1252."""
	try:
		with open(SOURCES_FILE, "rb") as f:
			data = f.read()
	except OSError:
		return None
	if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
		text = data.decode("utf-16", "replace")
	else:
		try:
			text = data.decode("utf-8-sig")
		except UnicodeDecodeError:
			text = data.decode("cp1252", "replace")
	return text.splitlines()


def parseSource(line):
	"""A line of the sources file: (source, name) - "Name | address" or the address alone; None for a comment."""
	line = line.strip()
	if not line or line.startswith("#"):
		return None
	name, bar, source = line.partition("|")
	source = source.strip()
	if not bar or (isUrl(name.strip()) and not (isUrl(source) or source.startswith("/"))):
		return line, ""  # no name, also an address with a | of its own
	return (source, name.strip()) if source else None


def sourceEntries():
	"""The own picon sources: [(source, name)], addresses (http/https) and paths of archives or folders."""
	entries, seen = [], set()
	for line in sourceLines() or []:
		entry = parseSource(line)
		if entry and entry[0] not in seen:
			seen.add(entry[0])
			entries.append(entry)
	return entries


def loadSources():
	return [source for source, name in sourceEntries()]


def writeSourceLines(lines):
	makedirs(dirname(SOURCES_FILE), exist_ok=True)
	atomicWrite(SOURCES_FILE, "".join(f"{line}\n" for line in lines))


def ensureSourcesFile():
	"""The sources file with its explanation, so it can be edited on the PC."""
	if sourceLines() is None and not isfile(SOURCES_FILE):
		with suppress(OSError):
			writeSourceLines(SOURCES_TEMPLATE.splitlines())


def saveSources(sources, new=()):
	"""Keeps the lines of the sources given (comments and blank lines too) and adds the lines new at the end.
	Raises OSError when the file can not be written - or is there but can not be read (it is never replaced then)."""
	current = sourceLines()
	if current is None and lexists(SOURCES_FILE):
		raise OSError(f"{SOURCES_FILE} can not be read")
	lines, kept = [], set()
	for line in current or SOURCES_TEMPLATE.splitlines():
		entry = parseSource(line)
		if entry is None:  # comments, blank lines and lines without an address stay as written
			lines.append(line)
		elif entry[0] in sources and entry[0] not in kept:
			lines.append(line)
			kept.add(entry[0])
	writeSourceLines(lines + list(new))


def sourceWorkFolder(folders, size):
	"""The first of folders with room for a download of size bytes (0: not known) and a bit more, None for none."""
	for folder in folders:
		if folder and isdir(folder) and access(folder, W_OK):
			free = freeBytes(folder)
			if free is None or free > size + 20 * 1024 ** 2:
				return folder
	return None


def fetchArchive(url, folders, progress=None, cancelled=None):
	"""Download the archive url into the first of folders with room for it: its path, None when cancelled. Raises
	on errors (runs in a thread; progress(percent, text, 100))."""
	with httpSession().get(url, stream=True, timeout=(10, 60)) as response:
		response.raise_for_status()
		length = response.headers.get("Content-Length", "")
		total = int(length) if length.isdigit() and not response.headers.get("Content-Encoding") else 0
		folder = sourceWorkFolder(folders, total)
		if not folder:
			raise ArchiveError(_("Not enough free space in %s.") % ", ".join(x for x in folders if x))
		path = join(folder, SOURCE_PART + downloadName(url))
		tmp = f"{path}.part"
		size, shown = 0, -1
		try:
			with open(tmp, "wb") as f:
				for chunk in response.iter_content(chunk_size=65536):
					if cancelled and cancelled():
						raise DownloadCancelled()
					f.write(chunk)
					size += len(chunk)
					step = size * 100 // total if total else size // 1024 ** 2
					if progress and step != shown:
						shown = step
						text = f"{size / 1024.0 ** 2:.1f} / {total / 1024.0 ** 2:.1f} MB" if total else f"{size / 1024.0 ** 2:.1f} MB"
						progress(min(step, 100) if total else 0, text, 100)
			if total and size != total:
				raise ArchiveError(_("incomplete download (%(size)d of %(total)d bytes)") % {"size": size, "total": total})
			replace(tmp, path)
		except DownloadCancelled:
			with suppress(OSError):
				remove(tmp)
			return None
		except BaseException:
			with suppress(OSError):
				remove(tmp)
			raise
	log(f"source     {url} -> {path} ({size} B)")
	return path


UNDO_LIMIT = 25 * 1024 ** 2  # an import that replaces more picon bytes is not noted for the undo (copies in the flash)


def importBytes(path, names, wanted, links=False):
	"""About the bytes the picons wanted {file name: member} of the source path (names: all its picons, readPicons())
	take in the picon folder: of a folder the sizes of the files, of an archive its size shared out on its members
	(picons are compressed already). Names that share a member are links with the setting symlinks, else copies."""
	members = set(wanted.values())
	if not members:
		return 0
	if isdir(path):
		sizes = {}
		for member in members:
			with suppress(OSError):
				sizes[member] = getsize(member)
		perMember = sum(sizes.values()) / len(members)
	else:
		try:
			perMember = getsize(path) / max(1, len(set(names.values())))
		except OSError:
			return 0
	return int(perMember * (len(members) if links else len(wanted)))


def changeBytes(folder, names):
	"""The bytes of the picon files names of folder (symlinks count nothing)."""
	total = 0
	for name in names:
		path = join(folder, name)
		if not islink(path):
			with suppress(OSError):
				total += getsize(path)
	return total


def sourcePlan(channels, names, fmt, protected=frozenset()):
	"""The picons of a source (readPicons()) for the channels [(serviceref, servicename, bouquet)]: ({file name in the
	picon folder: member}, [file names to remove]). A picon is found like the renderers look for it and saved in
	the name format fmt (the setting "Save as"); the picon of the channel in the other formats goes like after a
	download (it would be found first or hide the new one). protected: lower case names that stay as they are (own
	picons, downloadProtected())."""
	wanted, removals = {}, set()
	looseOn = config.plugins.piconmanager.iptv_loose.value
	# a file several channels share: a DVB channel before the IPTV ones (IPTV bouquets reuse its service reference)
	for serviceref, servicename, _bouquet in sorted(channels, key=lambda x: isIptvService(x[0])):
		found = next((f"{x}.png" for x in channelPiconNames(serviceref, servicename) if f"{x}.png" in names), None)
		if not found:  # other spellings ("hd", country, region, digits); IPTV without country and tags (setting)
			others = snpFallbackNames(servicename)
			if looseOn and isIptvService(serviceref):
				loose = looseIptvName(validName(servicename))
				if loose and loose != servicename.strip():
					others += channelPiconNames(serviceref, loose) + snpFallbackNames(loose)
			found = next((f"{x}.png" for x in others if f"{x}.png" in names), None)
		if not found:
			continue
		shared = sharedRef(serviceref)
		if fmt == "ref" and not shared:
			# as a download saves it: the service reference with reftype 1 (IPTV with the ids of a satellite channel
			# gets the name of that one, no copy), the name the renderers look for first
			target = f"{piconRefName(serviceref)}.png"
		else:
			target = piconTargetName(fmt, serviceref, servicename) or found
		if target.lower() in protected:
			continue
		wanted.setdefault(target, names[found])
		if fmt == "ref" and not shared:
			continue  # the service reference picon is found first
		others = [f"{x}.png" for x in (piconRefNames(serviceref) if shared or fmt != "ref" else [])]
		others += [piconTargetName(x, serviceref, servicename) for x in ("snp", "utf8", "vti") if x != fmt]
		removals.update(x for x in others if x and x != target)
	return wanted, sorted(x for x in removals if x not in wanted and x.lower() not in protected)


class MissingPiconWatch:
	"""After a scan or a change of the bouquets: once a note of the channels of the download bouquets that are new
	without picon in the picon folder (setting notify_missing). The channels without picon known before are in
	KNOWN_MISSING of the folder; the first check only notes them."""
	FIRST = 180  # s after the start of enigma2
	EVERY = 600
	instance = None

	def __init__(self, session):
		self.session = session
		self.stamp = None
		self.timer = enigma.eTimer()
		self.timer.callback.append(self.check)
		self.timer.start(self.FIRST * 1000, True)

	def check(self):
		self.timer.start(self.EVERY * 1000, True)
		if not config.plugins.piconmanager.notify_missing.value:
			return
		stamp = bouquetStamp()
		if stamp is None or stamp == self.stamp:
			return
		import Screens.Standby
		if Screens.Standby.inStandby or PiconManagerScreen.instance or PiconOverviewScreen.instance or PiconFolderUpdate.running:
			return  # next time
		folder = piconFolder()
		if not isdir(folder):
			return  # the drive is not mounted yet: next time
		self.stamp = stamp
		try:
			channels = buildChannellist()  # enigma2 services: in the main thread
		except Exception:
			logError("looking for new channels without picon")
			return
		# the picon names of all the channels and the file of the folder: in a thread (the GUI does not stop)
		threads.deferToThread(self.compare, folder, channels).addCallbacks(lambda new: self.notify(new, folder), lambda failure: logError(f"looking for new channels without picon: {failure.getErrorMessage()}"))

	@staticmethod
	def compare(folder, channels):
		"""The names of the channels without picon not in KNOWN_MISSING before, sorted; KNOWN_MISSING written new
		(runs in a thread)."""
		missing = channelsWithoutPicon(folder, channels)
		path = dataPath(folder, KNOWN_MISSING, True)
		known = None
		with suppress(OSError), open(path, encoding="utf-8", errors="replace") as f:
			known = {x.strip() for x in f if x.strip()}
		try:
			atomicWrite(path, "".join(f"{x}\n" for x in sorted(missing)))
		except OSError as e:
			log(f"new channels without picon: {path} not written ({e}), no note")
			return []
		new = sorted((name for key, name in missing.items() if key not in known), key=str.lower) if known is not None else []
		log(f"bouquets changed: {len(missing)} channels without picon in {folder}, new: {len(new)}" + (" (first check)" if known is None else ""))
		return new

	def notify(self, new, folder):
		if not new:
			return
		text = _("New channels without picon: %d") % len(new) + "\n\n" + "\n".join(new[:8]) + ("\n..." if len(new) > 8 else "")
		text += "\n\n" + _("Open the bouquet picon editor?")
		from Tools import Notifications
		Notifications.AddNotificationWithCallback(lambda answer: self.answer(answer, folder), MessageBox, text, MessageBox.TYPE_YESNO, timeout=30, default=False)

	def answer(self, answer, folder):
		# the note waits up to 30 s: an update of the picon folders may have started meanwhile
		if answer and not PiconOverviewScreen.instance and not PiconManagerScreen.instance and not PiconFolderUpdate.running and isdir(folder):
			self.session.open(PiconOverviewScreen, folder, "missing")


def autostart(reason, **kwargs):
	"""The Scheduler of openATV (Menu > Timers > Scheduler) gets the function "update the picon folders"; the note
	of new channels without picon starts."""
	if reason == 0 and kwargs.get("session") and not MissingPiconWatch.instance:
		with suppress(Exception):
			MissingPiconWatch.instance = MissingPiconWatch(kwargs["session"])
	with suppress(Exception):
		if reason == 0:
			from Scheduler import addFunctionTimer  # openATV 7.4+
			addFunctionTimer(SCHEDULER_KEY, _("PiconManager: update the picon folders"), schedulerRun, schedulerCancel, useOwnThread=True)
		else:
			schedulerCancel()
			from Scheduler import functionTimers
			functionTimers.remove(SCHEDULER_KEY)


def main(session, **kwargs):
	session.open(PiconManagerScreen)


def editChannelPicon(session, service=None, **kwargs):
	"""Menu of the channel list (service: the marked channel) / extensions menu (the playing channel): the bouquet
	picon editor of the picon folder at this channel."""
	if PiconManagerScreen.instance or PiconOverviewScreen.instance:
		return
	if PiconFolderUpdate.running:
		session.open(MessageBox, _("The picon folders are being updated in the background. Please try again later."), MessageBox.TYPE_INFO, timeout=5)
		return
	folder = piconFolder()
	if not isdir(folder):
		session.open(MessageBox, _("Drive not mounted"), MessageBox.TYPE_INFO, timeout=5)
		return
	if service is None:
		service = session.nav.getCurrentlyPlayingServiceReference()
	session.open(PiconOverviewScreen, folder, startRef=service.toString() if service else None)


def Plugins(**kwargs):
	entries = [PluginDescriptor(name=pname, description=pdesc, where=PluginDescriptor.WHERE_PLUGINMENU, icon="plugin.png", fnc=main),
		PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=autostart)]
	menu = config.plugins.piconmanager.menu_entry.value
	name = pname + ": " + _("Bouquet picon editor")
	if menu in ("channel", "both"):
		entries.append(PluginDescriptor(name=name, description=pdesc, where=PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, fnc=editChannelPicon))
	if menu in ("extensions", "both"):
		entries.append(PluginDescriptor(name=name, description=pdesc, where=PluginDescriptor.WHERE_EXTENSIONSMENU, fnc=editChannelPicon))
	return entries
