# garden.json: everything outside

Every part is optional. Nothing is downloaded: plants are modelled by the scripts. Plants that would stand on a path or in the
house are left out; the build report counts them and lists unknown names.

## Ground
- `ground_z`: level of the garden, for example -0.3. `seed`: another number gives another arrangement of the plants.
- `plot` [x0, y0, x1, y1]: the lawn. `grass_density` 25 to 40; large lawns need a lot of memory.
- `lawn_edge` [[x, y], ...]: a flowing edge instead of a rectangle. `meadow` {"rect": [...], "density": 2, "verge": 1.0}: tall dry
  grass beyond that edge.
- `boundary`: [{"rect": [x0, y0, x1, y1], "height": 1.8, "material": "WarmWhite"}] garden walls.

## Paths
- `paths`: straight paved areas and steps: `{"rect": [...], "top": -0.14, "material": "Paving", "glow": "S"}` (`glow` = light under
  that edge).
- `entry`: the front walk with a dark border and light lines, running south to north: `{"rect": [...], "beds": [[...], [...]],
  "row": ["ball", "grass"], "step": 0.95}`.
- `walks`: curved paths: `{"name": "...", "pts": [[x, y], ...], "width": 1.1, "lights": 3.5}` with a low light every 3.5 m (0 = none).
  `"style": "stones"` makes stepping stones (`slab`, `gap`).

## Planting
- `beds`: one of `rect`, `blob` [x, y, half width, half depth], `arc` [x, y, inner radius, outer radius, from, to in degrees], or `pts`
  with `w` [width at the start, at the end]. Plus `plants` [...], `step`, `size` [min, max], `lit` true, `material` "Mulch", "Pebble"
  or "PebbleLight", and `extra` [["agave", x, y, size]].
- `mounds`: low hills: `blob` or `pts` + `w`, height `h`, `shoulder` = width of the slope, `count` of plants, `high` and `low` = kinds for
  the top and the foot, `stones` [["boulder0", x, y, size]]. Keep the slope gentle: `shoulder` at least 2.5 times `h`.
- `trees`: `{"src": "jacaranda_a", "at": [x, y], "height": 6.5, "wide": 1.0}`.
- `pots`: `{"at": [x, y], "z": -0.3, "r": 0.25, "h": 0.5, "plant": "agave", "size": 0.6}`; `z` = what the pot stands on.
- `planted`: single plants at any height: `[["agave", x, y, size, z]]`.

Trees: acacia_a, acacia_b, tall_shade, jacaranda_a, jacaranda_b, flame_tree, euphorbia, banana.
Plants: ball (clipped bush), grass, agave, aloe, agapanthus, bougainvillea, hibiscus, strelitzia, euphorbia, banana, boulder0,
boulder1, boulder2. The list suits a warm climate. For others use downloaded models by their key ([models.md](models.md)).

## Places to sit
- `fire`: `{"center": [x, y], "radius": 2.6, "bench": [20, 170]}` round pebble court, curved bench between these two angles (degrees,
  counter-clockwise from east), fire bowl.
- `pergola`: `{"rect": [x0, y0, x1, y1]}`, about 5 x 4 m or more, with outdoor kitchen and oven along the west side and a table.

## Lights
`wall_lights` [[x, y, "S", height]] (the side the wall looks to), `downlights` [[x, y, underside height]], `pendants` [{"at": [x, y, z],
"ceiling": 2.5}], `bollards` [[x, y]], `uplights` [{"at": [x, y], "aim": [0, 0, 1]}].
`light` changes the strength of all of a kind in watts: `{"wall": 25, "bollard": 6, "uplight": 30, "entry": 4, "bed": 4, "pendant": 30,
"down": 25, "glow": 5}`.
