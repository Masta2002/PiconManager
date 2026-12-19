"""Logos for IPTV channels: the channel logo (stream_icon) the Xtream Codes API of the provider gives for the stream of
the channel. One request per provider account for all its channels (player_api.php, get_live_streams), then one
per logo. The stream URL of a bouquet entry holds the server, the account and the stream id:
http://server:port/[live/]user/password/12345[.ts|.m3u8]. The account is never written to the log."""
from io import BytesIO
from json import loads
from re import compile as re_compile
from urllib.parse import quote, unquote

try:
	from PIL import Image
	LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
except ImportError:
	Image = None

try:
	from .piconstyle import removeWhite
except ImportError:  # the tests load the module on its own
	from piconstyle import removeWhite

# on the whole URL, not urlsplit(): a password may hold "#" or "?" (the bouquet has it URL-encoded)
XTREAM_URL = re_compile(r"^(https?://[^/]+)/(?:live/)?([^/]+)/([^/]+)/(\d+)(?:\.(?:ts|m3u8))?$")
LOGO_FACTOR = 0.9  # logo size of the picon size: like the logos of the picon sets, room for the style
MAX_LOGO_PIXELS = 4096 * 4096  # larger images are not decoded (memory of the box)
# Wikimedia thumbnails: a direct request gets only the standard widths (others: "400 Use thumbnail sizes listed on
# https://w.wiki/GHai"), the logo URLs of the providers often have others (320px-...); a picon is at most 500 wide
WIKIMEDIA_THUMB = re_compile(r"^(https?://(?:upload|thumb)\.wikimedia\.org/.+/thumb/.+/)(\d+)(px-[^/]+)$")
WIKIMEDIA_WIDTHS = (20, 40, 60, 120, 250, 330, 500)


def streamUrl(serviceref):
	"""The stream URL of a bouquet entry ("" without one): field 11, before the ":" of the channel name."""
	fields = str(serviceref).split(":", 10)
	if len(fields) < 11:
		return ""
	return unquote(fields[10].split(":", 1)[0])


def xtreamStream(serviceref):
	"""((server, user, password), stream id) of an Xtream Codes stream, None for other services."""
	match = XTREAM_URL.match(streamUrl(serviceref))
	if not match:
		return None
	server, user, password, streamId = match.groups()
	return (server, user, password), streamId


def apiUrl(account):
	server, user, password = account
	return f"{server}/player_api.php?username={quote(user, safe='')}&password={quote(password, safe='')}&action=get_live_streams"


def wikimediaThumb(url):
	"""A Wikimedia thumbnail URL with a width it serves: the next standard width (at most 500), other URLs unchanged."""
	match = WIKIMEDIA_THUMB.match(url.split("?", 1)[0])
	if not match or int(match.group(2)) in WIKIMEDIA_WIDTHS:
		return url
	width = next((x for x in WIKIMEDIA_WIDTHS if x >= int(match.group(2))), WIKIMEDIA_WIDTHS[-1])
	return f"{match.group(1)}{width}{match.group(3)}"


def accountLabel(account):
	"""The server of an account for the log, without user and password."""
	return account[0]


def parseStreams(data):
	"""{stream id: logo URL} of the get_live_streams answer (streams without a logo left out)."""
	try:
		streams = loads(data.decode("utf-8", "replace") if isinstance(data, bytes) else data)
	except ValueError:
		return {}
	logos = {}
	if isinstance(streams, list):
		for stream in streams:
			if isinstance(stream, dict):
				icon = str(stream.get("stream_icon") or "").strip()
				if icon.startswith(("http://", "https://")):
					logos[str(stream.get("stream_id", ""))] = icon
	return logos


def hasTransparency(logo):
	"""True for a logo with transparent parts (more than 5 % of its pixels): a channel logo is often cropped to the
	logo, so the edge test of imageTransparent() takes its letters for a background; a JPG has no transparency."""
	transparentPixels = logo.getchannel("A").point(lambda v: 255 if v < 128 else 0).histogram()[255]
	return transparentPixels > 0.05 * logo.size[0] * logo.size[1]


def logoPicon(data, size, nowhite=False):
	"""(picon, transparent) of the logo (PNG, JPG, GIF, WebP ...) as a picon of size (width, height): without its
	transparent edges, scaled to LOGO_FACTOR of the picon and centered on a transparent picon. transparent: False
	for a logo with a background of its own (it keeps it, the scaling adds transparent edges: the picon style must
	not take it for a transparent logo); nowhite: a white background is removed first (logos of IPTV providers are
	often JPGs on white). (None, None) when it is no image Pillow can read (SVG ...)."""
	try:
		logo = Image.open(BytesIO(data))
		if logo.size[0] * logo.size[1] > MAX_LOGO_PIXELS:  # a few KB of PNG can decode to hundreds of MB
			return None, None
		logo.load()
	except Exception:
		return None, None
	logo = logo.convert("RGBA")
	if logo.size[0] > size[0] * 4 or logo.size[1] > size[1] * 4:
		# a large logo (IPTV providers: JPGs of 1000 px and more) at 4 times the picon at most: never needed larger,
		# and removeWhite() grows a pixel per pass over the whole picture
		logo.thumbnail((size[0] * 4, size[1] * 4), LANCZOS)
	transparent = hasTransparency(logo)
	if nowhite and not transparent:
		cleared, removed = removeWhite(logo)
		if removed and hasTransparency(cleared):
			logo, transparent = cleared, True
	box = logo.getbbox()
	if not box:
		return None, None
	logo = logo.crop(box)
	width, height = size
	scale = min(width * LOGO_FACTOR / logo.size[0], height * LOGO_FACTOR / logo.size[1])
	logo = logo.resize((max(1, int(logo.size[0] * scale)), max(1, int(logo.size[1] * scale))), LANCZOS)
	picon = Image.new("RGBA", size, (0, 0, 0, 0))
	picon.alpha_composite(logo, ((width - logo.size[0]) // 2, (height - logo.size[1]) // 2))
	return picon, transparent
