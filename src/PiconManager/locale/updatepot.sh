#!/bin/bash
# Script to generate po files outside of the normal build process
#
# Pre-requisite:
# The following tools must be installed on your system and accessible from path
# find, xgettext, sed (gsed on macOS), python, msguniq, msgmerge, msgattrib, msgfmt, msginit
#
# Run this script from within the locale folder.
#
# Author: Pr2 for OpenPLi Team, jbleyel
# Version: 2.0
#          2.1 - as updateallpo.sh 1.3 of ServiceApp / E2iPlayer: check for the
#                gettext tools up front; msgmerge --no-fuzzy-matching (no guessed
#                translations); no source line references (--no-location: a
#                change of the code does not touch every entry); msgfmt -c check
#                of every po file; the xml step only when there are xml files;
#                the po files are still merged when only the POT-Creation-Date
#                changed (a po file out of step with the pot is updated too)
#
localgsed="sed"
findoptions=""

#
# On Mac OSX find option are specific
#
if [[ "$OSTYPE" == "darwin"* ]]
	then
		# Mac OSX
		printf "Script running on Mac OSX [%s]\n" "$OSTYPE"
		findoptions=" -s -X "
		localgsed="gsed"
fi

# fail early with a clear message instead of a cryptic "command not found"
for tool in xgettext msguniq msgmerge msgattrib msgfmt msginit; do
	if ! command -v $tool > /dev/null 2>&1; then
		printf "Error: '%s' not found in PATH - install the gettext tools first.\n" "$tool" >&2
		exit 1
	fi
done
python=$(command -v python3 || command -v python)

#
# The arguments of xgettext / msgmerge are those of this script (no Makefile).
#
# Extract the plugin language domain from __init__.py or plugin.py
PLUGIN_DOMAIN=$(grep -r "PluginLanguageDomain\s*=" .. | head -1 | $localgsed "s/.*PluginLanguageDomain\s*=\s*['\"]\\([^'\"]*\\)['\"].*/\\1/")

if [ -z "$PLUGIN_DOMAIN" ]; then
	printf "Error: Could not find PluginLanguageDomain in __init__.py or plugin.py\n" >&2
	exit 1
fi

printf "Using plugin domain: %s\n" "$PLUGIN_DOMAIN"

# keep the current pot around so we can tell a real string change from a
# pure POT-Creation-Date bump once the new one is built
if [ -f "${PLUGIN_DOMAIN}.pot" ]; then
	cp "${PLUGIN_DOMAIN}.pot" "${PLUGIN_DOMAIN}.pot.bak"
fi

printf "Getting list of languages\n"
languages=($(ls *.po 2>/dev/null | $localgsed 's/\.po$//g'))

printf "Creating temporary file %s-py.pot\n" "$PLUGIN_DOMAIN"
find $findoptions .. -name "*.py" -exec xgettext --no-wrap -L Python --from-code=UTF-8 -kpgettext:1c,2 -kngettext:1,2 --add-comments="TRANSLATORS:" -d "$PLUGIN_DOMAIN" --package-name="$PLUGIN_DOMAIN" -s -o ${PLUGIN_DOMAIN}-py.pot {} \+
$localgsed --in-place ${PLUGIN_DOMAIN}-py.pot --expression=s/CHARSET/UTF-8/

if [ -n "$(find $findoptions .. -name "*.xml")" ] && [ -n "$python" ]; then
	printf "Creating temporary file %s-xml.pot\n" "$PLUGIN_DOMAIN"
	find $findoptions .. -name "*.xml" -exec "$python" xml2po.py {} \+ > ${PLUGIN_DOMAIN}-xml.pot
else
	: > ${PLUGIN_DOMAIN}-xml.pot
fi
printf "Merging pot files to create: %s.pot\n" "$PLUGIN_DOMAIN"
cat ${PLUGIN_DOMAIN}-py.pot ${PLUGIN_DOMAIN}-xml.pot | msguniq -s --no-wrap --no-location -o ${PLUGIN_DOMAIN}.pot -
printf "remove temp pot files\n"
rm -f ${PLUGIN_DOMAIN}-py.pot ${PLUGIN_DOMAIN}-xml.pot
# a failed xgettext / msguniq gives no strings: the merge would drop every translation
if ! grep -q '^msgid "..*"' "${PLUGIN_DOMAIN}.pot" 2>/dev/null; then
	printf "No strings in %s.pot (xgettext or msguniq failed) - nothing changed.\n" "$PLUGIN_DOMAIN"
	if [ -f "${PLUGIN_DOMAIN}.pot.bak" ]; then
		mv "${PLUGIN_DOMAIN}.pot.bak" "${PLUGIN_DOMAIN}.pot"
	fi
	exit 1
fi

# if nothing but the auto-generated POT-Creation-Date line differs from the
# previous pot, keep the previous one (no empty git diff); the languages are
# still processed: a po file out of step with the pot is merged
if [ -f "${PLUGIN_DOMAIN}.pot.bak" ]; then
	grep -v "^\"POT-Creation-Date:" "${PLUGIN_DOMAIN}.pot" > "${PLUGIN_DOMAIN}.pot.tmp1"
	grep -v "^\"POT-Creation-Date:" "${PLUGIN_DOMAIN}.pot.bak" > "${PLUGIN_DOMAIN}.pot.tmp2"
	if diff -q "${PLUGIN_DOMAIN}.pot.tmp1" "${PLUGIN_DOMAIN}.pot.tmp2" > /dev/null; then
		printf "No string changes (only POT-Creation-Date) - keeping the pot as it is.\n"
		mv "${PLUGIN_DOMAIN}.pot.bak" "${PLUGIN_DOMAIN}.pot"
	fi
	rm -f "${PLUGIN_DOMAIN}.pot.bak" "${PLUGIN_DOMAIN}.pot.tmp1" "${PLUGIN_DOMAIN}.pot.tmp2"
fi

failed=""
for lang in "${languages[@]}" ; do
	printf "Updating existing translation file %s.po\n" $lang
	msgmerge --backup=none --no-wrap --no-location --no-fuzzy-matching -s -U $lang.po ${PLUGIN_DOMAIN}.pot && touch $lang.po
	msgattrib --no-wrap --no-location --no-obsolete $lang.po -o $lang.po
	msgfmt -c -o /dev/null $lang.po || { printf "Error: msgfmt -c failed for %s.po\n" $lang >&2; failed=1; }
done
# a new language: msginit -l <lang> -o <lang>.po -i <domain>.pot --no-translator, then run this script again

if [ -n "$failed" ]; then
	exit 1
fi
printf "pot update from script finished!\n"
