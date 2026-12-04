# -*- coding: utf-8 -*-
"""Debug log of the PiconManager: time stamped lines to the file the settings choose, or to the enigma2 log."""
from __future__ import absolute_import, division, print_function

from datetime import datetime
from os import stat
from os.path import dirname
from sys import exc_info
from threading import Lock
from traceback import format_exc

from Components.config import config

from .compat import makeDirs, openText, replaceFile, text_type, toNative

LOG_FILES = ("/home/root/logs/piconmanager.log", "/media/hdd/piconmanager.log", "/tmp/piconmanager.log")
CONSOLE = "console"
SIZE_CHECK = 50  # lines between two checks of the file size

_lock = Lock()
_state = {"day": None, "lines": SIZE_CHECK}


def logTarget():
	"""The log file, CONSOLE or "" (no log)."""
	return config.plugins.piconmanager.logfile.value


def _stamp(now):
	return now.strftime("%H:%M:%S.") + "{:03d} ".format(now.microsecond // 1000)


def _limit(path):
	"""Over the maximum size the file becomes <file>.1 (the one before is dropped)."""
	_state["lines"] += 1
	if _state["lines"] < SIZE_CHECK:
		return
	_state["lines"] = 0
	maxSize = int(config.plugins.piconmanager.logsize.value) * 1024 * 1024
	try:
		if stat(path).st_size > maxSize:
			replaceFile(path, "{}.1".format(path))
			_state["day"] = None  # the new file starts with the date
	except EnvironmentError:
		pass


def log(text):
	"""Write text (several lines allowed) with the time stamp of each line; nothing without a log."""
	target = logTarget()
	if not target:
		return
	text = toNative(text) if isinstance(text, (bytes, text_type)) else str(text)
	lines = text.splitlines() or [""]
	if target == CONSOLE:
		for line in lines:
			print("[PiconManager] {}".format(line))
		return
	now = datetime.now()
	stamp = _stamp(now)
	day = now.strftime("%Y-%m-%d")
	with _lock:  # downloads log from several threads
		_limit(target)
		head = "{}=== {} ===\n".format(stamp, day) if _state["day"] != day else ""
		_state["day"] = day
		try:
			if target == LOG_FILES[0]:  # the image log folder; a missing /media/hdd is no drive, never create it
				makeDirs(dirname(target))
			with openText(target, "a") as f:
				f.write(head + "".join("{}{}\n".format(stamp, line) for line in lines))
		except EnvironmentError as e:
			print("[PiconManager] Error writing the log {}: {}".format(target, e))


def logError(text):
	"""An error line, with the traceback when called while an exception is handled."""
	if exc_info()[0] is not None:
		text = "{}\n{}".format(text, format_exc().rstrip())
	log("ERROR {}".format(text))
