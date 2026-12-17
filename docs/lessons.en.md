# Lessons learned

Translated from [licoes.md](licoes.md). They come from the first mod (Urban Strike, December 2026). Each lesson
cost a real failure; the details about the game are in [NOTES.en.md](../projetos/urban-strike/NOTES.en.md).

## Reverse engineering

- **"Never used" has to come from running the game, not from reading code.** I found a mid-mission character switch
  "unused" because no code filled the pointer; 60 minutes of random play showed the aircraft switch happening. Before saying a
  path never runs, cover it with play (mdtrace coverage or an mdtest endurance run).
- **Screen variables mislead.** `$FF05D7` looked like "game mode" and was 13 in Baja; `$FF470A` = 1 holds for the menu *and* for the status
  screen. Pick markers by checking several screens and campaigns, and prefer what the routine itself writes on entry.
- **The game may already have the mechanic.** Auto-aim already worked out speed and duration to the target; P2's shot became a fake target fed into that
  path. Before writing new physics, look for the path that does almost the same.
- **Read an object's whole path to the end**, not just its birth: a projectile ends by terrain height, not by duration, and terrain is only
  recalculated in flight on some maps (bit 7 of `$FF1056`). That only showed up after measuring trajectories frame by frame.

## Patching

- **Black screen at boot after a patch = protection.** Urban Strike checks a 32-bit sum of the ROM and the "ROM end" in the header. `mdtrace --trace`
  on the frozen frame shows the loop; `[protecao] soma32` and `fim_header = manter` solve it without disabling the protection.
- **Hooking an instruction that isn't called**: `hookjmp` for stretches with no `rts` nearby; the `mdpatch` report shows what was covered. Always read it.
- **Hardware input needs a sanity check.** On some emulators an empty port 2 reads "everything pressed", which froze the new screen. Up+down or left+right
  together = no controller.
- **Give visibility some slack.** The crosshair vanished for 1 frame when the game lagged, because it required an update on the previous frame; an 8-frame
  tolerance fixed it.

## RAM for the mod

- **"It was never anything but zero" proves nothing**: the game writes zeros. Urban Strike clears blocks when a mission starts, another when you switch
  aircraft, and almost all RAM when the demo cycle restarts.
- **Procedure**: find the routines that clear RAM (`mdtrace --bp` on them, look at A1/D0); choose outside them and with no reference in the code (`mdghidra faixa`);
  measure how deep the stack goes on every stage (`mdtrace --minimo`); only then confirm with **sentinels** (free bytes filled with a pattern, checked over a
  long endurance run on every stage). The safest spot is usually next to the few bytes the game itself preserves.
- Initialize with a magic number; rebuild volatile variables when the menu opens.

## Tests

- **Suspect the measurement first.** Half the "bugs" in the long tests belonged to the test: sampling while the sprite table was being rebuilt, a reused projectile
  object joining two trajectories, objects that aren't projectiles pointing to the weapon, structure addresses that change per stage. Before fixing the mod,
  prove the measurement is right.
- **Drift isn't a bug.** Games that skip frames when the CPU is busy shift the simulation by one step with any extra cycle. Use a **control ROM** (same hooks, only
  the original instruction) and compare: if the control also drifts, it's timing.
- **Savestates don't cross ROMs** (the core froze). To start different ROMs from the same point, copy the RAM (`md.write`) and leave the stack alone.
- **RAM cheats instead of playing**: a win forced through the game's own path (objectives done + ending state), same for game over, a password typed in the
  interface, teleporting to the map edges. That covers transitions a bot wouldn't reach.
- **The test set that worked** (`projetos/urban-strike/testes/`): functional 1P/2P, 1P x original on every stage, transitions, edges, long endurance with sentinels
  and sprite chain, chaos from boot (half the seeds already inside the mode under test, or chaos never gets there).
- **A freeze detector watches the main loop, not just VBlank.** The CPU can go off the rails while the interrupt keeps counting frames. Use something only the main loop updates.
- **A crash you can't reproduce needs a diagnostic screen.** Games with empty exception vectors ($FFFFFFFF) stop without a trace; stubs in the free vectors showing vector, PC,
  registers and stack turn a player's report into a photo of the guilty instruction. Keep vectors that hold code, and the sum compensation.
- **A "stop" that's the same at every speed can be a crash, not a wait.** In Landstalker, 496 frames without a loop turn
  looked like a cutscene; it was an exception the game only writes to RAM. Every meter checks for the exception before classifying.
- **A disassembly that reassembles byte for byte doesn't vouch for the expanded variant.** The 4 MB one of Landstalker had SRAM write-protected
  and tables at odd addresses. Prove saving and room changes before building on top of it.
- **Doubt the tool when an obvious path doesn't happen.** In `mdtrace`, two events for the same button in `--input` used to erase each other (fixed).

## Working with the person who asks for the mod

- They decide through rounds of questions until they say "start"; the closed spec becomes a summary to confirm before coding.
- Before stating something about the game (stage structure, what counts as a "mission"), check the data. They know the game as a player, and the internal structure can
  differ: the on-foot parts are internal "campaigns", but to a player they belong to the mission.
- Unattended work while they're away: tests through RAM and numbers, without making images or video.

## Widescreen (Genesis Plus GX Wide core)

- The core only shows what's already on the plane and in the sprite table. First find the terrain window the game keeps (origin + 512 px) and center the camera in it; in Urban
  Strike, shifting the limits was enough.
- The window layer (regs. 17/18) is drawn differently: use reg. 17 = 0 and a horizontal window. It starts 8 px before the 320.
- Fixed screens: measure the sides (40 px) by color instead of looking at each one; only a few are left (graphics preloaded off screen, a background that isn't black).
- An "identical to the original" regression test needs a build without widescreen.

## Saving mid-stage (SRAM)

- **Restoring the entire RAM works** if the game is already on the same stage and at the same point of the main loop, and a routine redraws everything: coming back from pause.
  Prove it before writing assembly: `md.write` the RAM in another process, pause, and compare screen and RAM.
- **ROM above 2 MiB:** SRAM at `$300000`, not `$200000`. Test with a tiny ROM on both cores.
- `md.load_sram(data)` (before the first `run`) simulates powering on with a save; `md.sram()` only returns up to the last byte other than $FF.
- **A new variable in the mod's RAM breaks the test sentinels**: they start at `v_fimSave`, the end of the used area.
- **A script that edits a file should work out the text before opening it to write.** `open(p, "w").write(f(...))` empties the file if `f` fails; that happened to a notes file that wasn't in git.

## Redrawing a game screen can leak VRAM

Urban Strike's image routine reserves tiles on every call. The mod called it a second time and the menu only released one: the next screen ran out of room and the game went black. When calling
a game's graphics routine, compare the free-tile counter before and after. The chaos test passed with "0 samples in flight": zero samples is a failure, not a pass.

## Changing the balance exposes the game's own bugs

Doubling the fire rate brought out a freeze that Urban Strike already had (pausing during the helicopter's explosion). After changing fire rate, speed or the number of objects, run several long random seeds,
not just the ones the tests already used: the winch test's "no cargo found" failure looked like bad luck, and the freeze turned up while looking for another seed.

## Teleporting in tests: wait for the camera to settle

In Urban Strike the camera takes up to ~20 s to settle after the helicopter's position changes, loading and unloading areas on the way. Memory, objects and lag measured before that belong to another place.
"The VBlank counter stopped" also happens while loading: run 300 more frames before calling it a freeze.

## More enemies: load only what's near the screen

Little more fits if everything stays in memory over a wide radius. Finding how the game already removes and restores objects (here, when the map chunk changes) and using the same over a smaller radius paid off more than
cutting enemies. Side effect: the heap fills with garbage and the compressed save grows; clear free memory before compressing. Budget by measuring, not by calculating.

## A test that looks for a state by playing at random breaks on every change

`teste_guincho` found cargo with fixed seeds; P2's crosshair limits changed, the runs took another course and it failed with no defect. Use randomness once to find out **where** the state happens, then take the game
straight there through RAM in the test (from several minutes to 1 s).

## A bug only the player sees: read the RAM from their emulator

With the game open, even paused, you can read the core's memory inside the RetroArch process, find the 68000 RAM and write it into the test bench
(`md.write`, up to the mod's own RAM) on the same stage. Hours of attempts had not reproduced the NEW+ map corruption. This did it in seconds, and
then I removed one item at a time from the game's lists until the bug went away.

When you copy a game record to another place in the ROM, check whether any code reads **before** it (a negative offset).

## A vblank counter doesn't measure slowdown (Urban Strike, 2026-12-05)

To measure slowdown, use a counter from the game's main loop, not the vblank one: the vblank counter goes up 60 per
second even when the game runs at 30. Find it by comparing two RAM snapshots 60 frames apart, idle and in combat: the
loop counter goes up 60 when the game is light and less when it's heavy. And a state forced into RAM right at stage entry
(mission end, for example) can be undone by the initialization: wait for the stage to start before writing.

## mdtest: a core option nobody asked for (2026-12-05)

Genesis Plus GX Wide reads the variable's `value` even when the frontend answers False. `mdtest` left the value from the
previous question in place: with `overclock = 400`, the next option (extra columns) also became 400 and the screen came
out 1472 px wide. Fixed (`value = None` when the option doesn't exist). Any core option passed to `MD` before this may
have leaked into others.

A test with a fixed frame ("at frame 1560 the N hasn't shown up yet") breaks with overclock: the game does more per
frame. Wait for the game's state (step counter, flag), not a frame number.

A height map isn't the drawing: in Baja the "ground" (height 0) includes the walls and legs of the platforms, and an
enemy placed there shows up in the water or on the side. To put someone "on top" of something, take the mask from the
screen itself (floor color, world = screen + camera) and check with a test. When teleporting the helicopter to take a
photo, the camera overshoots and comes back: wait for it to stand still (several frames with the same value) before the
screenshot; see `gerar_conves.py`.

## A test hook that reads RAM: RAM doesn't start at zero (2026-12-05)

An `ifdef NP_TESTE` that swapped the effect for an address read from `$FFFF18` "if not zero" crashed the game with an
address error on first use: the game leaves `$FFFFFFFF` there. In the test it looked like the loop had hung. Before
calling it a hang, read the vector and the exception frame (`$FFFF00` and the stack saved at `$FF0000+60` by `Diag`): the
PC and the accessed address point at the instruction right away. Test hooks only with a value the test itself writes,
and removed afterwards.

## A sprite or effect from another stage: its tiles aren't loaded (2026-12-05)

In Urban Strike each stage loads only its own sprites into VRAM. I picked as "dust" an effect that, tested in Hawaii,
looked like a beige column; it was the death animation of the Main Rig foot soldier, and in Baja it showed up as a giant
soldier dying. Before using an object or effect from the game, find where the game itself uses it (references to the
address) and check it belongs to the same stage; and test the visual **in the stage where the player will see it**, with
an image big enough to recognize. For the same reason, the position of a game object "next to the building" is measured
on screen: the rectangle stored in the record isn't the drawing.

## Wide screen photos: add the 40 px on the left (2026-12-05)

On the wide core the screen is 400 px and starts 40 px before the camera: screen X = world X − v_camX + 40. Marking
rectangles or positions on a photo without those 40 leads to wrong conclusions about where things are drawn (in Urban
Strike, the ruin seemed to be in the right half of the building, and the reinforcement soldiers ended up outside the
crater). Before drawing a conclusion from a marked photo, check the mark against a known object (the helicopter itself).

## A value the game keeps twice: change every copy, not just the one you see (2026-12-05)

The game can keep the same number in two places and use each for something different. In Urban Strike the object's
health (`$2C`) accepts or refuses a shot, but death is decided by the slot's health (`$C`). The mod only lowered the
object's: after half the damage the object sat at 0, refused shots, and the helicopter never died. When changing a game
value, look for whoever else reads it (a read watch in `mdtrace`, or the whole routine up to the death) and test the end
result (the enemy dies), not just the number written.

## Core overclock only kicks in after ~100 frames (Zero Tolerance, 2026-12-11)

Genesis Plus GX delays the overclock after boot and after `load_state`: at 400%, the first ~80
frames after loading a state came out identical to those at 100%. Speed measurements with
`opcoes={"..._overclock": ...}` are only valid after running some 150-300 frames.

## mdtest state in MAME: copy the whole RAM (Zero Tolerance, 2026-12-11)

When `mdtrace` can't reach a situation (the enemy didn't spawn through MAME's input path, not even
with teleporting), copy the RAM of the mdtest state into MAME: `--escreve` with every word from
$FF0000 up to below the stack, on a frame where the game is already in the same stage, calling
`mdtrace.main([...])` from Python (the Windows command line can't hold 28 thousand writes). From
there `--watch` and `--trace` show the code. To find out which call in the loop does what, without
a PC in mdtest: a test ROM with a mask in RAM that skips each chosen `jsr`.

## Cost before implementing: profiler and simulation (2026-12-11)

To know how heavy a routine is without a debugger: a hook around the `jsr` that reads the HV
counter (`$C00008`, high byte = line) and the game's VBlank counter, and adds up the lines in a RAM
variable; `mdtest` reads the sum. Lines since the VBlank: `v - $E0` if `v >= $E0`, otherwise
`v + 38` (NTSC). Careful: the measured time includes the game's own waits (in Zero Tolerance the
drawer waits for the DMA), so compare at 100%, where the CPU is the bottleneck.
To predict the cost of a big change (a wider 3D view), simulate it first: burn CPU in proportion to
the extra work (`subq.l`/`bpl.s` = 18 cycles per iteration; the overclock speeds up the burn the
same as the game) and stretch the DMA to the new size (a spare destination corrupts the VRAM, but
the timing comes out right). Half an hour measured what the implementation would have taken days to
show.
In H40, about 7.6 KB of DMA fit per VBlank; going past that costs a whole VBlank per frame.

## Widening a raycaster and giving the player a fixed pace (Zero Tolerance, 2026-12-11)

- **A defect only on screen, RAM correct: look at the DMA.** An empty strip in the wide view had
  the right framebuffer in RAM; the "wide frame" signal was erased by part 2 of one frame's DMA
  before part 1 of the next. For a signal that has to hold across a multi-part DMA: copy it in the
  first part and let the others read the copy.
- **Find every site of a screen constant by code pattern**, not only by RAM reference:
  projection = `divs` followed by `addi.w #$40` (half width); sprite drawer = `lea` of the
  framebuffer base minus 4; readers of the z-buffer center = address of the middle of the table. A
  grep over the linear disassembly of the whole ROM finds them all at once; coverage says which
  ones run.
- **A constant VDP command can be found by grep**: a VRAM write at address A = `$4000_0000 |
  (A&$3FFF)<<16 | A>>14`; a plane range becomes a pattern like `#$4[2-7]xx0003`.
- **Rewriting the tile map every frame is expensive**; one or two sentinels read from VRAM say
  whether the game redrew the panel, and only then rewrite.
- **Running the player's logic N times per frame**: on the extra steps, "previous frame's button" =
  "current button" (otherwise one tap counts N times); on a frame with no step, keep the new
  buttons for the next step. In the recorded demo, 1 step per frame. Leave a RAM variable that
  forces 1 step per frame for the tests that compare step by step with the original ROM.
- **Get into the game in tests by state (full health, player created)**, not by the rate of an
  animation counter: any change to the mod's speed breaks the second way.
- **A hook must never cover a conditional branch with `hook` (jsr).** The `jsr` in place of
  `cmpi` + `blt` erases the `blt`: whatever came after (an `rts`) now always runs, and the whole
  sprite drawer vanished without any test noticing. If the covered stretch has a `bcc`, use
  `hookjmp` and redo the branch at the destination; also check the instruction right after the
  stretch (the `sub` that only ran on the branch path). And every visible effect needs a counter or
  a check in the test: "the code runs" doesn't show up in any RAM by itself.
- **Death stops the logic on purpose**: a "didn't freeze" test only counts stalls with health > 0.

## A screen with more sprites than the game engine can handle (The Immortal, 2026-12-12)

The 10-figure inventory went past the limit of one pass of the sprite queue (425 tiles) and of the
sprite buffer (488). Instead of touching the engine: queue the figures one row at a time, copy the
tiles into VRAM that is free **on that screen** (the background, because clearing the view zeroes
the tile table and everything is resent on exit) and keep the finished entries; each frame the game
builds only what changes, and the fixed entries are chained onto the end of the table (up to 80).
First check who zeroes and who resends the VRAM you are about to borrow.

A new helper subroutine must save the registers it uses: an `InvCalcPag` that used d1 as scratch
erased the slot its caller had computed, and the cursor fell on the last item of the page. A test
that reads the screen after a step waits for a "screen sent" counter, not a few frames: changing
page darkens and redraws over several frames.

## Button hint (QTE): validate with a simulated player, not with theory (The Immortal, 2026-12-12)

To know whether a hint gives enough time, measure the deadline for real with savestates: at each
prompt, wait d frames doing nothing and then press; the largest d that still works is the deadline.
Human reaction to a visual signal is ~15 frames (250 ms): with a deadline below ~20 frames, the hint
has to appear earlier (in an earlier state of the enemy that already decides the strike), otherwise
it is decoration. In The Immortal the "direct" strike gave 4-10 frames from the prompt, but always
came after the recovery, with the side fixed by the pose: prompting at the start of the recovery
gave 22-46.

The "safe attack" formula copied from the base mod's test script was conservative (it never showed
"A"); the "theoretical" formula that added up the enemy's wind-up was wrong in 5 of 20 cases because
the game **ignores the thrust on move 5** (`$11D06`) and only accepts it on 9. Only the test with a
player who obeys the hint after N frames (`teste_dicas.py`, 15/20/30 frames, and with `MD_OC=400`)
found this. Classify the cases where obeying could not have worked (the character was in the middle
of his own strike, his strike already underway hit the enemy) separately from the failures of the
hint.

Drawing the hint on the plane instead of as a sprite avoids touching the sprite queue that the game
rebuilds every step; write only when the hint or the blink phase changes, with interrupts off. Fixed
tiles fit in the nametable rows that never show (128x32 plane: rows 29-31 with vscroll <= 7). Before
using a palette, check the CRAM on that screen: the enemy's changes per fight, the frame's does not.

## A mod on top of another mod: check its improvements with its own tests (The Immortal, 2026-12-12)

When the base is another mod's ROM, "implement its improvements" becomes **checking that our patch
didn't break them**. The shortest path was to port the author's tests to our bridge instead of
writing them from scratch: swapping his game class (`play.Game`) for ours **before** importing the
test (`play.Game = Jogo`) let his `retry_test.py` run without changing a line. Always compare three
ROMs on the same case: ours, the base (should be identical) and the original (should differ where
the improvement acts). A failure that happens the same on the base belongs to the test, not a
regression.

- One case per process when the case needs its own SRAM (the core only loads the SRAM before the
  first frame); in parallel, ~40 cases in ~20 s.
- His harness's "busy" signal (`busy()`: loop deadline overdue) doesn't catch waits that renew the
  deadline (typing, the new wait on death). Look for a counter of what you want to measure: run the
  message from a savestate and search the RAM for the byte that changes once per letter.
- One-frame flags (`FF1073` in The Immortal lasted 3 frames) vanish between two `until`s: wait for
  the effect (Game Over flag cleared, loop moving), not the flag.
- Timing is only measured at 100% CPU: with overclock the base itself fails (the original fights 3x
  faster). Crash and slowdown under overclock belong in the speed test.
- An event that depends on luck (the shadow that attacks half the time): savestate at the room
  entrance and wait N, N+3... steps until it happens, with a different N in each process.

## Widescreen without a frame on the sides: check the sprite edge (The Immortal, 2026-12-13)

While the frame (plane B, high priority) covered the edges, it hid what the game does with sprites
beyond the view. With the view across the whole screen (400 px), two things can show up: the sprite
X has only 9 bits (on the Wide core, x on screen = X - 88), so an object about 80 px past one edge
wraps around and appears on the other; and a sprite with X = 0 hides the following sprites on the
line. No reverse engineering of the sprite routine is needed to find out: read the sprite list the
game builds in RAM (in The Immortal, `FF8D54`) every frame in all the levels and check the smallest
and largest X. There it gave 94-500, because the game only lists objects near the view; the check
stayed in the widescreen test, to catch a regression.

The plane's fine scroll also shows: with hscroll of 1-8 px, the next column of the plane enters at
the edge; send one more column than the screen shows. And fixed positions drawn over the view
(hints, bars) should come from a formula of the width, not loose numbers, so that changing the
width doesn't leave one pressed against another.

## One-tap QTE: gather taps at vblank and force the pad only in the logic (The Immortal, 2026-12-13)

A complaint from someone who played: the dodge hint stayed on screen for a long time and he still
got the timing wrong, and the attack hint disappeared too fast. Both came from the same formula:
the hint lit as soon as the strike was predictable (up to 0.8 s early) and the attack hint only
appeared while there was still time to react, which on normal enemies lasted ~9 frames. The fix was
a modern-game QTE: the hint lights only in the window where a tap works, and the tap is enough (the
mod holds the dodge or stores the attack).

- **A tap shorter than the logic step:** the game reads the pad once per step (6 frames), so a tap
  of 2-4 frames vanishes. Gather taps **at vblank**, after the game reads the pad (in The Immortal,
  a hook at `$14DAA`): what went down (`new = pad & ~previous`) and the combinations seen, with OR,
  cleared at every step.
- **Forced pad:** replace the routine everyone uses to read the pad (`$14E06`) with one that
  returns the forced value only while a variable is on, and turn the variable on only around the
  call to the fight logic. Menus, inventory and vblank keep seeing the real pad.
- **Edge button (A pressed right now):** the game keeps an "already pressed" that only clears when
  it reads the button released. When releasing the stored thrust, force only that button (no
  direction, which would change the strike) and check that in the previous steps the forced value
  did not contain A.
- **Releasing the lock:** don't release in the same step in which the tap was accepted (the enemy
  may have just moved from the strike to the recovery); release when the strike lands (5->6), when
  the enemy is interrupted or strikes from the other side, and on a timer, for safety.
- **A fixed "ok" and the next hint:** any new hint must be able to erase the "ok". At first the ok
  ate the counterattack window; later, on the faster enemies, it hid the dodge for the direct strike
  that comes right after the recovery (the hint appeared 11 frames before the strike, strike taken,
  wizard staggering, second strike taken). It only showed up when forcing fights at the minimum
  slowdown.
- **A strike that pulls another strike:** after taking a strike the character spends a few steps
  unable to act; if the hint waits for him to be free, it appears late and the next strike lands
  too. Show the hint (and accept the tap) already during the stagger. And when strikes come close
  together, alternating sides, let the next one be tapped during the current one (queue).
- **Fights forced through RAM, with recorded difficulty:** the route only passes through some
  rooms; the timing defects appeared when forcing each type of enemy at the minimum slowdown and a
  reaction of 20-25 frames (333-417 ms), not with the reaction of 15 the route used.
- **Test:** the simulated player per hint (savestate at each new hint, on the route) measures the
  isolated hint, but the route attacks on its own and almost never lets the "A" show. Add a player
  that **only** obeys the hints from first to last, the whole fight, and count fights won, strikes
  dealt and taken, and the slack of each hint when it lit. On the route, the pass per hint saw 16
  "A" in v0.7; the hints-only player saw 165 in v0.8, winning all 18 fights.

## Inverted controls in The Immortal (v0.9): translate the routes, measure the route's luck

- **If the controls changed, translate the input of the old tests instead of rewriting them.** The
  base mod's routes fight with the original controls; a translator in the bridge's `step`
  (`immortal_md.traduz_luta`), turned on only when the ROM has a mark in RAM (`V_DINV` = 'DI') and
  the fight is on foot, made every route pass without touching them. The new players pass
  `cru=True`.
- **Before calling a death in the route test a regression, shift the base's timing.** In
  `teste_retry`, v0.9 "regressed" 3 entries of level 5; the base died at the same entries with 20-60
  frames of waiting after each fight. Fights that end on another frame change poison and creatures.
  Instrumenting health per frame (who takes it and when) tells these apart from a defect in minutes.
- **A hint that can only be seen for a fraction of a second becomes an automatic action.** The
  thrust's "A" fit in few openings and lit for ~0.3 s; it became an automatic thrust in the same
  openings.
- **A criterion of "equal to the base +/-5%" fails an improvement.** Use an inequality in the
  direction that matters (not slower), not a distance.

## Infinite lives (The Immortal v0.11): find the deduction, not the test

- **For infinite lives/continues, remove the instruction that deducts, not the test that reads the
  counter.** In The Immortal the `subi.b #1` at `$81E8` became a `nop`: the counter stays at its
  initial value and everything else (Game Over by the counter, the "Try again" that refills it)
  keeps working unchanged.
- **Check whether the death path also serves something else before changing it.** Level 8 skips the
  attempts because the end of the game goes through the same death code; changing it there would
  break the ending.
- **A test that compares with the base field by field breaks when the change is deliberate.** Take
  the changed field out of the comparison and check the new value separately, instead of deleting
  the check.
- **To know whether an old failure is yours, run the previous version alongside** (a copy of the
  test version): same frames at the same failures = the change didn't cause it.


## Bugs reported from memory (The Immortal v0.12)

- **A player's report is a clue, not an address.** "I used the note and got a Game Over" was the
  amulet: the route showed that the note only shows text. The right path was to find who turns on
  the Game Over (`move.b #1,($D72,a4)` at `$1261E`), search for the `jsr`s to it (`4EAE A61E`,
  a6 = `$18000`) and read each caller's question from the message table (`$1684`/`$177E`). Only
  two: death with no attempts left and "Read the runes here?" YES. Infinite lives that forget a
  direct Game Over look like a bug to the player.
- **A hint that lights for an event another automation will cancel is a false hint.** The arrow for
  the next strike was shown without knowing that the automatic counterattack would interrupt that
  strike. Test by savestate: at each hint, a branch where nothing is pressed; the hint is true if
  that branch takes the strike. 31 false out of 492 in v0.11, 0 after reusing the counterattack's
  own formula (`ContraCalc`) in the hint decision.
- **Text that waits for a button: the criterion for "dialogue" is not the typing mode.** In The
  Immortal `$948` (letter-by-letter text) is 0 in important lines; what separates dialogue from a
  system screen is the text address (`FF0600`): fight lines, certificate, title and "Prepare" sit
  together at the end of the table. Counting pages by the line counter misleads: '[' zeroes the
  counter before waiting; the new page is the 1st letter after the zeroing.
- **A tap that cuts the queue of pauses at the end of the page must count as the page's tap**,
  otherwise the player presses twice. Mark only when the tap came during the pause (the base mod's
  "skip" also lights with a tap during typing, and then the page still has to wait).
- **When the game waits for the player, the test routes that "wait it out" hang.** In the bridge,
  `end_of_level`/`end_of_game` tap A when a dialogue sits still for 30 frames, only on ROMs with the
  wait (mark in the hook bytes). On the others nothing changes, and the base's test stays
  comparable.
- **An old failure blamed on timing: prove it with two perturbations on the base.** Death shifted
  +/-20-60 frames and a wait of 20-60 frames after the fights; if the base falls with any of them,
  the entry is the route's luck. `teste_retry` does this by itself for each suspect failure.
- **A visual fix from another mod that RAM doesn't show: check it in the code.** The mod's and the
  base's screens run with different drawing timings and the pixel comparison turns into noise.
  Identical bytes in his block and in the tables, and only geometry (with the origin at multiples
  of 8) in the shared routine, is firmer proof than a photo.

## Before mapping a game, look for a public disassembly (X-Men 2, 2026-12-14)

- X-Men 2 had a complete disassembly (MIT) with every function named and the RAM map, and a PC
  port that documented widescreen and 2P at 60. Importing the names into Ghidra (`funcao ADDR Nome` in a
  batch) and adding the function entries to the `semear` coverage saved days. Even so, check every
  address in `mdtest` before putting it in the NOTAS.
- **Game compiled with a fixed A5** (MPW C): globals are `-d(a5)`, and stored pointers are signed
  (`$FFFFEAA8`). Passing `$00FFEAA8` to a game routine that compares pointers made P1 become P2.
- **"Free" RAM from another patch is not free**: `$FFD030`, used as a flag by the BillyTime IPS, held
  $0330 at boot; the hook that trusted it swapped characters with garbage and froze. An experiment hook only with a
  magic mark written by the test.
- **The level's frame counter survives the scene change**: right after the scene changes it still has
  the value of the previous level. Wait for it to zero and start rising again (`xm2.esperar_fase`), otherwise the test
  "starts" the level before it loads. And the last START of the selection paused the next level.

## Glitch only in overclock: race between the loop and the V-int (X-Men 2, 2026-12-14)

A game that waits for VBlank by reading the VB bit of the VDP status (`and.w ($C00004),d0` in a loop), and not a flag
that the V-int turns on, comes back before the interrupt is accepted. If the V-int sends the sprite table or the DMA
queue, the loop has already started rewriting them: sprites cut for one frame. At 100% the window is too short
to cause a defect; with a high CPU Speed more instructions fit in it (in X-Men 2: 100-300% clean, 400% half
the screens, 500% almost all). Fix: after the bit, wait for the flag that the V-int's work turns on.
How to find it: a state saved at 100%, the same input **indexed by logic pass** (not by frame) at
each CPU Speed, and compare RAM, screen, VRAM and CRAM pass by pass (`x-men-2/testes/caca_overclock.py`).
Equal RAM with different VRAM or screen = a VDP write that depends on timing. Compare from 300% up:
at 100-200% one slow frame already changes the logic of any game.

## Measuring a balance tweak: the variable the game passes, not the effect on the enemy (X-Men 2, 2026-12-14)

To measure "damage per hit" I tried to pin an enemy in front of the hero by writing the position: the flyer goes back to
its route (the position comes from a base + wave), and writing the collision box did not make the Beast's hit
land either. What worked: find where the game stores the strength of the current hit (in X-Men 2, `obj+$70`, which the attack
routine passes to `TakeDamage`) and read that; the real hit on an enemy stays as a cross-check when possible.
Teleporting a player standing on the ground is undone on the next frame (position tied to the ground segment):
jump first and write in the air. Objects and pickups only exist near the camera: take the camera along.


## A power that goes through walls: the block map is not the collision (X-Men 2, 2026-12-14)

In X-Men 2 collision is by segments; the "solid" bit of the map block only stops projectiles and marks the drawing. A
solid "floor" on the map may have no segment (the hero falls through it) and vice versa. For "got stuck inside the
wall" use what is visible (a solid block in the middle of the body, for a few frames in a row) and leave the collision to the
game, which already has its own safety net (the resolver returns the player to the last free point when it cannot
resolve). For the test, find the places through the map (a 1-block wall with floor on both sides) and measure first on the
original. And read the power's whole data table: there were 11 beam records, not the 10 the routine compares.


## One build for 4:3 and Wide: detect the core by sprite collision (X-Men 2, 2026-12-14)

The ROM can tell whether it runs on Genesis Plus GX Wide: two sprites overlapping at hardware X 460 (outside
the 320, inside the 400) are only drawn in Wide, and the VDP only turns on bit 5 (collision) of the status when it
draws. Make a control probe at X 40 (outside both screens): MAME counts collision off screen, and without
it, it "becomes" Wide. Run it at boot, with the screen on and interrupts off, for 3 frames. With the margin
M in a RAM variable, every width `cmpi #K` becomes `cmp (VAR).w` (same size) and M = 0 returns the
original. The same trick measures the core: Wide draws 25 sprites per line (bit 6, overflow, turns on at 26;
on normal at 21).
A level test with a randomly picked X-Man does not work after touching the boot: the probe changes the order of the random pick and
another hero may not climb where the previous one climbed. Pin the character in the test before blaming the patch.


## New physics in a compiled game: a hook before the state (X-Men 2, 2026-12-14)

To change the hero's movement (coyote, buffer, dash, cancel attack) all it took was a hook in the routine of each player
frame, right before it calls the current state: there you can read the controller, swap the state (`+$5C`) and zero its
wait, and the game's state runs on the same frame. Before writing, separate the four ways the game reads the
controller: **held, pressed now, released now and "latch"** (pressed and still held, cleared by whoever uses it). The jump
read the latch; the exit from the hard landing read pressed. Turning on the bit in the wrong place does nothing.
Use the game's own mechanisms whenever they exist: the dash's invincibility is the post-damage invincibility counter
(without the blink bit), the coyote jump is the class's jump routine. And measure before "adding": the variable jump already
existed (greater gravity with the button released), just weak on one character.
In 2P with double step the controller is read once every 2 VBlanks: test with 3-frame presses, otherwise the press vanishes.


## Taking the "reload the level" out of death touches everything that counted on it (X-Men 2, 2026-12-15)

If in the original game the death of the last one reloads the level, a lot of things are left dirty on dying because the load
cleans them: camera off, stuck timer, player still attached to the elevator, boss that ends the scene, gate that counts the
dead as "already passed". With a mod that revives in place, look for whoever reads "nobody is alive" and test death in
each level and in each arena, not just one. A random test (random buttons, forced deaths, and an alarm for a stopped
camera, player out of view and frozen loop) found what reading the code had not shown.
The suspicion of whoever played describes what he did, not the cause: reproduce with and without the action before fixing.

## A busy VBlank wait is expensive on an emulator; STOP fixes it, with care (X-Men 2, 2026-12-15)

With overclock, the emulator interprets every turn of the loop that waits for VBlank. Replacing the wait with `STOP` cut 29-44% of the
emulation time at 500%, with an identical game. Take care:
- Genesis Plus GX with overclock runs a few instructions after `STOP`. If one of them masks the V-int, the game sleeps forever.
  The first instruction after `STOP` must open the mask.
- Test the condition with the mask at 7 and let `STOP` release it, otherwise the V-int can slip in between the test and the sleep.
- Only sleep with the V-int on in the VDP and the right hook, and fall back to the old wait otherwise.
- Compare with the same source built without the change and with the same addresses (`-D`), leaving out the stack.
- Check the test with a ROM that hangs on purpose. A failure that also shows up in the old ROM can be the test's or an old
  defect: measure the original game before writing "the original does it too".

## A shortcut that writes a game variable must respect the limits the game assumes (X-Men 2, 2026-12-15)

The mod moved the starting point of the map drawing close to the scroll. The original opened one scene with garbage in the scroll, with
no effect, because the routine limited the drawing to the map. With the starting point already outside the map, that limit went
negative, the `dbra` wrapped and the screen froze for almost a minute. Before writing to the game's state, find out what range the next
routine assumes and clamp the value to it. And measure the original before deciding that the odd value comes from the mod: here the garbage was in both.

## New code in the middle of the loop changes leftover registers (Landstalker, 2026-12-16)

With the second player on the field, the teleport froze: the effect routine did `move.w d0,d1` and indexed a table with `d1.l`. The
original worked because the top of `d1` happened to be zero. A hook in the main loop must preserve every register, even the ones the game
"doesn't use" afterwards. To find the spot, put `bra *` (`60FE`) on one label at a time in a copy of the ROM, load the same
savestate and see which ones are reached before the exception.

## Comparing original and mod frame by frame means taming the RNG (Landstalker, 2026-12-16)

The RNG added a whole register left over from the code the V-int interrupted, and 67 of 162 rooms "changed" with no defect at all. Cancel
that sum in both copies and rewrite the seed every frame. Then the comparison is exact and shows what's real: here, a camera
that stopped 2 px behind when a cutscene held the loop, and a map corner that lost a strip.

## Second player: the first player's routine with another base register, and the globals swapped (Landstalker, 2026-12-16)

Moving the player routines to `a5` and swapping the few globals around the step gives identical physics without duplicating code. The test that proves it:
both in the same place, with the same inputs, must walk glued together (397 rooms, 85 thousand steps, no difference).

## "Free" RAM is proven over the whole game, intro and ending included (Landstalker, 2026-12-16)

The sentinel passed in 270 rooms, and still the intro room and the scene after the final boss filled the range with a fixed value, through a loop that
starts in a buffer 4 KB earlier. A symbol search doesn't show that. Look for fill loops and work out where each one ends.

## Reading the controller yourself: mask interrupts (Landstalker, 2026-12-16)

If the V-int also reads the controller, it can change TH between your write and your read, and a held button shows up as released now and then.

## Replacing a slow routine with a fast one: two ROMs in lockstep, not review (Landstalker, 2026-12-16)

Keep the old one in the sources behind a switch, build both ROMs and compare the whole RAM and the picture every frame, over hundreds of rooms. It found
a DMA command with its words swapped and a clobbered register that no gameplay test would catch. A difference that goes away when you change CPU Speed is
a one-frame offset, not a defect: repeat the room at another speed before investigating. An "each against all" loop does better
unrolled (one stretch per entity, entering in the middle according to the count): from ~75 to ~30 cycles per pair.

## Smooth camera in an isometric game: filter on screen, not on the map (Landstalker, 2026-12-16)

Smoothing the map's A and B axes and rounding each one makes the screen shake 1 px sideways when walking straight. Filter the screen's x and y, with a fraction, and
only then go back to A and B. A camera on an odd pixel breaks game code that assumes an even position (here, the redraw when coming back from the menu).

## MAME with the mdtest interface: `ferramentas/mdmame.py` (Landstalker, 2026-12-16)

Test scripts run on it almost unchanged (`run`, `r8`, `w16`, `vram`), with two 6-button controllers and SRAM ready; no savestate. Use it to
check what Genesis Plus GX forgives: controller reads and VDP data outside VBlank.

## Ledge tolerance without more reach (Landstalker, 2026-12-16)

Accepting the jump a few frames after the edge makes the character land farther, which opens shortcuts on the map. Start the late jump at the step
where it would already be and recover the missing height bit by bit, until it joins the curve of the jump taken at the edge: the measured gain was zero. Arm the window only
on the character's own step; that way trapdoors, pushes and vanishing platforms stay out without a list of exceptions. Put the windows in bytes in the ROM:
zeroed in a copy, they give the reference for the "same as the original" test.

## Checking text: read the box from VRAM and compare it with the font (Landstalker, 2026-12-17)

Calling the game's text routine with each message and comparing the box's pixels with the font drawn in Python takes 1 minute for 98
messages and proves what the width math only assumes. It found two defects nobody was looking for: the last letter that sped-up text didn't
show when the message ends without a prompt, and a line from the original cut mid-word because of the speaker's name.
For sprites, a "defect" only counts with proof in another frame of the same sprite: of 124 frames with a 1-pixel hole, only 4 passed.
