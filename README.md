# Blender House

A skill for [Claude Code](https://code.claude.com/docs/en/setup). You give Claude a floor plan and say in plain words what you want. It
builds the house in [Blender](https://www.blender.org), with furniture, garden and lights, and makes realistic pictures and a
walkthrough film.

![The sample house: outside, living room, bedroom and the plan from above](docs/sample.jpg)

*The sample house that comes with the skill. Everything in it is made by the scripts, nothing is downloaded.*

## What it does

1. Claude reads your plan (picture, PDF or description) and writes it down as a small text file with sizes in metres.
2. A script checks it and builds walls, doors, windows, floors, a flat roof, furniture, garden and lights in a few seconds.
3. You look at quick pictures and say what to change. Claude changes the text file and builds again.
4. When you are happy: large pictures, a film that walks through the house, and a numbered copy of every version.

## What you need

| | Needed for | Cost |
|---|---|---|
| Claude Code | everything | a Claude account that includes it |
| Blender 5.2 LTS | everything | free |
| Python 3.9 or newer | everything | free |
| ffmpeg | the film | free |
| MCP for Blender | optional: Claude works in your open Blender | free |
| Home Builder 5 | optional: another wall builder | free |
| BlenderKit | optional: real furniture models | free account is enough |

A computer with a good graphics card and 16 GB of memory or more is a sensible start. Without a graphics card it should work too, but
slowly.

**Tested only on macOS with Apple silicon** (M4 Max, Blender 5.2.1). The scripts are written for Windows and Linux too, but nobody has
tried them there yet.

## Install

Do steps 1 to 3, then try the sample house. Steps 4 to 7 can wait.

Commands are for a terminal. On Windows write `python` instead of `python3`.

### 1. Claude Code and Python

Install Claude Code as described at <https://code.claude.com/docs/en/setup>, start it once with `claude` and sign in.

Check Python with `python3 --version`. If it is missing, get it from <https://www.python.org/downloads/>.

### 2. Blender 5.2 LTS

Download **5.2 LTS** from <https://www.blender.org/download/lts/> and install it as usual. On a Mac, drag it into Applications. With
Homebrew you can instead run:

```bash
brew install --cask blender@lts
```

Newer versions such as 5.3 were not tested. If Blender is in an unusual place, set `BLENDER` to the full path of the program.

### 3. This skill

In a terminal:

```bash
claude plugin marketplace add miclondev/claude-blender
```

```bash
claude plugin install blender-house@blender-house
```

Or type `/plugin marketplace add miclondev/claude-blender` and `/plugin install blender-house@blender-house` inside Claude Code.

<details>
<summary>Other ways to install</summary>

From a copy on your computer (needs [git](https://git-scm.com/downloads)):

```bash
git clone https://github.com/miclondev/claude-blender.git blender-house
```

```bash
claude plugin marketplace add ./blender-house
```

```bash
claude plugin install blender-house@blender-house
```

Without the plugin system: copy the folder `skills/blender-house` into `~/.claude/skills/`.

</details>

Start Claude Code again, or type `/reload-plugins`. Then ask:

> /blender-house:blender-house check my setup

(After copying the folder by hand it is `/blender-house`.) You get a list of what is there and what is missing. The check installs
nothing and changes nothing.

**Now jump to [First run](#first-run).** The steps below add more.

### 4. MCP for Blender (optional)

Lets Claude work in the Blender window you have open. You need it to download furniture from BlenderKit, not for the rest.
Project page: <https://github.com/ahujasid/mcp-for-blender>.

1. Install `uv`: <https://docs.astral.sh/uv/getting-started/installation/>. On a Mac with Homebrew: `brew install uv`.
2. Put the add-on into Blender:
   ```bash
   uvx mcp-for-blender install-addon
   ```
3. In Blender open *Edit > Preferences > Add-ons* and switch on "Interface: MCP for Blender".
4. Connect it to Claude Code:
   ```bash
   claude mcp add blender uvx mcp-for-blender
   ```
5. In Blender's 3D window press **N**, open the "MCP for Blender" tab and click "Start MCP Server".

Good to know: through this connection Claude can run any code in Blender, and it has no password. Save your work first and use it only on
your own computer. It sends some usage data by default; its project page says how to turn that off. Blender also has an
[MCP server of its own](https://www.blender.org/lab/mcp-server/), which we have not tried with this skill.

### 5. ffmpeg (for the film)

- Mac: `brew install ffmpeg`
- Windows: `winget install ffmpeg`
- Ubuntu or Debian: `sudo apt install ffmpeg`
- Others: <https://ffmpeg.org/download.html>

### 6. Home Builder 5 (optional)

A free add-on with adjustable walls. Without it the skill uses its own walls, which look nearly the same.

Open <https://extensions.blender.org/add-ons/home-builder-5/> and drag the install button into Blender. Tested with version 5.1.0, which needs
a small repair for Blender 5.2 that the skill makes by itself. Newer versions (5.2.4 in December 2026) should work without it, but were
not tested. If it fails, the skill's own walls are used.

### 7. BlenderKit (optional)

Thousands of furniture models, doors and plants, many of them free. Needs step 4 as well.

1. Download the add-on from <https://www.blendkit.com/get-blendkit/> and drag the ZIP file into Blender. (BlenderKit is now also
   written "Blendkit".)
2. Sign in with **your own** free account in the add-on.

This skill contains no downloaded models. Every model has its own licence, see <https://www.blendkit.com/docs/licenses/>. Do not publish
the model files.

## First run

Ask Claude:

> Make a new project in ~/my-first-house from the sample house, build it and show me the pictures.

Or do it yourself. In a copy of this repository:

```bash
python3 skills/blender-house/scripts/house.py setup
```

```bash
python3 skills/blender-house/scripts/house.py new ~/my-first-house
```

```bash
python3 skills/blender-house/scripts/house.py build ~/my-first-house
```

```bash
python3 skills/blender-house/scripts/house.py pictures ~/my-first-house
```

The pictures are in `~/my-first-house/renders`. A quick look at the film (needs step 5):

```bash
python3 skills/blender-house/scripts/house.py film ~/my-first-house --size 320x180 --every 12
```

You can open `~/my-first-house/house.blend` in Blender and look around. Do not change things there: the next build makes the file new.

## Your own house

Put your plan into a folder and tell Claude, for example:

> Here is my floor plan: ~/house/plan.pdf. The long side is 14.2 m. Build it in ~/house/model. I like warm white walls, an oak floor and
> a garden with a few big trees.

- **Give at least one real length** if the plan has no sizes on it.
- Look at the plan picture Claude shows you and say what is wrong **before** you talk about furniture.
- Then say what you want in plain words: "a bigger window in the kitchen", "warmer light", "fewer plants at the door".
- Ask "save this version" when you like something. Old versions are never changed.
- Ask for a small draft film first. A large film can take hours.

## If something does not work

| Problem | Try |
|---|---|
| Claude does not use the skill | `/reload-plugins`, or start Claude Code again. `/plugin` shows whether it is installed |
| "Blender was not found" | Step 2, or set `BLENDER` to the full path |
| "Another Blender is already working" | The skill uses one at a time to protect your memory. Wait until it is done |
| Pictures take minutes | Ask for the setup check. If it finds no graphics card, use smaller pictures |
| The film stops with "ffmpeg is not installed" | Step 5, then run it again. Finished frames are kept |
| Claude cannot reach the open Blender | Blender must be open with "Start MCP Server" clicked. `claude mcp list` shows the connection |

More in [troubleshooting](skills/blender-house/reference/troubleshooting.md).

## Known limits

- One storey, flat roof, straight walls. No stairs, no pitched roofs, no round walls.
- It makes pictures of an idea. It is **not** a construction drawing: no structure, pipes, wires or building rules.
- Claude can misread a plan. Compare sizes and openings yourself.
- The built-in furniture is simple. For a finished look add your own models (step 7).
- The built-in plants suit a warm climate.
- Doors of downloaded models do not open in the film.
- Not tried yet: Windows, Linux, other graphics cards, Blender 5.3, Home Builder 5.2, Blender's own MCP server.

## What it does on your computer

It writes only to your project folder, and keeps one small settings folder for Blender in the temporary folder. It never changes
your own Blender settings; the setup check only looks at which add-ons are installed. It uses the network only when you ask for BlenderKit models. Claude Code itself sends your plan and messages
to Claude, as in any other session.

To remove it:

```bash
claude plugin uninstall blender-house@blender-house
```

## For the curious

- [What Claude reads](skills/blender-house/SKILL.md)
- The files that describe a house: [house](skills/blender-house/reference/house.md), [inside](skills/blender-house/reference/interior.md),
  [garden](skills/blender-house/reference/garden.md), [models](skills/blender-house/reference/models.md),
  [pictures and film](skills/blender-house/reference/pictures-and-film.md)

## Licence

[GNU General Public License](LICENSE), version 3 or (at your option) any later version (GPL-3.0-or-later). You may use, change and share this skill.
If you share a changed version, it must stay open under the same licence. There is no warranty.

The houses, pictures and films you make with it are yours. Models, surfaces and skies that you add yourself keep their own licences.

This is an independent project. It is not made or endorsed by Blender, Anthropic, Home Builder or BlenderKit.
