"""film.py: joins the frames made by walk.py into one film with soft fades between the shots. Needs ffmpeg, not Blender.

python3 film.py FRAMES_FOLDER OUT.mp4 [--fps 24]
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys


def join(frames, out, fps=24, fade=0.8):
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is not installed. See the README, step 5.")
    shots = []
    for d in sorted(glob.glob(os.path.join(glob.escape(frames), "[0-9][0-9]_*"))):
        files = sorted(glob.glob(os.path.join(glob.escape(d), "[0-9]*.png")))
        whole = [os.path.basename(f) for f in files] == [f"{i:04d}.png" for i in range(len(files))]
        if files and not whole:
            raise SystemExit(f"Frames are missing in {d}. Run the film step again; it fills the gaps.")
        if files:
            shots.append((d, len(files)))
    if not shots:
        raise SystemExit(f"No frames in {frames}")
    fade = min(fade, min(n for _, n in shots) / fps / 3)  # very short test shots get a shorter fade
    cmd, f, total = ["ffmpeg", "-y", "-loglevel", "error"], [], 0.0
    for i, (d, n) in enumerate(shots):
        cmd += ["-framerate", str(fps), "-i", os.path.join(d, "%04d.png")]
        f.append(f"[{i}:v]settb=AVTB,format=yuv420p[s{i}]")
        if i:
            before = "s0" if i == 1 else f"x{i - 1}"
            f.append(f"[{before}][s{i}]xfade=transition=fade:duration={fade:.4f}:offset={total - fade:.4f}[x{i}]")
            total += n / fps - fade
        else:
            total = n / fps
    last = f"x{len(shots) - 1}" if len(shots) > 1 else "s0"
    f.append(f"[{last}]fade=t=in:d={fade:.4f},fade=t=out:st={max(total - fade * 1.5, 0):.4f}:d={fade * 1.5:.4f}[v]")
    cmd += ["-filter_complex", ";".join(f), "-map", "[v]", "-c:v", "libx264", "-crf", "17", "-preset", "slow"]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run(cmd + ["-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print(f"FILM {out}: {total:.1f} s, {len(shots)} shots")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("frames")
    a.add_argument("out")
    a.add_argument("--fps", type=int, default=24)
    q = a.parse_args(sys.argv[1:])
    join(q.frames, q.out, q.fps)
