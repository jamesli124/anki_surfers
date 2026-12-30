# Anki Surfers

An Anki add-on that plays a looping video beside your cards while you review.

**Alpha:** works on macOS and Linux. Not tested on Windows yet.

- The 🎮 button in the top right, or Ctrl+Shift+U (Cmd+Shift+U on a Mac), shows or hides it.
- Vertical videos get a pane that fits them. Wide videos take half the window and are cropped to fill it.
- Works alongside AMBOSS, which uses the same corner and also splits the review screen.
- Silent unless you turn on sound in settings, which also has a volume slider.
- Shows only during reviews, or on the deck list too if you turn that on in settings.

## Settings

No videos are included, so the first review shows a prompt to add one.

Tools > Add-ons > Anki Surfers > Config. Open the video folder from there and drop in
mp4, webm, mov, mkv or m4v files, or paste YouTube links.

YouTube links use YouTube's own embedded player. It needs an internet connection, can show
ads, and is shown whole instead of cropped, because YouTube's rules don't allow covering or
changing the player. Some videos can't be played outside YouTube.

## Privacy

Anki Surfers collects nothing and has no analytics. Your settings and videos stay on your
computer. If you play a YouTube link, the add-on loads YouTube's player, which connects to
YouTube and Google under [YouTube's terms](https://www.youtube.com/t/terms) and
[Google's privacy policy](https://policies.google.com/privacy). Its cookies are kept in memory
and are gone when Anki closes.

## Development

- `python3 build.py` writes `dist/anki_surfers.ankiaddon`, which installs with a double-click.
  Videos in `anki_surfers/user_files` are never packed.
- `pytest` runs the quick tests. `python tests/smoke.py` starts real Anki with the built add-on.
- To run from source, link the `anki_surfers` folder into Anki's `addons21` folder.

To release, push a tag such as `v0.1.0`, or `v0.1.0-alpha` for a pre-release. GitHub Actions tests it and attaches the package to a
GitHub release. Then upload that file by hand at https://ankiweb.net/shared/addons, since
AnkiWeb doesn't allow automated uploads. The listing text is in `docs/ankiweb-description.md`.

## Licence

Copyright (C) 2026 James. AGPL-3.0-or-later, like Anki itself. See [LICENSE](LICENSE).
