# -*- coding: utf-8 -*-
#
#   (c)2022 by Oberhesse (contact through www.vuplus-support.org)
#   Creative Commons CC BY-NC-SA 3.0 License
#
from __future__ import absolute_import, division, print_function, unicode_literals

from functools import wraps
from re import sub
from unicodedata import combining, normalize

from .compat import toNative, toText, unique

FORBIDDEN = dict((ord(c), None) for c in '><|:*=\\/?')  # characters a picon file name must not have
UMLAUTS = (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss"), ("*", "star"), ("+", "plus"), ("&", "and"))
SUFFIXES = ("hd", "uhd", "fhd", "4k", "austria", "oesterreich", "österreich", "deutschland", "nord", "sued", "süd")  # dropped from the end
BASE_LOGOS = ("WDR", "NDR", "BR Fernsehen", "SR", "SWR", "MDR", "RTL", "SAT.1", "RBB", "VOX", "ORF2", "ORF1", "BBC", "CNN")
OWN_LOGOS = ("gold", "emotion", "ii", "2", "zwei")  # "SAT.1 Gold", "RTL 2" ... are no regional variants


def native(function):
	"""The name functions below work on text (unicode on Python 2); the plugin gets native str like enigma2 uses it."""
	@wraps(function)
	def wrapper(name):
		result = function(toText(name))
		return [toNative(x) for x in result] if isinstance(result, list) else toNative(result)
	return wrapper


def _correctedFileName(s):
	"""The name without the characters a file name must not have."""
	return s.translate(FORBIDDEN)


def _VTiName(serviceName):
	"""The VTi by-name picon file name of a service name ("/" becomes "_")."""
	return _correctedFileName(serviceName.replace("\x80", "").replace("\x86", "").replace("\x87", "").replace("/", "_") + ".png")


def _interoperableName(serviceName):
	"""The name in a-z0-9 only, to compare names in other spelling ("Nick/MTV+ HD" -> "nickmtvplushd").
	German umlauts get their two letter spelling, other accents are dropped ("Télé" -> "tele")."""
	for old, new in UMLAUTS:
		serviceName = serviceName.replace(old, new)
	serviceName = "".join(c for c in normalize("NFKD", serviceName) if not combining(c))
	return sub("[^a-z0-9]", "", serviceName.lower())


def _fallBackName(serviceName):
	"""The name without quality / region suffixes ("ORF1 HD Austria" -> "ORF1"), a regional variant reduced to
	its base logo ("WDR Köln" -> "WDR"); "" when nothing changes."""
	res = serviceName
	stripped = True
	while stripped:  # "HD Austria": both go
		stripped = False
		for suffix in SUFFIXES:
			if res.lower().endswith(" " + suffix):
				res = res[:-(len(suffix) + 1)].rstrip()
				stripped = True
	for logo in BASE_LOGOS:
		if res.upper().startswith(logo.upper() + " "):  # reducedName() passes upper case names
			if not any(" {}".format(x) in res.lower() for x in OWN_LOGOS):
				res = logo
			break
	return "" if res == serviceName else res


def _reducedName(byName):
	"""The comparable name of the base logo of a channel ("WDR Köln HD" -> "wdr")."""
	return _interoperableName(_fallBackName(byName.upper()) or byName)


def _getInteroperableNames(serviceName):
	"""Other by-name file names (without .png) the picon of a service may have, e.g. for "Nick/MTV+ HD":
	NickMTV+ HD, nickmtvplushd, Nick_MTV+, NickMTV+, nickmtvplus."""
	res = []
	serviceNameVTi = _VTiName(serviceName)[:-4]  # Nick_MTV+ HD
	corr = _correctedFileName(serviceName)  # NickMTV+ HD
	if corr != serviceName:
		res.append(corr)
		serviceName = corr
	comp = _interoperableName(serviceName)  # nickmtvplushd
	if comp != serviceName:
		res.append(comp)
	fb = _fallBackName(serviceNameVTi)  # Nick_MTV+
	res.append(fb)
	if serviceNameVTi != serviceName:
		fb = _fallBackName(serviceName)  # NickMTV+
		res.append(fb)
	res.append(_interoperableName(fb))  # nickmtvplus
	return unique(x for x in res if x)


correctedFileName = native(_correctedFileName)
VTiName = native(_VTiName)
interoperableName = native(_interoperableName)
fallBackName = native(_fallBackName)
reducedName = native(_reducedName)
getInteroperableNames = native(_getInteroperableNames)
