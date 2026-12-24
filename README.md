# Space Adventure Cobra: The Shooting (PlayStation) — English Translation

An English fan translation of *Space Adventure Cobra: The Shooting* (コブラ ザ・シューティング, Takara, 1996,
SLPS-00312) for the Sony PlayStation, by **shadwolf-labs**.

**Also known as:** Cobra: The Shooting. **Platform:** PlayStation (PS1 / PSX).

**Current version: 1.0** (23 December 2026). Download it from [Releases](../../releases/latest).

## Screenshots

![The title screen](screenshots/title.png)
![A story message](screenshots/story.png)

![A stage title](screenshots/museum.png)
![A movie with English subtitles](screenshots/subtitles.png)

![Lady in a subtitled movie](screenshots/turtle.png)
![The story text about Mars](screenshots/mars.png)

![The staff roll](screenshots/staff_roll.png)

## Translated

- All story messages, in a new proportional font, with the original timing of the voices
- English subtitles for the voiced movies, drawn over the picture by the game while the movie plays; the videos
  themselves are untouched, which keeps the patch small
- The story text about Mars shown in the first movie
- Stage titles, item names and button names
- The memory card messages, the name entry and the ranking
- The ending's staff roll: names and roles in English on a black box, moving with the roll
- The title screen (with a credit line)

Names follow the English release of the Cobra anime.

## Patching

The game is one data track. Apply the patch to the `.bin`, keep the `.cue` as it is.

| Your copy (Redump) | Patch |
|---|---|
| `Space Adventure Cobra - The Shooting (Japan).bin` (SLPS-00312) | `Space.Adventure.Cobra.-.The.Shooting.Japan.English.1.0.xdelta` |

Apply the patch with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher.
Keep the patched file's name as `Space Adventure Cobra - The Shooting (Japan).bin` (or edit the `.cue` to match).
The patch refuses a file that is not the right dump.

Checksums before patching (Redump):

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| `.bin` | 303,130,464 | 07B05FA4 | a810e0065096c7a491e51e3e41cb6a5f | 44ff92e45077a128a28c22f28739c1ec3c618453 |

After patching:

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| `.bin` (English 1.0) | 303,130,464 | B5E08176 | 82520c1291a7a89d47f375c18b771a0d | e1ed2e8f12d2f7d74157fd4300c49be47c902d95 |

The patched game is meant to run on a real PlayStation; it was tested in PCSX-Redux and DuckStation.

## Notes

- The Pirate Guild boss called "Gypsy Dog" in this game's Japanese voices is Golden Dog here, the name he has in
  *Cobra: The Psychogun* on the same console.
- Some staff names have no reading given anywhere in the game; those use the most likely reading.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow, numpy).
No game data is included in this repository. Put the Redump `.bin`/`.cue` in the project folder, extract the disc
files to `work/disc/` with `tools/disc.py`, then `python -X utf8 tools/build_disc.py NAME` writes `test_NAME/`, and
`python -X utf8 tools/release.py VERSION` makes the patch. The English text is in [`script/`](script/);
[`NOTES.md`](NOTES.md) describes the game's formats and the techniques used.

## Credits

Translation, tools and testing by shadwolf-labs. Fonts: DejaVu (Bitstream Vera licence), Cabin (SIL Open Font
Licence) and the X11 misc-fixed 6x12 font (public domain), see [`tools/fonts`](tools/fonts).

*Space Adventure Cobra* © Buichi Terasawa. Game © Takara Co., Ltd. 1996. This is an unofficial fan translation; it
contains no game data.
