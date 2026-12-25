# Working in the user's open Blender

Not needed for building, pictures or film. Useful to let the user watch, and needed to download from BlenderKit.

It works through an MCP connection (README, step 4). Tool names depend on the version; look for one that runs Python code in Blender,
often `execute_blender_code`.

- **Building clears the open scene.** The script refuses when it finds objects it did not make. Then ask the user to save their work
  and open a new file. Pass `replace=True` only when they say so.
- Build:
  ```python
  import sys; sys.path.insert(0, "${CLAUDE_SKILL_DIR}/scripts")
  import importlib, build_house; importlib.reload(build_house)
  print(build_house.build("/full/path/to/project"))
  ```
  Use the real path of this skill's `scripts` folder. This shows the house but does not save it. Afterwards also run `house.py build`, so
  that `house.blend` matches.
- Each call starts with empty variables: import again every time.
- Keep each call under about a minute, or the connection drops. Start long work, return, and look at a status file. Never render
  there; use `house.py pictures`.
- Home Builder walls are used only if the user has that add-on switched on. The script never switches add-ons on in an open Blender.
- The connection can run any code in Blender and has no password. Keep it on this computer only.
