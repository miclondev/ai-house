---
name: blender-house
description: Builds a furnished 3D house in Blender from a floor plan (a picture, a PDF or a description) and plain wishes, then makes realistic pictures and a walkthrough film. Use when someone wants to turn a floor plan or house drawing into a 3D model, change such a house (walls, windows, finishes, furniture, garden, lights), or get pictures, a film or numbered versions of it.
---

# House from a floor plan, in Blender

The house is described by small JSON files in a project folder. One command builds everything from them. **Never edit geometry
by hand: change the JSON and build again.** A build takes seconds, and hand edits are lost at the next one.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/house.py" <step> <project folder>
```

On Windows use `python` if `python3` is not found. Run it without a step for the full list. Below, `house.py` means this command.

## First time

1. `house.py setup` reports what is installed. It changes nothing. Only Blender is needed; the rest is optional.
   For what is missing, follow the install steps in `README.md`, two folders above this file. **Ask before you install anything,
   switch on an add-on or change a Blender setting.**
2. `house.py new <folder>` makes a project as a copy of the sample house. Put it in the user's own folder, never inside this
   skill: skill folders are replaced on update. Build the sample once to see that everything works.

## From drawing to house

1. **Read the drawing.** Find the outer size, the outline, inside walls, every door and window (which wall, how far along, how
   wide) and the room names. If no size is written on it, ask the user for one real length. Never guess the scale.
2. **Write `house.json`.** Start with `house.py new <folder> --empty`, which gives only a `house.json` with the sample's walls as a
   pattern to replace. Format: [reference/house.md](reference/house.md). The other files (`interior.json`, `garden.json`, `views.json`,
   `film.json`) are written later, when needed; `examples/sample_house/` here has one of each to copy from.
3. **Compare with the drawing.** `house.py check` finds mistakes. Then `house.py build --only-walls` and
   `house.py pictures --views plan` give `renders/plan.png`: the house from above, roof off, rooms named, windows and glass doors
   blue, doors orange with a line for the open leaf, open passages white. Look at it next to the drawing: outline, each opening, door
   swings, proportions. (`check` also writes `plan.svg`, a clean line drawing with wall numbers and sizes, best shown to the user in a
   web browser.) Repeat until they agree, and tell the user what you had to assume, such as heights and sills.
4. **Furniture and finishes.** Built-in furniture in `house.json`; tiles, curtains, lamps and colours in `interior.json`:
   [reference/interior.md](reference/interior.md). Models from BlenderKit are optional: [reference/models.md](reference/models.md).
5. **Garden.** Paths, beds, trees, lights in `garden.json`: [reference/garden.md](reference/garden.md).
6. **Look at it.** `house.py pictures` makes small, quick pictures. Open and really look at them after every change.

Wishes in plain words ("warmer", "more plants", "a bigger window") are small changes in one of these files. **Ask first when a
change is big:** moving walls, another layout, another style, replacing most of the furniture.

## Pictures, film, versions

Details: [reference/pictures-and-film.md](reference/pictures-and-film.md).

- **Small first.** Check with small pictures (640x360 is the default). Make large ones only when the small ones are right.
- **Save before you replace.** New pictures overwrite `renders/`. After each set the user has seen, run
  `house.py save <project> "short name" --note "what changed"`. It makes the next numbered version and moves the `LATEST`
  shortcut. Never change or delete an older version.
- **Film:** `house.py route` first. It finds furniture, doors and plants in the way of the camera. Then a small draft film, let
  the user watch it, and only then the large one. Say how long it will take, worked out from the time per frame of a short test
  with `--limit 5`.
- Run anything longer than about two minutes in the background and check on it now and then. A stopped film continues where it was.

## Rules that save trouble

- **One Blender at a time.** Two or more working at once fill the memory and are many times slower. `house.py` refuses to start
  beside another background Blender. Use `--anyway` only if the user agrees. Never close a Blender you did not start.
- The user's own Blender settings stay untouched: `house.py` always uses factory settings and a separate settings folder. Do the
  same if you ever start Blender yourself (`--factory-startup` and `BLENDER_USER_CONFIG`).
- `house.py view` opens a window that follows every build. For looking only.
- To work in the user's open Blender through an MCP connection, read [reference/open-blender.md](reference/open-blender.md) first:
  building there clears the open scene.
- Downloaded models, pictures and skies stay on the user's computer. Their licences often do not allow passing the files on.
- Something odd? [reference/troubleshooting.md](reference/troubleshooting.md).
