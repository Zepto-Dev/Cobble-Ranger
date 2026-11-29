# CurseForge page

Everything needed for the Cobblemon Ranger project page on CurseForge (and Modrinth, which takes the same Markdown).

| File | Where it goes |
|---|---|
| `summary.txt` | **Summary** field |
| `description.md` | **Description**, with the editor switched to Markdown (also works as-is on Modrinth) |
| `description.html` | Same description as HTML, for the WYSIWYG editor's source view |
| `logo.png` | **Project avatar** (400×400) |
| `screenshots/*.png`, `screenshots/capture.gif` | **Images** tab (1920×1080) |
| `art/` | Banner, section headers and divider used inside the description |
| `screenshots/page/` | Capture-screen shots cropped to the styler, used inside the description |

The description loads its images from `raw.githubusercontent.com/.../main/curseforge/...`, so they show up once this
folder is on `main`. To host them on CurseForge instead, upload them in the Images tab and swap the URLs.

Suggested settings: categories *Adventure and RPG* and *Addons*, loader NeoForge, game version 1.21.1, required
dependencies **Cobblemon** and **Kotlin for Forge**.

## Layout

Modelled on the big Cobblemon add-on pages (Mega Showdown, PokeNav, Radical Cobblemon Trainers): a banner header,
a row of badges, a short pitch, then one image header per feature with text, a table where it helps, and screenshots
under it, ending with compatibility and an FAQ/credits block. The banner and headers are drawn in the capture
screen's own look (the red styler bezel with its three status lights) using Minecraft's font:

    python3 tools/curseforge_art.py --jar <minecraft 1.21.1 client jar> --bg <capture screenshot at GUI scale 2> --box 160,240 --flip
    python3 tools/curseforge_html.py [--preview /tmp/preview.html]

The client jar is only read for the font. ModDevGradle keeps one at
`~/.gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar`.

## Screenshots

All are real in-game captures from a dev client (Cobblemon 1.8.4, NeoForge 21.1.265) on a headless display, with
[Toast Control](https://www.curseforge.com/minecraft/mc-mods/toast-control) blocking toasts. Toast Control is not a
dependency of the mod. Capture-screen shots were taken at 960×540 (GUI scale 2) and scaled up 2× with no smoothing,
so the pixel art stays sharp.

| File | Shows |
|---|---|
| `capture.gif` | Looping an Eevee through to "Capture Complete!" |
| `01-capture-minigame.png` | Drawing a loop around an Eevee |
| `02-poke-assist.png` | Charmander's Fire assist trapping a Bulbasaur (super effective) |
| `03-legendary-boss.png` | Lugia's signature beam in stage 2 of 3 |
| `04-legendary-attacks.png` | Lugia's projectile burst in stage 1 |
| `05-alpha-boss.png` | An Alpha Growlithe shielding at its stage notch |
| `06-field-move-picker.png` | The field move picker wheel |
| `07-field-move-cut.png` | The Partner Bulbasaur felling a tree with Cut |
| `08-rescue-event.png` | A Bunnelby trapped in a ring of fire, with the sparkle beam |
| `09-rescue-freed.png` | Surf putting the fire out and the Bunnelby joining as a friend |
| `10-ranger-browser.png` | The Ranger Browser |
| `11-ranger-guide.png` | The Guide's Boss captures page with the new 2× art |
| `12-mission-offer.png` | A Ranger offering a mission next to an HQ Terminal |
| `13-hq-terminal.png` | Installing an upgrade at the HQ Terminal |
| `14-ranger-sign.png` | Drawing the Darkrai Sign |
| `15-stylers.png` | The creative tab with all 16 stylers, the modules and the terminal |
| `16-jei-upgrades.png` | JEI's Ranger HQ Terminal upgrade recipe |

### Shots worth retaking by hand

The automated client renders at a low frame rate on a CPU-only display and has a short render distance, so these
would look better taken in a normal game (F1 hides the HUD, F2 saves a screenshot):

1. **A wide scenic banner shot**: your Partner and a couple of friends in a nice biome at golden hour, HUD hidden.
   It could replace the arena in the banner or sit just under it.
2. **The village Ranger HQ house** from outside, with the Ranger villager at the door.
3. **A Kyogre tidal wave or Groudon fissure** mid-attack (warning stripes visible).
4. **Ice assist walls** boxing a Pokémon in, and the Water bubble assist launching.
5. **String Shot** silk bridge over a ravine, and **Freeze** making an ice path across a river.
6. **Rayquaza Sign** launch: the view from high in the sky while gliding.
7. **A Ranger Browser** with a few dozen species filled in and an Alpha stamp.
8. **The other rescue traps** (rubble, vines, ice, sand mound) in their natural biomes.
9. **Surf** riding across a lake at sunset.
