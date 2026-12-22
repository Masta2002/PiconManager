from functools import lru_cache
from gettext import bindtextdomain, dgettext, gettext

from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

PluginLanguageDomain = "PiconManager"
PluginLanguagePath = "Extensions/PiconManager/locale"


@lru_cache(maxsize=4096)
def _(text):
	# dgettext returns the text itself when the plugin has no translation, fall back to enigma2's then. Cached: each
	# dgettext call looks for the .mo files on the disk again (a millisecond on a receiver, a list of thousands of
	# channels with a translated text each took a minute)
	if (translated := dgettext(PluginLanguageDomain, text)) != text:
		return translated
	return gettext(text)


def localeInit():
	bindtextdomain(PluginLanguageDomain, resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))
	_.cache_clear()  # another language


localeInit()
language.addCallback(localeInit)


DEFAULT_PICON_PATH = '/usr/share/enigma2/picon'
PICON_PATHS = [  # the usual picon folders (YELLOW offers those a mounted drive can get, the update of the picon folders looks into them)
	'/usr/share/enigma2/picon',
	'/media/usb/picon',
	'/media/hdd/picon',
	'/picon',
	'/data/picon',
	'/media/mmc/picon',
	'/media/sdcard/picon',
	'/usr/share/enigma2/piconlcd',  # the front display (openATV LcdPicon)
	'/media/usb/piconlcd',
	'/media/hdd/piconlcd',
	'/media/hdd/XPicons/picon',
	'/media/hdd/ZZPicons/picon',
	'/media/usb/XPicons/picon',
	'/media/usb/ZZPicons/picon',
	'/usr/share/enigma2/XPicons/picon',
	'/usr/share/enigma2/ZZPicons/picon'
]


__version__ = "2.8.2"
