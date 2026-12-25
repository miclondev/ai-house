# house.json: walls, openings, rooms, furniture

All sizes in metres, angles in degrees. x runs to the east, y to the north, z up; the floor is z = 0. Put the front of the house
to the south (small y). `examples/sample_house/house.json` is a complete small example.

```json
{
 "name": "my_house",
 "wall_height": 2.8,
 "exterior": {"points": [[0, 0], [12, 0], [12, 8], [0, 8]], "thickness": 0.25,
              "outside_material": "WarmWhite", "inside_material": "WallCream", "wall_materials": {"1": "Stone"}},
 "exterior_openings": [
  {"wall": 0, "type": "door", "note": "front door", "offset": 5.4, "width": 1.0, "height": 2.15},
  {"wall": 0, "type": "window", "note": "living front", "offset": 1.0, "width": 3.2, "sill": 0.3, "height": 2.0}
 ],
 "interior": [
  {"note": "hall", "from": [7.0, 0.15], "to": [7.0, 7.85], "thickness": 0.12,
   "openings": [{"type": "door", "note": "bedroom door", "offset": 3.15, "width": 0.9, "height": 2.1, "swing": "out"}]}
 ],
 "rooms": [{"name": "Bedroom", "rect": [7.06, 2.76, 11.75, 7.75]}]
}
```

## Walls
- `exterior.points`: corners on the **outer face**, **counter-clockwise**. Wall 0 runs from the first corner to the second, and so
  on. For a rectangle that starts bottom left: 0 = south, 1 = east, 2 = north, 3 = west.
- `interior`: each wall by its **centre line**. End it a little inside the outside wall (about half its thickness), never on the
  outer face. Optional: `height`, `material`.
- `wall_materials` gives single outside walls another material. `cladding` puts a thin panel on part of one:
  `[{"wall": 0, "from": 9, "to": 13, "material": "WoodWall"}]`.

## Openings
- `offset` = distance from the start of the wall to the near edge of the opening. Mind the direction: on wall 2 (north) of a
  rectangle it counts from the east end.
- `type`: `window` (sill 0.9 if not given), `slider` (glass doors, use sill 0.02), `door`, `opening` (a hole without a door).
- `note` = a name of its own for each opening. Curtains, frosted glass, doors in the film and bought models use it.
- Doors: `hinge` "start" or "end" of the opening; `swing` "in" or "out" ("in" = into the house, for an inside wall to the left
  when looking from `from` to `to`); `style` = material of the leaf; `frame` = material of the frame.
- Windows and sliders: `panels` = number of panes. A `door` with `"folding": true` becomes folding glass doors,
  drawn open: they always stack at the start of the opening, on the outside.

## Rooms
`rooms`: `name` and `rect` [x0, y0, x1, y1] between the **inner faces** of the walls. Needed for skirting, tiles, automatic lights
and inside views. An open side without a wall: `"open_sides": "N"`. A terrace listed as a room: `"inside": false`. Rooms are plain
rectangles: split an L-shaped room into two with different names, such as "Hall" and "Hall east", each with the shared side in
`open_sides`. Small steps in a wall do not matter.

## Floor, ceiling, roof, terrace
- `floor_material`, `ceiling_material`.
- `roof`: only flat roofs. `{"type": "flat", "overhang": 0.5, "parapet": 0.35, "parapet_material": "WarmWhite",
  "fascia_material": "Charcoal", "soffit_material": "Concrete", "cap_material": "Charcoal"}`. `"type": "none"` leaves it out.
- `site`: plain boxes around the house such as a terrace: `{"name": "Terrace", "center": [x, y, z], "dims": [w, d, h],
  "material": "Concrete", "rot": 0, "planks": true}`.
- `room_lights`: `{"watts": 60}` = one plain lamp per room, used until `interior.json` has `ceiling_lights`.

## Furniture
`{"type": "sofa", "at": [x, y], "rot": 0}` with `at` = middle. Optional sizes in brackets, `name` to refer to it later.

In brackets the sizes in metres when you give none:
bed (w 1.6, l 2.0, plus night tables: 2.8 wide), wardrobe (w 1.4, d 0.6, h 2.2), desk (w 1.2, d 0.6), chair, sofa (w 2.4, d 0.85),
sofa_l (w 2.6, d 0.95, chaise 2.2), coffee_table (w 1.1, d 0.6), round_table (dia 1.2), rug (w 3.6, d 3.0), tv (w 1.8), shelves
(w 1.4, d 0.3, h 2.2, n 5 boards), dining (w 1.8, d 0.9, seats 6; chairs add 0.5 on both long sides), kitchen_run (w 5.5, d 0.6, with
sink and hob, top at 0.94), fridge (0.7 x 0.7), island (w 2.4, d 0.9, stools 3), washer, tub (1.8 x 0.8), shower (w 1.0, d 1.0),
walkin (w 1.5, d 0.85, glass), vanity (w 1.2, d 0.55), wc, lounger, planter (w 1.6), car (l 4.5, w 1.85).

At `rot` 0:
- width runs east to west;
- the back is to the **north** for bed (head), chair, kitchen_run (tap), tv, wc, shower, walkin and washer; an island has its stools on the
  south side;
- **sofa and sofa_l are the other way**: back to the south;
- wardrobe, shelves, desk, vanity, fridge, tables and rug look the same from both sides;
- a lounger has its head to the east, a car drives east.

`rot` turns counter-clockwise. Turned by 90, width and depth change places. `check` warns when a piece reaches through an outside wall,
but not about inside walls or other furniture: look at the plan picture.

These are simple shapes that show size and place. For real models see [models.md](models.md).

## Materials
Walls: Plaster, WarmWhite, WallCream, OliveWall, ClayWall, RenderDark, Stone, Blockwork, WoodWall, White.
Floors: OakFloor, FloorLight, TileLight, TileDark, WoodDeck, Paving, Concrete, Granite.
Other: CeilingWarm, Charcoal, Anthracite, FeltDark, Metal, Ceramic, Fabric, Linen, WoodDark, Glass, Mulch, Lawn, Ground.
A wrong name stops the build with the list of right ones. Change a colour in `interior.json` under `colours`.
