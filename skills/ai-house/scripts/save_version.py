"""save_version.py: keep the current house as the next numbered version. Nothing older is ever changed or removed.

    python3 save_version.py PROJECT "warm lights" [--note "What changed"] [--pictures FOLDER]

Makes PROJECT/versions/v01_DATE_warm-lights/ with pictures/ (sorted by "group" from views.json), house.blend, the newest
film, settings/ (all JSON files) and WHAT_CHANGED.md. The LATEST shortcut in the project points at the newest version.
To go back: open that version's house.blend, or copy its settings/ over the project and build again.
"""

import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys


def copy(a, b):
    """On a Mac (APFS) and some Linux disks this copy takes no extra space until one side changes."""
    flag = {"darwin": "-c", "linux": "--reflink=auto"}.get(sys.platform)
    if not (
        flag and shutil.which("cp") and subprocess.run(["cp", flag, a, b], stderr=subprocess.DEVNULL).returncode == 0
    ):
        shutil.copy2(a, b)


def number(folder):
    m = re.match(r"v(\d+)_", os.path.basename(folder))
    return int(m.group(1)) if m else 0


def write_index(root):
    lines = ["# Versions, oldest first", ""]
    for d in sorted(glob.glob(os.path.join(glob.escape(root), "v*_*")), key=number):
        note = os.path.join(d, "WHAT_CHANGED.md")
        text = open(note, encoding="utf-8").read().split("\n", 2)[-1].strip() if os.path.exists(note) else ""
        n = len(glob.glob(os.path.join(glob.escape(d), "pictures", "**", "*.png"), recursive=True))
        lines += [f"## {os.path.basename(d)}", "", text, "", f"{n} pictures.", ""]
    with open(os.path.join(root, "README.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def point_latest(project, folder):
    link = os.path.join(project, "LATEST")
    if os.path.islink(link):
        os.remove(link)
    if not os.path.exists(link):
        try:
            os.symlink(os.path.relpath(folder, project), link, target_is_directory=True)
            return
        except OSError:  # Windows without the right to make links
            pass
    with open(os.path.join(project, "LATEST.txt"), "w", encoding="utf-8") as f:
        f.write(os.path.relpath(folder, project) + "\n")


def save(project, name, note="", pictures=None):
    project = os.path.abspath(os.path.expanduser(project))
    if not os.path.exists(os.path.join(project, "house.json")):
        raise SystemExit(f"There is no house.json in {project}")
    root = os.path.join(project, "versions")
    os.makedirs(root, exist_ok=True)
    n = 1 + max([number(d) for d in glob.glob(os.path.join(glob.escape(root), "v*_*"))] or [0])
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "version"
    d = os.path.join(root, f"v{n:02d}_{datetime.date.today().isoformat()}_{slug}")
    os.makedirs(os.path.join(d, "settings"))
    for f in glob.glob(os.path.join(glob.escape(project), "*.json")):
        shutil.copy2(f, os.path.join(d, "settings"))
    films = sorted(glob.glob(os.path.join(glob.escape(project), "film", "*.mp4")), key=os.path.getmtime)
    for f in [os.path.join(project, "house.blend")] + films[-1:]:
        if os.path.exists(f):
            copy(f, os.path.join(d, os.path.basename(f)))
    groups, path = {}, os.path.join(project, "views.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            groups = {k: v.get("group", "") for k, v in json.load(f).get("views", {}).items()}
    order = list(groups)
    folder = os.path.abspath(os.path.expanduser(pictures)) if pictures else os.path.join(project, "renders")
    files = {os.path.splitext(os.path.basename(f))[0]: f for f in glob.glob(os.path.join(glob.escape(folder), "*.png"))}
    if pictures and not files:
        print("No pictures found in", folder)
    for i, v in enumerate(sorted(files, key=lambda v: (order.index(v) if v in order else len(order), v)), 1):
        to = os.path.join(d, "pictures", groups.get(v, ""))
        os.makedirs(to, exist_ok=True)
        copy(files[v], os.path.join(to, f"{i:02d}_{v}.png"))
    with open(os.path.join(d, "WHAT_CHANGED.md"), "w", encoding="utf-8") as f:
        f.write(f"# {os.path.basename(d)}\n\n{note or name}\n")
    write_index(root)
    point_latest(project, d)
    return d


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("project")
    a.add_argument("name")
    a.add_argument("--note", default="")
    a.add_argument("--pictures")
    q = a.parse_args()
    print("SAVED", save(q.project, q.name, q.note, q.pictures))
