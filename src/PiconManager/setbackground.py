"""The background of a picon set, taken from its picons: the picons of a set share one background, only the logo
differs. Per pixel the colour most of the picons agree on is the background there (the logos differ from picon to
picon); where too few agree (the middle, where nearly every logo is) the pixel is filled from its neighbours. The
result is a graphic of your own for the picon style, so new picons get the look of the set (needs Pillow)."""
from collections import Counter
from os import listdir
from os.path import basename, join, realpath
from re import sub

try:
	from PIL import Image, ImageChops
except ImportError:
	Image = None

SAMPLE_MAX = 48  # picons looked at (spread over the set): enough for the logos to differ, fast on a receiver
SAMPLE_MIN = 8  # fewer picons of one size: no background can be told apart from the logos
AGREE = 0.12  # share of the picons (at least 3) that must have the colour of a pixel for it to be the background
QUANT = 0xF0  # colours compared in 16 steps per channel (the colours of an 8 bit set differ a little per picon)
TRANSPARENT_MEAN = 40  # mean alpha below this: a transparent set (the logos have no background to take)


class NoBackground(Exception):
	pass


def piconSize(path):
	"""(width, height) of a PNG file from its header, None for another file."""
	try:
		with open(path, "rb") as f:
			head = f.read(24)
	except OSError:
		return None
	if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
		return None
	return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def samplePicons(folder):
	"""(size, files, picons of that size) of the picons of the folder: the size most of them have, at most
	SAMPLE_MAX files spread over them (symlinks to the same picon once)."""
	seen = set()
	bySize = {}
	try:
		names = sorted(x for x in listdir(folder) if x.lower().endswith(".png"))
	except OSError:
		names = []
	for name in names:
		path = join(folder, name)
		real = realpath(path)
		if real in seen:
			continue
		seen.add(real)
		size = piconSize(path)
		if size and size[0] > 0 and size[1] > 0:
			bySize.setdefault(size, []).append(path)
	if not bySize:
		return None, [], 0
	size, files = max(bySize.items(), key=lambda x: len(x[1]))
	step = max(1, len(files) / SAMPLE_MAX)
	sample = [files[int(i * step)] for i in range(min(SAMPLE_MAX, len(files)))]
	return size, sample, len(files)


def extractBackground(files, size, cancelled=None, progress=None):
	"""(RGBA background, share of the pixels filled from their neighbours) of the picon files of size; raises
	NoBackground when there are too few picons or the set is transparent (runs in a thread)."""
	if Image is None:
		raise NoBackground("Pillow is missing")
	images = []
	for path in files:
		if cancelled and cancelled():
			raise NoBackground("cancelled")
		try:
			image = Image.open(path).convert("RGBA")
		except Exception:
			continue
		if image.size == size:
			images.append(image)
	if len(images) < SAMPLE_MIN:
		raise NoBackground(f"{len(images)} picons of {size[0]}x{size[1]}, {SAMPLE_MIN} needed")
	width, height = size
	data = [x.tobytes() for x in images]
	quantized = [x.point(lambda v: v & QUANT).tobytes() for x in images]  # point() in C: once per picon
	count = len(images)
	pixels = bytearray(width * height * 4)
	known = bytearray(width * height)
	# 1. the pixels most of the picons agree on (outside the logos)
	_agree(data, quantized, range(count), lambda x, y: True, max(3, count // 2), pixels, known, width, height, cancelled,
		progress and (lambda y: progress(y, 2 * height)))
	# 2. the rest (the middle): only the picons whose logo is not there (a common logo colour, white text, never wins
	# the middle then); their logo box from where they differ from the background of step 1, its gaps filled
	provisional = Image.frombytes("RGBA", size, bytes(pixels))
	_fill(provisional, bytearray(known), width, height)
	boxes = _logoBoxes(images, provisional, size)
	_agree(data, quantized, range(count), lambda x, y: not known[y * width + x], None, pixels, known, width, height, cancelled,
		progress and (lambda y: progress(height + y, 2 * height)), boxes)
	background = Image.frombytes("RGBA", size, bytes(pixels))
	filled = _fill(background, known, width, height)
	alpha = background.getchannel("A")
	if sum(i * n for i, n in enumerate(alpha.histogram())) / (width * height) < TRANSPARENT_MEAN:
		raise NoBackground("the picons of the set are transparent")
	return background, filled / float(width * height)


def _agree(data, quantized, indexes, wanted, need, pixels, known, width, height, cancelled, progress, boxes=None):
	"""Set the pixels (wanted(x, y)) the picons agree on: at least need of them (None: half of those without their
	logo box over the pixel, at least 3) in the colour of the most."""
	for y in range(height):
		if cancelled and cancelled():
			raise NoBackground("cancelled")
		for x in range(width):
			if not wanted(x, y):
				continue
			use = [i for i in indexes if not _inside(boxes[i], x, y)] if boxes else list(indexes)
			needed = need if need is not None else max(3, (len(use) + 1) // 2)
			if len(use) < needed:
				continue
			offset = (y * width + x) * 4
			end = offset + 4
			keys = [quantized[i][offset:end] for i in use]
			key, agreed = Counter(keys).most_common(1)[0]
			if agreed < needed:
				continue
			members = [data[i][offset:end] for i, k in zip(use, keys) if k == key]
			pixels[offset:end] = bytes(sum(m[c] for m in members) // agreed for c in range(4))
			known[y * width + x] = 1
		if progress and y % 8 == 0:
			progress(y)


def _inside(box, x, y):
	return box is not None and box[0] <= x < box[2] and box[1] <= y < box[3]


LOGO_DIFF = 40  # summed channel difference to the background above which a pixel is a part of the logo
LOGO_MARGIN = 2  # pixels around the logo box (its soft edge)


def _logoBoxes(images, background, size):
	"""The box of the logo of every picon: where it differs from the background (a picon that differs nearly
	everywhere, a logo with a background of its own: the whole picon)."""
	width, height = size
	boxes = []
	for image in images:
		diff = ImageChops.difference(image, background)
		bands = diff.split()
		total = bands[0]
		for band in bands[1:]:
			total = ImageChops.add(total, band)
		box = total.point(lambda v: 255 if v > LOGO_DIFF else 0).getbbox()
		if box:
			box = (max(0, box[0] - LOGO_MARGIN), max(0, box[1] - LOGO_MARGIN), min(width, box[2] + LOGO_MARGIN), min(height, box[3] + LOGO_MARGIN))
		boxes.append(box)
	return boxes


def _fill(image, known, width, height):
	"""Fill the pixels no colour was agreed on with the mean of their known neighbours, from the edge of the gap
	inwards; returns how many were filled."""
	pixels = image.load()
	missing = [(x, y) for y in range(height) for x in range(width) if not known[y * width + x]]
	filled = len(missing)
	while missing:
		done = []
		rest = []
		for x, y in missing:
			around = [pixels[nx, ny] for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1))
				if 0 <= nx < width and 0 <= ny < height and known[ny * width + nx]]
			if around:
				done.append((x, y, tuple(sum(p[c] for p in around) // len(around) for c in range(4))))
			else:
				rest.append((x, y))
		if not done:  # no known pixel at all
			break
		for x, y, value in done:  # after the pass: a pass grows the known part by one pixel on every side
			pixels[x, y] = value
			known[y * width + x] = 1
		missing = rest
	return filled


def backgroundName(folder, size):
	"""The file name of the background of the picons of folder: set_<folder>_<width>x<height>.png (the characters a
	graphic name in the style tag may have)."""
	name = sub(r"[^A-Za-z0-9._-]+", "_", basename(realpath(folder).rstrip("/")) or "picons").strip("._-") or "picons"
	return f"set_{name[:40]}_{size[0]}x{size[1]}.png"
