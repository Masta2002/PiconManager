"""Picon from the TV picture (experimental): the station logo of the playing channel out of a series of video grabs.

The logo stands still while the picture behind it moves. Per pixel the grab C is (1 - a) * B + a * L: B the picture
behind the logo, a the opacity and L the colour of the logo. B is guessed from the surroundings of the pixel (the
blurred grab without the pixels taken for the logo so far); over the grabs a straight line of C over B gives the
slope 1 - a and the colour. Edges that are the same in every grab mark the logo, so the edges of a still scene
do not count. Only the top corners are searched: show overlays and score boards are mostly at the bottom.

Pillow only (no numpy on the receivers): the sums are images of mode "F" (ImageMath), the blur works on "L".
The video grabs come from the grab tool of the image (aio-grab: -v video only, -s to stdout)."""
from contextlib import suppress
from io import BytesIO
from os.path import isfile
from subprocess import DEVNULL, PIPE, TimeoutExpired, run
from time import monotonic, sleep

try:
	from PIL import Image, ImageChops, ImageFilter, ImageMath
except ImportError:
	Image = None

GRAB = "/usr/bin/grab"
GRAB_WIDTH = 1280  # a station logo of a HD channel has ~100-250 pixels in this width
GRAB_TIMEOUT = 20
FRAMES = 30
INTERVAL = 2.0  # seconds from one grab to the next: the picture has to change
CORNER_WIDTH, CORNER_HEIGHT = 0.30, 0.26  # the part of the picture searched in each top corner
BLUR = 12  # the radius the picture behind the logo is guessed from
MIN_VARIANCE = 80.0  # the picture behind a pixel has to change this much (8 bit squared) for its opacity to count
ALPHA_MIN = 0.12  # less opacity is no logo
ALPHA_BLOCK = 0.25  # pixels with more opacity are left out of the guess of the picture behind the logo
EDGE_MIN = 6.0  # the mean edge of all grabs (Sobel / 8 of 8 bit) that marks the logo
EDGE_NEAR = 11  # MaxFilter size: logo pixels lie this close to such an edge
GROUP = 13  # MaxFilter size: parts of one logo lie this close together
PART = 5  # MaxFilter size: the parts of a find offered one by one too (a show overlay beside the logo)
MAX_PARTS = 2
MIN_SIDE = 10  # a smaller find is no logo
MIN_AREA = 12  # pixels: a smaller spot of opacity is noise
MIN_SCORE = 100.0  # opacity sum: a smaller find is noise (a station logo has ~350 and more)
VISIBLE = 64  # opacity (of 255, after the most solid tenth became full) the cropped logo shows
SOBEL_X = (-1, 0, 1, -2, 0, 2, -1, 0, 1)
SOBEL_Y = (-1, -2, -1, 0, 0, 0, 1, 2, 1)


def available():
	"""True when the image has the grab tool and Pillow."""
	return Image is not None and isfile(GRAB)


def _math(function, **images):
	return ImageMath.lambda_eval(function, **images)


def corners(size):
	"""{corner: (left, top, right, bottom)} of the top corners of a picture of size."""
	width, height = size
	cw, ch = int(width * CORNER_WIDTH), int(height * CORNER_HEIGHT)
	return {"left": (0, 0, cw, ch), "right": (width - cw, 0, width, ch)}


def grabFrame():
	"""The video picture now (RGB image GRAB_WIDTH wide), None when there is none."""
	try:
		done = run([GRAB, "-v", "-q", "-r", str(GRAB_WIDTH), "-s"], stdout=PIPE, stderr=DEVNULL, timeout=GRAB_TIMEOUT, check=False)
	except (OSError, TimeoutExpired):
		return None
	if done.returncode or not done.stdout:
		return None
	try:
		image = Image.open(BytesIO(done.stdout))
		image.load()
		return image.convert("RGB")
	except Exception:
		return None


def grabCorners(progress=None, cancelled=None, frames=FRAMES, interval=INTERVAL, grab=grabFrame):
	"""{corner: [RGB crops]} of frames video grabs, interval seconds apart (runs in a thread; progress(done) after
	each grab, cancelled() stops: {} then). Grabs that fail are left out."""
	crops = {}
	for index in range(frames):
		start = monotonic()
		if cancelled and cancelled():
			return {}
		image = grab()
		if image is not None:
			for corner, box in corners(image.size).items():
				crops.setdefault(corner, []).append(image.crop(box))
		if progress:
			progress(index + 1)
		while index + 1 < frames and monotonic() - start < interval:
			if cancelled and cancelled():
				return {}
			sleep(0.1)
	return crops


def _components(mask, width, height):
	"""[[pixel index, ...], ...] of the 4-connected areas of the true pixels of mask (a list of width * height)."""
	seen = bytearray(len(mask))
	areas = []
	for start, on in enumerate(mask):
		if not on or seen[start]:
			continue
		seen[start] = 1
		stack = [start]
		area = []
		while stack:
			index = stack.pop()
			area.append(index)
			x = index % width
			for other, ok in ((index - 1, x > 0), (index + 1, x < width - 1), (index - width, index >= width), (index + width, index + width < len(mask))):
				if ok and mask[other] and not seen[other]:
					seen[other] = 1
					stack.append(other)
		areas.append(area)
	return areas


def _background(lum, weight, weightBlur):
	"""The guess of the picture behind each pixel ("F", 0-255): the blur of the grab without the pixels of weight 0."""
	part = ImageChops.multiply(lum, weight).filter(ImageFilter.GaussianBlur(BLUR)).convert("F")
	return _math(lambda a: a["part"] * 255.0 / (a["weight"] + 0.5), part=part, weight=weightBlur)


def findLogo(crops, corner="right"):
	"""[(score, RGBA logo)] of the station logo in the crops of one corner ("left" / "right"): the whole find, then
	its parts when it has several, [] when none is found. score: the opacity sum (a bigger and more solid find is surer)."""
	if len(crops) < 8:
		return []
	count = float(len(crops))
	size = crops[0].size
	width, height = size
	lums = [crop.convert("L") for crop in crops]

	# edges that stay: the mean of the signed Sobel values (a moving picture averages out)
	sumX = sumY = None
	for lum in lums:
		gx = lum.filter(ImageFilter.Kernel((3, 3), SOBEL_X, 8, 128)).convert("F")
		gy = lum.filter(ImageFilter.Kernel((3, 3), SOBEL_Y, 8, 128)).convert("F")
		sumX = gx if sumX is None else _math(lambda a: a["s"] + a["g"], s=sumX, g=gx)
		sumY = gy if sumY is None else _math(lambda a: a["s"] + a["g"], s=sumY, g=gy)
	edges = _math(lambda a: abs(a["x"] / a["n"] - 128.0) + abs(a["y"] / a["n"] - 128.0), x=sumX, y=sumY, n=count)
	near = _math(lambda a: a["e"] > EDGE_MIN, e=edges).convert("L").point(lambda v: 255 if v else 0).filter(ImageFilter.MaxFilter(EDGE_NEAR))

	weight = Image.new("L", size, 255)
	alpha = slope = meanB = reliable = None
	for _round in range(2):  # the second guess of the picture behind leaves out the logo of the first
		weightBlur = weight.filter(ImageFilter.GaussianBlur(BLUR)).convert("F")
		sums = None
		for lum in lums:
			c = lum.convert("F")
			b = _background(lum, weight, weightBlur)
			if sums is None:
				sums = [c, b, _math(lambda a: a["c"] * a["b"], c=c, b=b), _math(lambda a: a["b"] * a["b"], b=b)]
			else:
				sums[0] = _math(lambda a: a["s"] + a["c"], s=sums[0], c=c)
				sums[1] = _math(lambda a: a["s"] + a["b"], s=sums[1], b=b)
				sums[2] = _math(lambda a: a["s"] + a["c"] * a["b"], s=sums[2], c=c, b=b)
				sums[3] = _math(lambda a: a["s"] + a["b"] * a["b"], s=sums[3], b=b)
		meanC = _math(lambda a: a["s"] / a["n"], s=sums[0], n=count)
		meanB = _math(lambda a: a["s"] / a["n"], s=sums[1], n=count)
		variance = _math(lambda a: a["bb"] / a["n"] - a["mb"] * a["mb"], bb=sums[3], mb=meanB, n=count)
		slope = _math(lambda a: (a["cb"] / a["n"] - a["mc"] * a["mb"]) / (a["v"] + 1.0), cb=sums[2], mc=meanC, mb=meanB, v=variance, n=count)
		reliable = _math(lambda a: a["v"] > MIN_VARIANCE, v=variance)
		alpha = _math(lambda a: a["min"](a["max"](1.0 - a["s"], 0.0), 1.0) * a["r"], s=slope, r=reliable)
		weight = _math(lambda a: a["a"] < ALPHA_BLOCK, a=alpha).convert("L").point(lambda v: 255 if v else 0)

	alpha8 = _math(lambda a: a["a"] * 255.0, a=alpha).convert("L").filter(ImageFilter.MedianFilter(3))
	values = list(alpha8.getdata())
	nearValues = list(near.getdata())
	low = int(ALPHA_MIN * 255)
	# areas of opacity count only with a steady edge in them (else a sharp edge of the scene)
	keep = [0] * len(values)
	for area in _components([v > low for v in values], width, height):
		if len(area) >= MIN_AREA and any(nearValues[i] for i in area):
			for i in area:
				keep[i] = values[i]
	if not any(keep):
		return []
	seeds = [255 if keep[i] and nearValues[i] else 0 for i in range(len(keep))]
	best = None
	for area in _components(_grow(seeds, size, GROUP), width, height):
		score = sum(keep[i] for i in area) / 255.0
		if best is None or score > best[0]:
			best = (score, area)
	score, area = best
	found = []
	logo = _logoImage(area, keep, size, crops, alpha, meanB, count)
	if logo:
		found.append((round(score, 1), logo))
	# the logo and a show overlay beside it can join up: the parts one by one too, the one nearest to the outer
	# corner first (there is the station logo)
	inArea = bytearray(len(keep))
	for i in area:
		inArea[i] = 1
	parts = []
	for part in _components(_grow([x if inArea[i] else 0 for i, x in enumerate(seeds)], size, PART), width, height):
		partScore = sum(keep[i] for i in part) / 255.0
		if partScore >= MIN_SCORE:
			distance = min((i % width if corner == "left" else width - 1 - i % width) + i // width for i in part if keep[i])
			parts.append((distance, partScore, part))
	if len(parts) > 1:
		for _distance, partScore, part in sorted(parts)[:MAX_PARTS]:
			logo = _logoImage(part, keep, size, crops, alpha, meanB, count)
			if logo:
				found.append((round(partScore, 1), logo))
	return found


def _grow(seeds, size, filterSize):
	"""The seed pixels (a list of 0 / 255) grown by MaxFilter(filterSize): parts this close together join."""
	image = Image.new("L", size)
	image.putdata(seeds)
	return list(image.filter(ImageFilter.MaxFilter(filterSize)).getdata())


def _logoImage(area, keep, size, crops, alpha, meanB, count):
	"""The RGBA logo of the pixels area (indexes of the grown seeds; keep: their opacity 0-255), None when too small."""
	width, height = size
	low = int(ALPHA_MIN * 255)
	inside = [i for i in area if keep[i]]
	if not inside:
		return None
	xs = [i % width for i in inside]
	ys = [i // width for i in inside]
	left, top = max(0, min(xs) - 3), max(0, min(ys) - 3)
	right, bottom = min(width, max(xs) + 4), min(height, max(ys) + 4)
	if right - left < MIN_SIDE or bottom - top < MIN_SIDE:
		return None
	box = (left, top, right, bottom)

	# a station logo is shown see-through: the opacity of the most solid tenth of the logo becomes full
	inArea = bytearray(len(keep))
	for i in area:
		inArea[i] = 1
	logoAlpha = Image.new("L", size)
	logoAlpha.putdata([keep[i] if inArea[i] else 0 for i in range(len(keep))])
	logoAlpha = logoAlpha.crop(box)
	solid = sorted(v for v in logoAlpha.getdata() if v > low)
	top90 = solid[int(len(solid) * 0.9)] if solid else 255
	logoAlpha = logoAlpha.point(lambda v: min(255, v * 255 // max(top90, 13)))

	# the colour: (mean grab - slope * mean picture behind) / opacity, per colour channel
	bands = []
	alphaBox = alpha.crop(box)
	slopeBox = _math(lambda a: 1.0 - a["a"], a=alphaBox)
	meanBBox = meanB.crop(box)
	for band in range(3):
		total = None
		for crop in crops:
			channel = crop.getchannel(band).crop(box).convert("F")
			total = channel if total is None else _math(lambda a: a["s"] + a["c"], s=total, c=channel)
		colour = _math(lambda a: a["min"](a["max"]((a["t"] / a["n"] - a["s"] * a["b"]) / a["max"](a["a"], 0.05), 0.0), 255.0),
			t=total, n=count, s=slopeBox, b=meanBBox, a=alphaBox)
		bands.append(colour.convert("L"))
	logo = Image.merge("RGBA", bands + [logoAlpha])
	# a faint haze around the logo is no part of it: cropped to where it is clearly visible
	visible = logoAlpha.point(lambda v: 255 if v > VISIBLE else 0).getbbox()
	if not visible:
		return None
	left, top, right, bottom = visible
	logo = logo.crop((max(0, left - 2), max(0, top - 2), min(logo.size[0], right + 2), min(logo.size[1], bottom + 2)))
	return logo if min(logo.size) >= MIN_SIDE else None


def findLogos(crops):
	"""[(score, corner, RGBA logo)] of {corner: [crops]} (grabCorners()): the corner with the surest find first, in
	each corner the whole find, then its parts (nearest to the outer corner first)."""
	corners = []
	for corner, images in crops.items():
		with suppress(Exception):
			found = [x for x in findLogo(images, corner) if x[0] >= MIN_SCORE]
			if found:
				corners.append((found[0][0], corner, found))
	return [(score, corner, logo) for _best, corner, found in sorted(corners, key=lambda x: -x[0]) for score, logo in found]
