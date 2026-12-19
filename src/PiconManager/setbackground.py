"""The background of a picon set, taken from its picons: the picons of a set share one background, only the logo
differs. Per pixel the colour most of the picons agree on is the background there (the logos differ from picon to
picon); in the middle, where nearly every logo is, the colour the most of many more picons have (the logos there
differ from each other too); a pixel still without one is filled from its neighbours. The result is a graphic of
your own for the picon style, so new picons get the look of the set (needs Pillow)."""
from collections import Counter
from heapq import heappop, heappush
from os import listdir
from os.path import basename, join, realpath
from re import sub

try:
	from PIL import Image, ImageChops
except ImportError:
	Image = None

from . import _
from .overviewtools import pngHeader

SAMPLE_MAX = 48  # picons for the edges (spread over the set): enough for the logos to differ, fast on a receiver
SAMPLE_MIDDLE = 240  # picons for the middle (at most 255: counted in 8 bit images)
CANDIDATES = 16  # picons whose colours in the middle are the candidates there (one of them nearly always without logo)
MIDDLE_AGREE = 0.03  # share of the picons (at least 4) with the colour of a pixel in the middle for it to be the background
MIDDLE_STEP = 48  # most summed channel difference of a pixel in the middle to a known neighbour (the background is continuous)
SAMPLE_MIN = 8  # fewer picons of one size: no background can be told apart from the logos
QUANT = 0xF0  # colours compared in 16 steps per channel (the colours of an 8 bit set differ a little per picon)
TRANSPARENT_MEAN = 40  # mean alpha below this: a transparent set (the logos have no background to take)
MAX_PIXELS = 800 * 480  # larger picons: too slow and too much memory on a receiver
GROUP_MAX = 600  # picons (spread over the set) sorted into groups by the colours along their edges
GROUP_GRID = (16, 10)  # the picon scaled to these cells (mean colours): the cells along the edge are its signature
GROUP_DIFF = 80  # most summed channel difference of the edge cells (at the GROUP_RANK share) within one group (3D sets tint the frame a little after the logo)
GROUP_RANK = 0.1  # share of the edge cells compared: a logo up to the edge changes the others (most logos leave the corners)
GROUP_LIMIT = 40  # more groups: the rest of the picons in none (a set with a background per channel)
GROUP_SHARE = 0.03  # share of the picons a second group needs to be offered (logos up to the edge make small ones)
GROUP_COVER = 0.5  # share of the picons the offered groups need together (less: a background per channel)


class NoBackground(Exception):
	pass


def edgeSignature(image):
	"""The mean colours (alpha premultiplied: transparent is one colour) of the cells along the edge of the image."""
	cols, rows = GROUP_GRID
	small = image.resize(GROUP_GRID, getattr(Image, "Resampling", Image).BOX).tobytes()
	cells = [(x, 0) for x in range(cols)] + [(x, rows - 1) for x in range(cols)] + [(0, y) for y in range(1, rows - 1)] + [(cols - 1, y) for y in range(1, rows - 1)]
	signature = []
	for x, y in cells:
		r, g, b, a = small[(y * cols + x) * 4:(y * cols + x) * 4 + 4]
		signature.append((r * a // 255, g * a // 255, b * a // 255, a))
	return signature


def edgeDistance(first, second):
	"""How much two edge signatures differ: the difference of the cell at the GROUP_RANK share (the cells a logo
	reaches differ more and are left out)."""
	diffs = sorted(sum(abs(a[c] - b[c]) for c in range(4)) for a, b in zip(first, second))
	return diffs[int(len(diffs) * GROUP_RANK)]


def groupPicons(files, size, cancelled=None, progress=None):
	"""The picon files of size in groups by the colours along their edges: [(files, mean edge colour RGBA)], the
	largest first; the groups with too few picons (SAMPLE_MIN, GROUP_SHARE) are left out (runs in a thread)."""
	if Image is None:
		raise NoBackground(_("Pillow is missing"))
	if size[0] * size[1] > MAX_PIXELS:
		raise NoBackground(_("the picons are too large (%s)") % f"{size[0]}x{size[1]}")
	groups = []  # [signature of the first picon, files, summed colours]
	loaded = 0
	for n, path in enumerate(files):
		if cancelled and cancelled():
			raise NoBackground(_("cancelled"))
		image = _load(path, size)
		if image is None:
			continue
		loaded += 1
		signature = edgeSignature(image)
		best = None
		for group in groups:
			distance = edgeDistance(signature, group[0])
			if distance <= GROUP_DIFF and (best is None or distance < best[0]):
				best = (distance, group)
		if best:
			group = best[1]
		elif len(groups) < GROUP_LIMIT:
			group = [signature, [], [0, 0, 0, 0]]
			groups.append(group)
		else:
			continue
		group[1].append(path)
		ranked = sorted(signature, key=sum)
		middle = ranked[len(ranked) // 2]  # the median cell: not a logo up to the edge
		for c in range(4):
			group[2][c] += middle[c]
		if progress and n % 8 == 0:
			progress(n, len(files))
	if loaded < SAMPLE_MIN:
		raise NoBackground(_("only %(count)d picons of the size %(size)s, %(need)d are needed") % {"count": loaded, "size": f"{size[0]}x{size[1]}", "need": SAMPLE_MIN})
	need = max(SAMPLE_MIN, int(loaded * GROUP_SHARE + 0.5))
	result = [(members, tuple(x // len(members) for x in total)) for _signature, members, total in groups if len(members) >= need]
	if sum(len(x[0]) for x in result) < loaded * GROUP_COVER:
		raise NoBackground(_("the picons of the set have no common background"))
	return sorted(result, key=lambda x: -len(x[0]))


def spreadFiles(files, most=SAMPLE_MIDDLE):
	"""At most most of the files, spread over them."""
	return _spread(files, most)


def samplePicons(folder, most=SAMPLE_MIDDLE):
	"""(size, files, picons of that size) of the picons of the folder: the size most of them have, at most most
	files spread over them (symlinks to the same picon once)."""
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
		size = pngHeader(path)
		if size and size[0] > 0 and size[1] > 0:
			bySize.setdefault(size, []).append(path)
	if not bySize:
		return None, [], 0
	size, files = max(bySize.items(), key=lambda x: len(x[1]))
	return size, _spread(files, most), len(files)


def _spread(files, most):
	step = max(1, len(files) / most)
	return [files[int(i * step)] for i in range(min(most, len(files)))]


def extractBackground(files, size, cancelled=None, progress=None):
	"""(RGBA background, share of the pixels filled from their neighbours) of the picon files of size (the first
	SAMPLE_MAX spread over them for the edges, all for the middle); raises NoBackground when there are too few picons
	or the set is transparent (runs in a thread)."""
	if Image is None:
		raise NoBackground(_("Pillow is missing"))
	width, height = size
	if width * height > MAX_PIXELS:
		raise NoBackground(_("the picons are too large (%s)") % f"{width}x{height}")
	edgeFiles = _spread(files, SAMPLE_MAX)
	images = [x for x in (_load(x, size) for x in edgeFiles) if x]
	if len(images) < SAMPLE_MIN:
		raise NoBackground(_("only %(count)d picons of the size %(size)s, %(need)d are needed") % {"count": len(images), "size": f"{width}x{height}", "need": SAMPLE_MIN})
	if _transparentSet(images):  # before the work
		raise NoBackground(_("the picons of the set are transparent"))
	data = [x.tobytes() for x in images]
	keys = [x.point(lambda v: v & QUANT) for x in images]  # point() in C: once per picon
	quantized = [x.tobytes() for x in keys]
	count = len(images)
	pixels = bytearray(width * height * 4)
	known = bytearray(width * height)
	# 1. the edges: the pixels most of the picons agree on (outside the logos)
	_agree(data, quantized, _same(keys), count, max(3, count // 2), pixels, known, width, height, cancelled,
		progress and (lambda y: progress(y, 2 * height)))
	del data, quantized, images, keys
	# 2. the middle: the colour the most of many picons have (a common logo colour, white text, is at another place in
	# every logo; the background is the same in all picons without a logo there)
	_middle(files, size, pixels, known, cancelled, progress and (lambda n, total: progress(height + n * height // total, 2 * height)))
	background = Image.frombytes("RGBA", size, bytes(pixels))
	filled = _fill(background, known, width, height)
	if _meanAlpha(background) < TRANSPARENT_MEAN:
		raise NoBackground(_("the picons of the set are transparent"))
	return background, filled / (width * height)


def _transparentSet(images):
	"""True when the pixels a quarter of the picons are transparent at (transparent is the same in every picon, the
	logos over it differ: it would be the colour most picons agree on there) leave a background of less than
	TRANSPARENT_MEAN: a set without a background (in C)."""
	count = None
	for image in images:
		clear = image.getchannel("A").point(lambda v: 1 if v < 128 else 0)
		count = clear if count is None else ImageChops.add(count, clear)
	quarter = max(2, len(images) // 4)
	opaque = count.point(lambda v: 0 if v >= quarter else 1).histogram()[1]
	return opaque * 255 / (images[0].size[0] * images[0].size[1]) < TRANSPARENT_MEAN


def _meanAlpha(image):
	return sum(i * n for i, n in enumerate(image.getchannel("A").histogram())) / (image.size[0] * image.size[1])


def _same(keys):
	"""Bytes per pixel, not 0 where all the images have the same colour (in C: most pixels outside the logos)."""
	low = high = keys[0]
	for key in keys[1:]:
		low, high = ImageChops.darker(low, key), ImageChops.lighter(high, key)
	bands = ImageChops.difference(low, high).split()
	differ = bands[0]
	for band in bands[1:]:
		differ = ImageChops.lighter(differ, band)
	return differ.point(lambda v: 0 if v else 1).tobytes()


def _load(path, size):
	try:
		image = Image.open(path).convert("RGBA")
	except Exception:
		return None
	return image if image.size == size else None


def _agree(data, quantized, same, count, need, pixels, known, width, height, cancelled, progress):
	"""Set the pixels at least need of the picons agree on (in the colour of the most; same: where all do)."""
	# where all agree (most of the picon): the mean of all, a channel at a time (zip and sum loop in C, the same
	# integer mean as pixel by pixel), set through a mask; only the other pixels are counted one by one below
	size = (width, height)
	mean = bytearray(width * height * 4)
	for c in range(4):
		mean[c::4] = bytes(sum(values) // count for values in zip(*(d[c::4] for d in data)))
	mask = Image.frombytes("L", size, bytes(255 if x else 0 for x in same))
	pixels[:] = Image.composite(Image.frombytes("RGBA", size, bytes(mean)), Image.frombytes("RGBA", size, bytes(pixels)), mask).tobytes()
	known[:] = bytes(1 if x else 0 for x in same)
	del mean, mask
	for y in range(height):
		if cancelled and cancelled():
			raise NoBackground(_("cancelled"))
		row = y * width
		for x in [i for i, x in enumerate(same[row:row + width]) if not x]:
			offset = (row + x) * 4
			end = offset + 4
			keys = [quantized[i][offset:end] for i in range(count)]
			key, agreed = Counter(keys).most_common(1)[0]
			if agreed < need:
				continue
			members = [data[i][offset:end] for i, k in enumerate(keys) if k == key]
			pixels[offset:end] = bytes(sum(m[c] for m in members) // agreed for c in range(4))
			known[y * width + x] = 1
		if progress and y % 8 == 0:
			progress(y)


def _middle(files, size, pixels, known, cancelled, progress):
	"""Set the unknown pixels to a colour (of the CANDIDATES first picons) at least MIDDLE_AGREE of the picons have
	there: counted per candidate in 8 bit images, every picon read once (Pillow, in C)."""
	width, height = size
	unknown = Image.frombytes("L", size, bytes(0 if x else 255 for x in known))
	box = unknown.getbbox()
	if not box:
		return
	files = files[:SAMPLE_MIDDLE]
	candidates = []
	counts = []
	for n, path in enumerate(files):
		if cancelled and cancelled():
			raise NoBackground(_("cancelled"))
		image = _load(path, size)
		if image is None:
			continue
		image = image.crop(box)
		key = image.point(lambda v: v & QUANT)
		if len(candidates) < CANDIDATES:
			candidates.append((image, key))
			counts.append(Image.new("L", key.size, 0))
		for i, (_image, candidate) in enumerate(candidates):
			bands = ImageChops.difference(key, candidate).split()
			total = bands[0]
			for band in bands[1:]:
				total = ImageChops.add(total, band)
			counts[i] = ImageChops.add(counts[i], total.point(lambda v: 0 if v else 1))
		if progress and n % 8 == 0:
			progress(n, len(files))
	if not candidates:
		return
	need = max(4, int(len(files) * MIDDLE_AGREE + 0.5))
	counts = [x.tobytes() for x in counts]
	values = [x[0].tobytes() for x in candidates]
	keys = [x[1].tobytes() for x in candidates]
	cropWidth, cropHeight = box[2] - box[0], box[3] - box[1]
	options = {}  # unknown pixel: the colours at least need picons have there, the most first
	for i in range(cropWidth * cropHeight):
		x, y = box[0] + i % cropWidth, box[1] + i // cropWidth
		if known[y * width + x]:
			continue
		groups = {}  # candidates of the same colour (16 steps): its exact colour the one most of them have
		for k, count in enumerate(counts):
			if count[i] >= need:
				groups.setdefault(keys[k][i * 4:i * 4 + 4], [count[i], []])[1].append(values[k][i * 4:i * 4 + 4])
		if groups:
			options[(x, y)] = sorted(((n, Counter(exact).most_common(1)[0][0]) for n, exact in groups.values()), reverse=True)
	# from the edges inwards: the colour the most picons have that fits a known neighbour (the background is continuous:
	# white text of the logos on a dark background is not), the pixel with the most picons for its colour first (the
	# background grows before a rarer logo colour next to a light part of it can; a pixel no colour fits is filled
	# from its neighbours later)
	heap = []

	def offer(xy):
		around = [pixels[(ny * width + nx) * 4:(ny * width + nx) * 4 + 4] for nx, ny in _around(xy, known, width, height)]
		for count, colour in options[xy]:
			if any(sum(abs(colour[c] - a[c]) for c in range(4)) <= MIDDLE_STEP for a in around):
				heappush(heap, (-count, xy, colour))
				return

	for xy in options:
		offer(xy)
	while heap:
		_count, xy, colour = heappop(heap)
		if xy not in options:  # set already (offered again when a neighbour became known)
			continue
		x, y = xy
		pixels[(y * width + x) * 4:(y * width + x) * 4 + 4] = colour
		known[y * width + x] = 1
		del options[xy]
		for n in _neighbours(xy, width, height):
			if n in options:
				offer(n)


def _neighbours(xy, width, height):
	x, y = xy
	return [(nx, ny) for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)) if 0 <= nx < width and 0 <= ny < height]


def _around(xy, known, width, height):
	return [(nx, ny) for nx, ny in _neighbours(xy, width, height) if known[ny * width + nx]]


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


def backgroundName(folder, size, group=0):
	"""The file name of the background of the picons of folder: set_<folder>_<width>x<height>.png (the characters a
	graphic name in the style tag may have); group: the number of the chosen group of a set with several (_1, _2...)."""
	name = sub(r"[^A-Za-z0-9._-]+", "_", basename(realpath(folder).rstrip("/")) or "picons").strip("._-") or "picons"
	return f"set_{name[:40]}_{size[0]}x{size[1]}{f'_{group}' if group else ''}.png"
