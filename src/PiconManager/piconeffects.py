"""The generated parts of the picon style (Pillow, no graphics to load): the finish of a colour (satin, metallic,
chrome, gradients, pearl, holographic, chameleon), textures and patterns, the shape of the picon with its mask, the
frame, the vignette and the effects of the logo (shadow, glow, relief, contrast).

Every effect is one function used for every place it appears (the finish of the background and of the frame are
the same function): a change of the look is made once. All sizes are relative to the picon height, randomness is
seeded (the same style gives the same picons on every download). Everything works on whole images with Pillow
operations: Python loops only draw shapes, never go over the pixels (the receivers are slow)."""
from colorsys import hsv_to_rgb, rgb_to_hsv
from math import cos, pi, radians, sin
from random import Random

try:
	from PIL import Image, ImageChops, ImageDraw, ImageFilter
	LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
	BILINEAR = getattr(Image, "Resampling", Image).BILINEAR
	BICUBIC = getattr(Image, "Resampling", Image).BICUBIC
except ImportError:
	Image = None

# keys in the style tag of the picon folders: never rename one
FINISHES = ("satin", "gloss", "metallic", "chrome", "linear", "radial", "pearl", "holo", "chameleon")
FINISHES_COLOR2 = ("linear", "radial", "chameleon")  # finishes with a second colour
TEXTURES = ("brushed", "linen", "leather", "hammered", "mosaic", "honeycomb", "dots", "stripes", "checker", "glitter", "rust", "patina")
SHAPES = ("rounded", "chamfer", "notch", "pillow", "barrel", "squircle", "tab", "hexagon", "slant")
SHAPES_ROUND = ("pillow", "barrel")  # shapes with pointed corners that can be rounded

SS = 4  # supersampling of the drawn masks (smooth edges)


def rgb(value):
	"""(r, g, b) of "RRGGBB"."""
	return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
	return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def _lut(stops):
	"""256 values of a profile given as (position 0..1, value 0..255) stops, linear between them."""
	values = []
	for i in range(256):
		t = i / 255
		for (p0, v0), (p1, v1) in zip(stops, stops[1:]):
			if p0 <= t <= p1:
				values.append(round(v0 + (v1 - v0) * ((t - p0) / (p1 - p0) if p1 > p0 else 0)))
				break
		else:
			values.append(stops[-1][1] if t > stops[-1][0] else stops[0][1])
	return values


def gradientY(width, height, stops):
	"""L image with the profile of the stops from the top (0) to the bottom (1)."""
	strip = Image.frombytes("L", (1, 256), bytes(_lut(stops)))
	return strip.resize((width, height), BILINEAR)


def _rotated(image, angle, width, height):
	"""The middle of an image rotated by angle, of the size width x height (the image must be larger)."""
	turned = image.rotate(angle, BICUBIC)
	x, y = (turned.size[0] - width) // 2, (turned.size[1] - height) // 2
	return turned.crop((x, y, x + width, y + height))


def gradientAngle(width, height, stops, angle):
	"""gradientY() turned by angle degrees (counter-clockwise): diagonal light."""
	size = int((width ** 2 + height ** 2) ** 0.5) + 2
	return _rotated(gradientY(size, size, stops), angle, width, height)


def _disc():
	"""256 x 256 L image: 0 in the middle, 255 at a distance of 128 and outside it (radial_gradient() reaches 255
	only in the corners: 181 at a distance of 128)."""
	return Image.radial_gradient("L").point(lambda v: min(255, v * 255 // 181))


def radial(width, height, cx, cy, rx, ry, stops):
	"""L image of a radial profile around (cx, cy) (relative 0..1), radii rx, ry relative to width and height:
	the stops go from the middle (0) to the radius (1) and stay at their last value outside it."""
	big = _disc().point(_lut(stops)).resize((max(2, int(width * rx * 2)), max(2, int(height * ry * 2))), BILINEAR)
	canvas = Image.new("L", (width, height), stops[-1][1])
	canvas.paste(big, (int(width * cx - big.size[0] / 2), int(height * cy - big.size[1] / 2)))
	return canvas


def shade(base, lmap):
	"""base (RGB) lit by an L map: 128 keeps the colour, darker values darken it to black, lighter ones lighten it
	to white (also visible on black). The one function behind finishes, textures and the frame bevel."""
	low = lmap.point(lambda v: min(255, v * 2))
	high = lmap.point(lambda v: max(0, (v - 128) * 255 // 127))  # 128: 0 (v * 2 - 255 lightened it by 1), 255: 255
	rgbImage = base.convert("RGB")
	result = ImageChops.screen(ImageChops.multiply(rgbImage, Image.merge("RGB", (low,) * 3)), Image.merge("RGB", (high,) * 3))
	if base.mode == "RGBA":
		result.putalpha(base.getchannel("A"))
	return result


def flat(color, width, height):
	return Image.new("RGB", (width, height), color)


def _noise(rng, width, height):
	return Image.frombytes("L", (width, height), rng.randbytes(width * height))


def _rainbow(saturation=0.55, value=1.0):
	"""1 x 256 RGB strip of the hues."""
	data = bytearray()
	for i in range(256):
		r, g, b = hsv_to_rgb(i / 256, saturation, value)
		data += bytes((int(r * 255), int(g * 255), int(b * 255)))
	return Image.frombytes("RGB", (256, 1), bytes(data))


def _shifted(color, hue):
	"""The colour with its hue turned (0..1): the second colour of a chameleon without one."""
	h, s, v = rgb_to_hsv(*(x / 255 for x in color))
	r, g, b = hsv_to_rgb((h + hue) % 1, max(s, 0.45), max(v, 0.45))
	return (int(r * 255), int(g * 255), int(b * 255))


def finish(kind, color, color2, width, height):
	"""RGB image of a colour with its finish; color2: (r, g, b) of the second colour of the linear and radial
	gradient and the chameleon, None: a lighter and a darker shade of the colour (linear), a lighter middle
	(radial), another hue (chameleon)."""
	if kind == "satin":
		light = ImageChops.add(gradientY(width, height, [(0, 150), (1, 112)]),
			radial(width, height, 0.5, 0.15, 1.13, 1.27, [(0, 28), (1, 0)]))
		return shade(flat(color, width, height), light)
	if kind == "gloss":
		image = shade(flat(color, width, height), gradientY(width, height, [(0, 160), (0.5, 128), (1, 96)]))
		arc = Image.new("L", (width * SS, height * SS), 0)
		ImageDraw.Draw(arc).ellipse((-width * SS * 0.25, -height * SS * 1.1, width * SS * 1.25, height * SS * 0.48), fill=255)
		arc = arc.resize((width, height), LANCZOS)
		alpha = ImageChops.multiply(arc, gradientY(width, height, [(0, 120), (0.48, 30), (1, 30)]))
		return Image.composite(Image.new("RGB", (width, height), (255, 255, 255)), image, alpha)
	if kind == "metallic":
		light = gradientAngle(width, height, [(0, 150), (0.18, 222), (0.34, 146), (0.52, 92), (0.7, 170), (0.84, 124), (1, 88)], -12)
		return shade(flat(color, width, height), light)
	if kind == "chrome":
		light = gradientY(width, height, [(0, 238), (0.28, 196), (0.47, 150), (0.5, 58), (0.6, 92), (0.84, 172), (1, 214)])
		return shade(flat(color, width, height), light)
	if kind == "linear":
		top = color2 or mix(color, (255, 255, 255), 0.35)
		bottom = color if color2 else mix(color, (0, 0, 0), 0.35)
		return Image.composite(flat(bottom, width, height), flat(top, width, height), gradientY(width, height, [(0, 0), (1, 255)]))
	if kind == "radial":
		middle = color2 or mix(color, (255, 255, 255), 0.4)
		return Image.composite(flat(color, width, height), flat(middle, width, height), radial(width, height, 0.5, 0.5, 1.06, 1.56, [(0, 0), (1, 255)]))
	if kind == "pearl":
		rng = Random("pearl")
		pastels = [(255, 214, 230), (210, 245, 230), (222, 214, 255), (255, 232, 210), (214, 236, 255)]
		cells = Image.frombytes("RGB", (6, 4), b"".join(bytes(rng.choice(pastels)) for _i in range(24)))
		cloud = cells.resize((width, height), BICUBIC).filter(ImageFilter.GaussianBlur(height * 0.12))
		base = Image.blend(flat(mix(color, (255, 255, 255), 0.55), width, height), cloud, 0.45)
		return shade(base, gradientAngle(width, height, [(0, 150), (0.35, 128), (0.6, 150), (1, 112)], -20))
	if kind == "holo":
		# twice the size, larger where the turned picture would not cover the corners (220x88, 400x160)
		turn = radians(28)
		bands = _rainbow().resize((max(width * 2, int(width * cos(turn) + height * sin(turn)) + 2),
			max(height * 2, int(width * sin(turn) + height * cos(turn)) + 2)), BILINEAR)
		hues = _rotated(bands, 28, width, height)
		base = Image.blend(hues, flat(color, width, height), 0.25)
		return shade(base, gradientAngle(width, height, [(0, 120), (0.3, 170), (0.45, 120), (0.7, 150), (1, 100)], 30))
	if kind == "chameleon":
		other = color2 or _shifted(color, 0.33)
		blend = Image.composite(flat(other, width, height), flat(color, width, height), gradientAngle(width, height, [(0, 0), (1, 255)], 35))
		return shade(blend, gradientAngle(width, height, [(0, 110), (0.42, 128), (0.5, 196), (0.58, 128), (1, 100)], 35))
	return flat(color, width, height)


def _unit(height):
	return max(1.0, height / 132.0)  # 1 for 220x132, 2.27 for 500x300


def texture(kind, width, height):
	"""(L map for shade(), RGBA layer over the background or None) of a texture or pattern."""
	rng = Random(kind)
	u = _unit(height)
	if kind == "brushed":
		coarse = _noise(rng, max(4, width // int(20 * u)), height).resize((width, height), BILINEAR)
		fine = _noise(rng, max(8, width // int(5 * u)), height).resize((width, height), BILINEAR)
		lines = Image.blend(coarse, fine, 0.5)
		return lines.point(lambda v: 128 + (v - 128) * 26 // 128), None
	if kind == "linen":
		rows = _noise(rng, max(4, width // int(30 * u)), max(4, int(height / u))).resize((width, height), BILINEAR)
		cols = _noise(rng, max(4, int(width / u)), max(4, height // int(30 * u))).resize((width, height), BILINEAR)
		weave = Image.blend(rows, cols, 0.5)
		return weave.point(lambda v: 128 + (v - 128) * 40 // 128), None
	if kind == "leather":
		size = (max(8, int(width / (2.2 * u))), max(5, int(height / (2.2 * u))))
		grain = _noise(rng, *size).resize((width, height), BICUBIC).filter(ImageFilter.GaussianBlur(0.9 * u))
		relief = grain.filter(ImageFilter.EMBOSS)
		return relief.point(lambda v: 128 + (v - 128) * 3 // 4), None
	if kind == "hammered":
		# dimples on a larger map: offset() wraps around, its seam lies in the margin that is cut off
		step = max(1, int(u))
		margin = step + int(5 * u) + 1
		fullWidth, fullHeight = width + 2 * margin, height + 2 * margin
		heightMap = Image.new("L", (fullWidth, fullHeight), 0)
		dimple = _disc().point(lambda v: int(255 * cos(v / 255 * pi / 2) ** 1.5))
		radius = 11 * u
		count = int(fullWidth * fullHeight / (radius * radius * 1.6))
		for _i in range(count):
			r = int(radius * (0.7 + 0.6 * rng.random()))
			piece = dimple.resize((2 * r, 2 * r), BILINEAR)
			x, y = int(rng.random() * fullWidth) - r, int(rng.random() * fullHeight) - r
			heightMap.paste(ImageChops.lighter(heightMap.crop((x, y, x + 2 * r, y + 2 * r)), piece), (x, y))
		heightMap = heightMap.filter(ImageFilter.GaussianBlur(1.5 * u))
		lit = ImageChops.subtract(ImageChops.offset(heightMap, step, step), ImageChops.offset(heightMap, -step, -step), 1, 128)
		lit = lit.crop((margin, margin, margin + width, margin + height))
		return lit.point(lambda v: max(88, min(170, 128 + (v - 128) * 3 // 4))), None
	if kind == "mosaic":
		size = max(5, int(14 * u))
		grout = max(1, int(u))
		image = Image.new("L", (width, height), 92)
		draw = ImageDraw.Draw(image)
		for y in range(0, height, size):
			for x in range(0, width, size):
				draw.rectangle((x + grout, y + grout, x + size - 1, y + size - 1), fill=128 + rng.randint(-22, 22))
		return image, None
	if kind == "honeycomb":
		r = max(4, 10 * u)
		big = Image.new("L", (width * SS, height * SS), 128)
		draw = ImageDraw.Draw(big)
		dx, dy = r * 3 ** 0.5, r * 1.5
		y, row = -r, 0
		while y < height + r:
			x = -r + (dx / 2 if row % 2 else 0)
			while x < width + r:
				points = [((x + r * cos(pi / 3 * k + pi / 6)) * SS, (y + r * sin(pi / 3 * k + pi / 6)) * SS) for k in range(6)]
				draw.polygon(points, fill=128 + rng.randint(-10, 10), outline=84)
				draw.line(points[3:6], fill=168, width=max(1, int(u * SS * 0.6)))
				draw.line(points[0:3], fill=84, width=max(1, int(u * SS * 0.6)))
				x += dx
			y += dy
			row += 1
		return big.resize((width, height), LANCZOS), None
	if kind == "dots":
		step = max(5, 9 * u)
		radius = max(1.2, 2.2 * u)
		big = Image.new("L", (width * SS, height * SS), 128)
		draw = ImageDraw.Draw(big)
		y, row = step / 2, 0
		while y < height + step:
			x = step / 2 + (step / 2 if row % 2 else 0)
			while x < width + step:
				draw.ellipse(((x - radius) * SS, (y - radius) * SS, (x + radius) * SS, (y + radius) * SS), fill=176)
				x += step
			y += step
			row += 1
		return big.resize((width, height), LANCZOS), None
	if kind == "stripes":
		size = int((width ** 2 + height ** 2) ** 0.5) + 2
		band = max(3, int(6 * u))
		stripes = Image.new("L", (size, size), 112)
		draw = ImageDraw.Draw(stripes)
		for x in range(0, size, band * 2):
			draw.rectangle((x, 0, x + band - 1, size), fill=146)
		return _rotated(stripes.filter(ImageFilter.GaussianBlur(0.6)), 45, width, height), None
	if kind == "checker":
		size = max(4, int(12 * u))
		image = Image.new("L", (width, height), 114)
		draw = ImageDraw.Draw(image)
		for y in range(0, height, size):
			for x in range(0, width, size):
				if (x // size + y // size) % 2:
					draw.rectangle((x, y, x + size - 1, y + size - 1), fill=142)
		return image, None
	if kind == "glitter":
		image = Image.new("L", (width, height), 120)
		draw = ImageDraw.Draw(image)
		for _i in range(int(width * height / (26 * u))):
			draw.point((rng.randrange(width), rng.randrange(height)), fill=rng.randint(150, 255))
		arm = max(2, int(2.5 * u))
		for _i in range(int(width * height / (900 * u * u))):
			x, y = rng.randrange(width), rng.randrange(height)
			draw.line((x - arm, y, x + arm, y), fill=250)
			draw.line((x, y - arm, x, y + arm), fill=250)
		return image.filter(ImageFilter.GaussianBlur(0.35)), None
	if kind in ("rust", "patina"):
		cloud = None
		for cells, weight in ((5, 1.0), (12, 0.35), (30, 0.2)):
			octave = _noise(rng, max(2, int(cells * width / height)), cells).resize((width, height), BICUBIC)
			cloud = octave if cloud is None else Image.blend(cloud, octave, weight)
		amount = cloud.point(lambda v: max(0, min(255, (v - 112) * 4)))  # patches, soft edges
		grain = _noise(rng, width, height).filter(ImageFilter.GaussianBlur(0.6 * u))
		if kind == "rust":
			dark, light = (88, 38, 18), (176, 84, 30)
		else:
			dark, light = (40, 112, 96), (132, 196, 172)
		layer = Image.composite(flat(light, width, height), flat(dark, width, height), grain.point(lambda v: max(0, min(255, (v - 96) * 3))))
		layer = layer.convert("RGBA")
		layer.putalpha(amount.point(lambda v: v * 225 // 255))
		return grain.point(lambda v: 128 + (v - 128) // 6), layer
	return Image.new("L", (width, height), 128), None


def background(finishKind, textureKind, color, color2, opacity, width, height):
	"""The RGBA background of a colour: finish, texture, opacity (0..255)."""
	image = finish(finishKind, color, color2, width, height)
	if textureKind:
		lmap, layer = texture(textureKind, width, height)
		image = shade(image, lmap)
		if layer is not None:
			image = Image.alpha_composite(image.convert("RGBA"), layer).convert("RGB")
	image = image.convert("RGBA")
	if opacity < 255:
		image.putalpha(opacity)
	return image


# shapes ---------------------------------------------------------------------------------------------------------

def _outline(kind, strength, w, h):
	"""Polygon of a shape in the box w x h (supersampled); strength 0..1."""
	if kind == "chamfer":
		c = h * 0.5 * strength
		return [(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)]
	if kind == "notch":
		r = h * 0.5 * strength
		points = []
		for cx, cy, start in ((0, 0, 90), (w, 0, 180), (w, h, 270), (0, h, 360)):
			for i in range(41):
				a = (start - 90 * i / 40) * pi / 180
				points.append((cx + r * cos(a), cy + r * sin(a)))
		return points
	if kind in ("pillow", "barrel"):
		d = h * 0.12 * strength
		n = 64
		points = []
		if kind == "pillow":  # corners in the corners of the box, the sides bent in
			sides = (((0, 0), (w, 0), (0, 1)), ((w, 0), (w, h), (-1, 0)), ((w, h), (0, h), (0, -1)), ((0, h), (0, 0), (1, 0)))
		else:  # corners d inside, the sides bent out to the edge of the box
			sides = (((d, d), (w - d, d), (0, -1)), ((w - d, d), (w - d, h - d), (1, 0)), ((w - d, h - d), (d, h - d), (0, 1)), ((d, h - d), (d, d), (-1, 0)))
		for (x0, y0), (x1, y1), (nx, ny) in sides:
			for i in range(n):
				t = i / n
				bend = d * sin(pi * t)
				points.append((x0 + (x1 - x0) * t + nx * bend, y0 + (y1 - y0) * t + ny * bend))
		return points
	if kind == "squircle":
		e = 2 + 8 * (1 - strength)
		points = []
		for i in range(480):
			a = 2 * pi * i / 480
			c, s = cos(a), sin(a)
			points.append((w / 2 + w / 2 * (abs(c) ** (2 / e)) * (1 if c >= 0 else -1), h / 2 + h / 2 * (abs(s) ** (2 / e)) * (1 if s >= 0 else -1)))
		return points
	if kind == "tab":
		c = h * 0.5 * strength
		return [(c, 0), (w, 0), (w, h - c), (w - c, h), (0, h), (0, c)]
	if kind == "hexagon":
		c = h * 0.5 * strength
		return [(c, 0), (w - c, 0), (w, h / 2), (w - c, h), (c, h), (0, h / 2)]
	if kind == "slant":
		c = h * 0.4 * strength
		return [(c, 0), (w, 0), (w - c, h), (0, h)]
	return [(0, 0), (w, 0), (w, h), (0, h)]


def roundedRect(w, h, r):
	"""L mask w x h of a rectangle with corners of radius r (rectangles and circles: rounded_rectangle needs
	Pillow 8.2)."""
	mask = Image.new("L", (w, h), 0)
	draw = ImageDraw.Draw(mask)
	r = int(min(r, w / 2, h / 2))
	if r < 1:
		draw.rectangle((0, 0, w - 1, h - 1), fill=255)
		return mask
	if w - 1 - r > r:
		draw.rectangle((r, 0, w - 1 - r, h - 1), fill=255)
	if h - 1 - r > r:
		draw.rectangle((0, r, w - 1, h - 1 - r), fill=255)
	for x, y in ((0, 0), (w - 1 - 2 * r, 0), (0, h - 1 - 2 * r), (w - 1 - 2 * r, h - 1 - 2 * r)):
		draw.ellipse((x, y, x + 2 * r, y + 2 * r), fill=255)
	return mask


def shapeMask(kind, strength, roundCorners, width, height):
	"""L mask of the shape (255 inside) in the picon size; strength 1..100 (%), "" or "rounded" with a strength:
	rounded corners with a radius of strength / 2 % of the height (the "corners" of 2.7.5)."""
	w, h = width * SS, height * SS
	if not kind or kind == "rounded":
		mask = roundedRect(w, h, h * strength / 200.0) if strength else Image.new("L", (w, h), 255)
	else:
		mask = Image.new("L", (w, h), 0)
		ImageDraw.Draw(mask).polygon(_outline(kind, strength / 100.0, w, h), fill=255)
		if roundCorners and kind in SHAPES_ROUND:
			mask = ImageChops.darker(mask, roundedRect(w, h, h * 0.14))
	return mask.resize((width, height), LANCZOS)


def applyMask(image, mask):
	"""The image cut to the mask (its transparency kept inside)."""
	result = image.copy()
	result.putalpha(ImageChops.darker(image.getchannel("A"), mask))
	return result


def _padded(image, pad):
	work = Image.new(image.mode, (image.size[0] + 2 * pad, image.size[1] + 2 * pad), 0)
	work.paste(image, (pad, pad))
	return work


def erode(mask, steps):
	"""The mask made smaller by steps pixels on every side (octagon steps: square and cross by turns, so the edge
	gets nearly the same width straight and diagonal). The mask is framed with 0 first: the picon edge counts as
	outside."""
	pad = steps + 2
	width, height = mask.size
	work = _padded(mask, pad)
	for i in range(steps):
		if i % 2:
			cross = ImageChops.darker(ImageChops.darker(ImageChops.offset(work, 1, 0), ImageChops.offset(work, -1, 0)),
				ImageChops.darker(ImageChops.offset(work, 0, 1), ImageChops.offset(work, 0, -1)))
			work = ImageChops.darker(work, cross)
		else:
			work = work.filter(ImageFilter.MinFilter(3))
	return work.crop((pad, pad, pad + width, pad + height))


def insideScale(mask):
	"""The largest scale (0.2..1) of a centered rectangle with the aspect of the picon that lies fully inside the
	mask: the room of the logo in a shape or a frame."""
	width, height = mask.size
	low, high = 0.2, 1.0
	if mask.getextrema()[0] >= 200:
		return 1.0
	for _i in range(12):
		s = (low + high) / 2
		w, h = width * s, height * s
		box = (int((width - w) / 2), int((height - h) / 2), int((width + w) / 2), int((height + h) / 2))
		if mask.crop(box).getextrema()[0] >= 200:
			low = s
		else:
			high = s
	return low


def frameLayer(kind, widthPercent, color, finishKind, color2, opacity, mask):
	"""(RGBA frame inside the edge of the mask, mask inside the frame): line = the ring in the colour with its
	finish, bevel = the same ring raised (lit from the top left)."""
	width, height = mask.size
	steps = max(1, round(height * widthPercent / 100.0))
	inner = erode(mask, steps)
	ring = ImageChops.subtract(mask, inner)
	fill = finish(finishKind, color, color2, width, height)
	if kind == "bevel":
		# a raised frame lit from the top left: the outer edge is light at the top left and dark at the bottom
		# right, the inner edge the other way round (it slopes down into the picon)
		s = max(1, steps // 3)
		soft = max(0.6, steps / 3.0)
		pad = steps + 4  # outside the picon counts as outside (offset() wraps around)
		outer, inside = (_padded(x, pad).filter(ImageFilter.GaussianBlur(soft)) for x in (mask, inner))
		lightOuter = ImageChops.subtract(ImageChops.offset(outer, s, s), ImageChops.offset(outer, -s, -s), 1, 128)
		lightInner = ImageChops.subtract(ImageChops.offset(inside, -s, -s), ImageChops.offset(inside, s, s), 1, 128)
		lit = ImageChops.add(lightOuter, lightInner, 1, -128).crop((pad, pad, pad + width, pad + height))
		fill = shade(fill, lit.point(lambda v: max(56, min(208, 128 - (v - 128) * 3 // 4))))
	layer = fill.convert("RGBA")
	layer.putalpha(ring.point(lambda v: v * opacity // 255))
	return layer, inner


def vignetteFactor(mask):
	"""The RGB factor map of vignette() for the shape mask (made once per style and size)."""
	height = mask.size[1]
	soft = erode(mask, max(1, int(height * 0.06))).filter(ImageFilter.GaussianBlur(height * 0.2))
	factor = soft.point(lambda v: 120 + v * 135 // 255)
	return Image.merge("RGB", (factor,) * 3)


def vignette(image, factor):
	"""The background darker to its edges (along the shape); factor: vignetteFactor() of the shape."""
	result = ImageChops.multiply(image.convert("RGB"), factor)
	if image.mode == "RGBA":
		result.putalpha(image.getchannel("A"))
	return result


# logo effects ---------------------------------------------------------------------------------------------------

def shadowLayer(alpha, height, strength=1.0):
	"""RGBA shadow of a logo placed on the picon (alpha: its alpha channel in the picon size)."""
	offset = max(1, int(height * 0.025 * strength))
	moved = Image.new("L", alpha.size, 0)
	moved.paste(alpha, (offset, int(offset * 1.4)))  # not offset(): it wraps around
	soft = moved.filter(ImageFilter.GaussianBlur(max(0.8, height * 0.03 * strength)))
	layer = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
	layer.putalpha(soft.point(lambda v: int(v * 0.7)))
	return layer


def glowLayer(alpha, color, height):
	"""RGBA glow of the colour around a logo placed on the picon (alpha: its alpha channel in the picon size)."""
	radius = max(1.5, height * 0.035)
	wide = alpha.filter(ImageFilter.GaussianBlur(radius * 1.6)).point(lambda v: min(255, v * 3) * 3 // 5)
	tight = alpha.filter(ImageFilter.GaussianBlur(radius * 0.5)).point(lambda v: min(255, v * 2))
	layer = Image.new("RGBA", alpha.size, color + (0,))
	layer.putalpha(ImageChops.lighter(wide, tight))
	return layer


def relief(logo):
	"""The logo raised: its edges lit from the top left and shaded to the bottom right (a thin bevel)."""
	alpha = logo.getchannel("A")
	size = max(logo.size[1], logo.size[0] * 0.35)
	radius = max(1, size * 0.012)
	pad = int(radius * 3) + 2
	heightMap = _padded(alpha, pad).filter(ImageFilter.GaussianBlur(radius))
	step = max(1, round(radius))
	lit = ImageChops.subtract(ImageChops.offset(heightMap, -step, -step), ImageChops.offset(heightMap, step, step), 1, 128)
	lit = lit.crop((pad, pad, pad + logo.size[0], pad + logo.size[1])).point(lambda v: max(84, min(184, 128 + (v - 128) * 5 // 4)))
	inside = alpha.point(lambda v: 255 if v > 0 else 0)
	lit = Image.composite(lit, Image.new("L", alpha.size, 128), inside)
	return shade(logo, lit)


def neutralParts(logo):
	r, g, b, a = logo.split()
	high = ImageChops.lighter(ImageChops.lighter(r, g), b)
	low = ImageChops.darker(ImageChops.darker(r, g), b)
	neutral = ImageChops.subtract(high, low).point(lambda v: 255 if v <= 28 else 0)
	return high, low, neutral, a


def darkenLight(logo):
	"""(logo, True) with its neutral light parts (white / light grey text and outlines) dark grey to black for a
	light background, coloured parts as they are; (logo, False) without such parts and for a logo with a dark
	panel of its own (its light text belongs on the panel)."""
	high, low, neutral, a = neutralParts(logo)
	opaque = a.point(lambda v: 255 if v > 128 else 0)
	dark = ImageChops.multiply(ImageChops.multiply(high.point(lambda v: 255 if v <= 60 else 0), neutral), opaque)
	if dark.histogram()[255] > 0.1 * max(1, opaque.histogram()[255]):
		return logo, False
	light = ImageChops.multiply(ImageChops.multiply(low.point(lambda v: 255 if v >= 170 else 0), neutral), a.point(lambda v: 255 if v > 0 else 0))
	# only the light parts that touch the transparent background (text on the background), not white text in a
	# coloured box of the logo: grown from the edge of the transparency through the light parts
	# (at half the size: 8 times faster, the receivers are slow)
	half = (max(1, logo.size[0] // 2), max(1, logo.size[1] // 2))
	clear = _padded(a.resize(half, BILINEAR).point(lambda v: 255 if v < 128 else 0), 1)
	lightHalf = _padded(light.resize(half, BILINEAR).point(lambda v: 255 if v >= 64 else 0), 1)
	grow = ImageFilter.MaxFilter(3)
	area = ImageChops.multiply(clear.filter(grow), lightHalf)
	for _i in range(sum(half)):
		grown = ImageChops.multiply(area.filter(grow), lightHalf)
		if not ImageChops.difference(grown, area).getbbox():
			break
		area = grown
	reached = area.crop((1, 1, 1 + half[0], 1 + half[1])).resize(logo.size, BILINEAR).point(lambda v: 255 if v >= 64 else 0)
	light = ImageChops.multiply(light, reached)
	if not light.histogram()[255]:
		return logo, False
	value = low.point(lambda v: max(20, min(60, int(20 + (255 - v) * 40 / 85))))  # lighter: darker
	return Image.composite(Image.merge("RGBA", (value, value, value, a)), logo, light), True


MONO_WHITE = 200  # neutral parts at least this light (in all channels) are the white of a logo
MONO_NEUTRAL = 40  # most difference of the channels of a neutral pixel
MONO_EDGE = 60  # colour step inside a logo that gets a seam
MONO_SHAPE = 60  # height of the mask the shape of the coloured parts is worked out on


def _hull(mask):
	"""The points of the convex hull of the set pixels of mask (the ends of its rows, monotone chain)."""
	data = mask.load()
	box = mask.getbbox()
	points = []
	for y in range(box[1], box[3]):
		row = [x for x in range(box[0], box[2]) if data[x, y]]
		if row:
			points += [(row[0], y), (row[-1], y)]
	points = sorted(set(points))
	if len(points) < 3:
		return points * 2

	def cross(o, a, b):
		return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

	lower, upper = [], []
	for point in points:
		while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
			lower.pop()
		lower.append(point)
	for point in reversed(points):
		while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
			upper.pop()
		upper.append(point)
	return lower[:-1] + upper[:-1]


def monoLogo(logo, color):
	"""The logo in one colour (RRGGBB): white parts inside the shape of its coloured parts (white text in a red box)
	become holes, a colour step inside the logo a thin transparent seam (the parts stay apart), the rest gets the
	colour. White parts outside of the coloured ones (text beside the logo) stay and get the colour too."""
	width, height = logo.size
	r, g, b, a = logo.split()
	opaque = a.point(lambda v: 255 if v > 128 else 0)
	high = ImageChops.lighter(ImageChops.lighter(r, g), b)
	low = ImageChops.darker(ImageChops.darker(r, g), b)
	neutral = ImageChops.subtract(high, low).point(lambda v: 255 if v < MONO_NEUTRAL else 0)
	white = ImageChops.multiply(ImageChops.multiply(low.point(lambda v: 255 if v > MONO_WHITE else 0), neutral), opaque)
	# the shape of the coloured parts: every part (touching ones joined) as its convex hull, worked out on the mask
	# made small (MONO_SHAPE pixels high: the flood fill of Pillow is Python, a receiver took a second for 400x240)
	coloured = ImageChops.subtract(opaque, white)
	scale = max(1.0, min(width, height) / MONO_SHAPE)
	small = (max(1, round(width / scale)), max(1, round(height / scale)))
	work = coloured.resize(small, BILINEAR).point(lambda v: 255 if v >= 128 else 0)
	work = work.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
	shape = Image.new("L", small, 0)
	draw = ImageDraw.Draw(shape)
	data = work.load()
	least = max(3, round(30 / scale ** 2))  # smaller parts (specks) give no shape
	for y in range(small[1]):
		for x in range(small[0]):
			if data[x, y] == 255:
				ImageDraw.floodfill(work, (x, y), 100)
				part = work.point(lambda v: 255 if v == 100 else 0)
				box = part.getbbox()
				if box and (box[2] - box[0]) * (box[3] - box[1]) >= least:
					draw.polygon(_hull(part), fill=255)
				work.paste(50, mask=part)
	shape = shape.resize(logo.size, BILINEAR).point(lambda v: 255 if v >= 128 else 0)
	holes = ImageChops.multiply(white, shape)
	# seams: the colour steps inside the logo (not at its outer edge), a pixel wide per 90 pixels of picon
	edges = None
	blur = max(0.5, min(width, height) / 160)
	soft = ImageFilter.GaussianBlur(blur)  # shading and gloss of a logo give no seams
	for band in (r, g, b):
		edge = band.filter(soft).filter(ImageFilter.FIND_EDGES)
		edges = edge if edges is None else ImageChops.lighter(edges, edge)
	seams = ImageChops.multiply(edges.point(lambda v: 255 if v > MONO_EDGE else 0), opaque.filter(ImageFilter.MinFilter(2 * round(2 * blur) + 1)))
	seam = max(1, round(min(width, height) / 90))
	if seam > 1:
		seams = seams.filter(ImageFilter.MaxFilter(2 * (seam // 2) + 1))
	cut = ImageChops.lighter(holes, ImageChops.multiply(seams, ImageChops.invert(holes.filter(ImageFilter.MaxFilter(3)))))
	alpha = ImageChops.multiply(a, ImageChops.invert(cut.filter(ImageFilter.GaussianBlur(0.6))))
	return Image.merge("RGBA", (*(Image.new("L", logo.size, c) for c in rgb(color)), alpha))
