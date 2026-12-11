"""Text picons: the channel name as a picon, for channels no source has a logo for (feeds, small regional channels,
IPTV without a logo). The name is wrapped into up to 3 lines and made as large as it fits; it is a transparent logo,
so the picon style puts it on its background like a downloaded logo (needs Pillow)."""
from os import listdir
from os.path import isfile, join

try:
	from PIL import Image, ImageDraw, ImageFont
except ImportError:
	Image = None

FONT_DIRS = ("/usr/share/fonts",)
# bold sans fonts first (nmsbd.ttf: the "Regular" font of enigma2, a bold Nimbus Sans)
FONT_PREFERRED = ("nmsbd.ttf", "DejaVuSans-Bold.ttf", "Roboto-Bold.ttf", "LiberationSans-Bold.ttf", "FreeSansBold.ttf", "arialbd.ttf")
FONT_SKIP = ("lcd", "tuxtxt", "symbol", "almateen", "icon", "glyph", "valis", "md.ttf")  # no letters or no Latin ones
TEXT_FACTOR = 0.9  # the text of the picon size without a style (with one the style sizes it like a logo)
MAX_LINES = 3
MAX_TEXT = 0.36  # font size of the picon height at most: a short name ("N24") not as a huge block
LIGHT = (255, 255, 255)  # text on a dark background (and on the dark skin without a background)
DARK = (28, 28, 28)  # text on a light background


def findFont(dirs=FONT_DIRS):
	"""The font file of the text picons: a bold sans font of FONT_PREFERRED, else a font with "bold" in its name,
	else any font with letters; None without one (Pillow's own font then)."""
	for folder in dirs:
		for name in FONT_PREFERRED:
			if isfile(join(folder, name)):
				return join(folder, name)
	found = []
	for folder in dirs:
		try:
			found += [join(folder, x) for x in sorted(listdir(folder)) if x.lower().endswith((".ttf", ".otf")) and not any(s in x.lower() for s in FONT_SKIP)]
		except OSError:
			pass
	bold = [x for x in found if "bold" in x.lower() or x.lower().endswith(("bd.ttf", "b.ttf"))]
	return (bold or found or [None])[0]


def listFonts(dirs=FONT_DIRS):
	"""[(path, name)] of the font files with letters in dirs (the first folder wins for the same file name), by name."""
	fonts = {}
	for folder in dirs:
		try:
			names = listdir(folder)
		except OSError:
			continue
		for name in names:
			if name.lower().endswith((".ttf", ".otf")) and not any(s in name.lower() for s in FONT_SKIP) and name not in fonts:
				fonts[name] = join(folder, name)
	return sorted(((path, name.rsplit(".", 1)[0]) for name, path in fonts.items()), key=lambda x: x[1].lower())


def _font(path, size):
	if path:
		try:
			return ImageFont.truetype(path, size)
		except OSError:
			pass
	try:
		return ImageFont.load_default(size)  # Pillow 10.1 and newer: a scalable font
	except TypeError:
		return ImageFont.load_default()


def wrappings(name, maxLines=MAX_LINES):
	"""The ways to put the words of name on 1 ... maxLines lines, the most even ones (shortest longest line) of each
	line count: ["Sky Cinema Premieren HD", "Sky Cinema\nPremieren HD", ...]."""
	words = name.split()
	if not words:
		return []
	result = [" ".join(words)]
	for lines in range(2, min(maxLines, len(words)) + 1):
		best = None
		for breaks in _breaks(len(words), lines):
			parts = [" ".join(words[a:b]) for a, b in zip((0,) + breaks, breaks + (len(words),))]
			key = max(len(x) for x in parts)
			if best is None or key < best[0]:
				best = (key, "\n".join(parts))
		result.append(best[1])
	return result


def _breaks(count, lines):
	"""The positions (tuples) to break count words into lines lines."""
	if lines == 1:
		yield ()
		return
	for first in range(1, count - lines + 2):
		for rest in _breaks(count - first, lines - 1):
			yield (first,) + tuple(first + x for x in rest)


def _measure(draw, text, font, stroke):
	box = draw.multiline_textbbox((0, 0), text, font=font, spacing=_spacing(font), align="center", stroke_width=stroke)
	return box[2] - box[0], box[3] - box[1]


def _spacing(font):
	return max(1, int(getattr(font, "size", 10) * 0.12))


def _stroke(size, outline):
	return max(1, size // 16) if outline else 0


def layout(name, width, height, fontPath=None, outline=True, maxSize=None, maxLines=MAX_LINES):
	"""(text with line breaks, font size) of name, as large as it fits into width x height (and at most maxSize):
	the wrapping (up to maxLines lines) with the largest font (fewer lines when it is as large)."""
	draw = ImageDraw.Draw(Image.new("L", (1, 1)))
	best = None
	for text in wrappings(name, maxLines):
		low, high = 4, max(4, min(height, maxSize or height))
		while low < high:  # the largest size that fits
			size = (low + high + 1) // 2
			w, h = _measure(draw, text, _font(fontPath, size), _stroke(size, outline))
			if w <= width and h <= height:
				low = size
			else:
				high = size - 1
		if best is None or low > best[1]:
			best = (text, low)
	return best or ("", 0)


def textLogo(name, size, color=LIGHT, fontPath=None, outline=True, maxLines=MAX_LINES, maxText=MAX_TEXT):
	"""The name as a transparent logo of size (width, height): centred, TEXT_FACTOR of the picon size (a font of
	maxText of the height at most, up to maxLines lines), with a thin outline (dark around light text, light around
	dark text: readable on every part of a background); None without Pillow or a name."""
	name = " ".join((name or "").split())
	if Image is None or not name:
		return None
	width, height = size
	text, fontSize = layout(name, int(width * TEXT_FACTOR), int(height * TEXT_FACTOR), fontPath, outline, max(4, int(height * maxText)), maxLines)
	if not fontSize:
		return None
	font = _font(fontPath, fontSize)
	stroke = _stroke(fontSize, outline)
	image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
	ImageDraw.Draw(image).multiline_text((width / 2, height / 2), text, font=font, fill=color + (255,), anchor="mm", spacing=_spacing(font),
		align="center", stroke_width=stroke, stroke_fill=(0, 0, 0, 170) if sum(color) > 384 else (255, 255, 255, 150))
	# two nearly invisible corner pixels: the picon style crops a logo to its visible part (autocrop) and sizes it to
	# fill its room, a text keeps its size of the picon with them
	for corner in ((0, 0), (width - 1, height - 1)):
		image.putpixel(corner, (0, 0, 0, 1))
	return image
