# Picon style templates

Backgrounds and glass effects for the picon style of the PiconManager. The plugin loads them from this folder
(`https://raw.githubusercontent.com/oe-alliance-plugins/PiconManager/main/templates/`) when a style uses them; they
are not part of the plugin package. A file is loaded once while enigma2 runs.

- `backgrounds/`: the picon background (scaled to the picon size, the logo is placed on it).
- `glass/`: a glass effect laid over the finished picon (transparent PNG).

New files here need an entry in `BACKGROUNDS` / `GLASSES` of `src/PiconManager/piconstyle.py`.

## Credits

### PiconsUpdater templates

From [gigablue-support-org/templates_PiconsUpdater](https://github.com/gigablue-support-org/templates_PiconsUpdater)
(`picon_backgrounds/`, `picon_foregrounds/`), by svox1 and mike-99; harmony and mirror glass by stefanbenno6.

| File | Key in the plugin |
|---|---|
| backgrounds/black.png | black |
| backgrounds/black_silver_3D.png | black_silver_3D |
| backgrounds/blue.png | blue |
| backgrounds/blue_elegance.png | blue_elegance |
| backgrounds/carbon.png | carbon |
| backgrounds/carbon_2.png | carbon_2 |
| backgrounds/dark.png | dark_silver_3D |
| backgrounds/darkgrey.png | darkgrey |
| backgrounds/espresso_glow.png | espresso_glow (from psd/black.psd, 500x300) |
| backgrounds/glossy.png | glossy |
| backgrounds/grey.png | grey |
| backgrounds/h900.png | petrol_glow |
| backgrounds/harmony_bg.png | harmony |
| backgrounds/lightgrey.png | lightgrey |
| backgrounds/mb.png | mb |
| backgrounds/mirror_glas.png | mirror_glass_wave |
| backgrounds/mirror_glass_bg.png | mirror_glass, mirror_glass_clean |
| backgrounds/red.png | red |
| backgrounds/reflection.png | reflection |
| backgrounds/transparent.png | transparent |
| backgrounds/transparent_frame.png | transparent_frame |
| backgrounds/transparent_glossy.png | transparent_glossy |
| backgrounds/white.png | white |
| glass/harmony.png | harmony |
| glass/mirror_glass.png | mirror_glass |

### E2_Piconizer graphics

From [kiddac/E2_Piconizer](https://github.com/kiddac/E2_Piconizer) (GPL-3.0), by kiddac and the designers named in
the original file names (gioppygio, huminator, mmark) renamed to say what they show.

| File | Original file |
|---|---|
| backgrounds/grey_waves.png | backgrounds/default.png |
| backgrounds/dark_light_beam.png | backgrounds/gioppygio-1.png |
| backgrounds/black_glass_edge.png | backgrounds/glass-edge.png |
| backgrounds/black_blue_glow.png | backgrounds/huminator-1.png |
| backgrounds/dark_mesh.png | backgrounds/mmark-1.png |
| backgrounds/dark_smoke.png | backgrounds/mmark-2.png |
| glass/soft_wave.png | glass/mirror-glass.png |
| glass/slant.png | glass/mmark-1.png |
| glass/curve.png | glass/mmark-2.png |
| glass/corner_shine.png | glass/q-shine.png |
| glass/straight.png | glass/straight.png |
| glass/swoosh.png | glass/swoosh.png |

### PiconManager backgrounds

Made for the PiconManager (computed, no photo or graphic of others in them), same license as the plugin.

| File | Key in the plugin |
|---|---|
| backgrounds/anthracite_spotlight.png | anthracite_spotlight |
| backgrounds/copper_spotlight.png | copper_spotlight |
| backgrounds/gold_spotlight.png | gold_spotlight |
| backgrounds/silver_spotlight.png | silver_spotlight |

### Free picon sets

The backgrounds of free picon sets, taken from their picons with the background extraction of the picon style
(MENU "Background from the picons of a folder...", `src/PiconManager/setbackground.py`) and scaled to 500x300.

| File | Key in the plugin |
|---|---|
| backgrounds/blue_waves.png | blue_waves |
| backgrounds/dark_stone_frame.png | dark_stone_frame |
| backgrounds/film_strip_light.png | film_strip_light |
| backgrounds/film_strip_stars.png | film_strip_stars |
| backgrounds/neon_frame.png | neon_frame |

### GioppyGio picon sets

The backgrounds of the picon sets of GioppyGio, renamed to say what they show.

| File | Picon set |
|---|---|
| backgrounds/black_shine.png | Elegant-Nero |
| backgrounds/brushed_steel.png | Silver |
| backgrounds/dark_wood_aurora.png | Egami |
