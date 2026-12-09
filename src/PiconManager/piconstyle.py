"""Picon styles after the download: the logo on a background (the templates of the PiconsUpdater, loaded from its
repository when used, a colour or a graphic of your own), a mirror effect, a glass effect, rounded corners (all need
Pillow), fewer colours (smaller files, needs pngquant: the octree of Pillow gives visible bands in colour
gradients)."""
from collections import namedtuple
from contextlib import suppress
from io import BytesIO
from os import listdir, remove, replace, stat, utime
from os.path import getmtime, getsize, isfile, join
from re import compile as re_compile
from shutil import which
from subprocess import DEVNULL, run
from threading import get_ident, Lock
from time import monotonic

try:
	from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat
	LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
	FLIP = getattr(Image, "Transpose", Image).FLIP_TOP_BOTTOM
except ImportError:
	Image = None

# the templates folder of the PiconManager repository: the backgrounds and glass effects of the PiconsUpdater and of
# E2_Piconizer (credits in templates/README.md); not in the plugin package
TEMPLATES = "https://raw.githubusercontent.com/oe-alliance-plugins/PiconManager/main/templates/"
# key (in the style tag of the picon folders: never rename one): (background file, logo size of the picon size,
# glass file); the PiconsUpdater templates as in its config.json
BACKGROUNDS = {
	"anthracite_spotlight": ("backgrounds/anthracite_spotlight.png", 0.9, None),
	"black": ("backgrounds/black.png", 0.9, "glass/mirror_glass.png"),
	"black_blue_glow": ("backgrounds/black_blue_glow.png", 0.9, None),
	"black_glass_edge": ("backgrounds/black_glass_edge.png", 0.9, None),
	"black_shine": ("backgrounds/black_shine.png", 0.9, None),
	"black_silver_3D": ("backgrounds/black_silver_3D.png", 0.78, None),
	"blue": ("backgrounds/blue.png", 0.9, None),
	"blue_elegance": ("backgrounds/blue_elegance.png", 0.9, None),
	"brushed_steel": ("backgrounds/brushed_steel.png", 0.9, None),
	"carbon": ("backgrounds/carbon.png", 0.9, None),
	"carbon_2": ("backgrounds/carbon_2.png", 0.9, None),
	"copper_spotlight": ("backgrounds/copper_spotlight.png", 0.9, None),
	"dark_light_beam": ("backgrounds/dark_light_beam.png", 0.9, None),
	"dark_mesh": ("backgrounds/dark_mesh.png", 0.9, None),
	"dark_silver_3D": ("backgrounds/dark.png", 0.78, None),
	"dark_smoke": ("backgrounds/dark_smoke.png", 0.9, None),
	"dark_wood_aurora": ("backgrounds/dark_wood_aurora.png", 0.9, None),
	"darkgrey": ("backgrounds/darkgrey.png", 0.9, None),
	"espresso_glow": ("backgrounds/espresso_glow.png", 0.9, None),
	"glossy": ("backgrounds/glossy.png", 0.9, None),
	"gold_spotlight": ("backgrounds/gold_spotlight.png", 0.9, None),
	"grey": ("backgrounds/grey.png", 0.9, None),
	"grey_waves": ("backgrounds/grey_waves.png", 0.9, None),
	"harmony": ("backgrounds/harmony_bg.png", 0.9, "glass/harmony.png"),
	"lightgrey": ("backgrounds/lightgrey.png", 0.9, None),
	"mb": ("backgrounds/mb.png", 0.9, None),
	"mirror_glass": ("backgrounds/mirror_glass_bg.png", 0.9, "glass/mirror_glass.png"),
	"mirror_glass_clean": ("backgrounds/mirror_glass_bg.png", 0.9, None),
	"mirror_glass_wave": ("backgrounds/mirror_glas.png", 0.9, None),
	"petrol_glow": ("backgrounds/h900.png", 0.9, None),
	"red": ("backgrounds/red.png", 0.9, "glass/mirror_glass.png"),
	"reflection": ("backgrounds/reflection.png", 0.9, None),
	"silver_spotlight": ("backgrounds/silver_spotlight.png", 0.9, None),
	"transparent": ("backgrounds/transparent.png", 0.9, None),
	"transparent_frame": ("backgrounds/transparent_frame.png", 0.9, None),
	"transparent_glossy": ("backgrounds/transparent_glossy.png", 0.9, None),
	"white": ("backgrounds/white.png", 0.9, None),
}
GLASSES = {  # key (in the style tag: never rename one): glass file of the templates
	"corner_shine": "glass/corner_shine.png",
	"curve": "glass/curve.png",
	"harmony": "glass/harmony.png",
	"mirror_glass": "glass/mirror_glass.png",
	"slant": "glass/slant.png",
	"soft_wave": "glass/soft_wave.png",
	"straight": "glass/straight.png",
	"swoosh": "glass/swoosh.png",
}
LOGO_FACTOR = 0.9  # logo size of the picon size on a colour or a graphic of your own
MIRROR_FACTOR = 0.82  # logo size with a mirror effect and no background (room for the reflection)
# picon sizes the picons can be scaled to: the sizes of the sets on the picon server and of picons/picons
SIZES = ("50x30", "70x53", "100x43", "100x60", "150x90", "220x88", "220x132", "300x130", "400x160", "400x170", "400x240", "417x250", "500x300")
# graphics of your own (PNG, scaled to the picon size): the folder of the PiconManager, then the one of E2Piconizer
GRAPHIC_DIRS = {
	"backgrounds": ("/etc/enigma2/PiconManager/backgrounds", "/etc/enigma2/E2Piconizer/backgrounds"),
	"glass": ("/etc/enigma2/PiconManager/glass", "/etc/enigma2/E2Piconizer/glass"),
}
GRAPHIC_NAME = re_compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.png$")  # file names the style tag can hold
COLOR = re_compile(r"^color_[0-9A-F]{8}$")  # color_RRGGBBAA
MIRROR = re_compile(r"^mirror_([123])_(\d{2,3})$")  # mirror_strength_size, "mirror" for the default
MIRROR_STRENGTHS = {"1": 0.3, "2": 0.45, "3": 0.6}  # opacity of the reflection at its top
MIRROR_DEFAULT = ("2", "33")  # the mirror effect of version 2.7.4

# background: "" | template key | color_RRGGBBAA | file_<name> (backgrounds of your own); mirror: "" | "mirror" |
# mirror_<strength>_<size>; size: "" | one of SIZES; corners: radius in % of the picon height; padding: "" (as the
# background) | space around the logo in % of the picon size; offset: logo up (-) / down (+) in % of the picon
# height; glass: "" (as the background) | "none" | key of GLASSES | file_<name> (glass graphics of your own);
# nowhite: a white background of a picon removed (the logo gets the style then); brighten: neutral dark parts of a
# logo white on a dark background
Style = namedtuple("Style", "background mirror reduce size corners padding offset glass nowhite brighten")
NO_STYLE = Style("", "", False, "", 0, "", 0, "", False, False)

_lock = Lock()
_templates = {}  # url or (path, time): RGBA image (None when it could not be loaded)


def styleAvailable():
	return Image is not None


def reduceTool():
	"""The tool that reduces the colours ("" when pngquant is not installed)."""
	return "pngquant" if which("pngquant") else ""


def ownGraphics(kind):
	"""The names of the graphics of your own ("backgrounds" / "glass"), the first folder wins for the same name."""
	names = set()
	for folder in GRAPHIC_DIRS[kind]:
		with suppress(OSError):
			names.update(x for x in listdir(folder) if GRAPHIC_NAME.match(x) and isfile(join(folder, x)))
	return sorted(names, key=str.lower)


def graphicPath(kind, name):
	return next((join(x, name) for x in GRAPHIC_DIRS[kind] if isfile(join(x, name))), None)


def mirrorToken(strength, size):
	"""The mirror value of the style for the settings ("mirror" for the effect of version 2.7.4)."""
	return "mirror" if (strength, size) == MIRROR_DEFAULT else f"mirror_{strength}_{size}"


def mirrorParams(mirror):
	"""(opacity, height of the reflection of the logo height) of the mirror value."""
	match = MIRROR.match(mirror)
	strength, size = match.groups() if match else MIRROR_DEFAULT
	return MIRROR_STRENGTHS[strength], min(100, max(10, int(size))) / 100.0


def logoStyled(style):
	"""True when the logo gets placed (background, mirror or glass): only for transparent picons."""
	return bool(style.background or style.mirror or (style.glass and style.glass != "none"))


def styleActive(style):
	return bool(logoStyled(style) or style.reduce or style.size in SIZES or style.corners or style.nowhite or style.brighten)


def styleTag(style):
	"""The style for the set marker ("" without one): another style loads every picon again. "crop": the logo is
	placed without its transparent edges (since 2.7.5), the styled picons of older versions are loaded again."""
	parts = [style.background, style.mirror, "reduce" if style.reduce else "", style.size if style.size in SIZES else "",
		f"corners_{style.corners}" if style.corners else "", f"pad_{style.padding}" if style.padding != "" else "",
		f"offset_{style.offset}" if style.offset else "", f"glass_{style.glass}" if style.glass else "",
		"nowhite" if style.nowhite else "", "brighten" if style.brighten else "", "crop" if logoStyled(style) else ""]
	parts = [x for x in parts if x]
	return "#" + ",".join(parts) if parts else ""


def _number(text, low, high):
	with suppress(ValueError):
		value = int(text)
		if low <= value <= high:
			return value
	return None


def parseStyleTag(url):
	"""(set url, Style) of a set marker url with the style tag. styleTag() of the Style differs from the tag of the
	marker for a style of an older version (the picons of the folder are loaded again then)."""
	url, _sep, tag = url.partition("#")
	values = NO_STYLE._asdict()
	for part in tag.split(",") if tag else []:
		if part.startswith("glass_"):
			glass = part[6:]
			if glass == "none" or glass in GLASSES or (glass.startswith("file_") and GRAPHIC_NAME.match(glass[5:])):
				values["glass"] = glass
		elif part in BACKGROUNDS or COLOR.match(part) or (part.startswith("file_") and GRAPHIC_NAME.match(part[5:])):
			values["background"] = part
		elif part == "mirror" or MIRROR.match(part):
			values["mirror"] = part
		elif part in ("reduce", "nowhite", "brighten"):
			values[part] = True
		elif part in SIZES:
			values["size"] = part
		elif part.startswith("corners_") and _number(part[8:], 1, 50):
			values["corners"] = _number(part[8:], 1, 50)
		elif part.startswith("pad_") and _number(part[4:], 0, 40) is not None:
			values["padding"] = str(_number(part[4:], 0, 40))
		elif part.startswith("offset_") and _number(part[7:], -40, 40):
			values["offset"] = _number(part[7:], -40, 40)
	return url, Style(**values)


def pixelSize(size):
	"""(width, height) of "220x132", None for other values."""
	width, _sep, height = (size or "").partition("x")
	return (int(width), int(height)) if width.isdigit() and height.isdigit() else None


def resizeImage(image, size):
	"""(image scaled to the picon size (aspect kept, centered on a transparent picon), note for the log): the
	image itself and "" when it has that size or the size is not one of SIZES."""
	target = pixelSize(size)
	if not target or image.size == target:
		return image, ""
	logo = _fit(image, *target)
	canvas = Image.new("RGBA", target, (0, 0, 0, 0))
	canvas.alpha_composite(logo, ((target[0] - logo.size[0]) // 2, (target[1] - logo.size[1]) // 2))
	return canvas, "{}x{} -> {}".format(*image.size, size)


_templateErrors = {}  # url: (monotonic() of the failure, why the template could not be loaded)
TEMPLATE_RETRY = 60  # seconds a template that could not be loaded is not tried again (not for every picon)
FAILED_NOTES = ("failed:", "no template", "no graphic")  # applyStyle(): the style could not be given (styleFailed())


def _template(url, fetch):
	with _lock:
		failed = _templateErrors.get(url)
		if url not in _templates or (_templates[url] is None and failed and monotonic() - failed[0] > TEMPLATE_RETRY):
			try:
				_templates[url] = Image.open(BytesIO(fetch(url))).convert("RGBA")
				_templateErrors.pop(url, None)
			except Exception as e:
				_templates[url] = None
				_templateErrors[url] = (monotonic(), str(e) or type(e).__name__)
		return _templates[url]


def _graphic(kind, name):
	"""A graphic of your own (read again when the file changes), None when it is missing or broken."""
	path = graphicPath(kind, name)
	if not path:
		return None
	try:
		key = (path, getmtime(path))
	except OSError:
		return None
	with _lock:
		if key not in _templates:
			try:
				_templates[key] = Image.open(path).convert("RGBA")
			except Exception:
				_templates[key] = None
		return _templates[key]


def styleFailed(note):
	"""True when the note of applyStyle() tells the style could not be given (the picon stays without it)."""
	return any(x in note for x in FAILED_NOTES)


def autocrop(logo):
	"""The logo without its transparent edges: the logos of a set have edges of different width, without them every
	logo fills the same room on the background."""
	box = logo.getbbox()
	return logo.crop(box) if box and box != (0, 0) + logo.size else logo


def _reflection(logo, mirror):
	"""The logo with its mirror image below it, fading out."""
	width, height = logo.size
	opacity, part = mirrorParams(mirror)
	depth = max(1, int(height * part))
	reflected = logo.transpose(FLIP).crop((0, 0, width, depth))
	fade = Image.linear_gradient("L").rotate(180).resize((width, depth))  # 255 at the top, 0 at the bottom
	alpha = reflected.getchannel("A").point(lambda v: int(v * opacity))
	reflected.putalpha(Image.composite(alpha, Image.new("L", reflected.size, 0), fade))
	result = Image.new("RGBA", (width, height + 2 + depth), (0, 0, 0, 0))
	result.paste(logo, (0, 0))
	result.paste(reflected, (0, height + 2))
	return result


def _fit(image, width, height):
	scale = min(width / image.size[0], height / image.size[1])
	return image.resize((max(1, int(image.size[0] * scale)), max(1, int(image.size[1] * scale))), LANCZOS)


def roundCorners(image, percent):
	"""The image with rounded corners, the radius in % of its height (50: round ends); smooth edges from a mask
	drawn 4 times larger (rectangles and circles: rounded_rectangle needs Pillow 8.2)."""
	width, height = image.size
	radius = min(height // 2, width // 2, int(height * percent / 100))
	if radius < 1:
		return image
	w, h, r = width * 4, height * 4, radius * 4
	mask = Image.new("L", (w, h), 0)
	draw = ImageDraw.Draw(mask)
	if w - 1 - r > r:  # not empty: radius of half the width / height
		draw.rectangle((r, 0, w - 1 - r, h - 1), fill=255)
	if h - 1 - r > r:
		draw.rectangle((0, r, w - 1, h - 1 - r), fill=255)
	for x, y in ((0, 0), (w - 1 - 2 * r, 0), (0, h - 1 - 2 * r), (w - 1 - 2 * r, h - 1 - 2 * r)):
		draw.ellipse((x, y, x + 2 * r, y + 2 * r), fill=255)
	result = image.copy()
	result.putalpha(ImageChops.darker(image.getchannel("A"), mask.resize((width, height), LANCZOS)))
	return result


def _mask(channel, test):
	"""A 0 / 255 mask of the pixels of an L image for which test(value) is true."""
	return channel.point(lambda v: 255 if test(v) else 0)


def _count(mask):
	return mask.histogram()[255]


def removeWhite(image):
	"""(image, True) with its white background transparent: the near-white pixels connected to the edge, and the
	light anti-aliasing pixels around them (no white fringe on a dark background); (image, False) when the edge is
	not white. Grows the area from the edge with a 3x3 maximum filter (fast in Pillow, no pixel loop in Python)."""
	r, g, b, a = image.split()
	low = ImageChops.darker(ImageChops.darker(r, g), b)  # the darkest channel: high only for white and light grey
	opaque = _mask(a, lambda v: v > 0)
	white = ImageChops.multiply(_mask(low, lambda v: v >= 235), opaque)
	width, height = image.size
	edge = Image.new("L", image.size, 0)
	ImageDraw.Draw(edge).rectangle((0, 0, width - 1, height - 1), outline=255)
	area = ImageChops.multiply(white, edge)
	if _count(area) < (width + height):  # less than half of the edge is white: no white background
		return image, False
	grow = ImageFilter.MaxFilter(3)
	for _i in range(width + height):
		grown = ImageChops.multiply(area.filter(grow), white)
		if not ImageChops.difference(grown, area).getbbox():
			break
		area = grown
	fringe = ImageChops.multiply(area.filter(grow), ImageChops.multiply(_mask(low, lambda v: v >= 190), opaque))
	result = image.copy()
	result.putalpha(ImageChops.subtract(a, ImageChops.lighter(area, fringe)))
	return result, True


def isDark(canvas):
	"""True for a dark background (mean brightness of its visible pixels below 110) and a transparent one (the
	picon is shown on the dark background of the skin)."""
	alpha = canvas.getchannel("A")
	if not _count(_mask(alpha, lambda v: v > 128)):
		return True
	return ImageStat.Stat(canvas.convert("L"), _mask(alpha, lambda v: v > 128)).mean[0] < 110


def brightenDark(logo):
	"""(logo, True) with its neutral dark parts (black / dark grey text and outlines) light grey to white, coloured
	parts as they are; (logo, False) without such parts, and for a logo with a white panel of its own (its dark text
	belongs on the panel)."""
	r, g, b, a = logo.split()
	high = ImageChops.lighter(ImageChops.lighter(r, g), b)
	low = ImageChops.darker(ImageChops.darker(r, g), b)
	neutral = _mask(ImageChops.subtract(high, low), lambda v: v <= 28)
	opaque = _mask(a, lambda v: v > 128)
	light = ImageChops.multiply(ImageChops.multiply(_mask(low, lambda v: v >= 200), neutral), opaque)
	if _count(light) > 0.1 * max(1, _count(opaque)):
		return logo, False
	dark = ImageChops.multiply(ImageChops.multiply(_mask(high, lambda v: v <= 105), neutral), _mask(a, lambda v: v > 0))
	if not _count(dark):
		return logo, False
	value = high.point(lambda v: max(230, min(255, int(230 + (105 - v) * 25 / 105))))  # darker: whiter
	return Image.composite(Image.merge("RGBA", (value, value, value, a)), logo, dark), True


def imageTransparent(image):
	"""True for a transparent logo, False for a picon with a background of its own: the middle of the edges
	(corners are often rounded off) is mostly opaque there; a transparent logo seldom reaches an edge."""
	width, height = image.size
	if width < 3 or height < 3:  # no edges to look at
		return True
	edges = [image.getpixel(x)[3] for x in ((width // 2, 1), (1, height // 2), (width - 2, height // 2), (width // 2, height - 2))]
	return sum(1 for x in edges if x > 128) < 3


def isTransparent(path):
	"""imageTransparent() of a picon file; None without Pillow or when the file can not be read."""
	if Image is None:
		return None
	try:
		return imageTransparent(Image.open(path).convert("RGBA"))
	except Exception:
		return None


def _background(background, width, height, fetch):
	"""(canvas, logo size of the picon size, foreground file of the template, why not): the canvas is None when the
	background could not be loaded."""
	if background in BACKGROUNDS:
		file, factor, foreground = BACKGROUNDS[background]
		url = TEMPLATES + file
		bg = _template(url, fetch)
		if bg is None:
			return None, 0, None, f"no template {file}: {_templateErrors.get(url, (0, ''))[1]}"
		return bg.resize((width, height), LANCZOS), factor, foreground, ""
	if COLOR.match(background):
		value = background[6:]
		return Image.new("RGBA", (width, height), tuple(int(value[i:i + 2], 16) for i in (0, 2, 4, 6))), LOGO_FACTOR, None, ""
	if background.startswith("file_"):
		bg = _graphic("backgrounds", background[5:])
		if bg is None:
			return None, 0, None, f"no graphic {background[5:]}"
		return bg.resize((width, height), LANCZOS), LOGO_FACTOR, None, ""
	return Image.new("RGBA", (width, height), (0, 0, 0, 0)), LOGO_FACTOR, None, ""


def _glass(glass, foreground, fetch):
	"""The glass graphic over the picon: of the setting, else the foreground of the template; None without one."""
	if glass == "none":
		return None
	if glass.startswith("file_"):
		return _graphic("glass", glass[5:])
	file = GLASSES.get(glass) or foreground
	return _template(TEMPLATES + file, fetch) if file else None


def styleImage(logo, style, fetch, transparent=None):
	"""(picon on the background, with a mirror and / or a glass effect in its own size, note for the log): (None,
	why not) for a picon with a background of its own or without the background, (None, "") without a style.
	transparent: imageTransparent() of the picon before it was scaled (scaling to another aspect adds transparent
	edges)."""
	if not logoStyled(style):
		return None, ""
	width, height = logo.size
	if not (imageTransparent(logo) if transparent is None else transparent):  # a picon with a background of its own stays as it is
		return None, "background of its own"
	canvas, factor, foreground, why = _background(style.background, width, height, fetch)
	if canvas is None:
		return None, why
	if style.mirror and not style.background:
		factor = MIRROR_FACTOR
	if style.padding != "":
		factor = max(0.2, 1 - 2 * int(style.padding) / 100.0)
	logo = autocrop(logo)
	brightened = False
	if style.brighten and isDark(canvas):
		logo, brightened = brightenDark(logo)
	if style.mirror:
		logo = _reflection(logo, style.mirror)
	logo = _fit(logo, int(width * factor), int(height * factor))
	# paste on a layer, not alpha_composite: the offset may move the logo over the edge
	layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
	layer.paste(logo, ((width - logo.size[0]) // 2, (height - logo.size[1]) // 2 + int(height * style.offset / 100)))
	canvas = Image.alpha_composite(canvas, layer)
	notes = [style.background.replace("file_", "") if style.background else "", "mirror" if style.mirror else "",
		"brightened" if brightened else ""]
	if style.glass or foreground:
		fg = _glass(style.glass, foreground, fetch)
		if fg is not None:
			canvas.alpha_composite(fg.resize((width, height), LANCZOS))
			notes.append("glass")
		elif style.glass.startswith("file_"):
			notes.append(f"no graphic {style.glass[5:]}")
	return canvas, ", ".join(x for x in notes if x)


def isPng(path):
	with open(path, "rb") as f:
		return f.read(8) == b"\x89PNG\r\n\x1a\n"


def reduceColors(path):
	"""Fewer colours (256 with transparency), only when the file gets smaller; True when it was changed."""
	size = getsize(path)
	tmp = f"{path}.{get_ident()}.reduce"
	try:
		# no --skip-if-larger: pngquant 2.2 (openATV) writes a broken or empty file with it
		result = run(["pngquant", "--force", "--speed", "3", "--output", tmp, path], stdout=DEVNULL, stderr=DEVNULL, timeout=30, check=False)
		if result.returncode == 0 and isfile(tmp) and 0 < getsize(tmp) < size and isPng(tmp):
			replace(tmp, path)
			return True
	finally:
		with suppress(OSError):
			remove(tmp)
	return False


def applyStyle(path, style, fetch, transparent=None):
	"""Style a downloaded picon file and keep its time (the server time "only changed picons" compares). Size and
	style in one pass, the file is written once (fewer colors write it again with pngquant). Returns what was done
	for the log ("220x132 -> 500x300, carbon, mirror, corners, 256 colors 41.2 -> 12.3 KB"), "" without a style.
	Rounded corners: for a picon on a background and a picon with a background of its own, not for a transparent
	logo without a background. transparent: whether the picon is a transparent logo, when the caller knows it
	better than imageTransparent() (an IPTV logo with a background of its own on a transparent picon)."""
	reduce = style.reduce and which("pngquant")
	if not styleActive(style):
		return ""
	times = stat(path)
	done = []
	changed = False
	if Image is not None and (logoStyled(style) or style.size in SIZES or style.corners or style.nowhite or style.brighten):
		try:
			image = Image.open(path).convert("RGBA")
			if transparent is None:
				transparent = imageTransparent(image)  # before the scaling: it adds transparent edges to another aspect
			whiteNote = ""
			if style.nowhite and not transparent:  # a logo on a white background: a transparent logo then
				cleared, removed = removeWhite(image)
				if removed and imageTransparent(cleared):
					image, transparent, whiteNote = cleared, True, "white removed"
			image, sizeNote = resizeImage(image, style.size)
			styled, styleNote = styleImage(image, style, fetch, transparent)
			result = image if styled is None else styled
			if style.brighten and styled is None and transparent and not logoStyled(style):  # on the dark skin
				result, brightened = brightenDark(result)
				styleNote = "brightened" if brightened else styleNote
			cornersNote = ""
			if style.corners and not styleFailed(styleNote) and ((styled is not None and style.background) or not transparent):
				result = roundCorners(result, style.corners)
				cornersNote = "corners"
			if sizeNote or styled is not None or cornersNote or whiteNote or result is not image:
				tmp = f"{path}.{get_ident()}.style"
				try:
					# no optimize (level 9): 8 times slower for 5 % smaller files; pngquant writes the file again anyway
					result.save(tmp, "PNG", compress_level=1 if reduce else 6)
					replace(tmp, path)
				except Exception:
					with suppress(OSError):  # no temp file left in the picon folder (drive full ...)
						remove(tmp)
					raise
				changed = True
			done += [whiteNote, sizeNote, styleNote, cornersNote]  # only what was written (or why not)
		except Exception as e:
			done.append(f"style failed: {e}")
	if reduce:
		before = getsize(path)
		try:
			if reduceColors(path):
				changed = True
				done.append(f"256 colors {before / 1024:.1f} -> {getsize(path) / 1024:.1f} KB")
		except Exception as e:
			done.append(f"colors failed: {e}")
	if changed:
		utime(path, (times.st_atime, times.st_mtime))
	return ", ".join(x for x in done if x)
