# Anki Surfers

An Anki add-on that plays a silent, looping video beside your cards while you review.

- The 🎮 button in the top right, or Ctrl+Shift+U (Cmd+Shift+U on a Mac), shows or hides it.
- Vertical videos get a pane that fits them. Wide videos take half the window and are cropped to fill it.
- Works alongside AMBOSS, which uses the same corner and also splits the review screen.

## Settings

Tools > Add-ons > Anki Surfers > Config. Open the video folder from there and drop in
mp4, webm, mov, mkv or m4v files, or paste YouTube links.

YouTube links use YouTube's own embedded player. It needs an internet connection, can show
ads, and is shown whole instead of cropped, because YouTube's rules don't allow covering or
changing the player. Some videos can't be played outside YouTube.

## Development

`python3 build.py` writes `dist/anki_surfers.ankiaddon`, which installs with a double-click.
It packs any videos in `anki_surfers/user_files`, so take out footage you don't have the
rights to before sharing a build. `pytest` runs the tests.

To run from source, link the `anki_surfers` folder into Anki's `addons21` folder.
