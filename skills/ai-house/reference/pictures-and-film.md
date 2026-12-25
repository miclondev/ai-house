# Pictures, film and versions

## Pictures
`house.py pictures <project> [--views front,living] [--size 1920x1080] [--samples 200] [--out folder]`

- Default: 640x360, 32 samples, about a second each on a fast graphics card. For the final set try 1920x1080 with 200 samples.
- Without `views.json` you get front, front_left, front_right, back, from_above and one view per room. `plan` (from above, roof off) is
  always there when asked for by name.
- `views.json`:
  ```json
  {"light": {"time": "late"},
   "exposure": {"outside": [0.8, 6300], "inside": [1.3, 4400]},
   "views": {
    "front": {"eye": [6, -12.5, 1.5], "look": [6, 0], "lens": 26, "group": "01_outside"},
    "bedroom": {"room": [7.06, 2.76, 11.75, 7.75], "lens": 18, "group": "inside_bedroom"}}}
  ```
  `look` [x, y] keeps the camera level, so walls stay upright; [x, y, z] points it there. `room` finds the best corner by itself.
  `lens`: 17 to 20 in small rooms, 24 to 35 outside. `shift` 0.02 moves the picture up without tilting. `focus` and `fstop` blur the
  background. `group` = folder for saved versions; names that start with "inside" get the inside exposure.
- `light.time`: "day", "late" (low warm sun) or "evening" (lamps lead). Change single values with `azimuth` (0 north, 90 east),
  `elevation`, `sun`, `strength`.
- `exposure` is [stops, kelvin]; one view can have its own `exposure` and `white`. Higher kelvin = warmer picture; if white walls look orange
  inside, go down to about 4000.
- Too dark inside? Raise the inside exposure first, then the lamps.

## Film
`film.json` holds the shots. Each key is `[x, y, look x, look y, seconds since the key before, eye height, look height]`; the two heights
are optional.
```json
{"open_doors": true, "shots": [
 {"name": "arrival", "lens": 25, "exposure": [0.8, 0.8], "white": [6300, 6200],
  "keys": [[5.9, -13, 5.9, 0, 0], [5.9, -7, 5.9, 0, 4], [5.9, -1.6, 5.9, 2, 4]]}]}
```
`exposure` and `white` go from the first to the second value during the shot. `open_doors` true, or a list of door notes. Doors of
downloaded models do not open; end the shot before them.

1. `house.py route <project>` walks the route and lists everything that comes too close, plus speed and turning. Aim for "ROUTE
   CLEAR", at most about 1 m/s inside and 40 degrees a second. Keep 0.45 m from plants. Better several calm shots than one long walk.
2. `house.py film <project>` makes a draft: 480x270, 16 samples, 24 pictures a second. `--every 12` gives a very quick look.
3. After the user has seen the draft: for example `--size 1920x1080 --samples 64`. First `--limit 5` to measure one frame, then
   seconds per frame x number of frames (from `route`) = the whole time. Tell the user before you start. As a guide, a large furnished
   house with a full garden took about 7.5 s a frame in full HD on an Apple M4 Max: 3 hours for one minute of film.
4. It can be stopped and started again: finished frames stay. After a new build the old frames are refused, so two houses never mix.
   Move the old frames folder away first.

## Versions
`house.py save <project> "warm lights" --note "What changed"` copies pictures, `house.blend`, the newest film and all JSON files to
`versions/v03_DATE_warm-lights/`. `--pictures folder` takes the pictures from another folder. `LATEST` always points at the newest (on
Windows it may be a text file). To go back, copy that version's `settings/` into the project and build; save the current state first.
