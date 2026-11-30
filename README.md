<p align="center"><img alt="Cobblemon Ranger" src="curseforge/art/banner.png"></p>

<p align="center"><img alt="NeoForge 1.21.1" src="https://img.shields.io/badge/NeoForge-1.21.1-d8402f?style=for-the-badge&labelColor=141826"> <img alt="Cobblemon 1.8.4+" src="https://img.shields.io/badge/Cobblemon-1.8.4%2B-3c8cdc?style=for-the-badge&labelColor=141826"> <img alt="Client and server" src="https://img.shields.io/badge/Side-Client%20%2B%20Server-5be07a?style=for-the-badge&labelColor=141826"> <a href="https://github.com/Zepto-Dev/Cobblemon-Ranger"><img alt="Source on GitHub" src="https://img.shields.io/badge/Source-GitHub-f2c14e?style=for-the-badge&logo=github&labelColor=141826"></a></p>

**Cobblemon Ranger** brings the Capture Styler from *Pokémon Ranger* to [Cobblemon](https://www.curseforge.com/minecraft/mc-mods/cobblemon). Instead of throwing a Poké Ball, you right-click a wild Pokémon and draw loops around it until it trusts you. Your new friend fights beside you, clears the way with field moves, and then heads back home.

Befriend Alphas and legendaries in multi-stage boss captures, rescue Pokémon in trouble, take missions from village Rangers, and work your way from Rank 1 to Legendary Ranger.

<p align="center"><img alt="" src="curseforge/art/divider.png"></p>

<p align="center"><img alt="The Capture" src="curseforge/art/header-capture.png"></p>

Right-click a wild Pokémon with a styler and the capture screen opens. Hold left click and draw loops around the Pokémon to fill its friendship gauge. If the Pokémon or one of its attacks touches your line, the line breaks and your styler loses energy.

- Every type attacks its own way: charges, projectile bursts, shockwaves and eruptions.
- The arena matches where the Pokémon stands: meadows, forests, beaches, snow, caves, the Nether and more.
- Rarer, higher-level Pokémon move faster, attack more often and need more loops.
- Original capture music and a victory jingle, in a note block style (can be turned off in the client config).

<p align="center"><img alt="Capturing an Eevee" src="curseforge/screenshots/capture.gif"></p>

<p align="center"><img alt="Boss Captures" src="curseforge/art/header-bosses.png"></p>

Alpha Pokémon and legendaries don't give up easily. Their captures come in stages, **2 for an Alpha and 3 for a legendary**, marked by red notches on the gauge. Each time you pass a notch the Pokémon shields itself for a moment, then comes back faster and harder. You never fall back below a notch you've passed.

- **Alphas** use their type's attacks, made stronger. Befriending one gives the reward a battle would, plus double styler XP.
- **Legendaries** have signature attacks of their own: Groudon opens fissures, Kyogre sends a tidal wave with one gap to slip through, Lugia fires a beam, Darkrai darkens the arena, Mewtwo raises a barrier that breaks loops drawn too close, Latios and Latias circle with mist balls, and more. Watch for the warning before each one.
- Boss attack sets are data-driven (`data/<namespace>/ranger_bosses/*.json`), so datapacks can add more.

<p align="center"><img alt="A legendary boss capture" src="curseforge/screenshots/page/03-legendary-boss.png"></p>

<p align="center"><img alt="Legendary signature attacks" src="curseforge/screenshots/page/04-legendary-attacks.png"></p>

<p align="center"><img alt="An Alpha boss capture" src="curseforge/screenshots/page/05-alpha-boss.png"></p>

<p align="center"><img alt="Poké Assists" src="curseforge/art/header-assists.png"></p>

During a capture, your friends and Partner Pokémon appear in a bar under the arena. Click one, or press its number, to call for help. Every type has its own effect:

| Type | Assist | Type | Assist |
|---|---|---|---|
| Normal | Line gets 50% longer | Flying | Blows attacks away, pins the target in a whirlwind |
| Fire | Ring of flames traps the target | Bug | Sticky web holds the target |
| Water | Blow a bubble, flick to launch it | Psychic | Slows the target and its attacks |
| Grass | Tall grass slows the target | Ghost | Target cowers in a corner |
| Electric | Recharges your styler | Dark | Target can't see your line |
| Ice | Strokes become ice walls; box it in to freeze it | Poison | Gauge fills by itself |
| Ground | Next loop becomes quicksand | Fairy | Next loops count double |
| Rock | Next stroke becomes a boulder wall | Dragon | A big burst of friendship |
| Fighting | Blocks the next hit and stuns the target | Steel | Line can't break for a while |

Type matchups matter: super effective assists are stronger, resisted ones weaker, and immune targets ignore them.

<p align="center"><img alt="A Charmander Poké Assist" src="curseforge/screenshots/page/02-poke-assist.png"></p>

<p align="center"><img alt="Friends and Partner" src="curseforge/art/header-partner.png"></p>

- **Friend Pokémon.** Every Pokémon you capture joins your party as a temporary friend. It battles with you, then heads home after your next battle or after it helps with an assist or field move. Friends can't be put in the PC or traded.
- **Partner Pokémon.** Send out one of your own Pokémon and use the styler on it to make it your Partner. It follows you, helps with field moves without leaving, and has a Poké Assist 50% stronger than a friend's. You charge it by drawing 10 loops, carried over between captures.

<p align="center"><img alt="Field Moves" src="curseforge/art/header-field_moves.png"></p>

There's **one field move for every type**. A friend or your Partner of that type can do it, and so can any Pokémon that knows a matching move. Right-click a target with your styler, or **sneak and right-click** to open the move picker.

| Move | Type | What it does |
|---|---|---|
| Cut | Grass | Cuts plants, vines and webs, or fells a whole tree |
| Rock Smash | Fighting | Breaks cobblestone, stone and sandstone |
| Surf | Water | Rides across water, or puts out fires |
| Dig | Ground | Tunnels through dirt, sand and gravel, and unearths suspicious blocks |
| Burn | Fire | Melts ice and snow, lights campfires and candles |
| Freeze | Ice | An ice path across water, or cools lava |
| Headbutt | Normal | Shakes a tree for sticks, saplings, fruit, and sometimes a Pokémon |
| Stone Edge | Rock | Shapes stone like a stonecutter |
| Outrage | Dragon | Breaks obsidian, deepslate and other hard rock |
| Telekinesis | Psychic | Flips a lever, button, bell or door from afar |
| Tailwind | Flying | Speed boost for 30 seconds |
| Flash | Electric | Lights up the dark for 2 minutes |
| String Shot | Bug | A silk bridge across a gap, or a ladder up a wall |
| Spook | Ghost | Scares hostile mobs away |
| Snatch | Dark | Takes the item a hostile mob is holding |
| Magnet | Steel | Pulls dropped items and XP to you |
| Decompose | Poison | Turns dropped bones, flesh and plant scraps into bone meal |
| Charm | Fairy | Calms angry mobs and makes farm animals fall in love |

<p align="center"><img alt="The field move picker" src="curseforge/screenshots/06-field-move-picker.png"></p>

<p align="center"><img alt="Cut felling a tree" src="curseforge/screenshots/07-field-move-cut.png"></p>

<p align="center"><img alt="Rescue Events" src="curseforge/art/header-rescues.png"></p>

Every 45 to 75 minutes, a wild Pokémon near you gets into trouble. A chat message tells you where, and a column of sparkles only you can see marks the spot. Free it with the right field move before it escapes on its own:

| Trap | Field move |
|---|---|
| Rubble | Rock Smash (Fighting) |
| Vines | Cut (Grass) |
| A ring of fire | Surf (Water) |
| Ice | Burn (Fire) |
| A sand mound | Dig (Ground) |
| Hostile mobs | Spook (Ghost), or fight them off |

The freed Pokémon joins you as a friend. Rescue missions from Rangers bring the next event within 5 minutes, and server owners can change the timing or turn rescues off.

<p align="center"><img alt="A Pokémon trapped by fire" src="curseforge/screenshots/08-rescue-event.png"></p>

<p align="center"><img alt="Ranger Browser" src="curseforge/art/header-browser.png"></p>

Right-click the air with your styler to open the **Ranger Browser**. It lists every species you've befriended, with a gold α for the ones you befriended as Alphas. New species give styler XP, and milestones at 10, 25, 50 and 100 species give Ranger points.

The **Guide** tab explains every feature with illustrated pages that unlock as you discover them.

<p align="center"><img alt="The Ranger Browser" src="curseforge/screenshots/10-ranger-browser.png"></p>

<p align="center"><img alt="The Ranger Guide" src="curseforge/screenshots/11-ranger-guide.png"></p>

<p align="center"><img alt="Ranger HQ and Missions" src="curseforge/art/header-hq.png"></p>

Look for a **Ranger HQ** house in plains, desert, savanna, snowy and taiga villages, or craft a Ranger HQ Terminal. Rangers are villagers who work there. Use your styler on one to be offered a mission: befriend certain Pokémon, use field moves or assists, rescue trapped Pokémon, battle with friends, or deliver supplies.

- Missions pay emeralds, styler XP and Ranger points, and sometimes an upgrade module.
- Ranger points raise your **rank from 1 to 10**, which unlocks harder missions and new Ranger Signs.
- Rangers level up from Novice to Master as you complete their missions, unlocking new trades.
- The **HQ Terminal** installs styler upgrades, recharges your styler and shows your current mission.

<p align="center"><img alt="A mission offer" src="curseforge/screenshots/12-mission-offer.png"></p>

<p align="center"><img alt="The Ranger HQ Terminal" src="curseforge/screenshots/13-hq-terminal.png"></p>

<p align="center"><img alt="Ranger Signs" src="curseforge/art/header-signs.png"></p>

Press **G** with a styler in your inventory and draw a sign in one stroke to call a legendary Pokémon for help. A new sign unlocks at every rank:

| Sign | Shape | Rank | Effect |
|---|---|---|---|
| Celebi | Circle | 1 | Plants nearby grow |
| Suicune | Wave | 2 | Heals you and your party |
| Entei | Triangle | 3 | Cooks dropped items nearby |
| Raikou | Lightning bolt | 4 | Wild Pokémon nearby glow, shinies are named |
| Latios | V | 5 | Flies you home |
| Groudon | M | 6 | Clears the weather |
| Kyogre | Spiral | 7 | Brings rain |
| Cresselia | Crescent | 8 | Ends the night |
| Darkrai | Star | 9 | Brings the night |
| Rayquaza | S, drawn upwards | 10 | Launches you into the sky |

Weather and time signs have long cooldowns, per player and shared across the server, so nobody can keep flipping the weather.

<p align="center"><img alt="Drawing the Darkrai Sign" src="curseforge/screenshots/14-ranger-sign.png"></p>

<p align="center"><img alt="Stylers and Upgrades" src="curseforge/art/header-stylers.png"></p>

- **16 colours.** Craft a styler from a glass pane, two iron ingots, redstone and a dye. Craft it with another dye to recolour it without losing upgrades.
- **Energy** is the styler's durability. It refills by 1 every 8 seconds while you carry it, with redstone at an anvil, or at an HQ Terminal. Stylers never break.
- **Styler levels.** Captures, missions and new Browser entries give XP. Each level up to Lv. 20 adds energy, line length and loop power, and raises the highest level of Pokémon you can capture (Lv. 15 at first, 5 more per level).
- **Upgrade modules** (Energy, Line, Power) turn up in dungeon, temple, mineshaft and other structure chests, and every village HQ chest holds one or two. Install them at the HQ Terminal, up to Lv. 5 each. JEI and EMI show the recipes.

<p align="center"><img alt="All 16 stylers and the upgrade modules" src="curseforge/screenshots/15-stylers.png"></p>

<p align="center"><img alt="Compatibility" src="curseforge/art/header-compat.png"></p>

| | |
|---|---|
| **Minecraft** | 1.21.1, NeoForge |
| **Requires** | [Cobblemon](https://www.curseforge.com/minecraft/mc-mods/cobblemon) 1.8.4 or newer, [Kotlin for Forge](https://www.curseforge.com/minecraft/mc-mods/kotlin-for-forge) |
| **Install on** | Client and server |
| **Recipe viewers** | JEI and EMI show styler upgrade recipes and info pages (optional) |
| **Config** | `cobblemonranger-server.toml`: recharge rate, capture level cap, mission and sign cooldowns, boss captures, rescue timing. `cobblemonranger-client.toml`: capture music and volume, Browser on right-click |
| **Datapacks** | Legendary boss attacks (`ranger_bosses`) and rescue species (`ranger_rescues`) |
| **Fabric** | Not supported |

<p align="center"><img alt="FAQ and Credits" src="curseforge/art/header-faq.png"></p>

**Do I keep the Pokémon I capture?** No. Captured Pokémon are friends who help for a while and then go home, like in *Pokémon Ranger*. Make one of your own Pokémon your Partner for a companion that stays.

**Can I use this in a modpack?** Yes, go ahead.

**Commands:** `/ranger friends`, `/ranger release`, `/ranger partner [clear]`, `/ranger mission [abandon]`, `/ranger rank`. Operators also get `/ranger setrank` and `/ranger rescue`.

**Found a bug?** Report it on [GitHub](https://github.com/Zepto-Dev/Cobblemon-Ranger/issues).

*Cobblemon Ranger is a fan-made add-on, not affiliated with Nintendo, Game Freak, Creatures, The Pokémon Company or the Cobblemon team. This mod was made with the help of AI. The code, textures and music were written or generated with AI assistance, then directed, play-tested and picked by the author. The textures are drawn and the music is composed by scripts, not copied from any Pokémon game. Source code on [GitHub](https://github.com/Zepto-Dev/Cobblemon-Ranger) under the MIT licence.*

## Building

Requires Java 21. Run `./gradlew build`; the jar ends up in `build/libs`. `./gradlew runClient` starts a dev client
with Cobblemon and Kotlin for Forge loaded (`-Pwith_jei` or `-Pwith_emi` adds a recipe viewer).

Textures, structures and music are generated by the scripts in `tools/` (for example `python3 tools/item_textures.py`
or `python3 tools/music.py`). The CurseForge page lives in `curseforge/`; edit `curseforge/description.md` and run
`python3 tools/curseforge_html.py` to rebuild `description.html` and this README.
