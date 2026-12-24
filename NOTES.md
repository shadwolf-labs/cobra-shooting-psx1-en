# Technical notes - Space Adventure Cobra: The Shooting (PS1)

First survey 2026-12-22 (tools/survey/); corrected and extended 2026-12-23. "PROVEN" = seen in the emulator.

## Disc
- SLPS-00312 (Takara, 1996-11-22), one MODE2/2352 track. **Exact Redump match**: size 303130464, CRC32 07B05FA4,
  MD5 a810e0065096c7a491e51e3e41cb6a5f, SHA1 44ff92e45077a128a28c22f28739c1ec3c618453.
- SYSTEM.CNF boots SLPS_003.12 -> ACE.EXE (title, menus, config, demos, ranking, endings) <-> MAINP.EXE (the game).
  Files are opened by name. All programs load at **0x80010100** = file offset 0x800.
- Folders: GAME (HUD, fonts, message box), GWAT/SMESnn.TEX (item names + stage titles, NOT the story text as the
  first survey said), TIM/Z*.TIM + FONT_CC (menus), MDEMO, GETC, XA (voices), ZSTR (movies), MTIM (stage textures:
  all looked at, signs are English or invented letters, no Japanese).

## Story messages (MAINP.EXE) - text codes, not pictures
- 123 messages, pointer table 0x8006705c, 16-bit codes at 0x80065404. tools/dumpjp.py lists them. Font GAME/FONT16.TIM
  (kana, VRAM 512,0) + FONT16B-E.TIM (kanji, one per message group, VRAM 320,0).
- Routine 0x8002588c(message, box position 0-5): code bits 8000 end (waits for the button), 4000 wait n ticks, 2000
  new line, 1000 new page, 0400 voice (XA file<<4 | channel), 0200 next voice allowed; else a letter, copied with
  MoveImage into a 256x64 text picture at VRAM 0x180,0x100. One letter per 2 ticks, 2 frames per tick.
  Variables: gp=0x800846f0; +78 voice busy, +7c message, +84 column, +88 line, +8c index, +90 delay.
- **English version (tools/messages.py, PROVEN in PCSX-Redux)**: hook at 0x80025a00 jumps to our routine; text is
  bytes with 128 letter pairs, letters 1-pixel proportional (font twice in FONT16.TIM, even/odd pixel). Code, widths,
  pairs and text all sit in the space of the Japanese text (5.7 of 7.2 KB). 188 px x 4 lines. Waits are recalculated so
  each voice/wait/page point comes at the same tick as in the Japanese.
- Test: write message number to 0x800bab0c, 0 to 0x800ba960, 1 to 0x800ba288, 0 to 0x800ba814 (32-bit) during play.
- Hidden debug menu (stage select): buttons value 0x1046 held when MAINP starts at stage 0 (0x80028c84). Left alone.

## Voices
- 131 XA clips, 9.5 min (work/audio/xa/XAn_cc.wav). 82 are played by the messages above. The other 49: XA1 0-6,15;
  XA2 0-10; XA3 0-7; XA4 0-6; XA5 0-2; XA6 0-2; XA7 0-1; XA8 0,3,5,9,10; XA9 0,6. MAINP plays XA3 ch12 on its own at
  0x800228c8. ACE.EXE's scene scripts have a play command (0x10000000, file, channel) but no script on the disc uses it (every file searched): the other 49 are never played, so need no subtitles.

## Movies (320x240, 15 fps)
- With voices and no text: A1A 85 s (also Japanese text about Mars at ~41-56 s), A2A 59, A3A 26, A4A 56, A56A 134,
  A7A 51, A8A 20. OPENING 107 s and ENDING 36 s: no sound sectors, no text. ESROLL 60 s: Japanese staff roll.
  Movie name table in MAINP 0x80053c18.

- **Subtitles (tools/moviesubs.py; PROVEN in PCSX-Redux and DuckStation, both programs)**: same player in MAINP 0x80037508
  and ACE 0x8001d768 (movie number = table index: OPENING 0, A1A..A8A 1-7, ESROLL 8, ENDING 9). 24-bit picture, so the
  GPU cannot draw letters: the box and letters are painted in memory into each decoded 16-pixel strip just before
  LoadImage. Timing = the stream's own frame number, so independent of CD speed. The program and texts load from
  GAME/FONT16E.TIM to 0x801bf40c when a movie starts (work area to 0x801ca200). In MAINP that is the stage load buffer,
  in ACE it was empty in every memory dump. Staff roll position = quadratic formula (rollpos()).
- Test discs: build_disc.py NAME --movie N (MAINP plays N at new game), --acemovie N (title program shows N in place of
  the opening), --stagejump (stage = 32-bit number at 0x801e0000, +1; work/stages.sh).
- Real route to a movie: in a stage write 0 to 0x80084b1c and 2 to 0x8008479c (stage clear). Stage 6 -> A1A, 8 -> A2A+A3A,
  13 -> A8A, 14 -> A4A, 16 -> A56A, 23 -> A7A (work/movies_run.sh).
- Stage number: 0x800847c0. Stages 9-10 and 17-19 are skipped to 11 and 20 at start-up (0x8001659c).

## Pictures with Japanese (1700 TIMs exported by tools/timlist.py)
- GAME/WINDOW, GAME/TIMALL #0, GWAT/TIMALL #0, SMESnn #0: item names. SMESnn #9: stage titles. ENDFNT #0,1,5: save
  messages; ENDFNT #4 / ENDFNT2 #3: "bar / Miss Madu's room". DEBUG.TIM: hidden menu.
- MDEMO/DEMO21B #9; GETC/GMOVBG #2,3 (advert); TIM/FONT_CC #0-2 (memory card); ZCOBRA #0; S7GRP01 #75-78; S7GRP11
  #15-18 (credits names); ZCONFIG #0,6 (button names).

- Title text: ZPANEL #12; ranking letters: ZPANEL #14, ANIME2_2 #26.

## Test tools
- tools/ds_run.ps1 -Slot A|B -NoCard: with a brand-new card the ORIGINAL also stops at "Loading failed", START ignored.
- tools/redux.py + redux/plans/run.lua (keys, shots, pokes, states); work/run.sh wraps it. Boot -> title ~2600 frames,
  new game START, START -> stage 1. tools/build_disc.py NAME -> test_NAME/.
- Demo 21B: with a stage 21 state write 1 to 0x800b1c7c, 0 to 0x800ba11c and 8 to 0x800ba1a0 (32-bit): the boss script (0x8002234c)
  jumps to the scene. Same numbers work in the original.
