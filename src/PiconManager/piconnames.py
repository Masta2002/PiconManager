from re import sub
from unicodedata import combining, normalize

FORBIDDEN = str.maketrans("", "", '><|:*=\\/?')  # characters a picon file name must not have
UMLAUTS = (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue"), ("ß", "ss"), ("*", "star"), ("+", "plus"), ("&", "and"))
SUFFIXES = ("hd", "uhd", "fhd", "4k", "austria", "oesterreich", "österreich", "deutschland", "nord", "sued", "süd")  # dropped from the end
BASE_LOGOS = ("WDR", "NDR", "BR Fernsehen", "SR", "SWR", "MDR", "RTL", "SAT.1", "RBB", "VOX", "ORF2", "ORF1", "BBC", "CNN")
# words that make a channel of its own, no regional variant of the base logo ("SAT.1 Gold", "RTL Nitro", "BBC News"):
# its picon is not replaced by the base logo
OWN_LOGOS = ("gold", "emotion", "ii", "2", "zwei", "nitro", "crime", "living", "passion", "up", "plus", "klub", "kockica",
	"news", "world", "one", "two", "three", "four", "parliament", "alba", "scotland", "earth", "brit", "kids", "international",
	"türk", "turk", "prima", "headline", "info", "alpha")


def correctedFileName(s):
	"""The name without the characters a file name must not have."""
	return s.translate(FORBIDDEN)


def VTiName(serviceName):
	"""The VTi by-name picon file name of a service name ("/" becomes "_")."""
	return correctedFileName(serviceName.replace("\x80", "").replace("\x86", "").replace("\x87", "").replace("/", "_") + ".png")


def interoperableName(serviceName):
	"""The name in a-z0-9 only, to compare names in other spelling ("Nick/MTV+ HD" -> "nickmtvplushd").
	German umlauts get their two letter spelling, other accents are dropped ("Télé" -> "tele")."""
	for old, new in UMLAUTS:
		serviceName = serviceName.replace(old, new)
	serviceName = "".join(c for c in normalize("NFKD", serviceName) if not combining(c))
	return sub("[^a-z0-9]", "", serviceName.lower())


def fallBackName(serviceName):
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
			if not any(f" {x}" in res.lower() for x in OWN_LOGOS):
				res = logo
			break
	return "" if res == serviceName else res


def reducedName(byName):
	"""The comparable name of the base logo of a channel ("WDR Köln HD" -> "wdr")."""
	return interoperableName(fallBackName(byName.upper()) or byName)


def getInteroperableNames(serviceName):
	"""Other by-name file names (without .png) the picon of a service may have, e.g. for "Nick/MTV+ HD":
	NickMTV+ HD, nickmtvplushd, Nick_MTV+, NickMTV+, nickmtvplus."""
	res = []
	serviceNameVTi = VTiName(serviceName)[:-4]  # Nick_MTV+ HD
	corr = correctedFileName(serviceName)  # NickMTV+ HD
	if corr != serviceName:
		res.append(corr)
		serviceName = corr
	comp = interoperableName(serviceName)  # nickmtvplushd
	if comp != serviceName:
		res.append(comp)
	fb = fallBackName(serviceNameVTi)  # Nick_MTV+
	res.append(fb)
	if serviceNameVTi != serviceName:
		fb = fallBackName(serviceName)  # NickMTV+
		res.append(fb)
	res.append(interoperableName(fb))  # nickmtvplus
	return list(dict.fromkeys(x for x in res if x))
