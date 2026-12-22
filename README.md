

# <p align="center">PiconManager Plugin for Enigma2 (E²) ![GitHub repo size](https://img.shields.io/github/repo-size/oe-alliance-plugins/PiconManager.svg)</p>

**Picon Manager by VTi**

Download picons (channel logos) for the channels of your bouquets directly on the receiver - no PC, FTP or manual copying needed.

The plugin reads the picon sets offered on [picons.vuplus-support.org](http://picons.vuplus-support.org/), the logo sets of [picons/picons](https://github.com/picons/picons) (as the PiconBrowser builds them) the logos of the PiconsUpdater and the SNP logos of [OwnerPlugins/logos](https://github.com/OwnerPlugins/logos) (Lululla), shows a preview of every set and loads exactly the picons your channel lists need into the picon folder of your choice (internal flash, USB stick, HDD, ...).

## Features

- **Many picon sets:** sets of different creators, sizes (e.g. 100x60, 220x132, 400x240) and colour depths (8 / 32 bit), for satellite, cable and terrestrial reception. Filter the list by group, creator, size, colour depth and age; the set your picon folder holds is marked as *installed*.
- **Preview:** a picon of the selected set is shown before you download it - a random one (OK shows another one) or always the picon of a channel you choose (INFO), so the sets are easy to compare.
- **Only what you need:** loads the picons of the channels in your bouquets - all bouquets or the ones you choose, with or without IPTV and radio channels, including channels hidden by parental control. Optionally the whole set (new channels of a later scan have their picon at once).
- **Only new and changed picons:** a second download of the same set only fetches what changed on the server, with one request for the file list of the set instead of one request per picon.
- **All picon name formats:** service reference picons (`1_0_19_...png`, found by every image), service name picons (SNP, e.g. `daserste.png`), UTF-8 service name picons (utf8snp, e.g. `das erste.png`, found first by openATV) and VTi by-name picons (e.g. `Das Erste.png`). IPTV channels without ids (bouquets made from m3u lists) get their picon under the channel name, never under the service reference name they all share. By-name sets are matched to your channel names even with other spelling, umlauts, accents or HD suffixes. How name picons are saved is your choice in the settings.
- **Remove unused picons:** the picon remover lists the picons no channel of your bouquets uses and deletes them or moves them to the subfolder `removed`. You choose whether the picons of all bouquets are kept or only those of the channels the download uses.
- **Bouquet picon editor** (RED, or BLUE / More): every channel of your bouquets with the picon your receiver shows for it (size, colour depth, file size, orbital position and provider), channels without picon in red (OK jumps to the next one). Copy the picon of one channel and save it for another one, also from another picon folder, or delete the picon of a channel. MENU: choose a picon for the channel (list with preview, also from another picon folder), load the logos of IPTV channels of Xtream Codes providers (in the picon style). Grouped by bouquets (EPG, CH+/CH- jump between bouquets), grid view (0), only channels without picon or only odd picons (YELLOW). MENU also searches the picon of the channel in all sources (set of the folder, PiconBrowser, PiconsUpdater, OwnerPlugins), gives one picon the picon style, loads a picture of your own (USB ...) and undoes the last changes; BLUE there chooses a picon style for this one picon. Optionally also in the menu of the channel list (starts at the marked channel) or the extensions menu, and it can switch to the channel under the cursor. Picons saved in the editor are own picons: downloads and folder updates keep them.
- **Symlinks:** a picon several channels share (a by-name picon saved with the service reference of each channel) is saved once, the other channels get a symlink to it. Drives without symlinks (FAT) get copies.
- **Missing picons:** after a download the channels the set has no picon for are listed in `missing_picons.txt` in `/etc/enigma2/PiconManager/folders/<picon folder>` (the picon folder holds only picons).
- **Logo sets:** group *picons/picons* with the sets of the PiconBrowser (100 / 220 / 400, light or dark transparent, dark blue; new sets of the PiconBrowser show up by themselves) group *PiconsUpdater* with its 220x132 transparent logos and group *OwnerPlugins* with the SNP logos of Lululla (about 40000, mostly 220x132 transparent). The filter "Not older than X days" leaves the logo sets in the list. Logos are found by service reference and by channel name, so they work for every image.
- **Picon style:** a screen with a before / after preview gives the picons a background (the templates in [`templates/`](templates/README.md) from the PiconsUpdater and E2_Piconizer, a colour or PNG files of your own in `/etc/enigma2/PiconManager/backgrounds`), a mirror effect and a glass effect (only transparent picons, the logo without its transparent edges; picons with a background of their own stay as they are), rounded corners, removes a white background, turns dark logo parts light, scales them to another picon size (50x30 ... 500x300, e.g. 70x53, 220x88, 400x160 or 417x250) and saves them with fewer colors (pngquant, much smaller files). The style is given while downloading.
- **Text picons:** channels no source has a logo for (feeds, small regional channels, IPTV without a logo) get their name as a picon, in the picon style - one channel or all channels without picon in the bouquet picon editor (MENU), or by themselves after a download (picon style "Create text picons": only for missing picons). With "Create text picons: yes" a download makes a complete set of text picons for all channels instead of loading the picons of the set (own picons are kept). A later download replaces a text picon when the set has a picon for the channel. Font (fonts of your own too), colour, bold / italic, underline, outline, shadow, upper case, lines and size are options of the picon style.
- **Assign an unused picon:** in "Remove unused picons" BLUE makes an unused picon the picon of a channel (the most alike channels first, or search).
- **Background of a picon set:** the picon style takes the background of a set from its picons (MENU "Background from the picons of a folder...") and keeps it as a graphic of your own - new picons in the look of a set that is no longer updated.
- **Other name format:** More *Rename the picons into another name format ...* renames the picons of the picon folder into another name format (service reference, SNP, utf8snp or VTi name); own picons keep their mark.
- **Back up and restore:** More: the picons of the picon folder into a ZIP file or a folder - as they are or under the names of another name format (for another image), optionally with CSV lists of the channels with and without picon, or only these lists (text or CSV, also for all channels of the channel list) - and *Load / restore picons* from a backup, any archive of picons (zip, tar.gz / .xz / .bz2 / .zst, ipk / deb picon packages, 7z, rar) or a source of your own (address or path, also written on the PC into `/etc/enigma2/PiconManager/sources.txt`, one per line, `Name | address` for a name in the list): all picons or only those of the channels of your bouquets, saved in your name format. Own picons stay as they are; undo in the bouquet picon editor.
- **Checked picons:** every downloaded picon must be a whole PNG with a picture size; a picon that broke off is loaded again, a broken one is left out.
- **Update available:** when picons of the set of the picon folder changed on the server, the main screen says how many.
- **Update all picon folders:** every picon folder the plugin downloaded a set into (also the several picon paths of openATV, each with its own set) gets the new and changed picons of its set in its style - with BLUE / *Update the picon folders now* or regularly with the Scheduler of openATV (*Menu > Timers > Scheduler*, function *PiconManager: update the picon folders*).
- **SNP sets for several countries:** a channel the set names otherwise (`comedycentralhdgermany`, `rtl2hd` for RTLZWEI HD, `13thstreethd`) still gets its picon, saved with the name your receiver looks for.
- **Picon folders:** without a chosen folder the plugin takes the folder the image shows its picons from. YELLOW lists all picon folders of the receiver (with count, drive and set). More *Tidy up the picon folders* merges several folders into one (the same picture twice is no question, for another picture with the same name you choose), renames the others to `<folder>.merged-<date>` and can undo it; front display folders (`piconlcd`) stay apart, `picon_lcd` can be renamed to `piconlcd`. More *Move the picon folder to another drive* moves a folder (e.g. out of the full flash) to `picon` / `piconlcd` on another drive, with its set and settings, and can be undone the same way.
- **Picon check:** More *Check the picons* shows why the image shows no picon for channels (wrong folder, broken link or picture, file names it can never find, VTi names, moved channels) and repairs what can be repaired; MENU in the bouquet picon editor checks one channel.
- **Free space and drive check:** shows the free space of the picon drive, warns when the drive is not mounted and asks before a download that does not fit.
- **Languages:** English, German, French, Italian, Dutch, Polish, Spanish, Turkish, Russian, Ukrainian, Czech, Slovak, Hungarian and Greek.

## Usage

Open *PiconManager* in the plugin browser. Select a set in the list and press GREEN to download it.

| Key | Function |
|---|---|
| OK | Show another preview picon of the set |
| GREEN | Download the picons of the selected set |
| RED | Bouquet picon editor |
| YELLOW | Picon folder: automatic (the folder of the image), the picon folders of the receiver, a new or any other folder |
| BLUE | More: bouquet picon editor, remove unused picons, picon style, bouquets, name format, back up, load / restore, update the picon folders |
| MENU | Settings (filters, download, remover, log) |
| EPG | Choose / clear the channel of the preview picon |
| CH+ / CH- | Next / previous group |
| 1 / 3 | Previous / next creator |
| 4 / 6 | Previous / next size |
| 7 / 9 | Previous / next colour depth |
| INFO / HELP | All keys |

The picons are shown by the picon renderers of your skin (infobar, channel list, EPG). The plugin uses the picon folder the image shows its picons from until you choose another one (YELLOW). After a download into a new folder, set the same folder as picon path of the image if it does not find it by itself (common paths: `/usr/share/enigma2/picon`, `/media/usb/picon`, `/media/hdd/picon`).

## Changelog
All versions since the first one in 2014: [CHANGELOG.md](CHANGELOG.md) (German: [CHANGELOG.de.md](CHANGELOG.de.md)).

## Github status
[![Build](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/buildbot.yml/badge.svg)](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/buildbot.yml)
[![Lint Status](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/pylint.yml/badge.svg)](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/pylint.yml)
[![Ruff Status](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/ruff.yml/badge.svg)](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/ruff.yml)
[![Build Status](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/compile.yml/badge.svg)](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/compile.yml)
[![AUTOTAG](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/autotag.yml/badge.svg)](https://github.com/oe-alliance-plugins/PiconManager/actions/workflows/autotag.yml)


[![Plugin Version](https://img.shields.io/github/v/tag/oe-alliance-plugins/PiconManager?label=Latest%20Version&color=darkviolet)](https://github.com/oe-alliance-plugins/PiconManager/tags)
[![Latest Release](https://img.shields.io/github/release-date/oe-alliance-plugins/PiconManager?label=From&color=darkviolet)](https://github.com/oe-alliance-plugins/PiconManager/releases/latest)
[![Github last commit](https://img.shields.io/github/last-commit/oe-alliance-plugins/PiconManager)](https://github.com/oe-alliance-plugins/PiconManager)
[![GitHub Activity](https://img.shields.io/github/commit-activity/y/oe-alliance-plugins/PiconManager.svg?label=commits)](https://github.com/oe-alliance-plugins/PiconManager/commits)
[![GitHub Activity](https://img.shields.io/github/commit-activity/m/oe-alliance-plugins/PiconManager.svg?label=commits)](https://github.com/oe-alliance-plugins/PiconManager/commits)

## SonarCloud status
[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Vulnerabilities](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=vulnerabilities)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Security Rating](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=security_rating)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Bugs](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=bugs)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Code Smells](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=code_smells)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Duplicated Lines (%)](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=duplicated_lines_density)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Reliability Rating](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=reliability_rating)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Maintainability Rating](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=sqale_rating)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)
[![Lines of Code](https://sonarcloud.io/api/project_badges/measure?project=oe-alliance-plugins_PiconManager&metric=ncloc)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)

[![SonarQube Cloud](https://sonarcloud.io/images/project_badges/sonarcloud-light.svg)](https://sonarcloud.io/summary/new_code?id=oe-alliance-plugins_PiconManager)

---

### 📜 License Information [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

This is free software; you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation

This plugin is released under GPLv3. See [LICENSE](https://www.gnu.org/licenses/gpl-3.0.html#license-text) for full details.

<img width="120" height="58" alt="GPLv3_Logo svg" src="https://github.com/user-attachments/assets/67d32b0a-2a44-4fa9-a972-202daf28808e" />

---

### 🤝 Contributing & Contact

PiconManager is created by users for users and we welcome every contribution. There are no highly paid developers. There are only users who have seen a problem and done their best to fix it. This means PiconManager will always need the contributions of users like you. How can you get involved?

For questions or feedback, feel free and please open an issue or contribute with a Pull Request!

Pull requests are very welcome for:
- **Coding:** Developers can help by fixing a bug, adding new features, Integration improvements, Feature enhancements
- **Localization:** Translate into your native language.
- **Helping users:** Our support process relies on enthusiastic contributors like you to help others.

Your contribution is very welcome! Follow these steps:

1. 🍴 Fork this repository
2. 🔄 Create a branch for your feature
3. 💻 Make your changes
4. ✅ Commit using conventional messages
5. 📤 Push to your branch
6. 🔍 Open a Pull Request

Enjoy and help us improve it today. :)

### 🚨 Disclaimer

The project author is not responsible for how this software is used by others. It is not intended to be used for accessing or distributing copyrighted materials without authorization.
Users are solely responsible for determining the legality of their actions.

This repository has no control over the streams, links, or the legality of the content provided by the different hosts (including all mirror sites). It is the end user's responsibility to ensure the legal use of these streams, and we strongly recommend verifying that the content complies with all applicable laws, including copyright laws and regulations of your countrys jurisdiction before use.

---

### 🤝 Contributing Details

For detailed contributing guidelines including testing procedures and AI policy, please see [CONTRIBUTING.md](https://github.com/oe-alliance-plugins/.github/blob/main/docs/CONTRIBUTING.md).

---

⭐️ If you find this plugin useful, please give it a star on GitHub!
Thanks! ❤️ 💞 💖 ❤️‍🔥 💗
