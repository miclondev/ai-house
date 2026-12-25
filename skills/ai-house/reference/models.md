# Better models, surfaces and sky (all optional)

The house works without any of this. **No downloaded files come with this skill**, because their licences may not allow passing them
on. The user gets their own, and the files stay in their project folder. Do not publish that folder's `assets/` or a `house.blend`
that contains such models without checking each licence.

## Furniture, doors and plants from BlenderKit
Needs an **open** Blender with the BlenderKit add-on signed in, and a connection to it ([open-blender.md](open-blender.md)). Ask the user
before you download, and say what and how much.

1. Search (in the open Blender):
   ```python
   import sys; sys.path.insert(0, "<this skill>/scripts")
   import bk_assets as bk
   print(bk.summarize(bk.search("grey fabric sofa", "model")))     # name, id, size in metres
   ```
   Prefer models of about the right size and a normal amount of detail.
2. Write `assets.json` in the project:
   ```json
   {
    "sources": {"sofa": {"id": "<asset id>"}, "door": {"id": "<asset id>"}},
    "joinery": {"door": "door", "front door": "door"},
    "furniture": [{"src": "sofa", "at": [2.6, 3.85], "rot": 180, "width": 2.4, "replaces": "sofa"}]
   }
   ```
   - `joinery`: a kind (`door`, `window`, `slider`) or the `note` of one opening. The model is fitted to the opening. `"uniform":
     {"door": true}` keeps its proportions.
   - `furniture`: `at` = middle on the floor; `width`, `depth`, `height` = largest size, the shape is kept; `z` = height it stands on;
     `replaces` = `name` (or type) of the built-in piece to hide.
   - A key from `sources` can also be a plant or tree in `garden.json`. In beds its size is then the width in metres.
3. In a new, empty Blender file: `bk.download_sources("<project>")`. It returns at once. Wait for
   `<project>/assets/download_status.json`, then `bk.save_sources("<project>")`. That writes `assets/sources.blend`.
4. `house.py build` uses that file from now on, with no login and no network. The report lists keys that are missing; the built-in
   piece stays in those places. Look at every new model from near: some are turned the wrong way, change `rot`.

## Photographed surfaces: textures.json
Put the pictures of one surface into a folder in the project (colour; if there are any also roughness, height). Then:
```json
{"OakFloor": {"folder": "assets/oak", "tile": 2.0, "turn": 90}, "WarmWhite": {"folder": "assets/plaster", "tile": 1.5, "colour": "#E9DFCF"}}
```
`tile` = metres one picture covers, `turn` in degrees, `colour` = average colour it should get, `keep` 0 to 1 = how much of the
picture's own variation stays, `wear` 0 to 0.3 = soft stains, `bump` = depth in metres (0.002). The kind of picture is found from words
in its file name such as "color", "rough", "height". Used for pictures and film.

## Your own sky
A 360 degree `.exr` or `.hdr` picture, in `views.json`: `"light": {"time": "late", "sky": "assets/sky.exr", "sky_sun_u": 0.25}`.
`sky_sun_u` = where the sun is in that picture, 0 = left edge, 1 = right edge. It is turned so that sun and shadows agree; also set
`elevation` to the height of the sun in that picture.
