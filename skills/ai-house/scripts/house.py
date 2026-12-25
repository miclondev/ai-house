"""house.py: one command for every step. Needs only Python 3.9 or newer; Blender is started in the background when needed.

    python3 house.py setup                        what is installed and what is missing
    python3 house.py new PROJECT [--empty]        a new project folder, as a copy of the sample house (--empty: walls only)
    python3 house.py check PROJECT                mistakes in house.json, and plan.svg to compare with the drawing
    python3 house.py build PROJECT                the house, garden and lights -> PROJECT/house.blend
    python3 house.py pictures PROJECT             pictures -> PROJECT/renders/    (--views, --size 1920x1080, --samples 200)
    python3 house.py route PROJECT                tests the film route for things in the way
    python3 house.py film PROJECT                 the film -> PROJECT/film/    (--size 480x270, --samples, --fps, --every, --shots, --limit)
    python3 house.py view PROJECT                 a Blender window that follows every new build
    python3 house.py save PROJECT "name"          keeps everything as the next numbered version    (--note)

Your own Blender settings are never read or changed: every start uses factory settings and a separate settings folder.
"""

import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SAMPLE = os.path.join(os.path.dirname(HERE), "examples", "sample_house")


def busy():
    """Other Blenders working in the background. Two at once fill the memory and are many times slower."""
    if os.name == "nt":
        return []
    out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    found = []
    for line in out.splitlines():
        words = line.split()
        if len(words) > 2 and "blender" in os.path.basename(words[1]).lower():
            if "-b" in words or "--background" in words:
                found.append(words[0])
    return found


def blender(args, window=False, force=False):
    from check_setup import blender_env, find_blender

    exe = find_blender()
    if not exe:
        raise SystemExit("Blender was not found. Run: python3 house.py setup")
    if not window and busy() and not force:
        raise SystemExit(
            f"Another Blender is already working in the background (process {', '.join(busy())}). "
            "Wait for it, or add --anyway if there is plenty of memory."
        )
    cmd = [exe] + ([] if window else ["-b"]) + ["--factory-startup"] + args
    if window:
        subprocess.Popen(cmd, env=blender_env(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    keep = (
        "BUILT",
        "WALLS",
        "SAVED",
        "PICTURE",
        "REALISM",
        "DEVICE",
        "FRAME",
        "SHOT",
        "ROUTE",
        "LIMIT",
        "TEXTURE",
        "SKY",
        "   TOO",
    )
    error, tail = False, []
    with subprocess.Popen(
        cmd, env=blender_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
    ) as p:
        for line in p.stdout:
            tail = (tail + [line])[-40:]
            error = error or line.startswith("Traceback")
            if line.startswith(keep) or error:
                print(line, end="", flush=True)
    if p.returncode or error:  # Blender ends with 0 even after a script error
        if not error:
            print("".join(tail))
        raise SystemExit("Blender stopped with an error, see above.")


def new(project, empty):
    if os.path.exists(project) and os.listdir(project):
        raise SystemExit(f"{project} is not empty. Choose another folder; nothing was changed.")
    os.makedirs(project, exist_ok=True)
    for f in sorted(os.listdir(SAMPLE)):
        if f.endswith(".json") and (f == "house.json" or not empty):
            shutil.copy2(os.path.join(SAMPLE, f), project)
    if empty:  # keep the shape as a pattern, drop what belongs to the sample
        path = os.path.join(project, "house.json")
        with open(path, encoding="utf-8") as f:
            spec = json.load(f)
        spec.update({"name": os.path.basename(project), "furniture": [], "site": []})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=1)
    for d in ("drawings", "assets"):
        os.makedirs(os.path.join(project, d), exist_ok=True)
    print("NEW PROJECT", project)


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "setup":
        import check_setup

        return check_setup.main()
    if not rest or rest[0].startswith("-"):
        raise SystemExit(f"Which project folder? For example: python3 house.py {cmd} my-house")
    project, more = os.path.abspath(os.path.expanduser(rest[0])), rest[1:]
    force = "--anyway" in more
    more = [m for m in more if m != "--anyway"]
    if cmd == "new":
        new(project, "--empty" in more)
        return 0
    if not os.path.exists(os.path.join(project, "house.json")):
        raise SystemExit(f"There is no house.json in {project}. Start with: python3 house.py new {rest[0]}")
    blend = os.path.join(project, "house.blend")
    script = lambda name: ["--python-exit-code", "1", "--python", os.path.join(HERE, name), "--", project]
    if cmd == "check":
        import check_spec

        return check_spec.main(project)
    if cmd == "save":
        import argparse
        import save_version

        a = argparse.ArgumentParser(prog="house.py save")
        a.add_argument("name")
        a.add_argument("--note", default="")
        a.add_argument("--pictures")
        q = a.parse_args(more)
        print("SAVED", save_version.save(project, q.name, q.note, q.pictures))
        return 0
    if cmd == "build":
        import check_spec

        if check_spec.main(project):
            return 1
        blender(script("build_house.py") + more, force=force)
        return 0
    if cmd not in ("pictures", "route", "film", "view"):
        raise SystemExit(f"There is no step called {cmd}. Run house.py without anything for the list.")
    if not os.path.exists(blend):
        raise SystemExit(f"There is no house.blend yet. Run: python3 house.py build {rest[0]}")
    if cmd == "view":
        blender(["--python", os.path.join(HERE, "live_view.py"), "--", blend], window=True)
        print("A Blender window is opening. It loads the house again after every build. Look only; do not edit there.")
        return 0
    if cmd == "pictures":
        blender([blend] + script("render_views.py") + more, force=force)
    elif cmd == "route":
        blender([blend] + script("walk.py") + ["--check"] + more, force=force)
    elif cmd == "film":
        import film

        value = lambda k, d: more[more.index(k) + 1] if k in more else d
        size, fps, every = value("--size", "480x270").lower(), int(value("--fps", 24)), int(value("--every", 1))
        name = f"{size}_{fps}fps" + (f"_every{every}" if every > 1 else "")
        if "--limit" not in more and not shutil.which("ffmpeg"):  # say so now, not after hours of pictures
            raise SystemExit(
                "ffmpeg is not installed, and the film cannot be joined without it. See the README, step 5."
            )
        frames = value("--out", os.path.join(project, "film", "frames_" + name))
        blender([blend] + script("walk.py") + more, force=force)
        if "--limit" in more:
            print("The film is not joined because of --limit. Run the same step without it to finish.")
        else:
            out = os.path.join(project, "film", f"film_{name}.mp4")
            film.join(os.path.abspath(os.path.expanduser(frames)), out, max(1, round(fps / every)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
