"""project.py: where a house project keeps its files, and small helpers for scripts that run inside Blender."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def args_after_dashes():
    """Blender passes everything after a lone -- on to the script."""
    return sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []


def read(project, name, default=None):
    path = os.path.join(project, name)
    if not os.path.exists(path):
        return {} if default is None else default
    with open(path, encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path} is not valid JSON: line {e.lineno}, {e.msg}")


def blend_path(project):
    return os.path.join(project, "house.blend")
