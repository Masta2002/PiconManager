"""Text picons: the channel name as a picon, for channels no source has a logo for (feeds, small regional channels,
IPTV without a logo). The name is wrapped into up to 3 lines and made as large as it fits; it is a transparent logo,
so the picon style puts it on its background like a downloaded logo (needs Pillow)."""
from functools import lru_cache
from os import listdir
from os.path import isfile, join

try:
	from PIL import Image, ImageDraw, ImageFilter, ImageFont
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
SLANT = 0.2  # italic: the letters slanted by this much of their height (any font, also one without an italic file)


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


@lru_cache(maxsize=128)
def _font(path, size):
	"""The font at a size (kept: the same few sizes are tried for every name); None without a scalable font."""
	if path:
		try:
			return ImageFont.truetype(path, size)
		except OSError:
			pass
	try:
		return ImageFont.load_default(size)  # Pillow 10.1 and newer: a scalable font
	except (TypeError, OSError):
		return None  # the bitmap font of an older Pillow has one size and no metrics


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


class Look:
	"""How the text is drawn: outline, bold (a stroke in the text colour: any font), italic (slanted), underline,
	shadow."""

	def __init__(self, outline=True, bold=False, italic=False, underline=False, shadow=False):
		self.outline, self.bold, self.italic, self.underline, self.shadow = outline, bold, italic, underline, shadow

	def boldWidth(self, size):
		return max(1, size // 22) if self.bold else 0

	def strokeWidth(self, size):
		return self.boldWidth(size) + (max(1, size // 16) if self.outline else 0)

	def lineWidth(self, size):
		return max(1, size // 14) if self.underline else 0


def _lines(draw, text, font, look):
	"""[(line, width)], line height, height of the text (with outline and underline) at the font."""
	size = getattr(font, "size", 10)
	stroke = look.strokeWidth(size)
	ascent, descent = font.getmetrics()
	step = ascent + descent + _spacing(font)
	lines = [(x, draw.textlength(x, font=font) + 2 * stroke) for x in text.split("\n")]
	height = len(lines) * step - _spacing(font) + 2 * stroke + look.lineWidth(size) * 2
	return lines, step, height


def _measure(draw, text, font, look):
	lines, _, height = _lines(draw, text, font, look)
	width = max(w for _, w in lines)
	if look.italic:
		width += SLANT * height  # the slanted top and bottom
	return width, height


def _spacing(font):
	return max(1, int(getattr(font, "size", 10) * 0.12))


def layout(name, width, height, fontPath=None, look=None, maxSize=None, maxLines=MAX_LINES):
	"""(text with line breaks, font size) of name, as large as it fits into width x height (and at most maxSize):
	the wrapping (up to maxLines lines) with the largest font (fewer lines when it is as large)."""
	look = look or Look()
	if _font(fontPath, 4) is None:
		return "", 0
	draw = ImageDraw.Draw(Image.new("L", (1, 1)))
	best = None
	for text in wrappings(name, maxLines):
		low, high = 4, max(4, min(height, maxSize or height))
		while low < high:  # the largest size that fits
			size = (low + high + 1) // 2
			w, h = _measure(draw, text, _font(fontPath, size), look)
			if w <= width and h <= height:
				low = size
			else:
				high = size - 1
		if best is None or low > best[1]:
			best = (text, low)
	return best or ("", 0)


def textLogo(name, size, color=LIGHT, fontPath=None, look=None, maxLines=MAX_LINES, maxText=MAX_TEXT):
	"""The name as a transparent logo of size (width, height): centred, TEXT_FACTOR of the picon size (a font of
	maxText of the height at most, up to maxLines lines), drawn as look says (the outline dark around light text,
	light around dark text: readable on every part of a background); None without Pillow or a name."""
	name = " ".join((name or "").split())
	if Image is None or not name:
		return None
	look = look or Look()
	width, height = size
	text, fontSize = layout(name, int(width * TEXT_FACTOR), int(height * TEXT_FACTOR), fontPath, look, max(4, int(height * maxText)), maxLines)
	if not fontSize:
		return None
	font = _font(fontPath, fontSize)
	letters = Image.new("RGBA", (width, height), (0, 0, 0, 0))
	draw = ImageDraw.Draw(letters)
	lines, step, total = _lines(draw, text, font, look)
	ascent = font.getmetrics()[0]
	bold, stroke, thick = look.boldWidth(fontSize), look.strokeWidth(fontSize), look.lineWidth(fontSize)
	edge = (0, 0, 0, 170) if sum(color) > 384 else (255, 255, 255, 150)
	fill = color + (255,)
	top = (height - total) / 2 + stroke
	for layer in ("outline", "text") if look.outline else ("text",):
		for n, (line, textWidth) in enumerate(lines):
			base = top + n * step + ascent
			left = (width - textWidth) / 2 + stroke
			if layer == "outline":
				draw.text((width / 2, base), line, font=font, fill=edge, anchor="ms", stroke_width=stroke, stroke_fill=edge)
			else:
				draw.text((width / 2, base), line, font=font, fill=fill, anchor="ms", stroke_width=bold, stroke_fill=fill)
			if look.underline:
				y = base + max(thick, fontSize // 10)
				grow = stroke - bold if layer == "outline" else 0
				draw.rectangle((left - grow, y - grow, left + textWidth - 2 * stroke + grow, y + thick - 1 + grow), fill=edge if layer == "outline" else fill)
	if look.italic:  # slanted to the right around the middle
		letters = letters.transform(letters.size, getattr(Image, "Transform", Image).AFFINE, (1, SLANT, -SLANT * height / 2, 0, 1, 0), getattr(Image, "Resampling", Image).BICUBIC)
	image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
	if look.shadow:  # soft, down to the right
		alpha = letters.getchannel("A").point(lambda v: v * 150 // 255)
		shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
		shadow.putalpha(alpha)
		offset = max(1, fontSize // 14)
		image.paste(shadow.filter(ImageFilter.GaussianBlur(max(1, fontSize // 20))), (offset, offset))
	image = Image.alpha_composite(image, letters)
	# two nearly invisible corner pixels: the picon style crops a logo to its visible part (autocrop) and sizes it to
	# fill its room, a text keeps its size of the picon with them
	for corner in ((0, 0), (width - 1, height - 1)):
		image.putpixel(corner, (0, 0, 0, 1))
	return image
