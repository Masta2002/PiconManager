# Changelog

PiconManager ("Picon Manager by VTi") downloads picons for the channels of the bouquets from the picon sets of
[picons.vuplus-support.org](http://picons.vuplus-support.org/) and other sources.

German: [CHANGELOG.de.md](CHANGELOG.de.md).

## 2.8.2 - 2026-12-22

- Back up the picons: "Back up as" has a third choice, "only lists of the channels" - no picons, just which channels
  have a picon and which have none, also when the picon folder is still empty. For the channels of the bouquets or
  for every TV and radio channel of the channel list (also those in no bouquet), as text with aligned columns to read
  in any editor or as CSV.
- The lists name the file a missing picon needs and say TV or radio. CSV files are separated by semicolons when the
  language of the receiver has a decimal comma: Excel opened them in one column there.

## 2.8.1 - 2026-12-20

- Load / restore picons: free space and the flash limits are checked before the picons are written, as for a
  download (an archive with all its picons went into the internal flash without the warning).
- More: "Picon from the TV picture (experimental)" looks for the station logo in about a minute of video grabs of
  the channel playing now (the logo stands still while the picture moves, top corners only) and offers it in the
  bouquet picon editor like a picture of your own (picon style, save, undo). Several finds (the other top corner, a
  show overlay beside the logo and its parts): LEFT / RIGHT goes from one to the other. Solid logos in colour work
  best; a white see-through logo gives its shape only, a score board that stands still can be found instead. Only
  shown when the image has the video grab tool.
- Key bar: LEFT / RIGHT shown where it does something (the finds of the TV picture, "Keep" in "Same name, other
  picture"), MENU ("Styles") in the picon style window; before, only the help text named them.
- More: "Info: plugin, system, reports" - pages (LEFT / RIGHT) with the version, license (GPLv3) and source of the
  plugin; the image, the picon folders with their picons and free space, the free flash, Python / Pillow, the
  programs for 7z / RAR imports and the TV picture, the main settings; the reports (YELLOW): debug log (its end,
  BLUE clears it), last picon check, channels without picon of the last download, changes of the bouquet picon
  editor and the merges / moves, sets of the picon folder and own sources. GREEN writes all of it into
  piconmanager-info.txt next to the log file (else /tmp) for a forum post.

## 2.8.0 - 2026-12-20

- Picon folder: without a folder chosen by the user the plugin takes the folder the image shows its picons from,
  found again every time it opens (it was fixed at the start of enigma2: before a drive was mounted or a picon shown,
  the flash folder, also when the picons were on the USB stick). The folder with the most picons when the image has
  not shown a picon yet.
- Picon folder: a chosen folder without picons while exactly one other folder holds picons of the channels: the
  question to use that one (once).
- YELLOW: all picon folders of the receiver in one list - automatic (the folder of the image), the folders with
  picons of the channels and of the front display (count, drive, set), the usual folders a mounted drive can get and
  the folder browser for any other folder. A note when several folders hold picons of the channels.
- RED opens the bouquet picon editor (it stepped through the drives; YELLOW lists them now).
- More: "Tidy up the picon folders" merges several picon folders into one: the picons the chosen folder does not have
  are copied, the same file twice is no question, for a picon with the same name but another picture the user keeps
  the one of the target folder, the newer one or chooses each one (both side by side). Then the other folders are
  renamed to <folder>.merged-<date and time> (the image does not find them any more). Undo and delete these backup
  folders in the same menu. Folders for the front display (piconlcd) are merged among themselves only; a folder
  picon_lcd (openATV does not look for it) can be renamed to piconlcd. Free space and the flash limits are checked,
  the picon paths of openATV's multi-path settings that named a merged folder can be changed to the target folder.
- More: "Move the picon folder to another drive" moves a picon folder (e.g. out of the full flash) into the folder
  picon (piconlcd) of another drive the image finds by itself; the set and the settings of the folder go with it. The
  old folder is renamed to <folder>.merged-<date and time>: delete it at once or later, or undo the move, in "Tidy up
  the picon folders". Deleting backup folders also removes a folder they leave empty (XPicons of XPicons/picon).
- More: "Check the picons" shows, as the picon renderer of the image sees it, why channels of the bouquets have no
  picon: broken picture, broken link, picon in another folder than the one the image shows (it stays with the first
  folder it found a picon in) or in a folder it does not search, a file name it can never find (capital letters,
  .PNG, characters like ? or :, a dot at the end, umlauts in another Unicode form), VTi names, a picon under an older
  service reference (the channel moved), a picon in "removed". It repairs such file names (links and own picon marks
  follow, nothing is overwritten), copies picons of moved channels to the new name, deletes broken links, puts
  picons back from "removed" and writes the list of all channels to piconmanager-check.txt next to the log file. In
  the bouquet picon editor MENU tells the same for one channel.
- Front display: folders piconlcd are found and updated like the others; the first download into one suggests a
  picon style for the display.
- Update of the picon folders: a folder that is not there (drive not mounted, renamed by a merge) is left out.
- Faster: the translations are looked up once (each text searched the language files on the drive again; the list of
  a picon check with 9000 channels took 45 s, now the whole check takes 3 s).
- Picon style "holographic": no dark corners on 220x88 and 400x160 picons; a missing glass graphic no longer drops
  the shape and the frame; the finishes and textures no longer lighten the colour by one step.
- The flash warning no longer comes for USB / HDD drives with NTFS or exFAT (ntfs-3g).
- Backups in another name format: the free space check counts every copy (one picon file can be saved under several
  names).
- A failed download says so (it only stopped); a program for 7z / rar archives that could not be installed is not
  asked for again and again; a 7z / rar member larger than a picon is never unpacked, a link in such an archive is
  saved as a file.
- Logos and own pictures larger than 4096 x 4096 pixels are not read (memory of the receiver).
- Smaller fixes: palette PNGs show their real colour depth, the time left of a download is rounded (no "60 min"), the
  note of new channels without picon waits for a drive that is not mounted yet, the log lists all picon style
  options.
- "Check the picons": the result is one window with the summary and the repairs below it (the summary was cut off
  in the title of a list); the repairs run in the background; broken links and "removed" count files, not channels.
- "Tidy up the picon folders": the menu shows the whole entry and the backup folders of a merge on the right.
- Faster and the GUI no longer stops: the background of a picon set is found about 1.5 times faster, large IPTV
  logos are made smaller first, the transparency of a picon is read without a copy of the whole picture, pngquant is
  looked up once, a template is loaded without stopping the other picons. "Delete all picons", the note of new
  channels without picon, the space check of a download, "Rename the picons into another name format" and the
  checks of the bouquet picon editor work in the background; the folder choice reads every folder once.
- By-name sets: "RTL Nitro", "BBC News", "VOX up" and other channels of their own no longer get the base logo
  ("RTL", "BBC", "VOX") when the set has no picon for them.
- Picon folders whose path has a folder name starting or ending with "_" get a data folder of their own (two such
  paths could share one); the data moves over by itself.

## 2.7.10 - 2026-12-17

- RED "Select drive" offers only picon folders on mounted drives that exist or can be made in a folder that exists
  (it went to /media/usb/picon without a USB stick, the download then stopped with "is not installed"); after the
  last folder it starts again with the first one, a folder not in the list (e.g. on a removed drive) goes to the
  first one.
- Download (GREEN): a picon folder that does not exist yet is created only after a question.
- Download (GREEN): a warning when the picon folder is in the internal flash and the download goes beyond the limits
  openATV keeps picon packages (opkg) out of the flash with: more than 8000 files, more than 10 MB, less than 32 MB
  would stay free or too few free file entries (inodes). A folder on a HDD or USB stick is recommended, the picons are
  saved in the flash anyway if the user wants. As with opkg the flash is everything that is no USB, SATA or NVMe
  drive and no SD card (network shares and RAM not); an update of the set the folder holds does not ask again.

## 2.7.9 - 2026-12-14

- Download window: the text picons for the channels without picon after a download show their progress and about
  the time left (the window stood at 100 % meanwhile); RED cancels them (the window closed, the text picons went on).
- Download window: the second line of a long set name was cut off.
- Download window: about the time left of a download on the bar (sets with a file index; only the picons it really
  loads count, not those missing in the set or unchanged).
- Download: the jobs are put together in a thread (thousands of IPTV channels made the GUI busy for seconds).
- Download result: what the channels got - picons loaded (unchanged, symlinks), no picon in the set, text picons made
  and the channels still without any picon ("Success" / "Errors" before; the errors were the channels the set has no
  picon for).
- IPTV channels, new setting "IPTV channels: find the logo without country and tags" (off by default): a channel the
  set has no logo for is looked up once more without the country in front and tags like HD, FHD, RAW, HEVC
  ("DE | Sky Sport 2 FHD RAW" finds "Sky Sport 2"). For the logo sets, the SNP sets, the VTi "by name" sets and the
  import of picons from an archive; the service reference sets have no names.
- Import of picons from an archive (zip, rar, 7z, tar): the other spellings of a channel name too ("hd", country,
  region, numbers as digits); a picon file several channels share gets the picon of the DVB channel.
- IPTV entries of one event (a game with date or time) get no text picon.
- Logo sets (PiconBrowser ...) also try the other spellings of a channel name the SNP sets try ("hd", country, region,
  numbers as digits).
- One download per picon file: IPTV bouquets reuse the satellite reference of a channel under another name, both
  loaded another logo into the same file (the last one won). The channel with a logo goes first, a DVB channel before
  IPTV ones; an IPTV channel without logo whose file another channel gets is no longer "not found".
- Download: no log line for each channel without picon (the list follows at the end); thousands of them (IPTV) made
  the GUI busy for a moment.
- Picon style, background from the picons of a folder: a set with different backgrounds (e.g. Sky Go blue and
  white) gave a mix of them (three or more: a white background, mostly filled from around). The picons are now sorted
  into groups by the colours along their edges; with several groups, the group is chosen in a list with example
  picons (file name with the group number). Logos up to the edge stay in their group; a set with a background per
  channel gets "no common background".
- Picon style, new setting "Logo in one colour" (white, black, a colour or automatic: white on a dark background,
  black on a light one), like the white picon sets: white parts inside the coloured parts of a logo (white text in a red
  box) become holes, a thin gap keeps the parts apart. For transparent picons; it replaces the logo contrast.
- Picon style: stepping quickly through an option no longer queues a preview per step (the last one showed after
  all the others, a minute and more with relief and glass); the lists of "Choose a picon" and of the background
  groups had a tiny font in some skins.
- Bouquet picon editor, text picon of one channel: the style chosen with BLUE is kept for the next text picons while
  the editor is open (each one started with the style of the settings again).
- Text picons have the file date 1.1.2000 (the time 0 they had showed no date in the Windows file manager); a download
  still replaces them when the set has a picon for the channel.

## 2.7.8 - 2026-12-12

- Text picons: the channel name as a picon, for channels no source has a logo for (feeds, small regional channels,
  IPTV without a logo). The name is wrapped into up to 3 lines and as large as it fits, in the picon style (light text
  on a dark background, dark text on a light one). Bouquet picon editor: MENU "Text picon for ..." (before / after,
  BLUE another style) and "Text picons for the channels without picon" (not the IPTV channels while the downloads
  leave IPTV out). Picon style, section "Text picons" (saved,
  exported and imported with the styles, "Create text picons" itself is no part of a style; the preview shows text
  picons while one of its options is selected):
  "Create text picons" yes: a download makes a complete set of text picons for all channels of the bouquets instead
  of loading the picons of the set (own picons are kept, the bouquet picon editor can undo it); only for missing
  picons: after a download the channels without any picon get one. A text picon is no own picon: a later download
  replaces it when the set has a picon for the channel. Font (automatic, the fonts of the image and of the skin,
  fonts of your own in /etc/enigma2/PiconManager/fonts), text colour (automatic or one of the style colours), bold /
  italic (for every font), underline, outline, shadow, upper case, lines at most, text size at most.
- Picon style: MENU "Background from the picons of a folder...": the background of a picon set taken from its
  picons (per pixel the colour most picons agree on; in the middle, under the logos, the colour most of up to 240
  picons have there that continues the background around it), saved as a graphic of your own in
  /etc/enigma2/PiconManager/backgrounds and chosen; new picons get the look of a set that is no longer updated.
- Picon style: five new backgrounds taken from free picon sets this way, 500x300: blue_waves, dark_stone_frame,
  film_strip_light, film_strip_stars, neon_frame.
- Remove unused picons: BLUE "Assign to a channel": the picon becomes the picon of a channel (renamed to its service
  reference name, an own picon afterwards, undo in the bouquet picon editor); the channels most like the picon name
  first, those without a picon before those with one (a question before replacing a picon), IPTV channels marked
  "(IPTV)" (after the others while the downloads leave IPTV out), "Search channel" with the keyboard.
- Settings: "Bouquet picon editor also in" the menu of the channel list (the editor starts at the channel marked
  there) and / or the extensions menu (at the channel that plays). "Bouquet picon editor: switch to the channel":
  the channel under the cursor plays after a second of rest; on exit the channel of before comes back.
- Bouquet picon editor: a line with the orbital position (or cable, terrestrial, IPTV) and the provider of the
  channel.
- More: "Back up the picons" into a ZIP file or a folder (target folder of your choice): as they are (all picons
  of the folder or those of the channels) or under the names of a name format, optionally with CSV lists of the
  channels with picon, without picon and without a file name in that format.
- More: "Load / restore picons ...": one list with the backups and archives of the
  backup folder (or another folder) and the sources of your own, added and removed there (address http / https
  or path of an archive or folder, kept in /etc/enigma2/PiconManager/sources.txt: one per line,
  optionally with a name for the list as "Name | address", editable on the PC too: UTF-8, UTF-16 or Windows-1252).
  Archives of every kind: zip (also of other tools, picons in a subfolder), tar.gz / .xz / .bz2 / .zst (zst needs
  an image with Python 3.14), ipk / deb picon packages (also the old tar.gz kind; their
  symlinks to the logos too), 7z and rar (the programs 7zip / unrar are offered for installing when missing).
  Then all picons (first for a backup) or only the picons of the channels a download gives picons (bouquets of
  the settings, without IPTV / radio when they are excluded), found like the picon renderer looks for them and
  saved in the name format of "Save as" (service reference: under the name of the channel as a download saves
  it; the picon of the channel in the other formats goes, as after a download). Own picons stay as they are;
  undo in the bouquet picon editor (not for a change of more than 25 MB of picons, the undo copies are kept in
  the flash: the message says so).
- More grouped, with lines between: work on the picons (bouquet picon editor, remove unused picons, rename into
  another name format), what the downloads load (picon style, bouquets, sets), back up / load, update.
- Downloads check every picon: a PNG with a picture size and its end mark; a picon that broke off (less than the
  server announced) is loaded again, a broken one is left out (the log names it). Picons out of archives too.
- "Save the picons of all channels as ..." moved from the MENU of the bouquet picon editor to More as "Rename the
  picons into another name format ..." (it renames the whole picon folder).
- Name format "Service name UTF-8 (utf8snp)": the channel name in lower case with spaces, umlauts and other
  scripts, as the picon renderer of openATV looks for it first; for downloads, the conversion in the editor and
  backups.
- IPTV channels without ids (4097:0:1:0:0:0:0:0:0:0:URL, bouquets made from m3u lists) share one service reference
  picon name: a picon saved under it was the picon of all of them. They get their picon under the channel name
  now (downloads, editor, text picons, assigning), a shared service reference picon goes for it.
- Translations: the new texts in all 13 languages. locale/updatepot.sh as in ServiceApp / E2iPlayer: no guessed
  (fuzzy) translations, no source line references, msgfmt -c check (the po files are sorted by its next run).

## 2.7.7 - 2026-12-11

- Picon style: 25 more colours (anthracite, silver, cream, steel blue, sky blue, ice blue, cyan, petrol, turquoise,
  mint, dark green, emerald, lime, dark red, burgundy, coral, amber, brown, copper, bronze, beige, gold, plum,
  lavender, magenta), 42 in all.
- Picon style editor in sections (background, logo, shape and frame, output). The settings of earlier versions are
  taken over; the downloaded picons stay valid as long as nothing is changed.
- Background colour: finish (satin, high gloss, metallic, chrome, linear or radial gradient, mother-of-pearl,
  holographic, chameleon), second colour for gradients and chameleon, structure (brushed, linen, leather, hammered,
  mosaic, honeycomb, dots, stripes, check, glitter, rust, patina) and vignette.
- Background and glass effect: a graphic of your own in its own row.
- Logo: effect shadow, glow (with colour) or relief; logo contrast "dark parts light", "light parts dark" or
  automatic (replaces "Dark logo parts light"); the reflection can also be used for picons with their own
  background.
- Shape: square, rounded, chamfered, notched, pillow, barrel, squircle, two corners, hexagon and slanted, with
  strength and rounded corners for pillow and barrel. "Rounded corners" becomes the shape "Rounded".
- Frame: line or 3D edge with width, colour, finish, second colour and opacity. Shape and frame also apply to picons
  with their own background; the logo keeps its distance from the inner edge of the frame.
- Style preview: page through the picons of the bouquet channels (yellow/blue or CH-/CH+) and multi view with 4 or
  6 picons (key 0).
- Group *OwnerPlugins*: the SNP logos of [OwnerPlugins/logos](https://github.com/OwnerPlugins/logos) (Lululla),
  about 40000, mostly 220x132 transparent.
- "Not older than X days" no longer hides the logo sets (PiconsUpdater, OwnerPlugins, PiconBrowser): they change
  seldom and are loaded by their lists anyway.
- Main screen: the preview shows "Please wait..." while it loads and a note when there is no preview picon
  (before: an empty field).
- Key icons (0, MENU, EPG, INFO, HELP, CH) in one look, without the soft shadow that showed as a dark rim over the
  TV picture; they and the colour button rings now scale with the skin (sharp and round in full HD / WQHD, in line
  with the button texts). Button texts fit in all languages.
- The channel overview is now called bouquet picon editor.
- Bouquet picon editor grouped by bouquets (EPG key or setting): a line per bouquet with the number of channels and of
  those without picon, TV bouquets first, then radio; a channel in several bouquets is shown in each of them ("in 3
  bouquets"). CH+/CH- jump to the next / previous bouquet, MENU "Go to bouquet" and "Search channel".
- Bouquet picon editor: own picons. A picon saved in the overview (inserted, chosen, from all sources, styled, picture
  of your own) is marked as own picon (blue in the list); the download and the update of the picon folders keep it
  and do not replace or remove it, nor the picon of the channel in the other name formats (before: a picon replaced
  by hand came back with the next download). MENU marks a picon as own picon or removes the mark.
- Bouquet picon editor: MENU "Search the picon in all sources": the picon of the channel in the set of the picon folder,
  the PiconBrowser sets, PiconsUpdater and OwnerPlugins, in the picon style and the picon size of the folder, to page
  through; GREEN takes one. Key 0 shows 4, 9 or 16 sources side by side (UP / DOWN: the row above / below).
- Bouquet picon editor: MENU "Give this picon the picon style" and "Picture of your own" (PNG, JPG ... e.g. from a USB
  stick, scaled to the picon size, with or without the picon style), each with a before / after preview. BLUE chooses
  there and in "Picons of all sources" a picon style for this picon only; the picon style settings stay as they are.
- Bouquet picon editor: grid view with 12 picons (key 0); YELLOW switches between all channels, only those without picon
  and only odd picons (broken, very small, another size than most, not transparent among transparent ones).
- Bouquet picon editor: undo. Every change of the overview can be taken back (MENU "Undo"), the last 30 changes; the
  old picons are kept in /var/lib/PiconManager/undo (about 20 MB at most), not in the picon folder.
- Picon style: MENU saves the style under a name, loads and deletes saved styles (/etc/enigma2/PiconManager/styles)
  and exports / imports them (piconmanager_style_*.json in /media/hdd, /media/usb or /tmp) to pass them on.
- Sets per bouquet: a download for some bouquets keeps the set and picon style of the other bouquets of the picon
  folder. The update of the picon folders loads every set for the channels of its bouquets (a channel in several of
  them gets the newest set); before, it loaded only the last set for all bouquets. More > "Sets of the picon folder"
  lists them.
- Download: when channels got no picon, the result asks to open the bouquet picon editor with the channels without
  picon (to search and assign their picons); the list stays in missing_picons.txt.
- New channels without picon: after a channel scan or a change of the bouquets a message names the new channels of
  the download bouquets that have no picon; yes opens the bouquet picon editor with them (setting, on).
- Files left by an interrupted write (crash, power cut) are removed at the next start of the editor or a download.
- The picon folder holds only picons: the helper files (version list, set marker, sets per bouquet, own picons, the
  list of the channels without picon) are kept in /etc/enigma2/PiconManager/folders/<picon folder>; those of earlier
  versions are moved there.
- The screens follow a change of the GUI resolution (HD, Full HD, WQHD) without a restart of the box.
- Translations: Spanish, Turkish, Russian, Ukrainian, Czech, Slovak, Hungarian and Greek new.

## 2.7.6 - 2026-12-09

- Picon style: four new backgrounds in satin metal with two soft light spots: gold spotlight, silver spotlight,
  copper spotlight (for dark logos) and anthracite spotlight (dark, for white logos).
- Picon style: the backgrounds of the GioppyGio picon sets Egami (dark wood aurora), Silver (brushed steel) and
  Elegant-Nero (black shine).
- Picon style: background espresso glow (dark brown with a soft glow in the middle, from a PiconsUpdater design).

## 2.7.5 - 2026-12-06

Fewer web requests
- Only new and changed picons with one request for the whole set instead of one request per picon: the file listing
  of the set folder on the picon server (date and size of every file), the md5 of the PiconBrowser
  (`info/files.md5`), the file sha of the PiconsUpdater (GitHub tree). The picon folder keeps the version of every
  picon it got (`.piconmanager_files`); a picon is loaded again when the set has a new version of it or the local
  file was changed.
- Picons the set does not have are not requested any more (no "404" per channel without picon).
- The lists of the PiconBrowser and the PiconsUpdater are loaded again only when they changed (ETag, "304").
- New PiconBrowser sets show up without a plugin update: the plugin reads the list of the sets of the PiconBrowser
  (sets.json, with title, size and date of every set), else the set repositories of the PiconBrowser on GitHub;
  without either the 9 known sets. The 9 known sets stay until the list marks one as no longer active.

Picon list of the set
- Preview, by-name matching and "download all picons of the set" use the file listing of the set folder instead of
  `zz_picon_list.txt`, which the uploader has to write by hand (Astra 19.2E XPicons: 1206 picons on the server,
  1095 in the list). Without a listing the plugin uses the list as before.

Update available
- The main screen says how many picons of the set of the folder changed on the server, also when the uploader did
  not change the date in the picon list.

Picon style
- The backgrounds and glass effects come from the `templates` folder of this repository: the templates of the
  PiconsUpdater and the graphics of E2_Piconizer (credits in `templates/README.md`).
  New: 14 backgrounds (black blue glow, black glass edge, blue, dark light beam, dark mesh, dark silver 3D, dark smoke,
  grey, grey waves, lightgrey, mirror glass wave, petrol glow, reflection, white) and 6 glass effects (corner shine,
  curve, slant, soft wave, straight, swoosh).
- The logo is placed without its transparent edges: every logo of the set fills the same room on the background.
  Folders with a background or mirror style of an older version get their picons again once.
- Background in one colour (17 colours, opacity 10 ... 100 %) and backgrounds of your own: PNG files in
  `/etc/enigma2/PiconManager/backgrounds` (the backgrounds of E2Piconizer in `/etc/enigma2/E2Piconizer/backgrounds`
  are offered too).
- Glass effect: the glass of the template, none, the glass graphics of the templates or your own
  (`/etc/enigma2/PiconManager/glass`).
- Rounded corners (radius 5 ... 50 % of the picon height), also for picons with a background of their own.
- Padding around the logo, logo up / down, strength and height of the mirror effect.
- Picon sizes 50x30, 70x53, 100x43, 220x88 (ZPicons), 300x130, 400x160 (ZZPicons), 400x170 and 417x250.
- The options of a colour and of the mirror effect show only when they are used; every option has its own
  description.
- Remove a white background: logos on white (often the logos of IPTV providers) become transparent logos and get
  the background, mirror and glass of the style.
- Dark logo parts light: black and dark grey text and outlines of a logo turn white on a dark background (or on the
  dark skin); coloured parts and logos with a white panel of their own stay as they are.

Channel overview
- MENU opens a menu: choose a picon for the channel (every picon of the folder with a preview, service reference
  picons with the names of their channels, the list starts at the most alike name, YELLOW: another picon folder,
  e.g. of another set), load the logos of IPTV channels, save all picons in another name format.
- Logos for IPTV channels of Xtream Codes providers: the channel logo of the provider (one request per provider
  account for all its channels), saved as the service reference picon in the picon style. Only for channels without
  picon, or for the selected channel. The account is not written to the log. One logo may take at most 15 s and
  2 MB; EXIT stops at once. Wikimedia logos in a size Wikimedia no longer serves are loaded in the next standard
  size.

Fixes
- Only new and changed picons did not work with the picon server: the plugin asked with the time of the file plus
  one second (If-Modified-Since), the server (nginx) answers "not modified" only for the exact time, so every
  picon was loaded again on every download.
- Picon remover *Delete all picons*: the set marker, the version list and `missing_picons.txt` go too; before, the
  update of the picon folders loaded the whole set into the emptied folder again.

## 2.7.4 - 2026-12-06

Picon sources
- Group *picons/picons*: the 9 PiconBrowser sets (100 / 220 / 400 px, light or dark transparent, dark blue).
- Group *PiconsUpdater*: its 220x132 transparent logos. Logos are found by service reference and channel name.
- SNP sets for several countries: a channel the set names otherwise (`comedycentralhdgermany`, `rtl2hd` for
  RTLZWEI HD, `13thstreethd`) gets its picon, saved with the name the receiver looks for.

Picon style (own screen with a before / after preview, the preview picon can be chosen, on / off switch)
- Background templates of the PiconsUpdater and a mirror effect, only for transparent picons.
- Picon size: scale the picons to 100x60 ... 500x300.
- Fewer colors with pngquant (much smaller files, installed on request).
- Size and style in one pass, about 5 times faster; the log shows what was done for every picon and how long it took.

Update of the picon folders
- Every picon folder the plugin downloaded a set into (also the picon paths of openATV, each with its own set and
  style) gets the new and changed picons of its set: BLUE / *Update the picon folders now* or regularly with the
  Scheduler of openATV (function *PiconManager: update the picon folders*).
- The main screen says when the set of the folder has a newer version in the list.
- Free space check before a download.

Screens
- BLUE *More*: channel overview, remove unused picons, picon style, bouquets, update of the picon folders, each with
  an explanation.
- Channel overview: size, color depth and file size of the picon; opens much faster.
- The bouquet filter is shown in the main screen; RED goes through every picon path of the image.
- Own skin names, so skins with screens of the old class names (MetrixHD) do not hide the new widgets.

Fixes (code review)
- FAT / exFAT drives: a picon is never removed under another spelling of its name (`ProSieben.png` / `prosieben.png`).
- Picon remover: the picons of channels hidden by parental control stay.
- Channel overview conversion: a picon another channel copies is not overwritten first; keys are off while it runs.
- Failed downloads (no connection, server error, drive full) are no "not found" any more: the download is not
  complete then, and the Scheduler tries again.
- Logo name lists are loaded again after a failed load and after 6 hours.
- A picon that could not get the style is loaded again next time; a picon with a background of its own keeps it
  when it is scaled; no temp files are left behind.
- The folder update never stays "running" after an error; callbacks after a screen was closed do nothing.
- Logo names with a path are ignored; only the symlinks of a deleted picon are removed; If-Modified-Since on FAT.

Translations: Polish, Dutch and French new, Italian completed.

## 2.7.3 - 2026-12-05

- Channel overview: every channel with its picon, the service reference and the picon set; copy, paste and delete
  picons, save all picons in another name format (service reference, SNP, VTi name).
- Channels sharing a picon get a symlink instead of a copy; channels without picon are listed in
  `missing_picons.txt`.
- The download window can be hidden (GREEN), the progress bars show the percent.
- Picon folder of openATV's single-path mode: the folder the picon renderer uses.
- Main screen: plugin name and version, framed preview picon, last download below it, progress below the filters.
- EPG sets / clears the standard picon, INFO / HELP shows all keys.

## 2.7.2 - 2026-12-04

- Settings: exclude IPTV channels, exclude radio channels, include channels hidden by parental control, download
  all picons of the set, download only new and changed picons (If-Modified-Since, set marker `.piconmanager_set`).
- Choice of the bouquets whose channels get picons.
- The picon set the folder holds is marked as installed; date of the last download.
- Picon remover: delete all picons, or move removed picons to the subfolder `removed`.
- Folder selection: create a new folder.
- Debug log, color buttons scaled with the skin.

## 2.7.1 - 2026-10-07

- PiconManager.pot regenerated and the German translation completed; English texts corrected.

## 2.7.0 - 2026-10-07

- Service name picon sets (SNP): picons are looked up by SNP name like the picon renderer does; new setting how
  SNP picons are saved (service reference or SNP name).
- Download window with progress bar and cancel; one connection per download thread (about 3.5 times faster);
  temporary files and PNG check, no broken picons after errors.
- By-name sets: the name list is loaded again, better name matching, no sibling logos.
- Picon remover: symlinks handled correctly, used picons found like the picon renderer does, question before
  deleting.
- Several crashes fixed (channel selection cancelled, number keys before the list was loaded, filters with
  "Not older than X days").

## 2.6.0 - 2025 / 2026

Recode by Lululla (Belfagor2005), recode date 2025-03-28, posted as "PiconManager (mod) V 2.5-r5" (2025-05-02),
version string 2.6-r0 (2025-05-11); first tag v2.6.0 when the plugin got its own repository
(oe-alliance-plugins/PiconManager, 2026-04-01).
- Progress bar on download, download and counter fixed.
- Show picons on OK (setScale(1) in the preview), picon path set and saved.
- Remove unused picons.
- Skin fixes, case-insensitive checks, symlink handling, special characters checked.
- Without the `six` module (Python 3 only), crash fixes (2025-10).

## 2.5 - 2022-06-21 ... 2025-05

- 2.5-r0 (2022-06-21, Oberhesse, build 2022-06-17): `piconnames.py` -
  by-name picons that do not follow the VTi spelling are found (umlauts, `+` / `&`, without HD / region suffix, base
  logo of regional channels such as WDR or NDR); the name list is read once before the download. IPTV channels
  (4097:1...) are looked up as 1:1..., references with a name (`#SERVICE 1:0:19:...::ZDF`) work; a local picon
  under the short name (`zdf.png` for `ZDF HD.png`) keeps its name. Added to oe-alliance-plugins by jbleyel
  (Python 3).
- 2.5-r1 (2022-08-16, MrServo): imports cleaned up, the deprecated `twisted.web.client.downloadPage` / `getPage`
  replaced.
- 2.5-r2 (2023-01-04, MrServo): crash on OK fixed, the count of the picons not found is shown after the download
  (0 without errors); crash on an invalid folder fixed (2023-01-15).
- 2.5-r3 (2023-08, MrServo): code improvements, wrong path building reverted.
- 2.5-r4 (2024-04-05, MrServo): timeout for the internet access; German translation updated (2025-05).

## 2.4 - 2016-11-29

V2.4-r0 (code date 2016-11-03), the version in the VTi image until 2022. openATV 6.5 (Python 3, 2020) had only the
old 2.2 package in its 3rd-party feed, which does not run there; from 2022 on 2.4-r0 ran on openATV 7.1 again (crash
on OK there).
- Filter "Not older than X days" for the picon sets.
- Standard picon also for by-name sets.
- IPTV services: the picon name without the stream URL.
- List of the picons not found (`/tmp/picon_dl_err`, debug setting).
- The second picon server (piconmanager.de) removed.
- 2017-08-01: port for DreamOS (zombi): DreamOS skin, picon folders /media/usb|sdcard|network/piconpool and /data;
  otherwise the functions of 2.4.
- 2022-01-07: added to oe-alliance-plugins with a Python 3 fix by jbleyel; 2022-01-08 crash fixes by MrServo;
  settings opened with MENU.

## 2.3 - 2016-10-18

- Sets of by-name picons (picon name = channel name) can be downloaded.
- 2016-07-23: setting for the synchronisation with the second server.

## 2.2 - 2015-03-29

V2.2-r0, part of the VTi image from 2015-04-03 on.
- Picon sets of picons.vuplus-support.org (and piconmanager.de) with groups, filters by creator, size and color depth.
- Preview: random picon of the set (OK) or the standard picon of a chosen channel (INFO).
- Download of the picons of the bouquet channels into a picon folder of the chosen drive; select or create the folder.
- Keys 1 / 3, 4 / 6, 7 / 9 for creator, size and color depth, CH+ / CH- for the group.

## Before 2.2

The plugin by einfall, from 12/2014 on continued by NaseDC, shadowrider and plnick as "PiconManager by VTi"; in the
feeds of VTi and openATV.

- V2.1-r0 ... r2 (2015-02-15 / 16, mostly plnick): creator, size and color depth also with the number keys,
  standard picon chosen from the channel list, new package lists, safer picon upload for the uploaders; error of the
  channel key fixed. Skins with a screen of their own for the plugin need the new widgets `creatorname` / `creator`,
  `sizename` / `size`, `bitname` / `bit`.
- V2.0-r0 (2015-02-08, shadowrider and plnick): two picon servers (vuplus-support.org and piconmanager.de of
  Tekram3456, kept in sync): when the chosen one is not reachable, the other one is used; server also chosen with OK
  (packages loaded without a restart), debug log on / off, filters stay on CH+ / CH-, German translation adapted.
  Picon uploaders put a 00_picon_info.txt with the date of the last update in its first line into their package.
- V1.1-r0 (2015-01-20): server move to the web space of Tekram3456.
- V1.0-r0 / r1 (2015-01-14 / 17): settings (MENU) with filters for size, color depth and creator, kept with
  "remember"; standard picon (EPG / INFO) without a restart, shown when the set has it, OK shows more random picons;
  message "Server temporarily unavailable", more translations; crash with empty lists and on GREEN fixed; new
  key icons for HELP, MENU, INFO and CH+ / CH- (maggy).
- V0.2-r2 ... r4 (2015-01-06 ... 12): new picon packages (Kabel BW), version shown, better search in "show group",
  update error fixed.
- 2015-01-04: online again with new web space (sponsored by logos2), new URL.
- 2014-12-26, r2 ... r4 (shadowrider): picon sets limited to a satellite position / provider (CH+ / CH-), standard
  picon (INFO / EPG) to compare the sets, help; picon folder saved, the new version replaces the old one.
- 2014-12-24 / 25: the HTTP access to the old picon server was blocked (2014-12-21); with the consent of einfall,
  NaseDC and shadowrider rebuilt the plugin for a new server: first IPK "PiconManager by VTi" (0.1), preview always
  shown, list cached; crash on DMM receivers on exit fixed. In the openATV feed from 2014-12-26.
- 2014-08-15: einfall's PiconManager as a beta (2014-08-16 translation German / English and small changes of the
  look, 2014-08-20 slider of the skin adapted): downloads the picons of the channels
  from picon packages that volunteers keep up to date (sets of Stefanbenno6, Linuxlover2012 and others); RED drive,
  GREEN download, YELLOW / BLUE choose / create the folder, OK preview, CH+ / CH- group, HELP.
