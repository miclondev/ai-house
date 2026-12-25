# When something goes wrong

| What you see | Why and what to do |
|---|---|
| "Blender was not found" | Install it, or set `BLENDER` to the full path of the program |
| "Another Blender is already working" | One at a time. Wait, or with the user's consent `--anyway` |
| Openings in the wrong wall | Corners not counter-clockwise, or `offset` measured from the wrong end |
| A wall shows outside as a thin line | An inside wall ends on the outer face. End it inside the outside wall |
| "There is no material called ..." | A wrong name in a JSON file; the message lists the right ones |
| No skirting, tiles or inside views | `rooms` is missing, or a room name is written differently |
| "Home Builder 5 failed ... using the built-in walls" | Fine: the walls look nearly the same. `--walls mesh` chooses them directly |
| Home Builder error about modifier inputs | Home Builder 5.1.0 does not know Blender 5.2; `hb_compat.py` repairs that while running. Newer ones do it themselves |
| Window glass is black from the side | Glass must mirror equally strongly on both faces. `realism.py` does this; check that `--plain` was not used |
| Downloaded furniture is turned or floats | Change `rot` or `z` in `assets.json` |
| Pictures are very slow | `setup` shows whether a graphics card is used. Also lower `grass_density`, and close other heavy programs |
| Memory fills up | Smaller lawn or lower `grass_density`, fewer detailed models, one Blender at a time |
| Film: "made from an earlier house" | Built again after the frames were made. Move the frames folder away |
| Film jumps or brushes a plant | `house.py route`, then move the keys |
| "ffmpeg is not installed" | README, step 5. Finished frames are kept |
| The view window shows the old house | It looks again every 3 seconds. If it was edited by hand, close it and run `house.py view` again |
| Things look different after an update of Blender | Built on Blender 5.2 LTS. Set `BLENDER` to that version |
