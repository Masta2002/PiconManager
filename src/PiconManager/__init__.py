# -*- coding: utf-8 -*-
from __future__ import absolute_import, division, print_function

from gettext import bindtextdomain, dgettext, gettext
from os import environ
from sys import version_info

from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

PluginLanguageDomain = "PiconManager"
PluginLanguagePath = "Extensions/PiconManager/locale"


def localeInit():
	if version_info[0] == 2:  # VTi: gettext picks the language from LANGUAGE (the 2.5 of the image sets it too)
		environ["LANGUAGE"] = language.getLanguage()[:2]
	bindtextdomain(PluginLanguageDomain, resolveFilename(SCOPE_PLUGINS, PluginLanguagePath))


def _(text):
	# dgettext returns the text itself when the plugin has no translation, fall back to enigma2's then
	translated = dgettext(PluginLanguageDomain, text)
	if translated != text:
		return translated
	return gettext(text)


localeInit()
language.addCallback(localeInit)


DEFAULT_PICON_PATH = '/usr/share/enigma2/picon'
PICON_PATHS = [  # drives RED steps through, after the last one the folder selection opens
	'/usr/share/enigma2/picon',
	'/media/usb/picon',
	'/media/hdd/picon',
	'/picon',
	'/data/picon',
	'/media/mmc/picon',
	'/media/sdcard/picon',
	'/media/hdd/XPicons/picon',
	'/media/hdd/ZZPicons/picon',
	'/media/usb/XPicons/picon',
	'/media/usb/ZZPicons/picon',
	'/usr/share/enigma2/XPicons/picon',
	'/usr/share/enigma2/ZZPicons/picon'
]


__version__ = "2.7.2"
