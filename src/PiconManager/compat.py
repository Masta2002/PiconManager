# -*- coding: utf-8 -*-
"""Python 2.7 (VTi) / Python 3 compatibility: the plugin works with native str (utf-8 bytes on Python 2)."""
from __future__ import absolute_import, division, print_function

import io
import sys
from os import makedirs, rename

PY2 = sys.version_info[0] == 2

if PY2:
	from urllib import quote, unquote  # noqa: F401
	from time import time as monotonic  # noqa: F401
	text_type = unicode  # noqa: F821

	class suppress(object):
		"""contextlib.suppress of Python 3."""

		def __init__(self, *exceptions):
			self.exceptions = exceptions

		def __enter__(self):
			return self

		def __exit__(self, excType, excValue, traceback):
			return excType is not None and issubclass(excType, self.exceptions)
else:
	from contextlib import suppress  # noqa: F401
	from time import monotonic  # noqa: F401
	from urllib.parse import quote, unquote  # noqa: F401
	text_type = str


def toText(s):
	"""s as text (unicode on Python 2) for normalize(), lower() of non-ASCII letters ..."""
	if isinstance(s, bytes) and not isinstance(s, text_type):
		return s.decode("utf-8", "replace")
	return s


def toNative(s):
	"""s as native str: utf-8 bytes on Python 2 (enigma2 wants those), text on Python 3."""
	if PY2:
		return s.encode("utf-8") if isinstance(s, text_type) else s
	return s.decode("utf-8", "replace") if isinstance(s, bytes) else s


def unique(items):
	"""The items without doubles, in their order (list(dict.fromkeys(items)) keeps no order on Python 2)."""
	seen = set()
	result = []
	for x in items:
		if x not in seen:
			seen.add(x)
			result.append(x)
	return result


def openText(path, mode="r"):
	"""A text file with native str lines (utf-8; broken bytes replaced on Python 3)."""
	if PY2:
		return open(path, mode)
	return io.open(path, mode, encoding="utf-8", errors="replace")


def makeDirs(path):
	"""os.makedirs(path, exist_ok=True)."""
	try:
		makedirs(path)
	except EnvironmentError:
		from os.path import isdir
		if not isdir(path):
			raise


def replaceFile(src, dst):
	"""os.replace: rename() replaces an existing file on POSIX too."""
	rename(src, dst)
