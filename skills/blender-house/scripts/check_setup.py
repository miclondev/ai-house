"""check_setup.py: reports what is installed, what is missing and how to get it. It only looks. It installs nothing and changes no
Blender settings: the test start of Blender uses factory settings and an empty temporary settings folder.

    python3 check_setup.py
"""

import glob
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile

BUILT_ON = (5, 2)
PROBE = r"""
import bpy, json, os, sys
ext = bpy.utils.user_resource("EXTENSIONS")
out = {"version": list(bpy.app.version), "extensions": {}, "cards": []}
if ext and os.path.isdir(ext):
    for repo in sorted(os.listdir(ext)):
        for name in sorted(os.listdir(os.path.join(ext, repo))) if os.path.isdir(os.path.join(ext, repo)) else []:
            m = os.path.join(ext, repo, name, "blender_manifest.toml")
            if os.path.exists(m):
                v = [l.split("=")[1].split("#")[0].strip().strip('"') for l in open(m, encoding="utf-8") if l.startswith("version")]
                out["extensions"][name] = v[0] if v else "?"
old = bpy.utils.user_resource("SCRIPTS", path="addons")
out["addons"] = [f for f in sorted(os.listdir(old)) if f.endswith(".py")] if old and os.path.isdir(old) else []
out["mcp_addon"] = any("mcp" in f.lower() or "BlenderMCP" in open(os.path.join(old, f), encoding="utf-8", errors="ignore").read(60000) for f in out["addons"]) or any("mcp" in k for k in out["extensions"])
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        p.get_devices()
        out["cards"] += [f"{d.name} ({kind})" for d in p.devices if d.type == kind]
except Exception as e:
    out["cards_error"] = str(e)
print("PROBE" + json.dumps(out))
"""


def find_blender():
    """BLENDER from the environment, then the PATH, then the usual folders."""
    given = os.environ.get("BLENDER")
    if given:
        return given if os.path.exists(given) or shutil.which(given) else None
    places = [shutil.which("blender")]
    if sys.platform == "darwin":
        places += ["/Applications/Blender.app/Contents/MacOS/Blender"]
        places += [os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    elif os.name == "nt":
        root = os.environ.get("ProgramFiles", r"C:\Program Files")
        places += sorted(glob.glob(os.path.join(root, "Blender Foundation", "Blender*", "blender.exe")), reverse=True)
    else:
        places += sorted(glob.glob(os.path.expanduser("~/blender-*/blender")) + glob.glob("/opt/blender*/blender"))[
            ::-1
        ]
    return next((p for p in places if p and os.path.exists(p)), None)


def blender_env():
    """An empty settings folder of our own, so the user's Blender settings are neither read nor written."""
    folder = os.path.join(tempfile.gettempdir(), "blender-house-config")
    os.makedirs(folder, exist_ok=True)
    return {**os.environ, "BLENDER_USER_CONFIG": folder}


def probe(blender):
    import json

    cmd = [blender, "-b", "--factory-startup", "--python-expr", PROBE]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, env=blender_env())
    line = next((l for l in r.stdout.splitlines() if l.startswith("PROBE")), None)
    if not line:
        raise RuntimeError((r.stderr or r.stdout)[-600:])
    return json.loads(line[5:])


def port_open(port=9876):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def main():
    must = 0

    def say(state, what, text="", fix=""):
        print(f"[{state:^8}] {what}{': ' + text if text else ''}")
        if fix:
            print(f"           {fix}")

    print("Needed")
    say("ok", "Python", platform.python_version())
    info, blender = None, find_blender()
    if not blender:
        must += 1
        say(
            "MISSING",
            "Blender",
            "",
            "Get 5.2 LTS from https://www.blender.org/download/lts/ or set BLENDER to its full path.",
        )
    else:
        try:
            info = probe(blender)
            v = tuple(info["version"])
            text = f"{'.'.join(map(str, v))} at {blender}"
            if v[:2] < BUILT_ON:
                must += 1
                say("TOO OLD", "Blender", text, "Get 5.2 LTS from https://www.blender.org/download/lts/")
            elif v[:2] > BUILT_ON:
                say(
                    "untested",
                    "Blender",
                    text,
                    "Built and tested on 5.2 LTS. A newer Blender may work, but was not tried.",
                )
            else:
                say("ok", "Blender", text)
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            must += 1
            say("PROBLEM", "Blender", f"found at {blender} but did not start", str(e).strip()[-400:])
    if info:
        cards = ", ".join(info["cards"])
        say("ok" if cards else "slow", "Graphics card", cards or "none found, pictures are made by the processor")
    print("\nFor the film")
    ff = shutil.which("ffmpeg")
    say(
        "ok" if ff else "missing",
        "ffmpeg",
        ff or "",
        "" if ff else "See https://ffmpeg.org/download.html or the README, step 5.",
    )
    print("\nOptional: to watch and steer an open Blender from Claude Code")
    uv = shutil.which("uvx")
    say(
        "ok" if uv else "missing",
        "uv",
        uv or "",
        "" if uv else "See https://docs.astral.sh/uv/getting-started/installation/",
    )
    if info:
        found = info["mcp_addon"]
        say(
            "ok" if found else "missing",
            "MCP for Blender add-on",
            "installed" if found else "",
            "" if found else "See the README, step 4.",
        )
    say(
        "ok" if port_open() else "off",
        "Connection to an open Blender",
        "something answers on port 9876" if port_open() else "nothing answers on port 9876",
    )
    claude = shutil.which("claude")
    say(
        "ok" if claude else "missing",
        "Claude Code command",
        claude or "",
        "" if claude else "See https://code.claude.com/docs/en/setup",
    )
    print("\nOptional: better walls and real furniture models")
    ext = info["extensions"] if info else {}
    for key, name, fix in (
        ("home_builder_5", "Home Builder 5", "Without it the built-in walls are used. See the README, step 6."),
        ("blenderkit", "BlenderKit", "Without it simple built-in furniture is used. See the README, step 7."),
    ):
        have = ext.get(key)
        note = " (installed; sign in and on/off state are not checked)" if have and key == "blenderkit" else ""
        say("ok" if have else "missing", name, (have or "") + note, "" if have else fix)
    print("\nRESULT:", "ready for the sample house." if not must else "not ready yet, see above.")
    print("Nothing was installed or changed.")
    return 1 if must else 0


if __name__ == "__main__":
    sys.exit(main())
