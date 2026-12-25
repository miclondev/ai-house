# interior.json: finishes and lights inside

Every part is optional. Room names come from `rooms`, window and door names from `note` in `house.json`.

| Part | What it does |
|---|---|
| `"colours": {"WallCream": "#D8CDB8"}` | Gives a material another colour everywhere |
| `"skirting": {"h": 0.08}` | Board along all walls, open at doors. Also `t`, `material`, `skip` [rooms]. Tiled rooms get none |
| `"tiles": [{"room": "Bathroom"}]` | Wall and floor tiles, doors and windows left open. Also `sides` "NESW", `height`, `floor` false, `material`, `floor_material` |
| `"curtains": ["bedroom"]` | Curtains at these windows. `"curtain_clear": {"bedroom": 0.9}` stacks them this many metres beside the glass |
| `"frosted": ["bath"]` | Milky glass in these windows |
| `"ceiling_lights": "auto"` | An even grid of small ceiling lights. `"watts_per_m2": 4`. Or your own list `[[x, y, watts], ...]` |
| `"pendants": [{"at": [x, y, z], "watts": 20}]` | Hanging lamp, z = its lowest point. Also `r`, `material`. `"style": "lantern"` = paper lantern (`r`, `h`) |
| `"wall_lamps": [{"at": [x, y, z], "face": [0, -1]}]` | `face` = the way from the wall into the room. Also `watts` |
| `"mirrors": [{"at": [x, y, z], "face": [0, -1], "w": 1.1, "h": 0.9}]` | `at` = middle of the mirror. `watts` = lamp in front of it, 0 for none |
| `"slats": [{"lo": [x, y, z], "hi": [x, y, z]}]` | Upright wooden strips in this space. Also `width`, `pitch`, `material` |
| `"boxes": [{"name": "Shelf", "lo": [...], "hi": [...], "material": "WoodJoinery"}]` | Any fixed piece: worktop, headboard, cushion. `"soft": 0.05` rounds the edges |
| `"strips": [{"name": "cove", "at": [x, y, z], "size": [4, 0.05], "watts": 15}]` | Hidden light strip; size along x and y. `"dir": [0, 0, 1]` shines up, `"glow": true` shows a bright bar |
| `"paint": [{"on": ["sofa"], "swap": [["Leather", "FabricOlive"]]}]` | On placed downloaded models: materials whose name starts with the first word become the second |

More materials for these parts: WoodJoinery, StoneBeige, TileWall, TileFloor, LacquerCream, FabricCream, FabricClay, FabricOlive,
Mirror, FixtureBlack.

Good starting points: warm light everywhere, hanging lamps about 0.75 m above a table, wall lamps 1.3 to 1.6 m high. If a room looks
flat, use fewer ceiling watts and add lamps at the walls.
