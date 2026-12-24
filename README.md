# X-Men 2 Plus

**English** | [Português](README.pt-BR.md)

A mod for X-Men 2: Clone Wars on the Mega Drive / Genesis. You can switch X-Men in the middle of a stage, the picture is widescreen, the game saves, and the characters move faster. Version 0.19 beta.

![Cyclops' beam crossing the 400-pixel picture](imagens/tela-larga.png)

**[Download the mod (x-men-2-plus.bps)](../../raw/main/patches/x-men-2-plus.bps)**

**The mod was made for the Genesis Plus GX Wide core in RetroArch, with CPU Speed at 500%.** That's the setup to use. [How to play](#how-to-play) shows where to set it.

The file is 19 KB and holds only the changes. To play, you need your own X-Men 2: Clone Wars ROM.

This is my fourth mod, after [Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus), [Zero Tolerance Plus](https://github.com/lordraphaelfox/zero-tolerance-plus) and [The Immortal Plus](https://github.com/lordraphaelfox/the-immortal-plus).

- [What's new in 0.19](#whats-new-in-019)
- [What the mod changes](#what-the-mod-changes)
- [How to apply the mod](#how-to-apply-the-mod)
- [How to play](#how-to-play)
- [What's missing and what can go wrong](#whats-missing-and-what-can-go-wrong)
- [How the mod was made](#how-the-mod-was-made)
- [The tools](#the-tools)
- [Building the mod from source](#building-the-mod-from-source)
- [Credits and license](#credits-and-license)

## What's new in 0.19

These are the changes since 0.17.

- **You can hold the switch button early.** Hold it while you're blinking from a hit, attacking or in the air, and the faces open as soon as the switch is allowed. Letting go before that cancels it.
- **The camera waits longer when you crouch.** It takes a full second to look down, up from half a second, and each attack restarts the count. Crouching to dodge a shot no longer makes the picture jump.
- **Magneto aims with the camera.** Hold A or B and a direction, and the camera looks that way. When he flies up or down, it keeps looking there until he changes direction or lands.
- **Hold down while falling** and the camera shows what's below, with any X-Man.
- **Black side borders in the ending and the credits.** The widescreen edges used to repeat bits of the text, mirrored.

And these came between 0.14 and 0.17.

- **The last stage no longer freezes with two players.** In 0.14 the picture could stop for 8 seconds to a minute when you got there, depending on the CPU speed. It was the mod's fault.
- **The X-Man who comes in no longer hides behind the scenery.** After a switch, a death or player 2 joining, the new one could walk behind walls and machines for the rest of the stage, in seven of them. The switch was dropping a flag the stage gives the player.
- **Magneto flies with C.** Jump, then press C again in the air and hold it.
- **Magneto's energy ball crosses the screen.** It goes on while you hold A and blows up when you let go, or at the edge of the picture. He can throw it in the air too.
- **Widescreen turns on every time.** With the core's Frameskip on auto, the game could start in 4:3 with garbage on the sides.
- **Lighter on the emulator.** At 500% CPU speed, each frame takes 29 to 44% less time to emulate. I measured that on my PC.

To update, apply the new `.bps` to the original ROM, not to one that already has the mod.

## What the mod changes

### The team

- **Switch X-Men at any time.** Stand still for half a second, hold the button and a row of faces opens on top of the screen. The selection screen between stages is gone.
- **No lives.** Each X-Man has his own health, shared by both players. When one dies, you pick another. When they all die, the stage starts over with everyone back. Finishing a stage also brings everyone back.
- **Magneto** joins after Avalon, like in the original.
- **Player 2 joins on any stage** by pressing START, and leaves through the pause menu. In the original he could only come in during Siberia or on the selection screen.
- **The full-health DNA** also revives the first X-Man who died.

![The row of faces, with Psylocke in play](imagens/troca.png)

### Picture and speed

- **Widescreen.** 400 pixels on the Genesis Plus GX Wide core, with enemies, the HUD and the bosses adjusted to it. The same ROM runs in 4:3 on the regular core.
- **A new camera.** It shows more of the side you're facing. Hold up or down to look that way, on the ground or while falling, and it drops ahead of you in long falls.
- **Two players at 60.** The original updates the game 30 times a second with two players. Here it's 60, at the same game speed. When the CPU can't keep up it goes back to 30 for a while.
- **Broken sprites with overclock, fixed.** Above 300% CPU speed, the original could send a half-built sprite list to the screen.

### Movement

- **Dodge.** Y on a 6-button controller jumps back. On a 3-button controller, tapping a direction twice dashes forward. Both are invincible for a moment.
- **Jumps.** A short tap gives a short jump. You can still jump just after leaving a ledge, and pressing C just before landing also counts.
- **Double jump** at any point in the air for Nightcrawler, Psylocke and Wolverine.
- Attacks can be cancelled into a jump or a walk, and everyone gets to full speed sooner.

### Powers and balance

| X-Man | What changed |
|---|---|
| Beast | double damage |
| Cyclops | charges twice as fast, and the beam reaches the edge of the screen or the first wall |
| Gambit | charges twice as fast, jumps 25% higher and got back an idle animation the original never plays |
| Nightcrawler | teleports through walls and floors, and goes back to safe ground if he gets stuck |
| Psylocke | jumps 25% higher, and the sword does 3 damage, up from 2 |
| Wolverine | heals 4 times faster, up to the same 3 bars |
| Magneto | jumps 25% higher, flies in 8 directions while you hold a second C in the air, and his energy ball goes as far as the edge of the screen |

The large DNA gives 4 bars, up from 3. Tusk has half the health. The electric doors in the first Sentinel stage stay open longer. To reach the secret Magneto clone in the last stage, you just walk through the wall.

### Save

The game saves at the start of every stage after Siberia, in one slot. To go back to it, pause in Siberia in a one-player game and press A, B or C on CONTINUE. If you play through Siberia instead, that's a new game, and it saves over the old one on the next stage.

## How to apply the mod

You'll combine two files: your ROM and the `.bps` from this repository. The ROM has to be this one:

| | |
|---|---|
| Name | X-Men 2 - Clone Wars (USA, Europe) |
| Size | 2 MB (2,097,152 bytes) |
| CRC32 | `710BC628` |
| MD5 | `b687660446f6e49dfd465cd0ef9f0bc3` |
| SHA-1 | `61409e6cf6065ab67d8952b891d8edcf47777193` |

The result has 2,162,688 bytes, CRC32 `8C8BA9D1` and MD5 `fb536a526f01f74d15a384ebc452fbe0`. Please don't ask for the ROM in the Issues. It isn't here and it won't be.

### In your browser

1. Download [x-men-2-plus.bps](../../raw/main/patches/x-men-2-plus.bps).
2. If your ROM is in a `.zip`, extract it first.
3. Open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Under **ROM file**, pick your ROM.
5. Under **Patch file**, pick the `.bps`.
6. Click **Apply patch** and keep the file it downloads. That's the modded game.

If you get a checksum error, your ROM isn't the one in the table. Compare the CRC32.

### On Windows, with Flips

1. Download [Flips](https://github.com/Sir-Walrus/Flips) and open it.
2. Click **Apply Patch**, pick the `.bps`, then the ROM.
3. Save it under a new name so you keep the original ROM.

## How to play

I play on [RetroArch](https://www.retroarch.com/) with the **Genesis Plus GX Wide** core. Other emulators and real hardware haven't been tested.

1. In RetroArch, go to **Online Updater > Core Downloader** and get Genesis Plus GX Wide.
2. Open the ROM with that core.
3. In the core options, set **CPU Speed** to **500%**.

At 500% and at 400%, the tests hold 60 updates a second in all 23 stages, with one or two players. The one exception is a dip of about a second in a stage of the clone factory. At 100% the game runs, but it can slow down in the heavier stages. The original does that too.

| Button | What it does |
|---|---|
| Hold Z (6 buttons) or START (3 buttons) | opens the row of faces. Left and right choose, and letting go confirms |
| Tap START | pause |
| Y (6 buttons) | dodge backwards |
| Same direction twice (3 buttons) | dash forward |
| C again in the air, held, with Magneto | fly |
| Hold A with Magneto | energy ball. Letting go blows it up |
| START on controller 2 | player 2 joins |

The switch only opens when you've been on the ground for half a second without walking, attacking or charging, and not while you're blinking from a hit. If you hold the button too early, the faces open when the wait is over. Right after a switch you can switch again, as long as you haven't done anything.

With two players, player 2's faces open at the bottom of the screen. Each X-Man can only be with one player.

![Psylocke and Wolverine in Bani Maza](imagens/coop.png)

## What's missing and what can go wrong

- What changed in 0.18 and 0.19 was checked with the automated tests. Two-player games need people playing them most of all.
- In the escape from the Sentinel complex, if Nightcrawler teleports back past a barrier that has already closed, the other X-Men can't get through. The countdown runs out and the stage starts over.
- In crowded scenes the wide picture shows more sprites, so some of them flicker.
- The random pick in Siberia depends on the save. If your emulator doesn't keep the save file, you'll get the same X-Man every time you turn the game on.
- The tests don't climb the tower in the last stage on foot. They place the X-Man in front of each clone.

Found something else? Open an [Issue](../../issues) with your emulator, the core, the stage, the X-Man and what happened. If you want to change the code, send a pull request.

## How the mod was made

I'm not a programmer. Like my other mods, this one is an experiment in using AI. I don't want to make money from it. I want to trade knowledge and share the fun with people who played these games.

Claude wrote the code, through Claude Code. I decided what the game should be, played it and said what was wrong.

### The numbers

| | |
|---|---|
| Time up to version 0.14 | 2 days, December 14 and 15, 2026 |
| Conversations with Claude up to 0.14 | 12, counting the one that published it |
| Mod code | 5,933 lines of assembly, plus what the scripts generate |
| Automated tests | 24 |

### 1. Someone had already mapped the game

crabsmack published [a complete disassembly](https://github.com/crabsmack/xmen2disasm) of the game, with 3,621 named functions, and [a PC port](https://github.com/crabsmack/xmen2-pc) whose notes list every place where the screen width matters. That saved days. The mod's code is ours, but it was written with that map open.

### 2. The glitch that only shows up with overclock

With the emulator's CPU speed turned up, sprites came out broken. To find out why, Claude ran the same stage with the same buttons at several speeds and compared memory and picture, step by step. From 100% to 300% they were identical. At 400%, half of the Siberia screens were different.

The game waits for the gap between two frames by asking the video chip. The interrupt that sends the sprites comes a little later. With a faster CPU, the game starts rebuilding the sprite list before it has been sent. Now it waits for the interrupt to finish.

### 3. What I found by playing

- **Always Gambit.** Siberia is supposed to start with a random X-Man, and I always got Gambit. The original picks him using a counter that varies on a console, but on an emulator it gives the same number at every boot. Now the pick changes with a number kept in the save.
- **Cyclops' beam looked like a staircase.** The longer beam repeats the middle piece of the drawing, and each copy came out a little higher or lower than the last.
- **"Everybody jumps less."** The variable jump was cutting normal presses. It now only cuts a real tap.
- **Stuck after the first Sentinel boss.** I had put Nightcrawler behind the boss and blamed the teleport. It was the camera. The original turns it off when the last X-Man dies, because the stage is going to reload. In the mod you come back in the same stage, and the camera stayed off.

That last one led to a sweep through all 23 stages, with a robot that plays, dies and switches. It found more places that counted on that reload, and they're fixed. It also found a bug from the original: Deathbird could fly off after a low dive and never come back.

The lessons from all four mods are in [docs/lessons.en.md](docs/lessons.en.md). The method for changing a game without its source code is in the [Urban Strike Plus README](https://github.com/lordraphaelfox/urban-strike-plus#how-the-mod-was-made). The instructions Claude reads in this project are in [CLAUDE.md](CLAUDE.md), in Portuguese.

## The tools

Made for this project, in the [ferramentas](ferramentas) folder.

| Tool | What it does |
|---|---|
| `mdtest.py` | Runs the game with no window, presses buttons, reads memory and saves the screen |
| `mdtrace.py` | Shows which code writes to an address and which parts run |
| `mdghidra.py` | Drives Ghidra from the command line |
| `mdpatch.py` | Assembles the new code, applies it to the ROM, makes the `.bps` and runs the tests |
| `mdis.py` | Shows the instructions in a stretch of the ROM |
| `mdpar.py` | Finds matching functions in two games |
| `mdtool.py` | Reads the ROM header, fixes the checksum, compares files and exports graphics |

Made by other people, and there'd be no mod without them.

- [xmen2disasm](https://github.com/crabsmack/xmen2disasm) and [xmen2-pc](https://github.com/crabsmack/xmen2-pc), by crabsmack: the map of the game
- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) and [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulation
- [MAME](https://github.com/mamedev/mame): debugging
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) and [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): reverse engineering
- [AS](https://github.com/flamewing/asl-releases): assembler
- [Flips](https://github.com/Sir-Walrus/Flips) and [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches

The full list is in [docs/ferramentas.md](docs/ferramentas.md), in Portuguese. What we found inside the game is in [NOTES.en.md](projetos/x-men-2/NOTES.en.md).

## Building the mod from source

You only need this to change the code. It takes Windows, Python 3.10 or newer and git. The code comments are in Portuguese.

1. Get the tools.

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Put your ROM in `roms\X-Men 2 - Clone Wars (USA, Europe).bin`.

3. Generate the files that contain game data. They aren't in the repository. These scripts make them from your ROM.

   ```powershell
   python projetos\x-men-2\patch\gerar_raio.py
   python projetos\x-men-2\patch\gerar_titulo.py
   python projetos\x-men-2\patch\gerar_rostos.py
   python projetos\x-men-2\patch\gera_bolsoes.py
   ```

4. Build and test.

   ```powershell
   python ferramentas\mdpatch.py projetos\x-men-2 --testar
   ```

The game comes out at `projetos\x-men-2\build\x-men-2-plus.bin`, with the CRC32 of the result given above.

## Credits and license

Mod by SteveMauCarater, 2026, with code written by Claude, from Anthropic.

- **crabsmack**, for [xmen2disasm](https://github.com/crabsmack/xmen2disasm) and [xmen2-pc](https://github.com/crabsmack/xmen2-pc) (MIT): the map of the game, the list of places that depend on the screen width, and the value that brings back Gambit's idle animation. The function names in `simbolos.inc` come from there, and [the license notice](projetos/x-men-2/LICENSE-xmen2disasm) goes with them.
- **BillyTime! Games**, for [X-Men 2 SRAM - Wall Warp](https://www.romhacking.net/hacks/8110/), which showed the point in the collision code that lets Nightcrawler through walls.

The mod, the text and the images that are mine are under [CC BY-NC-SA 4.0](LICENSE). You can modify and republish them, with credit and without selling. The tools in the `ferramentas` folder are under [MIT](ferramentas/LICENSE).

X-Men 2: Clone Wars was developed by Headgames and published by Sega in 1995. On the title screen, the mod's credit takes the line that named Headgames, so here's theirs. This project has no connection to them, to Sega or to Marvel.
