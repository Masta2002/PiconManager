"""Picon styles after the download: the logo on a background (the templates of the PiconsUpdater, loaded from its
repository when used) and a mirror effect (both need Pillow), fewer colours (smaller files, needs pngquant: the
octree of Pillow gives visible bands in colour gradients)."""
from contextlib import suppress
from io import BytesIO
from os import remove, replace, stat, utime
from os.path import getsize, isfile
from shutil import which
from subprocess import DEVNULL, run
from threading import get_ident, Lock
from time import monotonic

try:
	from PIL import Image
	LANCZOS = getattr(Image, "Resampling", Image).LANCZOS
	FLIP = getattr(Image, "Transpose", Image).FLIP_TOP_BOTTOM
except ImportError:
	Image = None

TEMPLATES = "https://raw.githubusercontent.com/gigablue-support-org/templates_PiconsUpdater/master/"
# key: (background file, logo size of the picon size, foreground file) as in the config.json of the templates
BACKGROUNDS = {
	"black": ("black.png", 0.9, "mirror_glass.png"),
	"black_silver_3D": ("black_silver_3D.png", 0.78, None),
	"blue_elegance": ("blue_elegance.png", 0.9, None),
	"carbon": ("carbon.png", 0.9, None),
	"carbon_2": ("carbon_2.png", 0.9, None),
	"darkgrey": ("darkgrey.png", 0.9, None),
	"glossy": ("glossy.png", 0.9, None),
	"harmony": ("harmony_bg.png", 0.9, "harmony.png"),
	"mb": ("mb.png", 0.9, None),
	"mirror_glass": ("mirror_glass_bg.png", 0.9, "mirror_glass.png"),
	"mirror_glass_clean": ("mirror_glass_bg.png", 0.9, None),
	"red": ("red.png", 0.9, "mirror_glass.png"),
	"transparent": ("transparent.png", 0.9, None),
	"transparent_frame": ("transparent_frame.png", 0.9, None),
	"transparent_glossy": ("transparent_glossy.png", 0.9, None),
}
MIRROR_FACTOR = 0.82  # logo size with a mirror effect and no background (room for the reflection)
SIZES = ("100x60", "150x90", "220x132", "400x240", "500x300")  # picon sizes the picons can be scaled to

_lock = Lock()
_templates = {}  # url: RGBA image (None when it could not be loaded)


def styleAvailable():
	return Image is not None


def reduceTool():
	"""The tool that reduces the colours ("" when pngquant is not installed)."""
	return "pngquant" if which("pngquant") else ""


def styleTag(background, mirror, reduce, size):
	"""The style for the set marker ("" without one): another style loads every picon again."""
	parts = [x for x in (background if background in BACKGROUNDS else "", "mirror" if mirror else "", "reduce" if reduce else "",
		size if size in SIZES else "") if x]
	return "#" + ",".join(parts) if parts else ""


def parseStyleTag(url):
	"""(set url, (background, mirror, reduce, size)) of a set marker url with the style tag."""
	url, _sep, tag = url.partition("#")
	parts = tag.split(",") if tag else []
	background = next((x for x in parts if x in BACKGROUNDS), "")
	size = next((x for x in parts if x in SIZES), "")
	return url, (background, "mirror" in parts, "reduce" in parts, size)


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
FAILED_NOTES = ("failed:", "no template")  # applyStyle(): the style could not be given (styleFailed())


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


def styleFailed(note):
	"""True when the note of applyStyle() tells the style could not be given (the picon stays without it)."""
	return any(x in note for x in FAILED_NOTES)


def _reflection(logo):
	"""The logo with its mirror image below it, fading out (a third of the height)."""
	width, height = logo.size
	box = logo.getbbox()
	if not box:
		return logo
	logo = logo.crop((0, box[1], width, box[3]))  # without transparent rows, the reflection starts below the logo
	height = logo.size[1]
	depth = max(1, height // 3)
	mirror = logo.transpose(FLIP).crop((0, 0, width, depth))
	fade = Image.linear_gradient("L").rotate(180).resize((width, depth))  # 255 at the top, 0 at the bottom
	alpha = mirror.getchannel("A").point(lambda v: int(v * 0.45))
	mirror.putalpha(Image.composite(alpha, Image.new("L", mirror.size, 0), fade))
	result = Image.new("RGBA", (width, height + 2 + depth), (0, 0, 0, 0))
	result.paste(logo, (0, 0))
	result.paste(mirror, (0, height + 2))
	return result


def _fit(image, width, height):
	scale = min(width / image.size[0], height / image.size[1])
	return image.resize((max(1, int(image.size[0] * scale)), max(1, int(image.size[1] * scale))), LANCZOS)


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


def styleImage(logo, background, mirror, fetch, transparent=None):
	"""(picon on the background and/or with a mirror effect in its own size, note for the log): (None, why not)
	for a picon with a background of its own or without the template, (None, "") without a style. transparent:
	imageTransparent() of the picon before it was scaled (scaling to another aspect adds transparent edges)."""
	template = BACKGROUNDS.get(background)
	if not (template or mirror):
		return None, ""
	width, height = logo.size
	if not (imageTransparent(logo) if transparent is None else transparent):  # a picon with a background of its own stays as it is
		return None, "background of its own"
	if template:
		url = TEMPLATES + "picon_backgrounds/" + template[0]
		bg = _template(url, fetch)
		if bg is None:
			return None, f"no template {template[0]}: {_templateErrors.get(url, (0, ''))[1]}"
		canvas = bg.resize((width, height), LANCZOS)
		factor = template[1]
	else:
		canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
		factor = MIRROR_FACTOR
	if mirror:
		logo = _reflection(logo)
	logo = _fit(logo, int(width * factor), int(height * factor))
	canvas.alpha_composite(logo, ((width - logo.size[0]) // 2, (height - logo.size[1]) // 2))
	if template and template[2]:
		fg = _template(TEMPLATES + "picon_foregrounds/" + template[2], fetch)
		if fg is not None:
			canvas.alpha_composite(fg.resize((width, height), LANCZOS))
	return canvas, ", ".join(x for x in (background if template else "", "mirror" if mirror else "") if x)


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


def applyStyle(path, background, mirror, reduce, size, fetch):
	"""Style a downloaded picon file and keep its time (the server time "only changed picons" compares). Size and
	style in one pass, the file is written once (fewer colors write it again with pngquant). Returns what was done
	for the log ("220x132 -> 500x300, carbon, mirror, 256 colors 41.2 -> 12.3 KB"), "" without a style."""
	reduce = reduce and which("pngquant")
	if not (background in BACKGROUNDS or mirror or reduce or size in SIZES):
		return ""
	times = stat(path)
	done = []
	changed = False
	if Image is not None and (background in BACKGROUNDS or mirror or size in SIZES):
		try:
			image = Image.open(path).convert("RGBA")
			transparent = imageTransparent(image)  # before the scaling: it adds transparent edges to another aspect
			image, sizeNote = resizeImage(image, size)
			styled, styleNote = styleImage(image, background, mirror, fetch, transparent)
			if sizeNote or styled is not None:
				tmp = f"{path}.{get_ident()}.style"
				try:
					# no optimize (level 9): 8 times slower for 5 % smaller files; pngquant writes the file again anyway
					(image if styled is None else styled).save(tmp, "PNG", compress_level=1 if reduce else 6)
					replace(tmp, path)
				except Exception:
					with suppress(OSError):  # no temp file left in the picon folder (drive full ...)
						remove(tmp)
					raise
				changed = True
			done += [sizeNote, styleNote]  # only what was written (or why not)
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
