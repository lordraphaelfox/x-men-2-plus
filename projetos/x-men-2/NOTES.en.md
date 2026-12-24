# X-Men 2: Clone Wars

English translation of [NOTAS.md](NOTAS.md). The code comments are in Portuguese.

## Base ROM

- No-Intro file: `X-Men 2 - Clone Wars (USA, Europe).zip` (from `C:\Roms`, imported into `roms/`)
- CRC32: 710BC628   SHA-1: 61409E6CF6065AB67D8952B891D8EDCF47777193
- Size: 2 MiB ($000000-$1FFFFF), no SRAM declared. Region JEU. Serial GM MK-1550 -00.
- Entry point $1F43AE (Sega's ICD_BLK4), VBlank $1F4860 and HBlank $1F4870 (stubs that call the pointers at
  `$210/$214/$218`). The header checksum matches ($A1A3). Initial stack $FFC518.
- **Public disassembly: there is one, complete and documented.** `crabsmack/xmen2disasm` (MIT, 2026): reassembles the
  cartridge byte for byte, 3621 named and commented functions, a RAM map (`src/ram.asm`) and notes
  (`docs/NOTES.md`). The port `crabsmack/xmen2-pc` (MIT; its engine is PolyForm Noncommercial) documents
  widescreen, 2P at 60 fps and what had to change. Cloned into `ref/` (outside git). See "Third-party
  material" at the end.

## Engine facts

- Compiled with Apple MPW C 3.3: `link a6` functions, arguments on the stack, result in d0.
- **A5 = $000200, fixed.** Globals are `-d(a5)` = `$FF0200 - d` (`-$3BBC(a5)` = `$FFC644`); `+d(a5)` is the
  jump table at `$220 + 8i` (`jsr $4ACA(a5)`). In Ghidra, RAM address minus $10200 = offset.
- **Object pointers are signed**: the game compares `$FFFFEAA8`, not `$00FFEAA8` (`lea -$1758(a5)`).
  Passing `pea ($FFEAA8).l` to `Player_SetCharacter` made the game treat P1 as P2 (found in the swap
  experiment; use `pea (-$1758,a5)` or a short address).
- Objects have a vtable at +0 (class). Classes by "slots" (+$12 Init, +$26 TakeDamage, +$3E Activate,
  +$4A Update, +$52 Kill...). Player = XPLAYER ($F0 bytes).
- **There is no title screen with a menu**: power on and it drops into Siberia, playing a randomly picked X-Man; with no input the
  level ends (~frame 1380) and the logos, title and demos follow. Any button takes over control.
  START, after the intro, **pauses** (tests use B to get in).
- Planes 64x32 cells (512x256 px): A at VRAM $E000, B at $0000, window $D000, sprites $F000, H-scroll
  $F400 (reg. $9011; `VDP_InitRegs`).

## RAM (68000, $FF0000-$FFFFFF)

Names from xmen2disasm; "checked" = read in `mdtest` (2026-12-14) with the expected behavior.

| Address | Size | What it is | How I found it |
|---|---|---|---|
| FFEAA8 | $F0 | player 1 object (`g_Player1`); vtable +0 = the character's class | ram.asm; checked (vtable changes with the character) |
| FFE9B8 | $F0 | player 2 object (`g_Player2`); vtable 0 until P2 joins | ram.asm; checked |
| obj+$08 / +$0C | long | x / y in the world in 24.8 (`>> 8` = pixel) | mdtest: object dump walking right (goes up with the camera) |
| obj+$68 | word | health: $700 at birth, max $900; HUD bars = (v-1)>>8 + 1 | ram.asm; checked (drops from $700 to $200 taking damage in Siberia) |
| obj+$9D | byte | 0 = player 1, 1 = player 2 (where it reads the controller from) | Player_SetCharacter; experiment |
| obj+$9E | word | charge meter (2nd HUD bar), up to $20 | XPlayer_UpdateCharge |
| obj+$5C / +$6C | long/word | current state / wait until the next | the disasm's NOTES; dump |
| obj+$90 | long | flags: 4 double jump used, 8 jumped, $800 meter full ... | the disasm's NOTES |
| obj+$8C | long | pointer to the "character record" (damage, jump, gravity; see ROM) | NOTES; IPS diffs |
| FFC644 | byte | P1's character: 0 Beast 1 Cyclops 2 Gambit 3 Nightcrawler 4 Psylocke 5 Wolverine 6 Magneto, $FF out | ram.asm; checked. **Writing only the index does not swap the class** (test: the vtable stays the same) |
| FFC645 | byte | P2's character | same |
| FFC958 / FFC956 | word | lives P1 / P2 (9 in a new game; 8 with the first one in play) | ram.asm; checked |
| FFC66C / FFC66A | word | health carried from one scene to the next (P1 / P2) | Game_SceneLoop |
| FFCC64 | word | **current scene** (index into `g_SceneTable`, list below) | ram.asm; checked |
| FFCC66 | word | frames until the scene ends (0 = not ending) | Scene_EndAfter; checked |
| FFC93E | byte | scene written directly: the scene loop does not add 1 (the select turns on) | Game_SceneLoop; test |
| FFC66E | word | scene to resume after the post-death select | Game_SceneLoop |
| FFCC5E | long | game frame: +1 per pass (+2 in 2P) | ram.asm; checked |
| FFC7DC | word | **level loop counter** (+1 per pass of `Level_FrameLoop`; zeroed on load). Measures slowdown and freezes | ram.asm; checked: 60/s in 1P, 30/s in 2P |
| FFC7F0 | long | VBlank counter | checked |
| FFC7F8 | byte | "VBlank happened": in 2P the loop waits on it (half pace) | the port's NOTES |
| FFC920 | byte | players present and alive (recounted every pass) | checked |
| FFC922 | byte | **double step**: 1 with two alive; objects move 2 steps and the loop waits 2 VBlanks | `Level_FrameLoop` $1FA176; checked |
| FFC646 | byte | Siberia intro in progress | ram.asm |
| FFC5A2 | word | progress flags ($10 heal, $20 99 lives, $40/$80 prev./next scene, $200 invincible... in the pause) | Pause_HandleInput |
| FFCD72 / FFCD70 | word | camera x / y (top-left corner; center = +$A0 / +$70) | ram.asm; checked |
| FFC770/72, FFC76C/6E | word | camera limits x min/max, y min/max (targets at FFC768/6A, FFC764/66) | ram.asm; checked (Siberia: x 0..8000) |
| FFCC4A | long | CAMERA object (tracking: `Cam_TrackPlayer` $16136E, `Cam_TrackBoth` $16103C) | ram.asm |
| FFC73E / FFC73A / FFC738 | word | scroll of plane A x, plane B x, plane B y | ram.asm |
| FFCC5A/58/5C/56 | word | spawn window (left -128, right 448, top -128, bottom 352, relative to the camera) | ram.asm; checked |
| FFCC48/46/44/42 | word | activation window (-90, 410, -40, 304) | checked |
| FFCC52/50/54/4E | word | "out of view" window (-256, 576, -256, 480) | ram.asm |
| FFCD5A | long | object pointer table (slot 0 = P1, 1 = P2, then the level's) | checked (Siberia: $FF5012, 22 slots) |
| FFEE0E | word | how many slots | checked |
| FFEE0A | long | storage of the level's objects ($C2 bytes each) | checked ($FF5072) |
| FFC924 / FFC928 | long/word | spawn records (14 bytes) / count | ram.asm |
| FFEE10 | byte | narrow map streaming (1 = normal margin) | ram.asm |
| FFC7CA / FFC7C8 | word | P1 / P2: buttons held this frame (bits 0-3 UDLR, $10 B, $20 C, $40 A, $80 START, $100 Z, $200 Y, $400 X) | ram.asm |
| FFC7DA / FFC7D8 | word | P1 / P2: buttons pressed now | ram.asm |
| FFFA58 / FFFA5A | word | raw controller read at VBlank ($4000 = 6 buttons, $8000 = no controller) | ram.asm |
| FFE226 | $280 | sprite table in RAM, sent to VRAM $F000 every VBlank | ram.asm |
| FFC7C7 | byte | **mod RAM** (`MOD_SEGURA`): bit 7 = the last 2P pass overran the frame; bits 0-6 = passes that still stay in double step. Alignment byte after the 7 action masks (`g_ActionButtonMasks` FFC7C0, indices 0-6): no access in the disasm; sentinel $5A intact in the 23 2P levels, on a death and in 9000 frames with no input | disasm; sentinel (2026-12-14) |
| FFC7F4 | byte | `g_FrameUpdated`: `VDP_FrameUpdate` (V-int) already did this frame's work; `VDP_WaitVBlank` zeroes it. The step 1 fix waits on it | ram.asm; overclock hunt |
| FFC7F6 | byte | `g_VBlankFrameDone`: the DMA queue was sent in this V-int | ram.asm |
| FFC7EC | long | `g_VBlankHook`: the V-int's system hook; $0000531A (= `$511A(a5)`) is `VDP_FrameUpdate` | Sys_InitGameVideo; checked |
| FFE4B6 | byte | `g_DmaFlushReq`: the loop turns it on at the end of the pass (sprite table and DMA queue ready); the V-int sends and zeroes it | ram.asm; overclock hunt (differed in RAM at 100%) |
| FFE4B8 | word | `g_VdpReg1`: copy of VDP register 1 ($40 screen on) | ram.asm |
| FFC646 | byte | `g_SiberiaIntro`: **only with it on does P2 join in the middle of the level** (`Player2_StartLife` returns 0 without it); outside Siberia, 2P only joins at the select | Player2_StartLife; test (P2's START in SentinelsD1 does nothing) |
| FFC94E | byte | redraw the HUD | ram.asm |
| FFC942 | byte | inside a level's loop (Player_SetCharacter only initializes the object with this on) | ram.asm |
| FFC6F2 | word | at the select: how many faces (6, or 7 with Magneto) | PlayerSelect_Run; checked |
| FFC6D8 / FFC6D4 | long | P1 / P2 cursor at the select (+$3C character, +$40 confirmed) | checked |
| FFE7AC / FFE8AE | obj | flux bomb and Magneto's globe (one of each, reused) | ram.asm |
| FFE95E | 3x$10 | Gambit's cards (not objects) | NOTES |
| obj+$E0..$EF | — | **mod RAM, only in Nightcrawler's object** (class $C6 bytes, player object $F0): +$E0 watch ($5A armed; Cyclops uses +$E0 as "beam active" 0/1, hence the magic value), +$E1 frames stuck, +$E2 long / +$E6 / +$E8 / +$EA word = +$94/+$98/+$9A/+$C0 from before the teleport, +$EC/+$EE word = x/y of where he teleported | XClimber/Nightcrawler GetSize; step 3 |
| FFE95E | 3x$10 | Gambit's cards: +0 x, +4 y (24.8), +8/+$A vx/vy, +$E type ($FF free) | NOTES; step 3 (measured) |
| obj+$44 | long | current animation (script; 0 = none). Magneto floating = `Tbl_MagnetoAnim` (long at `$200+$467A+2`); Gambit's idle wait = $1CEC6E | Magneto_AirSteer, XPlayer_StateStand |
| obj+$16/+$18, +$1E/+$20 | word | vx/vy and ax/ay (1/256 px per frame); +$20 is gravity in the air | Magneto_HoverDamp |
| obj+$D0, +$D4/+$D6 | long/word | Cyclops: beam record at the level (= instance +$14) and beam origin on screen; +$BC+$1C/+$1E probe x/y cut ($FFFF = no cut); +$E0 beam active | Cyclops_StartBeam/DrawBeam; step 3 |
| FFC76C/6E, FFC770/72 | word | camera limits (y min/max, x min/max): bottom of the level = y max + 224 | ram.asm; step 3 |
| FFCC36 | byte | `g_SolidMapIsBg`: the block probes use plane B's map (Siberia) | ram.asm |
| FFC77C/88/8E/92 | — | plane A block map: pointer, height and width in 32 px blocks, row table (plane B: FFC778/84/8A/86). Block: bit $4000 solid | ram.asm; `xm2.solido` |
| FFD030 | — | **is not free**: held $0330 at boot (BillyTime uses it as the flight flag). The experiment froze using it | experiment |

### Scenes (`g_SceneTable`, read at boot)

| Scene | Name | | Scene | Name |
|---|---|---|---|---|
| 0 | SiberiaB1 Blizzard | | 24 | CerebroScreen Savage |
| 1 | CerebroScreen Sentinels | | 25 | SavageC1 Jungle_1 |
| 2 | SentinelsD1 Exterior_1 | | 27 | SavageB1 Jungle_2 |
| 4 | SentinelsB1 Exterior_3 | | 29 | SavageA2 Perimeter_1 |
| 6 | SentinelsA1 CoolantCore | | 31 | SavageA3 Perimeter_2 |
| 7 | SentinelsB2 Exterior_Escape | | 33 | SavageA4 Chamber (Tusk) |
| 8 | CerebroScreen Avalon | | 34 | CerebroScreen Space |
| 9 | AvalonB1 Exterior | | 35 | SpaceB1 Maintenance_Shaft |
| 11 | AvalonB2 InnerShell | | 37 | SpaceA1 Space_Elevator |
| 13 | AvalonA2 Falling_Room | | 38 | CerebroScreen Clone |
| 15 | AvalonA3 Exodus | | 39 | CloneA1 Factory_Floor_1 |
| 17 | AvalonA4 Throne_Room (Magneto) | | 41 | CloneA2 Vertical_Corridor_1 |
| 18 | CerebroScreen BaniMaza | | 43 | CloneA5 BroodBoss |
| 19 | BaniMazaB2 Exterior | | 44 | FinalText |
| 21 | BaniMazaA1 Moving_Blocks | | 45 | Credits |
| 23 | BaniMazaA2 ApocalypseBoss | | 46 | Failure (game over) |
| 3,5,10,12,... | CerebroScreen PlayerSelect (between levels) | | 47 | PlayerSelect (after dying) · 48 LogoAndDemo |

- **Magneto unlocked**: `PlayerSelect_Run` uses the 7-face table when SCENE >= 18 (Cerebro BaniMaza,
  after Avalon); before that, if a player was Magneto, it picks 0-5 at random. There is no flag: it goes by the scene. Checked
  (`teste_fases.py`: 6 faces at the 1st select, 7 after Avalon).
- **Changing level through RAM** (checked in all 23): `SCENE = target - 1`, `FFC93E = 0`, `SCENE_END = 1`. The
  current scene ends on the next frame, the loop adds 1 and loads the target with the same X-Man and health restored
  ($700 if it was below). `QUADRO_FASE` keeps the old value until the level loads: wait for it to zero
  (`xm2.esperar_fase`). Do not write the scene with the level paused.
- Health and lives are **per player**, not per X-Man: you die, spend a life and go to the select (scene 47) with
  $700. With no lives: the player leaves; both with no life: Failure.

## ROM: routines and data

| Address | What it is | Note |
|---|---|---|
| $005466 | `Game_Main` | initializes and runs `Game_SceneLoop` forever |
| $005CC6 | `Game_SceneLoop` | runs the scenes; after each one: health -> FFC66C, spend a life, select or Failure. `$5DDE addq #1,SCENE` (hook of BillyTime's save) |
| $005C7C | `Game_ResetPlayers` | new game: 9 lives, nobody in play, scene 0 |
| $005FA2 | `Player_SetCharacter(class, player)` | **swaps the class of a living player in place** (Kill + Init at the same position, health $700, Activate). Basis of step 5 |
| $0060B0-$0061B8 | `Player1_Set*` / `Player2_Set*` | shortcuts per character (no Magneto) |
| $0061D0 | `Player_CharIndexOf` | class -> index 0-6 |
| $006242 | `Player1_StartLife` | new life in the middle of the level (same or random character), used by 2P's entry |
| $006386 / $006584 | `HUD_UpdateHealthBars` / `HUD_Redraw` | HUD |
| $006672 | `Player_CalcMaxTiles` | VRAM reserved per player = the largest tile set among the 7 (swap does not overflow VRAM) |
| $0656B0 | `PlayerSelect_Run` | select screen; 7-face table if SCENE >= 18 |
| $066F44 | `PlayerSelect_RunScene` | select after dying |
| $15CAA4 | `Pause_Check` | START: pause, or a player with life joins |
| $15C5D6.. | `Pause_HandleInput` | combinations in the pause (cheats by flag in FFC5A2) |
| $15D988 | `Obj_AllocPool` | the level's object table |
| $15E7FA / $15E55A | `Actor_Update` / `Actor_Draw` | object update and draw (screen x = (x>>8) - camera) |
| $15F95C / $15DB26 | `Spawn_InitRecords` / `Actor_SpawnRecInView` | spawning by window around the camera |
| $16103C / $16136E / $161816 | `Cam_TrackBoth` / `Cam_TrackPlayer` / `Cam_DefaultUpdate` | camera: 2P aims at the middle with a dead zone; 1P follows with special cases |
| $1F5F78 | `Cam_SetPos` | applies the limits and recalculates the scroll |
| $1F98A8 | `Level_Load` | loads a level; sets the spawn/activation windows (width constants) |
| $200000.. | mod code (`build/x-men-2-plus.lst`) | `PassoInicio`, `PassoFim`, `NovoWaitVBlank` (step 1); `DnaCheio`, `CargaPasso`, `AbreParedeClone` (step 2); `Raio_*`, `SondaRaio`, `MagnetoAr`/`Voar`, `AtravessaNC`, `ArmaNC`, `VigiaNC` (step 3) |
| $1FA124 | **`Level_FrameLoop`** (the level's main loop) | input, demo, objects, timers, sprites, DMA. `$1FA176 move.b d3,g_TwoPlayerStep`; `$1FA6C0` waits for the extra VBlank in 2P |
| $1FA6FE | `Level_Run` | fade, classes, loop, end |
| $1FDCCA | `Irq_VBlank` | reads controllers, counts, calls hooks `FFC7EC` (system) and `FFC7E8` (game) |
| $1FDC90 | `VDP_FrameUpdate` | once per frame: palette, scroll, DMA queue (sprites -> $F000) |
| $1FDC5C | `VDP_WaitVBlank` | waits for VBlank **by the VDP status VB bit, not by the V-int**: race with overclock (see "Overclock") |
| $1FDA56 | `Pad_Update` | button edges |
| $1F0A94 | `XPlayer_StateControl` | the player's central state: A special, B attack, C jump |
| $1F2306 | `XPlayer_Jump` | jump: vy from the character record (+$10) |
| $1F293A / $1F2AEA | `XPlayer_CanDoubleJump` / `XPlayer_DoubleJump` | double jump |
| $1F2126 | `XPlayer_UpdateCharge` | charge: +1 per step (2 in 2P) up to $20; `$1F2175` = the 1 |
| $1F1DEC | `XPlayer_TakeDamage` | damage to the player |
| $1F1D88 | `XPlayer_AddHealth` | +N bars, limited to 1..$900 |
| $1F3C7C | `XPlayer_StateHurt` | hurt state |
| $197A3C | `Wolverine_Update` | **regeneration**: `$197A64 move.w #$384,$C4(a4)` (900 frames between gains), `$197A6A cmpi.w #$300,$68(a4)` (only below 3 bars) |
| $1A757E.. | `Nightcrawler_StartTeleport` and states ($1A775E `StateTeleport`) | teleport: stops on touching a segment |
| $1CDB32 | `Magneto_AirSteer` | A in the air turns floating on/off |
| $1F8B42 | `Obj_CollideSegs` | collision with the floor/walls (hook of the Wall Warp at $1F8BAC) |
| $113D20 | `XNpc_TakeDamage` | damage to an enemy |
| $1177AA.. | `*PowerUp_Collect` | DNA: Segment +1, XPowerPlus +3 (`$1179AD` = 3), MondoPlus = full ($117AD6 `move.w #$900,$68(a4)`) |
| $05CF68 | `Tusk_Init` | health 30 at `$05CFA4` (word $001E); Tusk is in BaniMazaB2 |
| $0DCF58 | `Blast_StateStick` | `$0DCFA0 move.w #$3C,$6C(a4)`: what the Ultimate changes to "doors open for longer" |
| $182A16 | Beast's record ($5E bytes) | +0..7 attack strength |
| $1B9002 | Psylocke's record | +4 sword strength; +$E normal gravity |
| $1CD99C | Magneto's record | +$E gravity |
| $1CEE64 | Gambit's record | +$E gravity |
| $1E2CFC | `Cyclops_StartBeam` | beam: strength 1/2/4 by health and charge |

Character record (obj+$8C, $5E bytes, the disasm's `docs/NOTES.md`): +0..7 attack strength, +$C/+$E
gravity (jump released / normal), +$10 jump vy, +$12/+$14 speed/acceleration in the air, +$18 max. fall,
+$1C/+$1E walk, +$22 combo window, +$4E/+$50 double jump window, +$52 impulse.

## Measured behavior (2026-12-14, `testes/`)

- **Pace**: 1P = 60 logic passes per second; **2P = 30 on purpose** (double step, FFC922),
  not for lack of CPU: at 400% it is still 30. Real slowdown at 100% in 1P only in CloneA1 (min. 47/s),
  CloneA2 (41) and AvalonB1 (52); in 2P BaniMazaB2 and CloneA2.
- **Overclock (CPU Speed) 400% and 500%**: the game **does not speed up** (loop at 60/s in 1P, 30/s in 2P, tied to
  VBlank), **does not freeze** in any of the 23 levels (1800 frames each, 1P and 2P, script with attacks and
  jumps) nor in the no-input cycle (Siberia, logos, title, demos, 6000 frames); the 1P slowdown goes away
  (except CloneA2's valley, which shows up the same at 100/400/500%: it is a pause in the level's script, not CPU).
  Visual glitches were not measured (no images); nothing in RAM indicated any.
- **2P at 60 passes (experiment)**: `$1FA172 seq d3` -> `moveq #0,d3` (2 bytes) leaves the step single
  with two alive. At 400% and 500% the 23 levels run at a full 60/s (min. 59, only CloneA2's script
  valley), no crash; at 100% they run 37-60/s (slow, allowed). Experiment ROM outside the project.
- **Swapping X-Men in the middle of the level (experiment)**: hook at `$1FA16A` calling
  `Player_SetCharacter(class, g_Player1)` with the class from the jump table ($2B9A Beast, $2BA2
  Nightcrawler, $2BAA Psylocke, $2BB2 Wolverine, $2BBA Magneto, $2BC2 Gambit, $2BCA Cyclops; class =
  long at `$200 + jt + 2`). All 7 enter Siberia in the same place, load their tiles (900-2300 bytes of
  VRAM change), walk, jump, the loop goes on. Missing: the FFC644 index and the HUD do not update by themselves, and
  health goes back to $700 (the pool rewrites it).

## Overclock and 2P at 60 (step 1, 2026-12-14)

- **2P at 60 passes/s, same game pace**: hooks `PassoInicio` ($1FA16A, picks the step) and `PassoFim`
  ($1FA6AE) in `Level_FrameLoop` (constants `PASSADAS_2P` and `SEGURA_PASSO` in main.asm). Step 0 with two
  alive; **adaptive**: if `g_FrameTick` (FFC7F8) is on at the end of the pass, the V-int came during the bulk of
  it (the loop zeroes it before input and objects): the pass overran the frame. **Two in a row** overrunning
  put the game in the original's double step (30 x 2) for `SEGURA_PASSO` (90) passes; one alone does not (with just one, a
  one-off load dropped BaniMazaB2 and CloneA2 to 30 for 4 s at 400%). Without the adaptive part, at 100% 2P
  was slower than the original (Siberia 2P: 75 game steps in 120 VBlanks). Measured in the 23 2P levels:
  at 100%, average game pace 56.97/s against the original's 57.34 (short drops to 54 in some levels), with the
  loop between 30 and 60/s (average well above the original's 30); at 400%, a full 60 (only CloneA2's script valley).
  Readers of `g_TwoPlayerStep` in the disasm: 152 functions; 140 `tst.b` (pick 2 or 1), 7 `move.b` used as
  `step+1` (`Cam_TrackPlayer`, `XPlayer_Draw` $1F1A2E, `Nightcrawler_StateTeleportFlash` $1A7848,
  `BioNpc_UpdateStunned` $114C4C, `FluxBomb_Update` $158A60) or as an offset (`XPlayer_AirSteer` $1F241C,
  `Actor_Move` $1F4C56, `SwampFly_StateFly` $0C0A52, where the `lsr` is dead code), 22 `clr.b` and 5 `move.b #1` in
  level loaders (only valid until the 1st pass). With step 0, **every reader takes the 1P path**, and 60 passes
  of 1P is the original 1P's pace (the original 2P did 30 x 2). Measured at 400%: game frame (FFCC5E) 60/s in 1P,
  original 2P and mod 2P; walking 165 px/s in all three; Cyclops's charge meter fills in 32 VBlanks in 1P and 2P
  (`teste_ritmo_2p.py`). `PlayerSelect_Run` inherits the 0 (does not wait for the 2nd VBlank).
- **Overclock glitch found and fixed: the VBlank race.** `VDP_WaitVBlank` waits for the status VB bit
  to rise and returns; the V-int (which sends the sprite table and the DMA queue, `VDP_FrameUpdate`) is accepted a little
  later. In that window the loop already starts the next pass (`Spr_BeginFrame` rewrites FFE226) and the V-int sends
  the table half-written (sprite link cut: sprites vanish/flicker/swap pieces for a frame). With more
  CPU more instructions fit in the window. Measured on the original, same input and same logic RAM: 100, 200 and 300%
  give identical screens; **at 400% half of Siberia's screens differ, at 500% almost all**, worse on Wide (e.g.
  VRAM $F0FB, link of sprite 31: 00 at 200%, $20 at 400%, with identical RAM). Fix: `NovoWaitVBlank`
  (hook at $1FDC5C): after the VB bit, if the hook is `VDP_FrameUpdate` and the V-int is not masked,
  wait for `g_FrameUpdated` (or for the VBlank to end). After it, 200/300/400/500% give the same RAM and the same screen
  pass by pass in the 23 levels, 1P and 2P, on the normal core (`caca_overclock.py`, 460 runs of 1500 passes).
- **Not reproduced** (recorded as it was searched for): the game **does not speed up**: loop tied to VBlank in every
  level; in the scenes outside the level (opening Siberia, logos, title, demos, Cerebro, select) the duration in frames
  is the same at 100/400/500%, only the loads get shorter (`cenas_overclock.py`). The ROM's CPU wait loops
  are only `Z80_DriverPause` (repeats until the Z80 answers) and `Z80_ResetRun` (reset pulse): they do not
  keep time. Hardware reads in the logic: only the VDP's HV in the random pick of Siberia's X-Man (that is why the boot X-Man
  changes with overclock) and the Z80 status in BroodClaw. **No freeze or restart** in 460 runs
  (23 levels x 1P/2P x 2 cores x 100/200/300/400/500%, combat by script) nor in the no-input cycles.
- **Differences that remain, all small and not from overclock:**
  - Wide: a few pixels in the side strips (x < 40 or >= 360), at the top of the screen, with RAM/VRAM/CRAM equal: the
    column the map streamer writes during the screen; at 320 px it is out of view. Step 4 (streamer).
  - AvalonA2 2P at 400%: one HUD color in ~60 px of 10 lines (lines 15-25) differs for one frame, with everything
    equal at the end of the frame: color swapped mid-screen on a line that depends on the CPU. Negligible.
  - 100% and 200%: when a pass runs late (slow frame), something tied to VBlank runs one extra time and the logic
    diverges (AvalonA4 at 200%: 603 x 602 frames; Magneto's camera). Same in the original; slow is allowed at 100%.

## Step 2 adjustments (2026-12-14)

Constants at the top of `main.asm`; test `testes/teste_ajustes.py` (measures mod and original by RAM, ~12 s) and
`testes/teste_clone.py`. Measured numbers (original -> mod):

| Adjustment | Where | Measured |
|---|---|---|
| Cyclops and Gambit charge 2x (`CARGA_CYCLOPS/GAMBIT`) | hook `CargaPasso` in `XPlayer_UpdateCharge` $1F216A (12 bytes: the "2 in double step, else 1"); multiplies by the player's X-Man (`FFC644 + obj+$9D`) and caps at $20 | holding A up to $20: 32 -> 16 VBlanks; Nightcrawler (the meter gives the teleport distance) stays 16 |
| Jump +25% for Psylocke, Gambit, Magneto (`GRAV_*`) | record +$E (gravity with C held, `XPlayer_Jump` copies it to obj+$20): $1B9010, $1CEE72, $1CD9AA | SavageC1 (open sky): 116 -> 146, 103 -> 129, 165 -> 206 px; Beast 124 same. The start of SentinelsD1 has a ceiling: the jump stops there the same in the original (108/92/101 px; vy zeroes) and returns to the floor |
| Damage: Psylocke 2 -> 3, Beast 2x (`PSYLOCKE_ESPADA`, `BEAST_DANO`) | record +0..7 (strength per attack) $1B9002, $182A16. The current hit's strength is kept in **obj+$70** and `XPlayer_Attack` ($1F1FEE) passes it to the target's `TakeDamage` | obj+$70 with B, up+B, down+B: Beast 4 -> 8, Psylocke 2 -> 3, Wolverine 2 same; SentinelsD1's flyer loses 2 -> 3 per sword hit |
| Hit spark by band | `XPlayer_Attack` $1F2080 (16 bytes): the original only recognizes strength 1/2/4/8 and the rest fell to the smallest | <2, <4, <8, >=8; original values same |
| Wolverine regenerates 4x (`WOLV_REGEN`) | `Wolverine_Update` $197A64 `move.w #$384,$C4(a4)` -> 225; the limit `$197A6A cmpi.w #$300` does not change | from $50: 901 -> 226 VBlanks between gains; stops at $300 in both |
| Big DNA +4 (`DNA_GRANDE`) | `XPowerPlusPowerUp_Collect` $1179AC `moveq #3,d0` | from $200: $500 -> $600 |
| Full DNA +1 life (`DNA_CHEIO_VIDA`, `VIDAS_MAX` 99) | hook `DnaCheio` in `MondoPlusPowerUp_Collect` $117AD6: health $900 and lives of whoever picked it up (obj+$9D: P1 FFC958, P2 FFC956) | from $200: $900 and lives +0 -> +1 |
| Tusk half (`TUSK_VIDA`) | `Tusk_Init` $05CFA2 `move.w #$1E,$68(a4)` | health at birth 30 -> 15. **Tusk is in BaniMazaB2** (scene 19), (1712, 320) |
| Electric door (`PORTA_ABERTA`) | `Blast_StateStick` $0DCFA0 `move.w #$3C,$6C(a4)` -> 150 | key 1 of SentinelsD1: open 52 -> 143 out of every 181 frames; still closes between shocks |
| Magneto clone (`CLONE_PAREDE_LIVRE`) | hook `AbreParedeClone` in `CloneA5_InitTileHooks` $0883B4: `Seg_FindInBlock($14, $5B, 28)` + `Seg_Free` | see below |

How the doors work (SentinelsD1, `g_SentinelsD1Flags` FFC606 = pointer to 15 words, one per key):
the destroyed panel (`CONTROLPANEL`) turns on bit 0 of the key; the box (`CONTROLBOX`) of the same key starts
firing shocks (`BLAST`) every +$9E frames ($B4 = 180); the shock that sticks to the wall turns on bit 1 for
+$6C frames; the `SENTINELDOOR` stays open (state $0DE71A, segment off) while bit 1 is on.
With 255 (the Ultimate's value) two shocks overlap and the first one to let go clears the bit: hence 150.

Magneto clone (CloneA5, scene 43; checked by the test):
- The EVILMAGNETO (class $099EF6) is an object placed in the level, arena at x 3168, y 928 (locks with the
  players at x 3064..3272). There are 7 fixed clones, one per arena, not "the one for your character".
- The wall is **collision segment no. 119** (`g_Segs` FFCE2E + 119 x $14 = FFD77A, type $14, flags $A4),
  x 2880-2944, y 824-936; the map's $4000 tiles only stop projectiles. Corridor before it: y 928, x 2752-2855.
- The original's secret, key `g_SceneVar3B08` (FFC6F8): killing your character's clone turns on bit 8+type
  (`XClone_TakeDamage`); hitting tile hook 6 (`XClone_TileHookReward`, col 45, rows 48-50) with that
  bit turns on bit 1; hitting the wall (hook 3, `XClone_TileHookOpenWall` $0995xx, col 90-91, rows 26-28)
  with both opens it. A Magneto player never opens it.
- `g_CloneMakerKills` FFC5C4: 2 kills make the `EVILMAKER` call `XClone_StartMakerMode`, which installs the hook
  of segment type $19 (FFCDFA = $099C22; segment hook table at FFCD96, +$64 = type $19). Segment $19 no. 120 (x 2912-2976) is the arena's fence.
- The player's teleport on the floor is undone on the next frame (stuck to the segment); in the air it works. The test writes
  +8/+$C, +$10/+$12, +$98/+$9A, the safe points FFC01C/FFC018 and FFEE9C/FFEE98 and clears bit $200 of +$90.

Useful findings for the tests (`xm2.py`): `com_xmen(md, c, cena)` picks the X-Man (writes the class to P1's +0
and the index; the new level runs the Init); `objetos(md, classe)`; `teleporte` (jumps and moves the camera along).
Classes: big DNA $117DAE, full DNA $117EB8, Tusk $05D03A, SentinelDoor $0DE9A0. The level's class list
at FFC900 (pointer to ROM: word bytes, then descriptors); spawn records at FFC924 (14 bytes,
+$A = 16-byte entry: word class, x, y, parameters). Object box +$4C..+$52 and +$54..+$5A (`Obj_UpdateBoxes`).
**DNA collection only happens with health below $900** (`PowerUp_Update`).

## Step 3 powers (2026-12-14)

Constants at the top of `main.asm`; test `testes/teste_poderes.py` (measures mod and original by RAM, ~11 s).

**Nightcrawler** (teleport passes through walls and floors; returns by itself to safe ground):
- Teleport: `Nightcrawler_StartTeleport` $1A757E (A released; distance = meter +$9E, min. $E, travel of
  10 px per frame while +$C4 -= 2), `TeleportVanish` $1A76E6 (23 animation frames), `StateTeleport`
  $1A775E (stops on touching a segment, +$7B != $FF, or at 176 px of height from the safe point), `TeleportDone` $1A77F0.
  With the meter full he walks 160 px.
- Passing through: hook `AtravessaNC` in `Obj_CollideSegs` $1F8BAC (the same point as BillyTime's Wall Warp):
  an object with Nightcrawler's class in the `StateTeleport` state -> the contact becomes 1 (none). Valid for P1 and P2.
- Safe ground: `XPlayer_Update` writes +$94 (segment), +$98/+$9A (x, y), +$C0 (climb mode) every frame
  on the floor (`XClimber_SaveSafePos`); `PlaceAtSafePos` (vtable +$9E; `XClimber_PlaceAtSafePos` $1F413E) puts
  him back with no damage, like 2P's respawn (`XPlayer_StateRejoin` $1F0834). `ArmaNC` (hook at $1A76F0, start
  of the travel) copies those fields to +$E2..+$EB and arms the watch; `VigiaNC` (hook in `Nightcrawler_UpdateCharge`
  $1A7A86, slot +$76, called every frame at the end of `XPlayer_Update`) returns him if the middle of the body (foot - 24 px)
  is in a solid block or outside the map for 8 frames in a row (`Tile_TestAt(0, x, y, plane, $4000, 0)`, which
  gives 1 outside the map), or if the foot went past the bottom (camera y max + 224 + 32). Landed in a free place: disarms.
- **The game already has a net of its own**: `Obj_CollideSegs` that does not resolve the contact in 30 passes returns the
  player to `g_CollideSafeX/Y` (FFEE9C/FFEE98). A teleport that ends up crossing segments (e.g. SentinelsB1,
  going down with charge 7: stops at y 324 inside the floor) goes back to the starting point that way, also with no damage.
- **Solid map blocks are not the collision**: collision is by segments; the block's $4000 bit is what stops
  projectiles (and the wall's drawing). E.g. SentinelsB1 block (45,10) is solid on the map and has no segment floor
  (Nightcrawler falls through it). The watch uses the map because "inside the wall" is what you see.
- Measured (`teste_poderes`): SentinelsD1 1-block wall (x 928-959): original stops at 907, mod reaches 1067 on the
  floor; ceiling (block y 352-383) crossed, stays on top (y 352); SentinelsB1 floor (y 224-255) crossed
  downward with charge 9, lands at y 448; start of SentinelsD1 upward (stops at the ceiling block) and to the left
  (negative x, outside the map): returns to (80, 1056) in 8 frames, same health and lives.

**Magneto** (up to v0.14, flies with A held in the air; **in v0.15 it is the second C**, see "Magneto in v0.15"): `Magneto_AirSteer` $1CDB32 (slot +$8A). In the original A in the air turns
floating on/off (animation `Tbl_MagnetoAnim`; `Magneto_HoverDamp` brakes -v/8 and sways). Hook `MagnetoAr` at $1CDB3E:
A pressed now starts it (like the original); while floating, A held keeps it and the d-pad gives acceleration in +$1E/+$20
up to `VOO_VEL` ($280 = 2.5 px/frame; diagonal $1C4) with at most `VOO_ACEL` per frame; with no direction, the
original's `HoverDamp`; A released falls by the original path ($1CDBC0, clears +$44). Limits: does not go above
camera y min + 64, does not go below the bottom, does not pass the sides (±16 px). Wall and ceiling by the
game's collision (SentinelsD1: climbs to the ceiling at y 952 and stops). The shot in the air (B) is the states `Magneto_StateAirShot`
$1CDEB2 / `StateAirShotEnd` $1CDDA4, untouched: he fires, goes back to floating and keeps flying. Measured in 30
frames: up -63, down +61, sides ±61, diagonal (46, -46); original 0 (only sways); released, falls 93 px in 40 f.
Valid for P2 (controller 2).

**Magneto in v0.15** (`patch/main.asm`; test `teste_magneto.py`).
- He has no double jump (+$92 = `XPlayer_CanDoubleJumpNo`), so the second C was free. The player class is the method table
  $11379A; neither the boss ($035B5C) nor EVILMAGNETO ($099EF6) uses `Magneto_AirSteer`.
- **Flight:** `MagnetoAr` starts with C in the latch (pressed in the air) and goes on while C is held. Object +$E0.b (`MAG_ARMADO`) = the
  held C was pressed in the air, so flight resumes after a dodge, hit or shot. The jump cut does not apply while flying.
- **Ball = flux bomb** $FFE7AC, class $159AB4: the original stopped it after 45 frames at 2 px = 90 px (`FluxBomb_StartHeld` $158FE4,
  `StateHeld` $159030). `BolaSegura` ($15903A) keeps it going while the owner holds A and it is more than 8 px from the edge
  of the view, only on the axis it moves along. A hit on Magneto releases it (original).
- **In the air:** slots +$C6/+$CA/+$CE ($113860-$11386B) -> `MagBolaAr`; states `EstBolaLanca` and `EstBolaFim`.
- **Breakable blocks on Wide:** `FluxBomb_HitTilesInArea` only saw 12 columns from the camera; `BolaColunas` ($158658) adds the margins.

**Cyclops** (beam crosses the view): the beam is sprite pieces from a record per direction and strength level
(`Cyclops_StartBeam` $1E2CFC). Records (pointers in the jump table, `$200 + jt + 2`): jt $4A4A/$4A82
diagonal down, $4A52/$4A8A diagonal up, $4A5A/$4A7A down, $4A62/$4A92 up, $4A6A/$4A72/$4A9A straight ($4A9A
is the straight one standing, `Cyclops_StateGroundAim`). Level: +0/+1 origin, +2/+4 lists A/B (8-byte pieces: x, y,
group+mirrors, size, tile), +6/+7 how many (signed byte), +9 attack type, +$C direction, +$D probe length
(byte; straight 212-216, vertical 138, diagonal 118-130). `Cyclops_DrawBeam` $1E1604 probes the map
(`Tile_TestAt` mask $7800) every 20 px (10 on the diagonal) up to the length and cuts both drawing and hit; the two
lists blink alternately (`Cyclops_BeamVBlankFlicker`). Mod: new records (`patch/raio_cyclops.inc`, generated from the
ROM by `patch/gerar_raio.py`) repeat the middle group up to `RAIO_ALCANCE` (440 px) with the tip at the end, +$D = $FF
and length in word +$E; the new probe (`SondaRaio`, $1E16EA) stops at the wall (turns on +$90 bit 5, like the original)
or at the edge of the view (`VISTA_*`, no bit). Drawing cut at `VISTA_ESQ-32`/`VISTA_DIR` ($1E182C/$1E1832) and at
most `RAIO_SPR_MAX` (68) sprites in the table ($1E1848; the original filled up to 80). Measured: straight reaches x 321-323 of
the screen (edge 320), up and diagonal at y -3..-13 (top 0), in Siberia, BaniMazaB2 and SpaceB1.

**Stepped beam (v0.2 bug, fixed 2026-12-14)**: at levels 1 and 2 (level = +1 with health >= $701, +1
with the meter full, `playerFlags` $800) the original widens the beam to the tip, and between the middle groups there is a
bit of y in the straight one (A +1/B +2 at level 1, -5 at level 2) and of x in the vertical (+4 at level 2). `gerar_raio.py`
repeated the whole (dx, dy) step from the third-to-last to the second-to-last group: with each copy (56 px) the beam went up or
down, and A and B at different paces, hence the step. Fix: the copies' step only on the axis (straight dy = 0,
vertical dx = 0; diagonals already at 45 degrees). Both lists A and B are drawn in the same frame (the V-int only swaps
a link to blink a group), all with the same origin (`x - camera` of the frame), so camera and core do not
come into it. Test: the beam's pieces in the RAM sprite table ($FFE226, slots from `g_BeamFlickerNew[1]` $FFE991 to
`g_BeamFlickerSpr[3]` $FFE99B); each tile repeated beyond the middle group (straight x >= 100 from the eye, vertical y >= 80,
diagonal x >= 82) has a single y (straight) or x (vertical), or up to 2 values of x+y/x-y (the diagonal's wings).
The record is in the ROM, and mdtest's `md.r8` does not read the ROM: the test reads the direction (+$C) from the file.

**Gambit**: cards (`Gambit_UpdateCard` $1CF432) already went up to 50 px outside the view (vanish at screen x 374-380) or
on hitting an enemy/wall (`Gambit_CardCollide`); only the right edge became `VISTA_DIR` ($1CF490) and the left
is ready for step 4 (`if VISTA_ESQ <> 0`: hooks at $1CF4EE and $1CF642). Wait: `XPlayer_StateStand`
$1F383A draws `Rand_Next` (0-$FFF) when the idle animation ends; above record+$26 it plays record+$44.
Gambit had $1B58 (never); now `GAMBIT_ESPERA` $ED5 (the value from crabsmack's port): in 60 s standing still, 850
wait frames (original 0). The animation ($1CEC6E) is the same as the "look up" one.

## Wide view and camera of step 4 (2026-12-14)

Code in `patch/wide.asm` (included at the end of `main.asm`; `-D SEM_WIDE=1` builds without it) and
`patch/wide_cortes.inc`/`wide_tabela.inc`, generated by `patch/gerar_wide.py` from the original ROM.
Map: list of width points from crabsmack's port (`ref/xmen2-pc/docs/NOTES.md`, "width sites").
Test: `testes/teste_wide.py`.

**Wide core**: 40 px more on each side (screen x = world x - camera + 40; sprite: screen x = X - 88,
on the normal one X - 128). Sprite X has 9 bits: outside 0..511 it wraps around.

**Detection** (`DetectaWide`, hook in Game_Main `$0054A2`, before `Sys_InitHardware`): two overlapping 8x8
sprites at X 460 are only drawn on the Wide, and only drawing them turns on bit 5 (collision) of the VDP status.
Control probe at X 40 (outside both screens): MAME counts collisions off screen, so it is only Wide if
X 40 does not collide and X 460 collides. Measured: GPGX normal $838C (no collision), Wide $83AC; MAME (mdtrace) gives M = 0.
The Wide core draws **25 sprites per line** (status bit 6 turns on at 26; the normal one turns on at 21; test ROM
with N sprites on a line). Without the mod the margin does not exist: everything vanishes/spawns at the 320 edges.

**Mod RAM: `$FFFF00-$FFFF7F`**. After the DMA queue (`g_DmaQueue` $FFFA5C, $18 bytes per request, no
limit in `VDP_QueueDma`): 49 requests fit, the maximum measured in the 23 levels and bosses on Wide was 9.
`mdghidra faixa FFFC00 FFFFFB` only finds EntryPoint at $FFFFF8. `teste_wide` checks the margin and the
magic ($5741 at $FFFF1A) every frame. Variables: see the top of `wide.asm` (`WS_M` $FFFF00, `WS_NEGM`
$FFFF02, `WS_WIDE` $FFFF04, camera $FFFF08-$FFFF18) and `wide_cortes.inc` ($FFFF40-$FFFF7F: each width
constant becomes `base + mult*M`, filled at boot by `WsPreenche` from `WsTabela`).

**Changed points** (all with M = 0 give the original value):
- Drawing cuts (`cmpi #K` -> `cmp (VAR).w`, same size), 118 generated patches: 017506, 01C282,
  026AA0, 037BFE, 039E94, 03A2F4, 04E3F6, 04E644, 077988, 0ABF3A, 0BA8FA, 0BEA74, 0BF680, 0BFE6C, 1182D4,
  11BE72, 11E9CC, 1219FE, 1375DA, 13DBD8, 13E14A, 13E6EE, 13EE20, 158AF8, 158C0E; by hand: $04E468/$04E584/
  $04E6E2 (left computed, `WsEsqDx`) and $111CD6 (x in a stack variable, `Corte111`).
- Sprite emitters ($60/$1C0 hardware): 1FB6D6, 1FB9B8, 1FBC76, 1FBE1A, 1FD5A0. `Spr_Draw`
  `add.l #$140` ($1FB3EA, $1FB4E6): on Wide it always cuts piece by piece (the "whole on screen" test uses the camera).
- Activation (right side only, as in the port at R6): 05B750, 05B8E2, 05B9A6, 05BE14, 081D74, 0BFA20, 11D2E8,
  1340F0, 1F1A50; the 8 windows that `Level_Load` writes (spawn/vanish/activate/deactivate, $1F9BCC...).
- Streamer's narrow strip (`g_MapStreamNarrow` -$13F0, `g_BgNarrow` -$13EE): $1F98DE, $1F5AC0, $0FCC72
  write 0 on Wide (whole plane). `Map_StreamColumns` $15F1F8: `StreamA` $15F230 / `StreamB` $15F2FE add M
  to the distance, margin $B8-2M ($15F272, $15F346): plane drawn from camera-144 to camera+368.
- Camera clamped to the limits (`LimitesX`: min+M, max-M; a range smaller than 2M = the middle): 7 identical places
  ($00FC22, $0AD6B8, $0FC7C2, $10B7C4, $1F5854, $1F5F94, $1F6100) and `Cam_TrackPlayer` ($1616E6). The ones that
  compute the limit (`- $140`) stay: they give the 320 camera's range. On Wide the camera stops 40 px before the
  edge of the level (the view shows up to the edge).
- HUD: $1FA204 ($A5), $1FA24A ($8F), $1FA28C ($97), $1FA306 ($17A), $1FA34C/$1FA390 ($1A1), $1FA3F4 ($16D),
  $1FA434 ($191): moves to the edges of the 400 screen.
- Sprites that wrap around: `LimpaSprites` (before `g_DmaFlushReq` in Level_FrameLoop $1FA67C) zeroes the y of
  anything outside 0..511.
- **Magneto boss** (`MagnetoBoss_StateWaitCamera` $0377D6): waits for `g_CameraX >= $750` and locks zone 5
  at $750. On Wide the camera stops at `g_CamMaxX - 40` = 1848 < $750 (1872) and he would wait forever (the
  "Magneto boss bug with widescreen"). `MagnetoEspera` ($0377E0) uses min($750, limit with margin) and the zone
  is locked at that point ($0377F2). The tests' script does not reach that state (the original at 320 does not
  either: it stays in the boss's back-and-forth); checked by reading and no crash in the 4 bosses.
- **FarAcolyte** (`FarAcolyte_StateWaitOnScreen` $017AF4): invisible until it gets near the middle of the view, then
  enters sliding from the camera's left edge; `AcolitoCasa` ($017B88) uses camera - M.
- Cyclops's beam and Gambit's cards (step 3) read `WS_NEGM`/`WSV_DIR`/`WS_CARTA` instead of the constants.
- Magneto's flight (step 3, `g_CamMaxX + 320 - VOO_BORDA`) stayed: it is the right edge of the **level**, not of the view.

**New camera** (`CameraMod`, replaces `Cam_ApplyPos` $160FFE, valid on both cores; `CAM_MODERNA 0` goes back to
the original): target = the game's (the point between the players with a dead zone in 2P, `Cam_TrackBoth` $16103C; the
player with springs and edges in 1P, `Cam_TrackPlayer` $16136E) + look-ahead (since 12-15 that of "New camera 2",
below; side by bit 4 of the actor's `$2E` = facing left; fall and rise by vy at `$18`).
If the game (scene, arena, script) touched `g_CameraX/Y` since the last frame, the smoothing starts from there
(`CAM_REAL_X/Y` $FFFF20/$FFFF22). 24.8 smoothing (step = distance*6/16, at most
16 px/frame; target more than 96 px away goes straight there). The game still keeps the two at most 282 px apart
(`XPlayer_TetherToPartner` $1F0582): they fit in the 400.

**Measured on Wide** (`teste_wide`, Wolverine, script from `medir_fases`): 23 levels and 4 bosses 1P/2P with no error in
plane A in the strips, no placed object spawning inside the strips (shots and items spawn where the parent is),
largest camera step 16 px/frame, players always within the 400 px (except 2P in the Apocalypse arena, which the
original at 320 also has). Sprites per line: the wide view shows more objects and goes past the 25 limit in
full scenes (CloneA1, Apocalypse and Tusk in 2P), just as the mod on the normal core already goes past the 20 one (and the original
in CloneA1). Hiding sprites outside the view does not help (measured: 0 fewer lines); rotating the order would swap the
priority between sprites: not done.

**Delayed streamer (CloneA5), cause found on 12-15:** only in the `teste_clone` shortcut, which turns on the clone mode
with the boss's camera hook ($088112) still installed. Both use `g_SceneVar3B20` ($FFC6E0; the clone mode
stores a pointer there), the scroll grows $3C0 per frame and the first move redraws ~1900 columns (79 frames
still, also in v0.11). In the real fight (robot, 1P and 2P, 2 cores, v0.11) the boss's camera is released before. `SaltoStream` (hook at
$15F1FC, inside `Map_StreamColumns`) fixes the cause: a column or row drawn more than 704/384 px from the scroll is brought
close, and at most one plane is redrawn. `teste_clone` passes unchanged; `salto` and `lixo` cases of `teste_camera`.
Step 2 tests: Psylocke's hit in `teste_ajustes` uses the nearest MAINTROBOT.

### New camera 2 (2026-12-15, `wide.asm`; replaces step 4's look-ahead)
`CameraMod` (hookjmp at $160FFE) computes the view; `CamEnvolve` does the same in scenes with their own apply: SiberiaB1 $0FC78A,
SavageA2/A3 $0AD674, CloneA5 after the boss $09B8A0. These keep the game's camera: locked x (+$4A bit 0), wall
climbing, script cameras, SavageA4 $0B632E, SpaceA1 $10B7A0 and CloneA5's boss $088112.
- **Side:** only changes in a free state (`MvLivre` + `TabCamLivre`: $1F0A48, Beast $183E1A/$183BAE, Psylocke
  $1B976C/$1B947C, Wolverine $1979A4/$19777E), climbing, dashing, aiming or with Magneto. A hit does not turn the camera.
- **Native look** (+$5C of the camera; 128 px down, 32 up) is zeroed and replaced by the mod's.
- **Up on the floor only gives 32 px:** the hero already has his feet at line 192 of 224. In the air it goes up to 80.
- **RAM:** `CAM_LADO` $FFFF26, `CAM_MIRA` $28, `CAM_PARADO` $2A, `CAM_SEG` $2C, `CAM_SEGD` $2E (1 byte per player),
  `CAM_PASSO` $30, `CAM_PROP` $31 (0 starts, 1 game's x, 2 own x), `CAM_BASEX` $32, `CAM_VOLTA` $34.
- **Attacking does not touch the look or the aim (v0.13):** in v0.12 the attack left `TabCamLivre`, zeroed `CAM_PARADO` and
  `CAM_SEG`, and the shot zeroed the charge (+$9E); the view went back to neutral on every hit, for every X-Man. Now, outside the
  command on the floor (`.ataque` in `CamJogador`), the look that already held stays and the one still counting restarts (shooting does not
  start movement). The aim stays in `CAM_FICA` $FFFF36 (2 bytes) while the direction is held, with no tolerance;
  releasing, changing direction, walking or jumping undoes it. `CAM_FICAR` $FFFF38 (2 bytes): 1 = aim made in the air. Wolverine's
  charge: states $19767C and $004ECA in the air count as a standing attack.
- **Long fall (v0.13):** `CAM_CAI` $FFFF3A (2 bytes) counts the frames with vy >= `QUEDA_VY` $300 (Magneto's flight descends at
  $280 and stays out; so does the slow script fall, state $1F2572 in CloneA2 and AvalonA2). Past `QUEDA_CURTA`,
  the look-ahead goes to the foot at line `QUEDA_PE`. The fall reaches 16 px/frame (vy $1000), the same cap as the camera, and
  the smoothing lags 10/6 of vy: `CAM_AVANCA` $FFFF3C (word, px) adds that lag to the target and the cap rises to
  `QUEDA_VMAX`. Height of the X-Men falling, from foot to hair: up to 88 px (`VISTA_PE_MIN` 64 would cut the head). The HUD stays
  at the bottom. Landing with down held goes straight into the look down. Free RAM now: $FFFF3E-$FFFF3F (`CAM_MAG` in v0.18).
- **Arena lock releasing:** in the same frame the game updates the camera 2 times (AvalonA4: 1 + 16 = 17 px). The
  `teste_wide` accepts up to 2 px more only in that frame.
- **What is behind the hero leaves the active area earlier:** he stays 96 px from the back edge also standing still (in the
  original, only running). A door, barrier and boss behind him may not be active until he turns.

**Mirror of the strips on fixed screens (finishing touch, 2026-12-14)**. On Wide, on fixed screens, the 40 px strips
showed the plane wrapping around (the images take up the 64 columns; in Cerebro, Xavier's face on the left).
Now each strip shows the 5 edge columns of the 4:3 image mirrored, as requested in testing.
- `EspelhoFaixas` (wide.asm), called at the entry of `NovoWaitVBlank` (main.asm, step 1), on the main thread: the
  V-int touches the VDP address, so each line runs with it masked. Reads the H scroll of the plane's line 0 at
  `$F400`/`$F402`, c0 = ((-hs) & 511) >> 3; for the 32 lines it copies columns c0..c0+4 to c0-5..c0-1 and
  c0+35..c0+39 to c0+40..c0+44, in reverse order and with the $800 bit (H mirror) flipped. One plane per call
  (`FX_VEZ` $FFFF24 alternates; VBlank parity does not work: in AvalonA2 the loop moves every 2 VBlanks and plane B
  was never redone). ~14 thousand cycles per call; a new image reaches the strips within 2 frames.
- Where it runs: `TabFixa` by `g_SceneIndex` ($FFCC64): 1 = screen outside the levels (Cerebro, logos, title; demos not:
  the demo switches the scene to the level's, select, FinalText, credits, game over); 2 = 320 px room (13
  AvalonA2); 0 = level (nothing changes). AvalonA3 (15) was left out: it has 384 px, so on Wide the strips show
  32 px of real level and only 8 px wrapping around; mirroring swapped real wall for a mirror (`fase_15_1`
  of `teste_wide` flagged 3392 cells). The 8 px stay. Wide only (`WS_WIDE`).
- Measured (12-14): all these screens use whole-screen scroll, planes A $E000 and B $0000, 64x32; scroll 0 on the fixed
  screens and 0 in AvalonA2 (exact mirror). In a test with a mirrored AvalonA3, walking, the
  mirror stays one step behind for 1-2 frames when the camera crosses a column (the streamer rewrites the column).
- Sprites: on type 1 screens, `EscondeFaixa` sets y = 0 on anything that sits entirely inside a strip (hardware x 88..127 with
  the right edge up to 128, or 448..487) in the `g_SpriteTable` ($FFE226) before the V-int sends. x < 88 does not show up
  even on Wide (x = 0 is a line mask: stays). On levels and rooms it does not touch. Headless I found no sprite sitting in the
  strips in logos, title, demos and select (original and mod, 100/400/500%); only the level's in the scene-switch
  frame (1 frame). What showed up in testing in v0.1 may have been a piece of the plane wrapping around.
- GPGX 1.7 savestate (for tests): after the VRAM come CRAM ($80), VSRAM ($80) and the VDP registers
  ($20): `VRAM_NO_STATE + $10100` (found by searching for $38 $34 .. $78 of registers 2, 3 and 5).

**Title framerate (2026-12-14)**: measured on Wide at 100/400/500%, original x mod: the title animation changes the
screen ~25 times per second in both (every 4 frames, with blinks at 1 and 3 frames), same as on the normal core. It is the
original's drawing. Nothing of the mod runs extra on the title: 60-frame trace in MAME, only `NovoWaitVBlank`
waiting (22,773 instructions in the mod, 23,073 in the original). Cost on the PC per frame: title 0.85 ms (mod) x 0.98 ms
(original) at 500%, lower than Siberia's. The test device runs the Wide core with **overclock 500%** and 10 extra columns
(400 px, default): `RetroArch/config/Genesis Plus GX Wide/Genesis Plus GX Wide.opt`.

## Wide view not turning on (v0.14 bug, fixed in v0.15)

Two faults in the `DetectaWide` probe made the mod run as 4:3 inside the 400 px:
- **Frameskip:** a frame skipped by the core is not drawn and does not set the collision bit. With `frameskip = "auto"`, if the 4
  probe frames were skipped, the margin stayed 0 until a restart.
- **Reset in the middle of a level:** the control probe (X 40) saw a collision. Starting on VBlank removed every failure.
- **Fix (`WsSonda`):** wait for VBlank, clear the status and put 30 sprites on line 80. Bit 6 (sprite overflow, set on both cores)
  proves the frame was drawn; each probe only decides with it, after 4 to 180 frames. Test: `teste_sonda.py`.
- A savestate made with the margin at 0 stays that way.

## Dynamic swap of step 5 (2026-12-14)

Code in `patch/troca.asm` (included at the end of `main.asm`; `SEM_TROCA` turns it off), art in `patch/rostos.inc`
generated by `patch/gerar_rostos.py` (runs the original ROM up to the selection of scene 18 and cuts it out of VRAM).
Test `testes/teste_troca.py` (6 buttons, 3 buttons and Wide) and `testes/teste_sorteio.py`. `xm2.entrar` goes through the
title when the boot lands on the logo (mod) and straight through when it lands on Siberia (original).

### Siberia random pick (v0.1 bug, "always Gambit")
**Step 6:** the boot through the logo/title described below was removed; the game opens straight on Siberia and the variation comes from the SRAM
(see "Save of step 6").
- The original picks the boot X-Man in `SiberiaB1_InstallHooks` ($0FD614): seed = the VDP V counter
  (`$C00008`) at a fixed point of the boot + `g_AttractDemoNum` → `Rand_Seed` → `Player1_StartLife` (Rand % 6).
  On a console the V counter varies; **in the emulator it is deterministic** for the same ROM, core and CPU Speed.
  Measured: original normal 100% = Beast, Wide 100% = Gambit; mod v0.1 normal 100% = Gambit, Wide 100% = Beast,
  Wide 500% (the test device) = Gambit. The original itself also always comes out the same in the emulator; any byte
  changed in the ROM changes the X-Man. It is not a mod bug, it is the game's random pick with no entropy in the emulator.
- The v0.1 fix (`SorteioSiberia`, random pick again on the first button) **swapped the X-Man on screen** (v0.2 on the
  test device: it started as Gambit and turned into the picked one in the first second). Replaced on 12-14:
  - At boot the game drops straight into the demo Siberia, whose P1 is born on frame 146, before any
    button: in the emulator there is nothing human to draw a random pick from. `JogoNovo` now redoes the body of
    `Game_ResetPlayers` ($005C7C; it ends by writing `g_ScnSiberiaB1` into `g_SceneIndex`) and, while
    nobody has pressed START (`g_ProgressFlags` $FFC5A2 bit 1 off), picks the logo scene
    (`g_ScnLogoAndDemo` $FFC676 = 48): the boot goes to logos/title, with no demo Siberia.
  - From the title, START turns on bit 1 and `SiberiaB1_InstallHooks` picks with P1 absent. The hook
    `NascerP1` ($0FD64E, 10 bytes: `move.l d0,-(a7)`, `Rand_Seed`, `Player1_StartLife`) adds to the seed the
    VBlank, which restarts at each scene and so counts how long the title stayed on screen until START.
    P1 is born already with the picked X-Man (class and `$FFC644` on the same frame) and does not change afterwards.
  - Discarded attempt: leave the boot Siberia without P1 and create it on the first button
    (`Player1_StartLife` + `Players_PlaceAtStart(104, 728)`). The camera chooses its target only at assembly
    (`Cam_FollowPlayer`, target +$24 = P1 if present) and stayed stuck in the corner (0,0), showing the sky.
  - The title only accepts a START tap after it appears (~750 frames from the logo); pressing
    START repeatedly skips the logos. `teste_sorteio.py` finds the first accepted frame and presses at 12 times.
- "Every selection becomes Gambit" (v0.1): **not reproduced** in normal/Wide at 100-500%, 3-button and 6-button pads,
  boot and title. The selection only confirms with START and the cursor only responds 18-30 frames after it appears
  (same as the original): whoever presses START repeatedly from the Cerebro on confirms early and keeps the previous X-Man.
  The selection went away in step 5.

### Hooks
| Where | Routine | What |
|---|---|---|
| $1FA682 (44 bytes, Level_FrameLoop) | `EntradaMod` | in place of "START → pause": pending choices, 2P joins, held Z/START open the row, pause (menu in 2P) |
| $1FA39A (6) | `MostraPress` | P2's PRESS START (tile $7D0, y $148) now applies whenever P2 is out, not only in `g_SiberiaIntro` ($FFC646) |
| $1F046E (6, XPlayer_DeathDone) | `MorteFim` | the X-Man leaves the pool; whoever died chooses; no free ones and no partner: `Scene_EndAfter(120)` + restart |
| $005D2C (6, Game_SceneLoop) | `FimCena` | pool full at the end of each scene; restart jumps to $005F10 (same scene, without spending a life) |
| $0656B0 (8, PlayerSelect_Run) | `SemSelecao` | rts: the selection inside the Cerebro screens with text passes by itself |
| $005EE4 (6) / $005EF8 (8), Game_PlayAttractDemo | `DemoLiga` / `DemoFim` | turn `XP_DEMO` on/off around the demo scene |
| $066F44 (8, PlayerSelect_RunScene) | `PulaSelecao` | empty selection scene between levels does not run (see "Scenes between levels") |
| $066F28 (8, CerebroClone_RunScene) | `PulaClone` | same for scene 38 (Cerebro Clone, script 0) |
| $005C7C (8, Game_ResetPlayers) | `JogoNovo` | builds the pool (magic $5850) and redoes the rest of the routine; scene = Siberia (step 6: the boot through the logo was removed) |
| $0FD64E (10, SiberiaB1_InstallHooks) | `NascerP1` | seed + SRAM number (step 6) + VBlank if it came from the title |
| DnaCheio (main.asm) | `DnaRevive` | revives the X-Man who died first with $900 |

### Mod RAM ($FFFE80-$FFFEB3; step 4 uses $FFFF00-)
| Addr. | Size | Use |
|---|---|---|
| FFFE80 | word | $5850 = pool built (new game); any other value = mod off (demos also turn it off) |
| FFFE82 | 7 words | life of each X-Man (0 = dead); `SincPool` copies the life of those on the field on every pass |
| FFFE90 | 7 bytes | order of death (0 alive); FFFE97 = deaths since the last full pool |
| FFFE98 | 2 bytes | `XP_PARADO` (P1, P2): frames standing still on the ground, up to 30 = swap unlocked |
| FFFE9A | 2 bytes | `XP_ENTRA`: nonzero = just entered or swapped and has not yet acted or landed |
| FFFE9C | 2 words | `XP_VIDAANT`: life on the previous pass (dropped = took damage) |
| FFFEA0 | 2 bytes | frames with START held (3 buttons; $FF = already opened) |
| FFFEA2 | byte | bit 0/1: P1/P2 died and has to choose |
| FFFEA3 | byte | 1 = all died, restart the scene |
| FFFEA4 | byte | `XP_JUNTO` bit 0/1: P1/P2 asked for the swap with the other's row open and is still holding |
| FFFEA5-A8 | | row open (1) / 2P menu (2), cursor, player, swaps done (for the tests) |
| FFFEAB/AC | byte/7 | faces in the row and the X-Man of each; FFFEB3 menu item |

### VRAM, palette and sprites
- Palette 1 is the same in all 23 levels (players and HUD); the selection portraits already use it: faces with attribute $A000.
- Free in every level (normal and Wide, 1P and 2P): $F280-$F3FF (tiles $794-$79F; the game's pause uses it) and
  $F780-$F9FF ($7BC-$7CF). $FB40-$FCFF ($7DA-$7E7) only in 1P (it belongs to P2's HUD). The allocator goes up to $DEE0.
  Faces: $7BC/$7C0/$7C4/$7C8/$7CC/$79B and the 7th (Magneto, only in 1P) at $7E4. Bars and corners $794-$79A.
- The original's PRESS START: `HUD_Redraw` ($006584) puts the art at $FA00 (tiles $7D0-$7D9) when P2
  is out; `Level_FrameLoop` draws it at y $148, x $16D/$191, lit by bit 4 of `g_FrameCounter`.
  `TiraP2` calls `HUD_Redraw` so the art comes back.
- The row makes room at the start of the sprite table ($FFE226) by shifting the chain; it saves and returns the HUD.
  Hardware X of the middle of the screen = 288 in both cores.

### When the swap unlocks (v0.14, 2026-12-15)
All in `patch/troca.asm`:
- `ContaParado` runs on every pass of the level loop (inside `EntradaMod`; so it does not run with the row or the pause open) and
  adds 1 or 2 (`g_TwoPlayerStep` $FFC922) to `XP_PARADO` of whoever is standing still. It resets with a sideways direction held,
  A/B/C/Y pressed, life lower than on the previous pass, or outside `Parado`. Blinking (+$6A) does not reset it.
- `Parado`: +4 bit $1000 (in the air; includes Magneto's flight) and +6 bit $2000 (grabbing) at 0, A released, +$16 (own
  speed) 0, and +$5C = vtable +$A6 or one of the states of `TabParado`. On an elevator or platform the player's +$16 is
  0 (the speed is the parent's, +$3A), so it counts. The wide.asm `CAM_PARADO` does not work: it belongs to the camera.
- `LiberaTroca` (start of level, with g_LevelFrame $FFC7DC <= 2, and every `PoeXMen`) fills the counter and turns on `XP_ENTRA`:
  while it is on, falling and the entry states do not spend the unlock; only acting or taking damage does. It turns off on landing.
  A held up to 15 frames (`TOQUE_A`) on entering is the tap that confirmed the face, not a charge.
- `PodeTrocar`: counter full, `Parado` on this frame, +$6A <= 0, and the earlier protections.
- Two players: `OuveOutro` (every frame of the row) stores the other's request in `XP_JUNTO` and forgets it if he
  lets go; once the row is closed, `EntradaMod` answers (6 buttons) or `PassaVez` starts counting START (3 buttons).
- Row: `FILA_Y` (P1, faces 12 px from the top) and `FILA_Y2` (P2, end of the bars 12 px from the bottom edge: screen lines 189-211),
  chosen in `DesenhaFileira` by `XP_QUEM`. It fits between P1's HUD and PRESS START in 4:3 and 16:9.
- In the tests: lowering life through RAM counts as damage (resets the counter), and killing without setting +$6A = 40000 lets an enemy
  restart the death.

### Swap buffer (v0.18, 2026-12-18)
Only `EntradaMod` changed (`patch/troca.asm`). `XP_SEGURA` ($FFFEA0, one byte per player) now stores the request.
- **6 buttons:** pressing Z writes 1; while Z stays held, each pass calls `PodeTrocar` and opens the row on the frame the swap unlocks.
- **3 buttons:** it counts the frames of START; at 20 it stays there as the request, and becomes $FF once the row opens. START released at 1-19 pauses.
- The request is dropped on release, on pause, when the player dies or leaves, and at the start of each scene. A Z already held at those moments needs a new press.
- 2P: whoever held the button during the other player's row keeps the request. If both unlock in the same pass, P1 opens first.
- Braking after a run with Wolverine takes ~40 frames that don't count as standing, so the row opens ~70 frames after the direction is released.

### Camera while crouching, flying and falling (v0.18, `wide.asm`)
- **Crouch:** looking down waits `LOOK_ESPERA_B` 60 frames, and an attack below that count restarts it. Looking up is unchanged (30).
- **`CAM_MAG` $FFFF3E** (one byte per player; the mod's RAM $FFFF00-$FFFF7F is now full): bits 0-3 frames with A or B held (up to 6), bit 4 falling with down
  held this frame, bit 5 the same in the previous one, bits 6/7 flight stored down/up.
- **Magneto:** A or B for 6 frames plus a direction is an aim. In flight the last vertical direction is kept until he lands or lets go of C; sideways is neutral.
- **Any X-Man falling with down held** aims down, with the feet at line 96. Line 64 cut the head off. Scripted slow falls and Wolverine's dive stay out.

### Black margins in the ending and credits (v0.19, `wide.asm`)
Scenes 44 (FinalText) and 45 (credits) use type 3 in the fixed-screen table: 5 cells of an empty tile on each side of both planes. Tile 0 holds garbage in those
scenes, so the empty tile is written at VRAM `$F420`, inside the horizontal scroll table, where full-screen scroll only uses the first 4 bytes.

### Depth of whoever comes in (v0.16 bug, fixed on 2026-12-16, build $92C6)
In v0.16 whoever came in through the swap sometimes showed up behind the scenery. It's layering, not position.
- **Field:** object +$2E bit 2 = sprite priority ($8000 in the attribute, in front of plane A). It also orders the draw
  list: `g_DrawNodes` $FFEEB4 (30 x $14), key at +$10, with $400 when the bit is off; the object's node at +$88.
- **Who sets it:** the level, once, when placing the players at the start: SentinelsA1 (6), BaniMazaB2 (19), BaniMazaA2 (23), SpaceB1 (35),
  SpaceA1 (37), CloneA1 (39), CloneA5 (43). At the end of AvalonB2 (11) `BigAcolyte_ActWaitPlayers` ($010B3C) sets it past
  x $19C0 and stops checking once everyone passes $1A5E. In the other levels the bit is 0 on purpose.
- **Cause:** the Init that `Player_SetCharacter` calls clears the object; the routine only copies the bit from a living partner. In the original
  that's enough (only 2P comes in this way, with P1 on the field). On a 1P swap the bit was gone until the end of the level. BaniMazaB2 got away with it:
  it sets the bit again on the next frame. In 2P the error was the opposite: whoever was behind took the partner's bit.
- **Fix** (`troca.asm`): `PoeXMen` keeps the bit (bit 31 of d4) of whoever was on the field, the partner or the dead one itself, and
  `PoePrioridade` puts it back, on or off, with `DrawList_SetPriority` (jt $4F7A). It covers swap, return from death and 2P joining.
  Cards, bomb and shots copy the player's bit when they spawn, so they come back with it.
- **Other fields the level writes on the player:** +$90 bit $200000 (`XClone_LockArena`) only means "still crouching", which the game
  clears on standing up. Layer +$42 comes back on landing. Nothing else is lost.
- Test: `teste_prioridade.py` (object, list and the sprite table in VRAM; 22 levels, 1P and 2P, 2 cores; 17 failures on $70AB).
  In SavageA2/A3 the water rises and hurts nonstop (`g_WaterHurts` $FFC5EC, `Water_DrawHook` $0C0FD2), and the swap doesn't open there; the test turns it off.

### Game routines used
- `Player_SetCharacter` $005FA2 (class, player): alive = Kill + Init in the same place; dead = at the partner or
  at the center of the camera; life $700; Activate. May dirty d2-d4/a2 (save them).
- `XPlayer_StateRejoin` $1F0834 copies the **partner's** safe point (+$94/+$98/+$9A/+$C0) without checking whether
  he exists: in 1P it copied zeros and the X-Man ended up at (0,0). With no partner `PoeXMen` does the rest of it by hand
  (x/y of its own safe point, `$FFC96E` = 1, state = vtable +$9E PlaceAtSafePos).
- `XPlayer_StartDeath` $1F0334 (state; the tests kill with +$5C = it and life 0). `Gambit_ClearCards`
  $1D0270, `Cyclops_ResetBeams` jt $4ACA, `MagnetoShots_Reset` jt $3DBA, `HUD_Redraw` $000262.
- Buttons: bits 0-3 UDLR, $10 B, $20 C, $40 A, $80 START, $100 Z. `g_Pad1Raw` $FFFA58 (+2 = P2): $4000 = 6
  buttons, $8000 = no controller. An empty port that reads "everything pressed" (MAME) is treated as no controller.

### Scenes between levels (polish after v0.7, 12-14)
Each scene between levels is a Cerebro screen (`Cerebro_Run` $066B26: loads the screen, optional intro, text script
in `g_SceneVar3B14` $FFC6EC, selection if `g_SceneVar3B0A`). Survey from `Scene_RegisterAll` ($0054C6)
and the scene functions:

| Scene | Function | Text | With the mod |
|---|---|---|---|
| 1 | CerebroSentinels_RunScene $066E80 | intro + briefing (jt $F82) | appears (without the selection) |
| 8, 18, 24, 34 | CerebroAvalon/BaniMaza/Savage/Space $066EA8-$066F08 | briefing (jt $F8A/$F92/$F9A/$FA2) | appears (without the selection) |
| 38 | CerebroClone_RunScene $066F28 | none (script 0) | **skipped** (`PulaClone`) |
| 3, 5, 10, 12, 14, 16, 20, 22, 26, 28, 30, 32, 36, 40, 42 | PlayerSelect_RunScene $066F44 | none | **skipped** (`PulaSelecao`) |
| 44 | FinalText | story of the ending | appears |
| 45, 46, 47 | credits, Failure, post-death selection | | as before (47 does not happen in the mod: no lives) |
| 6 -> 7 | no scene between them | | |

- Before: `SemSelecao` made the selection return at once, but `Cerebro_Run` still loaded the screen and did the
  fade in and fade out: ~84 frames of empty Cerebro screen.
- Now: with the mod on and `g_ResumeSceneIndex` ($FFC66E) < 0, `PulaCerebro` does only what `Cerebro_Run`
  leaves for the next level (`Snd_StopAll`; `g_SceneIndexSet` = 0; X-Man index through
  `Player_CharIndexOf` (jt $42) for whoever has scene life; +4 of the objects = 0; `g_PxHealth` -> +$68) and
  returns. The scene loop adds 1 and loads the level: from the level that is ending (already black) straight to the black of
  the load and the next level, with no lit frame in between (2 -> 4: 164 black frames; the original shows 84
  of selection). Counter `XP_PULADAS` $FFFEE4 (word, tests).
- The save does not depend on this: `SaveTalvez` runs in the loop of the new level.
- **AvalonB1 (scene 9), fixed on 12-15:** the game turns on `g_SndMute` ($FFE954) until the opening camera ends
  (~460 frames, `AvalonB1_CamHookFinish` $00FA24), and `ModLigado` (and `Movimento` of step 7) used that byte
  to recognize a demo: the mod stayed off for the first ~8 s of the level. See "Demo signal".

### Demo signal (`XP_DEMO` $FFFEE6, 12-15)
- The 4 demos (logo/title) all come out of `Game_PlayAttractDemo` ($005EB8): it turns on `g_DemoActive`, turns on
  `g_SndMute` ($005EE4), calls the scene and turns the mute off ($005EF8). Hooks `DemoLiga`/`DemoFim` on those two
  instructions turn the mod's `XP_DEMO` byte on and off along with them; `JogoNovo` also zeroes it (boot and end of demo).
- Why not `g_DemoActive` alone: the START that skips the demo zeroes it (Level_FrameLoop $1FA654) and the scene
  keeps running until it ends; `Level_Run` also zeroes it at the end of the level. `XP_DEMO` covers the whole scene.
- `ModLigado` = magic $5850, `g_DemoActive` 0 and `XP_DEMO` 0. `movimento.asm` reads `XP_DEMO` in place of
  `g_SndMute` (with `SEM_TROCA`, it goes back to `g_SndMute`).
- Levels that start muted: only AvalonB1 (sweep of the 22 passages in `teste_entre_fases`).

## Gates and locks (v0.9 bug, 2026-12-15)

**Cause of the freeze seen in testing (scene 6):** it was not Nightcrawler. `g_CamActive` ($FFC970) is zeroed by
`Cam_DefaultUpdate` ($161816) and by `SpaceA1_CamUpdate` ($10B840) when nobody is alive, and only `Level_Load`
turns it back on. In the original the death of the last one reloads the level; with the swap he comes back in the same one, and the camera stayed
stopped until the end. In the Sentinel arena the boss falls, the camera does not follow and the elevator rises off screen. It applied to
any level and any X-Man (in v0.9 the death of the only one on the field leaves the camera dead in almost all 23).

### What changed (`troca.asm`, `main.asm`, `portoes.asm`, `bolsoes.inc`)
| Where | Routine | What |
|---|---|---|
| `PoeXMen` | `AcordaCamera` | turns on `g_CamActive` and points the camera at whoever came back |
| $1F0444 (10, XPlayer_DeathDone) | `MorteSolta` | `Obj_Detach` + `Timer_Free`: a dead one stuck on the elevator froze SentinelsB1; each death spent 1 of the 30 timers ($FFF118, $16 each, free = $FFFD) |
| `PoeXMen` | `.noar` / `NoAlcance` | no safe point, or a point outside the camera's reach: enters in the air where he died (CloneA2, death in the fall at the start: he stayed hanging at (144, 8)) |
| `PodeTrocar` | | refuses the swap with Nightcrawler between the teleport and the landing and with P2 falling off the screen (+6 bit 7, which locks the camera in y) |
| `FimCena` | `FaseFalhou` | scenes 7 and 37: when the game kills everyone and ends the scene, it restarts (it used to advance the level). It only counts as a defeat with the escape countdown at 0 (`$FFC6FE`, scene 7) or the elevator at the bottom (`$FFC63C` = pointer, +4 negative, scene 37); in v0.10, beating Deathbird and dying until the scene ended also restarted |
| $121AAE (6, BigBio_Draw) | `BigBioSemNinguem` | dying at BigBio ended scene 35 and jumped to 37 |
| $0E9E68, $0EC740, $0DC816, $010B3C, $122F64, $095CB2, $09B6A2 | `portoes.asm` | the "everyone passed" gates count the dead as passed; they now wait for someone alive, with a foot on the ground if he is alone, and Nightcrawler landed |
| $0DC864 (20, Barrier) | `LadoBarreira` | the direction of each SentinelsB2 barrier is fixed; the game took it from whoever first got to its height |
| $112D34 (6, Deathbird_StateDiveLow) | `MergulhoDeathbird` | the low dive only ended 100 px from the top of the camera; if it went down in the middle (jump), he rose forever and the level never ended. A defect of the original, where death reloads the level. Now the bottom of the arc (+$18 <= 0) also ends the dive |
| `PoeXMen` | `.semmodo` / `.escala` | +$C0 is only a climb mode in those who climb (vtable +$9E = $1F413E: Beast, Wolverine, Psylocke, Nightcrawler); in Cyclops and Gambit it is another value. Copied to Beast, it "grabbed" the floor and went to x -160, outside the map. Only bits 4-5 pass, and only between climbers (same as `XPlayer_StateRejoin`) |
| $05C3C2, $05C3EE (Tusk) | `TuskEsperaP1/P2` | one on the platform waited forever for the other if he left (REMOVE 2P or no X-Man) |
| `VigiaNC` | `ForaDaVista`, `EmBolsao` | the teleport still goes through everything; it returns to the place he left from if it spends 60 frames outside what the camera shows or stops in a closed pocket of the map |

- Pockets: `patch/gera_bolsoes.py` generates `bolsoes.inc` from the original ROM (empty space with no connection to the start of
  the level): 23 rectangles in 10 scenes. None contains a block with a map hook (door or breakable block). Left
  out are 41 (the rooms are real pockets) and 43 (the wall opens after the clones).
- New fields in Nightcrawler's object: +$EC/+$EE (word) = x/y of where he teleported.
- The rescue now frees him from the floor first (`Obj_Detach`, +$6C = 0, bits 0-1 of +$C0 = 0): `SaveSafePos` runs before
  `PlaceAtSafePos` and was recording the bad place as safe.

**SentinelsB2 barriers (class $0DCAAA; the disasm says it never runs, but it runs):** posts (2096,160),
(1360,456), (399,704) and (1968,960); the one at (384,192) is born closed. All 4 are mandatory passages (breadth-first search on the
map). States: $0DC816 watching, $0DC9A0 closed; +$96 = 1 closed; +$90 = direction (+1 whoever flees comes from the right, -1 from the
left, only the one at x 1968). The game recorded +$90 the first time someone was at the height of the barrier: whoever was already
on the far side inverted the direction, and it closed on the way back, with him on the start side. Reproduced at all 4 by putting
the X-Man on the other side through RAM, in the original and in v0.10; with the Nightcrawler teleports I tested, alone, no.
A limit that remains: a Nightcrawler who returns by teleport to the start side with it already closed leaves the other X-Men
with no passage; the escape countdown ends and the level restarts.

### Sweep of the levels
"Played" = `mdtest` at random with deaths and swaps, 1P and 2P, on the 2 cores (8000 to 12000 frames per seed), plus the
death of the only one on the field (`teste_progresso`). This holds for **all** 23; the column says what went beyond that.
"Robot" = `testes/robo.py`: hits, jumps and runs to the enemy; through RAM it restores the X-Men's life, lowers the enemies' and kills
everyone on the field from time to time. The game itself ends the level. Nobody played those stretches by hand.

| Scene | Boss, gate or trigger | Risk | Tested | Result |
|---|---|---|---|---|
| 0 Siberia | exit wall | low | played | ok; timers fixed |
| 2 SentinelsD1 | doors by hit, exit by segment | low | played | ok |
| 4 SentinelsB1 | elevator | high | death on top of it | froze; fixed |
| 6 SentinelsA1 | Hologram: arena lock, 2 elevators | high | whole, up to scene 7, with and without death; Nightcrawler to both sides, same as the original | camera stopped; fixed |
| 7 SentinelsB2 | escape countdown kills everyone | high | forced end | skipped the level; fixed |
| 7 | Barrier $0DC816 (4 posts) | medium | all 4, side swapped, 1P and 2P | closed with the X-Man on the start side; fixed |
| 9 AvalonB1 | opening camera | low | played | ok |
| 11 AvalonB2 | BigAcolyte: x > $1A5E, camera at $1A3C | high | gate in the air and on the ground | closed in the air; fixed |
| 13 AvalonA2 | exit by segment, retractable floors | low | played | ok |
| 15 AvalonA3 | Exodus, end by life 0 | low | robot up to scene 17, 1P and 2P, with deaths in the fight and at the exit (boss life lowered) | ok |
| 17 AvalonA4 | Magneto: locks at $1A4/$39F/$600/$750, released by the globe; ends at ThronePhone | medium | from the start to the victory with deaths, on the 2 cores | ok |
| 19 BaniMazaB2 | Tusk: waits for both on the platform | high | P2 leaves with P1 waiting | waited forever; fixed |
| 21 BaniMazaA1 | breakable doors, pocket | medium | pocket rescue | fixed |
| 23 BaniMazaA2 | Apocalypse; BeamScooter waits for the free living (+$3A) | medium | beaten with deaths (Wide; boss life lowered) | ok |
| 25, 27 | exit wall | low | played | ok |
| 29, 31 | PerimeterDoor (11 hits), flood | medium | robot breaks the door and leaves for 31 and 33, 1P and 2P, with deaths (post near the door through RAM) | ok |
| 33 SavageA4 | SavageBio runs to the target with no time limit | medium | robot up to scene 34 and 35, 1P and 2P, with deaths in the fight and at the exit (boss life lowered) | ok |
| 35 SpaceB1 | BigBio | high | gate and death in the fight | jumped to 37; fixed |
| 37 SpaceA1 | bottom of the elevator kills everyone | high | forced end; robot beats Deathbird and leaves for 39, 1P and 2P, with deaths | skipped the level; winning and dying at the exit restarted (v0.10); Deathbird vanished after the dive; fixed |
| 39 CloneA1 | exit wall, floor outside the map | medium | rescue | ok |
| 41 CloneA2 | rooms with camera limit | high | death in the fall | hanging; fixed |
| 43 CloneA5 | BroodBoss, claw, XClones, camera at (1952, 1432) | high | robot from the BroodBoss to the claw, 6 clones, scene 44, credits (45) and back to the start, 1P and 2P, with deaths, including with the arena locked (life lowered; carried through RAM to each clone: **the climb on foot up the tower was not played**) | Nightcrawler stuck on top of the ceiling; fixed |

- A savestate from v0.9 that is already frozen cannot be fixed in the new ROM: the code moved. The level has to be redone.

## Save of step 6 (2026-12-14)

Code in `patch/save.asm` (included after `troca.asm`; `SEM_SAVE` turns it off). Tests `testes/teste_save.py` and
`testes/teste_sorteio.py`. Design decision (12-14, during the step): **a single slot**, no opening menu.
- **Boot:** goes back to being the original's, straight to Siberia (`JogoNovo` no longer picks the logo). `NascerP1` adds to the
  `Rand_Seed` seed a number from the SRAM that, at each birth of P1 in Siberia, is read, mixed (xorshift32) and
  written back (`SementeSram`; `Rand_Seed` uses only the low word, so the high one is folded into it). Coming from the
  title, it also adds the VBlank. Measured: 10 boots in a row with the same SRAM gave 6-7 different X-Men on the 2 cores at 100% and 4 on Wide at 400%.
- **Saving:** `SaveTalvez`, called by `EntradaMod` on every pass of the loop with the mod on: the first pass
  of each level (scene in the list of the 23, except Siberia) saves once (`SV_ULTCENA`). Demos are left out by
  `ModLigado`; Siberia with no button ends at the logo, never at the next level.
  **Bit 1 of `g_ProgressFlags` does not work as "game taken"**: the button only turns it on if bit 0 is already on, and
  bit 0 only turns on in the logo scene. On the direct boot it stays 0 the whole game.
- **CONTINUE:** a 1P pause in Siberia with a valid save (`PausaSave` in `.pausa1` of `EntradaMod`) opens
  `MenuContinue` in place of the game's pause: PAUSE and arrow + CONTINUE, just the word (in v0.4 there was a face and the number of the
  level; in testing, the player read the number as lives).
  A, B or C: screen off (`g_VdpReg1` $FFE4B8 without $40, written to the VDP), `PoeXMen` for P1 (if another X-Man) and
  P2, and the saved scene by the same path as the end of the demo (`g_SceneIndex` = scene, `g_SceneIndexSet` = 1,
  `g_SceneExitTimer` = 1). The pool fills in `FimCena`. The level load turns the screen back on. START: returns to the game
  (`FechaEspaco`). In 2P the pause stays that of step 5 (CONTINUE / REMOVE 2P), with no save.
- `EntradaMod` does nothing during the level entry fade (`g_PalFadeActive` $FFC7FE): START in the first
  ~30 frames of Siberia does not pause (the original does not either).
- Unlocked Magneto is saved (`R_MAGNETO`), but the game's rule is by scene (>= 18): loading the scene is enough.

### SRAM ($300000, 16 bits, 64 KiB; header `$1B0` = "RA" $E0 $20, $300000-$30FFFF)
| Addr. | Size | Use |
|---|---|---|
| 300000 | long | "XM2S" ($584D3253); without it, `GaranteSram` zeroes the first 32 bytes |
| 300004 | long | random pick seed (xorshift32; 0 becomes $2545F491) |
| 300010 | 10 | record: +0 word $5853, +2 word scene, +4 X-Man P1, +5 X-Man P2 ($FF = 1P), +6 Magneto (0/1), +8 word sum of the 4 words + $5A5A |

### Mod RAM ($FFFEB4-$FFFEB9)
| Addr. | Size | Use |
|---|---|---|
| FFFEB4 | word | last scene saved ($FFFF on a new game) |
| FFFEB6 | byte | 1 = CONTINUE menu open (tests) |
| FFFEB7 | byte | 1 = CONTINUE loaded (tests) |
| FFFEB8 | word | saves since boot (tests) |

Menu VRAM: CONTINUE $7BC-$7C3 and arrow $7C4 (free area of every level). `ArteDigitos` (0-9 of the selection font)
stays in `rostos.inc` (`gerar_rostos.py`), unused since the number left the menu.

## Movement of step 7 (2026-12-14)

Code in `patch/movimento.asm` (included at the end of `main.asm`; `SEM_MOVIMENTO` assembles without it, each `MOV_*` = 0
turns off one mechanic). Test `testes/teste_movimento.py` (6 and 3 buttons, normal and Wide core, and the original in
`orig` mode, which checks that it does NOT do any of this).

**How the game moves** (xmen2disasm, checked in `mdtest`):
- `XPlayer_Update` ($1F1644; Wolverine goes through his own, $197A3C, which calls this one) moves, counts the clocks and calls
  state `+$5C` when the wait `+$6C` < 1. `XPlayer_StateControl` ($1F0A94, vtable +$A6) is the center: it reads the
  controller and dispatches (B attack, C jump, A special, direction walks).
- Control per player (`+$9D` 0/1; P2 = address - 2): `g_Pad1Held` $FFC7CA, `Pressed` $FFC7DA (edge),
  `Released` $FFC7D6, **`Latch` $FFC7D2** (pressed and still held; the game clears the bit on use: the jump from the ground and the
  attack read the latch). Fixed masks (`Game_InitButtonMasks`): C $20, B $10, A $40, Y $200, Z $100.
- `+4` $1000 in the air; `+$90`: 8 jumped (`DropThrough` also turns it on), 4 double jump used, $200 landing processed
  (`XPlayer_Land` turns it on, `LeaveGround` turns it off), $200000 crouching attack. `+$2E` bit 4 facing left.
- Walking: `XPlayer_WalkAccel` sets `+$1E` = register +$1E (80 in all) and `+$22` = register +$1C; on the ground the
  speed `+$16` walks along the segment (`+$72`). Stopping is instant (`XPlayer_Stand`); turning was braking 80 per
  frame (13 frames from 900 to -900). In the air `XPlayer_AirSteer` ($1F241C) uses register +$12/+$14 (Beast, Cyclops,
  Gambit and Wolverine with acceleration = maximum; Nightcrawler 128, Psylocke 128, Magneto 200) and brakes $40/frame with no
  direction ($1F24A2/$1F24C0, `moveq`).
- **The variable jump already existed**: `AirSteer` uses gravity +$C (released, 350-400) instead of +$E while C is released
  and vy < -900. A 1-frame tap: Beast 36 px (held 124), Magneto only 74 (206): his released gravity is 80.
- **Hard landing**: a landing with a fall > 1099 (`+$1C`) goes to `XPlayer_StateHardLanding` ($1F31F0; Cyclops $1E3278 and
  Gambit $1D04C4 go through it), which only exits with time (register +$23) or with a press (`XPlayer_ActionPressed`
  reads **Pressed**, not the latch). Beast falls into it on every full jump.
- **Invincibility is `+$6A`** > 0: `XPlayer_TakeDamage` ignores the hit, `Obj_CollideSegs` skips the block hook;
  the game subtracts 1 per frame by itself. Blinking is another bit (`+6` $40, turned on only in pain). The dash uses `+$6A` without blinking.
- Ground attack (`XPlayer_GroundAttack` $1F2F0C) zeroes vx and sets `XPlayer_StateAttackCombo` ($1F2E56; end in
  `XPlayer_AttackRecover` $1F2B8E, which returns the held direction to the latch). Each class has its own attack states
  (Magneto $1CE34E.., Gambit $1D059C.., Psylocke $1B9198..): the mod does not list them; it marks "attack" when B was
  in the latch in a free state and the state stopped being free.
- Double step of 2P (`g_TwoPlayerStep`): `Pad_Update` runs once per pass, so a 1-VBlank press can be
  lost. The mod's clocks subtract 2 in this mode.

**Hook and data** (all with the mechanic off go back to the original):
| Where | What |
|---|---|
| $1F173A (12 bytes, XPlayer_Update) | `Movimento` ($204FF4 in the 12-14 build): redoes `tst +$6A / andi +6`, runs before the state, outside the demos (`g_DemoActive` $FFC7E6, `g_SndMute` $FFE954) |
| `EstadoDash` ($205430) | new dash state in `+$5C`; at the end it returns `StateControl` |
| register +$1E of the 7 (Beast $182A16, Cyclops $1E2A52, Gambit $1CEE64, Nightcrawler $1A6180, Psylocke $1B9002, Wolverine $1964F4, Magneto $1CD99C) | walking acceleration 80 -> `ACEL_ANDAR` 300 |
| register +$14 of Nightcrawler, Psylocke, Magneto | air acceleration = +$12 (668, 578, 650) |
| $1F24A2, $1F24C0 (`moveq #$40,d1`) | air brake with no direction `AR_FREIO` $7F |

Free states (`TabLivre` + vtable +$A6): `XPlayer_Walk` $1F3342 / `StateWalk` $1F33D0, `Stand` $1F39C4 /
`StateStand` $1F383A, `Crouch` $1F37F2 / `StateCrouch` $1F364E / `StateCrouchLook` $1F35DC, `StateLookUp` $1F09D6,
`StateDoubleJump` $1F2972. Crouching of the classes that have their own (Beast, Psylocke, Wolverine) does not count: no dash comes out of it.

**Mechanics:**
- Coyote: on the ground in a free state the counter stays at `MOV_COYOTE` (6); in the air, without bit 8 and free, C pressed calls
  the class's jump (vtable +$82) and clears C from Pressed and Latch (otherwise it becomes a double jump on the same frame).
- Buffer: C pressed in the air arms `MOV_BUFFER` (8) frames; if the double jump happened (bit 4 changed) it disarms. On the ground,
  with the landing processed (+$90 $200) and a free state or hard landing, it turns C on in Pressed and Latch.
- Cut: edge of releasing C, in the air, bit 8, vy < 0, free or attacking: vy *= `PULO_CORTE`/256 ($60). Magneto with A
  held (the flight of step 3) is left out.
- Dash: Y (raw `$FFFA58`/+2 with $4000 = 6 buttons) or double tap (3 buttons: a press in the same direction up to
  `TOQUE_JANELA` 12 frames after the previous one). Direction: the held one, otherwise where he faces. Turns on `+$6A` = 14,
  `+$5C` = `EstadoDash`, which keeps vx = ±`DASH_VEL` ($600), `+$22` = $600, `+$1E` = 0 and, if it started in the air, vy and
  gravity 0, with the run animation (`XPlayer_SetWalkAnim`). At the end: walking vx (or air vx and normal gravity),
  recharge `DASH_RECARGA` 30, held direction in the latch. State changed from outside (X-Man swap, script): the counter zeroes.
- Dodge (Y, `DASH_Y_TRAS` 1, requested in testing on 12-14 after v0.5): backwards from where he faces, without turning
  (`MV_DDIR` bit 1), ~66 px, with the last frame of the jump (descending) fixed and vx 0 at the end. Sprite frame = `+$2F`
  (`+$38` = the previous one); `Actor_SetFrame` $15E410 writes `+$2F` and, if it changed, clears `+$2E` bit 5 and turns on `+4` bit 3.
  Measured jumping (+$2F in the air): Beast $0E, Cyclops $13, Gambit $1E (then $20/$21 in the long fall), Nightcrawler $22,
  Psylocke $14, Wolverine $34, Magneto $2B; hard landing: Beast $03, Cyclops $1F, Gambit $17, NC $12, Psylocke $09,
  Wolverine $10, Magneto $2E. Table `TabEsquiva` per register (+$8C). In the air the game leaves `+$44` = 0 (no script).
- **v0.5 bugs on the test device (12-14, by savestate):**
  - Wolverine stuck in Siberia (x 4420, y 787): `+5C` = StateControl, `+4` $1000 (in the air) and **`+6` $2000** on.
    `+6` $2000 = climbing: turned on by `Wolverine_StartWallClimb` $196E64 and `Wolverine_StateGrab` $197116 (Nightcrawler:
    $1A6B4C, $1A70C6, $1A7112), turned off by the climb states ($1968F0, $196AA2, $196FCA; NC $1A669E...). In a free
    state with it on, the player sinks 19 px into the floor and never lands (clearing the bit by hand frees him). The mod's
    path: a B on the grab frame marked "attack" and the held direction (12 frames) "cancelled" to
    StateControl without turning off the bit (reproduced in v0.5 by `caso_escalada`). Fix: while climbing there is no attack
    marked, the attack mark expires in `ATQ_MAX` 60 frames, and a free state with $2000 turns it off.
    `+$BC` = grabbed object, `+$C0` & 3 = type (1 ceiling, 2/3 wall; 0 stays still in `StateGrab`).
  - Low jump: with C held to the end the height was the same as in v0.4, but the cut applied at any point of the
    rise; a normal press of 8-20 frames lost 10-30% (Beast 12 frames: 89 versus 95). Now it only cuts if C
    was released in the first `CORTE_JANELA` 8 frames of the rise ((vy - register+$10) / register+$E).
  - RetroArch: `.state` = RZIP v2 (zstd) with a `MEM ` block of RASTATE; `testes/estado_retroarch.py` decodes it; the mdtest `load_state` loads it into the exact ROM
    (and, in this case, into the new build too).
- **Free double jump** (`MOV_DUPLO_LIVRE`, requested in testing after v0.7): `XPlayer_CanDoubleJump` $1F293A
  accepts if `+$90` bit 4 (used) is zero and register+$4E < vy < register+$50. Only Nightcrawler (-1536..0; vtable +$92
  = $1F293A), Psylocke and Wolverine (-1024..768) have it; the others use $1F01F4 (no) and window 0..0. The mod writes
  -$8000/$7FFF into +$4E/+$50 of the three registers ($1A61CE, $1B9050, $196542): a double jump from the start of the jump to the
  ground, falling off the edge without jumping and after the dash. The impulse is the register's (+$52: NC 488, Psylocke 1106,
  Wolverine 768; Wolverine rises ~16 px). Bit 4 does not light on the press (the `StateDoubleJump` state $1F2972
  prevents another): the test measures the jump in vy.
- Cancel: marked attack + C in the latch (ground, after `ATQ_PULO_MIN` 4 frames), held direction (ground, after
  `ATQ_ANDAR_MIN` 12; the direction goes back to the latch, like `AttackRecover`) or C pressed in the air with a double jump available
  (vtable +$92) -> `+$5C` = StateControl, `+$6C` = 0, clears $200000. Pain (+6 $40) or death unmark it. The dash
  also comes out of an attack.
- Turn: on the ground in `StateWalk` with the direction opposite to the speed, vx = 0.

### Mod RAM ($FFFEC0-$FFFEE3)
| Addr. | Size | Use |
|---|---|---|
| FFFEC0 / FFFED0 | $10 | P1 / P2 block: +0 coyote, +1 buffer, +2 double jump bit on the press, +3 dash (frames), +4 recharge, +5 dash direction, +6/+7 last tap and frames since it, +8/+9 marked attack and frames, +$A pending attack, +$B dash in the air, +$C cancels, +$D coyote jumps, +$E word dashes (the last 3 are for the tests) |
| FFFEE0 | word | $4D56 = blocks zeroed since boot (RAM does not start at zero) |
| FFFEE2 | word | buffer jumps (tests) |
| FFFEE4 | word | troca.asm: `XP_PULADAS`, empty selection scenes skipped (tests) |
| FFFEE6 | byte | troca.asm: `XP_DEMO`, 1 = demo running. Free: $FFFEE7-$FFFEFF |
The blocks (except the test counters) are zeroed when the level counter ($FFC7DC) is at 0-2: nothing from one level
passes to the next.

**Measured** (`teste_movimento`, Beast at SavageC1, original -> mod): maximum walking speed in 13 -> 5 frames;
turning from +900 to negative in 13 -> 2; coyote: C 2 frames after leaving the edge rises 112 px (original falls), 12
frames after does not jump; buffer: C 4 frames before landing jumps on landing (original does not), 16 before does not; tap of
C: Beast 36 -> 24 px, Magneto 74 -> 16 (held equal, 124 and 206); dash 78 px in 16 frames, `+$6A` from 13 to 2,
straight in the air (y ±1), recharge of 30 frames; does not go through the SentinelsD1 wall (Gambit against it at 908 stays at
908, ground and air); B + C: in the air on the same frame (original 9 frames later); B + direction: walks 16 frames after the B
(original ~29). Same on the 2 cores and on the 3-button and 6-button pads; P2's dash through controller 2.

## Title screen of step 8 (2026-12-14)

Found by reading `Cerebro_PlayIntro` ($65E6C, scene 48 LogoAndDemo) in the disasm and checked in VRAM through `mdtest`
(planes, sprite table at $F000), original at frame ~1440 after the start of scene 48.
- **"CLONE WARS"** is a sprite: frame 1 of `Art_CerebroSpr` ($618DE, definition type $18; jt[440] = `$DE2(a5)`,
  whose `jmp` is in the ROM at $FE2, pointer at $FE4). The game draws the frame into a bitmap (`Spr_RenderToBitmap`) and
  enlarges it in software (`Cerebro_BigSpriteInit/Decode/Draw`): from x $A0 to x $48 ($664EE), then rises from y $95 to
  $8F (x from $666D0 to $666C4). On screen: 5 sprites 4x2, tiles $5DC.., palette 2, x 72..231, y 143. Tile reservation
  $2C ($664A0 `move.w #$2C,-$1E0(a6)` and $664B2 `addi.w #$2C,g_VramTileCursor`). Frame 0 of the same definition is the
  X-MEN logo. Pieces of 8 bytes {x, y, attr (high nibble = tiles-1, low = size), tile offset}.
- CLONE WARS font (14 px per letter, 13 useful lines out of 16): only C L O N E W A R S. Step 8 built P (the A without
  the right leg) and U (top of the L's stems, sides and bottom of the O).
- **"DEVELOPED BY  HEADGAMES, INC."** is text on plane A: `Cerebro_PrintText` at row 21 (TextWinBottom-1),
  column TextWinLeft+1 = 6; text window at columns 5..34. ASCII font $20-$5F at tile $6C0 + (c - $20),
  palette 3, priority (uppercase only; it has hyphen and digits). String `Str_DevelopedByHeadgamesInc` at $66B04
  (30 bytes). "PRESS START" uses another font, a sprite one, at $640 + (c - $20).
- **Mod** (`patch/titulo.asm`, `SEM_TITULO` turns it off): `patch/gerar_titulo.py` generates `titulo_plus.inc` (copy of the
  definition, 5868 bytes, with frame 1 of 240 px: the 8 old pieces 38 px to the left + 2 pieces 4x2 of the
  " PLUS", +16 tiles; box (-120,-18,120,-2)); the pointer at $FE4 points to it; reservation $2C -> $40 tiles (VRAM
  $5DC..$61B, free on the title: the rest of the title is below $5DC or from $640); final x $48 -> $28 in the
  three places. The patches change only the opcode and immediate (4 bytes) and leave the original displacement: the
  "middle of an instruction" warning of `mdpatch` is expected. The line sits at x 40..279: centered and inside 4:3 in Wide, nothing in the
  strips. The credit "MOD BY STEVEMAUCARATER - 2026" has 29 letters, like the original: it goes in its place, columns 6..34,
  4 px right of the exact center (like the original).
- Test `teste_titulo.py`: original x mod in one process each, normal and Wide cores; row 21, enlarged line pixel
  by pixel (= frame 1 of the definition that $FE4 points to, and the first 160 px = CLONE WARS of the original), x 40..279,
  planes A and B (columns 0..39) and other sprites equal to the original.

## Third-party material (map only; we redo everything in `main.asm`)

### crabsmack/xmen2disasm and xmen2-pc (GitHub, cloned into `ref/`)

- **MIT** license in both (copyright 2026 crabsmack). The port's engine (segagenesisrecomp) is PolyForm
  Noncommercial, but we use nothing from it. MIT allows copying with the copyright notice; even so we only
  use names, addresses and explanations as a map. Credit in the README/opening.
- Works as a map: names of the 3621 functions (imported into this project's Ghidra with `mdghidra funcao`, via
  `ghidra_lote.txt`), `src/ram.asm` (546 globals, converted to absolute address), `docs/NOTES.md`
  (subsystems, character record, class slots, camera, streaming, pause and cheats).
- The port documents for 16:9 widescreen (400 px) the list of **all width points** of the game (drawing
  cuts, activation/spawn windows, camera limits, map streamer, HUD, sprites
  that wrap around the 9 bits of X) and the 2P at 60 (just `g_TwoPlayerStep = 0`). Excerpts in
  `ref/xmen2-pc/docs/NOTES.md` sections E3 and E5. Direct map for steps 1 and 4.
- The script cites a "bug of the Magneto boss with widescreen" and "Gambit idle animation not used": in the port,
  Gambit's idle is picked at random by `GAMBIT_IDLE_CHANCE $ED5` (NOTES, P34_SelectIdle). Look there in step 3.

### IPS from BillyTime! Games (in `ref/ips/`, nothing run)

Downloaded: RHDN 5684 "X-Men 2 SRAM" v1.1b (`X-Men 2 - Clone Wars SRAM.ips`), RHDN 8110 "SRAM - Wall
Warp" (69 bytes, on top of the SRAM) and Romhack Plaza "Ultimate X-Men 2" v2.0 (`Ultimate X-Men 2 v2.ips`,
applies straight to the original and already includes the SRAM). RHDN 10052 (BlodTor) has no direct download on the page.

**SRAM (5684)**, also inside the Ultimate:
- Header: name "X-MEN 2 SRAM", `$1A0` ROM end $27FFFF, `$1B0` "RA" $F820 SRAM $200001-$200200 (odd
  bytes). The ROM goes to 2.5 MiB ($200000-$27FFFF almost all zero; the new code sits at $1FFEF0-$1FFFCF,
  which is $FF free at the end of the original, and at $2092xx-$2094xx).
- `$005DDE` (`addq #1,CENA` in Game_SceneLoop) -> `jmp $1FFEF0`: saves the scene (`movep.w` at $200001,
  turns on the SRAM with `$A130F1 = 1` and turns it off) at each new level.
- `$15C6AC` `beq` -> `nop` and `$15C700` -> `jmp $1FFF20` (in Pause_HandleInput): enables the C+Right combination
  in the pause to load (reads the scene from the SRAM, `CENA = saved - 1`, leaves the pause) and Left+C to go back to the
  selection. With no save recorded, black screen.

**Wall Warp (8110)**: `$1F8BAC` (Obj_CollideSegs) -> `jmp $1FFF60`: if `$FFEB38` (P1 +$90) = $A0
(Nightcrawler's teleport flags), it returns "no contact" and the teleport goes through walls. P1 only.

**Ultimate X-Men 2 v2.0**, besides the SRAM and the Wall Warp:

| Range | Original -> Ultimate | What it does |
|---|---|---|
| $05CFA5 | $1E -> $0F | Tusk_Init: life 30 -> 15 (half-life Tusk) |
| $0DCFA3 | $3C -> $FF | Blast_StateStick: 60 -> 255 frames ("electric doors open longer"; check in step 2 that it is the door) |
| $1179AD | 3 -> 4 | XPowerPlusPowerUp (large DNA): +3 -> +4 bars |
| $117AD6 | `move.w #$900,$68(a4)` -> `jmp $209300` | MondoPlus (full-life DNA): life $900 and `addq #1,g_P1Lives` (+1 life, always to P1 even if P2 picked it up) |
| $182A16-$182A1D | 04 04 04 04 04 08 08 08 -> 08 08 08 08 08 0F 0F 0F | Beast's register: attack strength doubled |
| $1B9006 | 2 -> 3 | Psylocke register +4: stronger sword |
| $1B9011 | $51 -> $40 | Psylocke +$E lower gravity: jumps higher |
| $1CD9AB | $23 -> $15 | Magneto: lower gravity |
| $1CEE73 | $46 -> $41 | Gambit: lower gravity |
| $197A6C | 3 -> 7 | Wolverine_Update: regenerates up to 7 bars (the script asks to keep 3 and speed it up: change `$197A64` $384 -> $E1) |
| $1F2175 | 1 -> 2 | XPlayer_UpdateCharge: charge 2x (applies to all who use the meter) |
| $1F01F5, $1F2969, $1F2B62 | CanDoubleJumpNo -> `jmp $209200`; CanDoubleJump 0 -> 1; DoubleJump -> `jmp $1FFFA0` | Magneto's flight: Magneto's double jump (class low word $379A at $FFEAAA) becomes a fixed impulse vy = $F900 |
| $1CDB8E, $1CDBAC | Magneto_AirSteer -> `jmp $2094A2` / `$209400` | 8-direction flight while on with A in the air (flag at `$FFD030`), C locks in place; speeds $280 / $220 |

Note: the Ultimate's code at $2092xx-$2094xx sits in the space where the SRAM is mapped ($200000+);
it works because the SRAM is only turned on during the save. In our mod (step 6) the save goes at $300000 if the
ROM passes 2 MiB (Urban Strike lesson) or the new code stays below $200000.

## VBlank wait asleep (v0.15)

`NovoWaitVBlank` (`main.asm`, `DORME`) used to poll the VDP status, and the emulator interpreted every turn. Now it sleeps with `STOP #$2000`.
- **When it sleeps:** V-int hook = `VDP_FrameUpdate`, V-int on in register 1, mask 0 and outside VBlank. Otherwise, the old wait.
- **Gain at 500%** (ms per frame on the PC): normal core 0.85 against 1.43, Wide 0.88 against 1.35; 37-44% and 29-36% over all runs.
- **Same game:** 23 levels, 1P and 2P, two cores, 400 and 500%: RAM (minus the stack), VRAM and screen identical, 184 of 184.
- **Genesis Plus GX trap:** with overclock it runs a few instructions after `STOP`. If one of them masks the V-int, the CPU never wakes
  up. Here the next instruction opens the mask. Tests: `teste_espera.py`, `teste_dorme.py`.

## CloneA5 in 2P: frozen screen on entry (fixed in v0.16)

Entering scene 43 with two players could stop the game for 43-64 s at 100% and 8-12 s at 500%.
- **The garbage is in the original too:** in 2P `CloneA5_InitCamera` calls `CloneA5_CamApply` before `BroodBoss_Init` ($0866CE) sets
  `g_SceneVar3B24`/`3B22` (arena x/y). What is there is the pointer to the selection cursor, read as y = 27284. The original gets
  away with it because `Map_StreamRows` limits the drawing to `g_FgMapExtraH`.
- **The fault was the mod's:** `SaltoStream` brought `g_FgStreamY` close to that scroll, outside the map. The limit `g_FgMapExtraH - y` went
  negative and the `dbra` wrapped: ~62 thousand rows.
- **Fix:** `SaltoStream` clamps the scroll to the map first. Now VBlank stops for 2-4 frames at 100% and 0 at 500% (original 16-17 and 2).
- Of the 23 levels, only this one opens with garbage in the camera. Test: `teste_carga.py`.

## Free space in the ROM

- `$1FFED2-$1FFFFF` is $FF after the sound driver (BillyTime uses $1FFEF0-$1FFFCF). Little. `mdpatch` expands
  the ROM by default; at 2 MiB+ the save has to go at $300000.

## Ghidra

`ghidra/`: imported, seeded with `cob.txt` (13 MAME runs + 3621 disasm entries; 4154
functions, 14 PCs outside a function) and with the disasm names (`ghidra_lote.txt`: `funcao` for each one,
`renomear` for ~45 globals; 12 entries did not become functions). `patch/simbolos.inc` has 3659 names.
The decompiler does not know that A5 = $200 (it shows `unaff_A5`): read `-d(a5)` by the rule above or from the disasm's
`src/f/<ADDR>.asm`, which already comes commented.

## Tests (`testes/`)

`xm2.py` (addresses and shortcuts: `entrar`, `ir_para_cena`, `esperar_fase`, `Laço`; step 5: `troca_ligada`,
`escolher` (swap through the row), `passar_ate` (gets through the Cerebro by pressing B)), `teste_1p.py`,
`teste_2p.py`, `teste_fases.py` (23 levels by RAM + selection + Magneto), `teste_velocidade.py` (23 levels
1P/2P at 100/400/500% + cycle with no controller; `MD_OC=400` runs only one; at 400%+ it fails with more than 3 s in a row
below 50 passes/s), `medir_fases.py` (pace per level), `teste_ritmo_2p.py` (2P at 60 with the game pace
of 1P), `teste_overclock_tela.py` (same RAM and screen at 300/400/500% on both cores; catches the VBlank race),
`teste_ajustes.py` and `teste_clone.py` (step 2: measure original and mod, original in a second process),
`teste_poderes.py` (step 3, same), `teste_wide.py` (step 4: detection, 23 levels and bosses on the Wide core,
camera, mirroring of the strips through VRAM (`espelho_*`) and title framerate (`titulo_fps`); `WIDE_CASOS=fase_2,chefe` runs only those, `WIDE_NORMAL=1 ... --caso` measures on the normal core),
`teste_troca.py` (step 5: 6 buttons, 3 buttons and Wide; v0.14: `regras`, `elevador`, `queda`, `agarrado`, `dois`, `regras3`, on the 2 cores; each mode in one process), `teste_sorteio.py` (Siberia
random pick: 10 boots in a row with the same SRAM, each in one process, on both cores), `teste_save.py` (step 6:
save, reload and continue, new game on top; 6 buttons, 3 buttons and Wide), `teste_movimento.py` (step 7:
coyote, buffer, jump cut, dash, cancel attack, acceleration; 6 and 3 buttons on the 2 cores and the original),
`teste_titulo.py` (step 8: CLONE WARS PLUS and credit, original x mod on the 2 cores), `teste_entre_fases.py`
(23 level passages: no frame of the empty selection scene, screens with text appear, X-Men, pool and save
right, mod on at the 1st step of each level's loop; 1P and 2P on the 2 cores; and the 4 boot demos without the mod,
including skipped with START).
`teste_progresso.py` (nothing locks progress: 36 cases on the 2 cores, 21 of them fail in v0.9 and 5 in v0.10; the robot lives in `robo.py`; see "Gates and
locks"). `teste_magneto.py` (flight and ball), `teste_sonda.py` (Wide detection on boot and reset, with and without Frameskip),
`teste_espera.py` and `teste_dorme.py` (VBlank wait asleep: same game, never sleeps forever), `teste_carga.py` (entering every level without a frozen screen), `teste_prioridade.py` (whoever comes in doesn't go behind the scenery).
Tools: `caca_overclock.py` (state at 100% + input by pass, compares RAM/screen/VRAM/CRAM between CPU
Speeds; `tudo` sweeps the 23 levels), `cenas_overclock.py` (duration of the scenes outside the level by CPU Speed).

## Log
- 2026-12-18: v0.19 ($7EC1), black margins in the ending and credits.
- 2026-12-18: v0.18 ($B78E), swap buffer, 1 s crouch camera, Magneto's aim and flight camera, looking down while falling.
- 2026-12-16: $92C6 (based on v0.16): whoever comes in stays at the same depth as whoever was there ("Depth of whoever comes in").
- 2026-12-16: v0.16, CloneA5 in 2P no longer freezes on entry.
- 2026-12-15: v0.15, Magneto's flight on the second C and ball to the edge, Wide view always on, VBlank wait with `STOP`.
- 2026-12-15: v0.14, swap with 0.5 s standing still instead of 3 s and the 2P row at the bottom (section "When the swap unlocks").
- 2026-12-15: end of the sweep (for v0.11): fixed direction of the SentinelsB2 barriers, `FaseFalhou` criterion, Exodus,
  Deathbird that vanished in the dive, X-Man that entered outside the map after Cyclops/Gambit, SavageBio, SavageA2/A3 doors and end of the game taken to the next level (`testes/robo.py`).
- 2026-12-15: v0.9 bug (stuck at the Sentinel boss) and sweep of the 23 levels: section "Gates and locks",
  `patch/portoes.asm`, `bolsoes.inc`, `gera_bolsoes.py`, test `teste_progresso.py`.
- 2026-12-15: own demo signal (`XP_DEMO`, section "Demo signal"): the mod no longer stays
  off in the ~8 s of the AvalonB1 opening; `teste_entre_fases` checks the 23 levels and the demos.
- 2026-12-14: polish after v0.7. Empty selection scenes between levels no longer run (`PulaSelecao`,
  `PulaClone`; section "Scenes between levels"), test `teste_entre_fases.py`; battery (16 tests) at 100% and `MD_OC=400`.
- 2026-12-14: step 8. Title screen: CLONE WARS PLUS and the mod's credit (section "Title screen of step 8"),
  `patch/titulo.asm`, `gerar_titulo.py`, test `teste_titulo.py`; the whole battery passes at 100% and `MD_OC=400`.
- 2026-12-14: step 7. Dead Cells-style movement (section "Movement of step 7"), `patch/movimento.asm`, test
  `teste_movimento`.
- 2026-12-14: step 6. Direct boot into Siberia with a seed in the SRAM, one-slot save and CONTINUE in the Siberia pause
  (section "Save of step 6"), `patch/save.asm`, tests `teste_save` and new `teste_sorteio`.
- 2026-12-14: step 5. Dynamic swap, pool and no lives (section "Dynamic swap of step 5"), cause of
  "always Gambit", `patch/troca.asm`, `gerar_rostos.py`, tests `teste_troca` and `teste_sorteio`.
- 2026-12-14: step 4. Wide view and camera (section "Wide view and camera of step 4"), `patch/wide.asm` and
  `gerar_wide.py`, test `teste_wide`, `--wide` in `medir_fases`/`teste_velocidade`, `xm2.terreno`.
- 2026-12-14: step 3. Powers (section "Powers of step 3"), test `teste_poderes`, `xm2.solido`/`mapa_txt`,
  generator `patch/gerar_raio.py`.
- 2026-12-14: step 2. Easy tweaks (table "Tweaks of step 2"), tests `teste_ajustes` and `teste_clone`,
  test shortcuts in `xm2.py`.
- 2026-12-14: step 1. 2P at 60 passes (`PASSADAS_2P`), VBlank race fixed (`NovoWaitVBlank`),
  tools `caca_overclock.py` and `cenas_overclock.py`, tests `teste_ritmo_2p`, `teste_overclock_tela`,
  slowdown criterion at 400% in `teste_velocidade`.

- 2026-12-14: step 0. ROM imported, Ghidra with coverage from 13 MAME runs + 3621 entries and
  names from xmen2disasm, RAM map checked, IPS compared, battery passing, experiments with 2P at 60
  and X-Man swap mid-level.
- 2026-12-14: finish of step 4. Mirroring of the strips on the fixed screens and in the AvalonA2 room (`EspelhoFaixas`),
  sprites only in the strips vanish outside the levels; title framerate measured: same as the original. Test device at 500% on Wide.
- 2026-12-16: the Wide probe, filling the width variables and the VBlank wait moved from `patch/` to
  `ferramentas/asm/nucleo.inc` (macros `SondaWide`, `MargemWide`, `EsperaVBlank`). The ROM comes out identical to v0.16 ($70AB),
  also with `-D DORME=0` and `-D SEM_WIDE=1`.
