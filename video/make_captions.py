"""Work out when each caption of the demo video is shown.

What goes in:  video/demo_script.md (each line that starts with ">" is one caption).
What comes out: video/out/captions/scenes.json with the length of each scene and the start and
                end time of each caption (in seconds, from the start of its scene).
Tiny example:  .venv/Scripts/python.exe video/make_captions.py
               -> title    5.0 s  1 caption ... Total: 196 s

A caption stays on screen long enough to read it: about READING_SPEED letters per second,
but never shorter than SHORTEST seconds.
"""
import json
import re
from pathlib import Path

VIDEO_DIR = Path(__file__).parent
SCRIPT_FILE = VIDEO_DIR / "demo_script.md"
OUT_DIR = VIDEO_DIR / "out" / "captions"

READING_SPEED = 14      # letters per second
SHORTEST = 2.6          # seconds
PAUSE = 0.25            # a short gap between two captions


# read_scenes
# What goes in:  the text of demo_script.md.
# What comes out: a list of (scene name, list of captions, smallest length in seconds or 0).
# Tiny example:  "## Scene title\nSeconds: 5\n> Hello." -> [("title", ["Hello."], 5.0)]
def read_scenes(markdown):
    scenes = []
    for block in re.split(r"^## Scene ", markdown, flags=re.M)[1:]:
        name = block.split()[0]
        captions = [line[1:].strip() for line in block.splitlines() if line.startswith(">")]
        smallest = re.search(r"^Seconds:\s*([\d.]+)", block, flags=re.M)
        scenes.append((name, captions, float(smallest.group(1)) if smallest else 0.0))
    return scenes


# caption_time
# What goes in:  one caption.
# What comes out: how many seconds it stays on screen.
# Tiny example:  caption_time("Bad input never crashes the app.") -> 2.6 (32 letters / 13 = 2.5)
def caption_time(caption):
    return round(max(SHORTEST, len(caption) / READING_SPEED), 2)


# time_scene
# What goes in:  the scene name, its captions, and its smallest length.
# What comes out: {"name", "length", "lines": [[start, end, caption], ...]}.
# Tiny example:  time_scene("end", ["Thank you!"], 5) -> length 5.0, lines [[0.2, 2.8, "Thank you!"]]
def time_scene(name, captions, smallest):
    lines, clock = [], 0.2
    for caption in captions:
        end = clock + caption_time(caption)
        lines.append([round(clock, 2), round(end, 2), caption])
        clock = end + PAUSE
    return {"name": name, "length": round(max(clock, smallest), 2), "lines": lines}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    scenes = [time_scene(*scene) for scene in read_scenes(SCRIPT_FILE.read_text(encoding="utf-8"))]
    for scene in scenes:
        print(f"{scene['name']:12} {scene['length']:6.1f} s  {len(scene['lines'])} captions")
    (OUT_DIR / "scenes.json").write_text(json.dumps(scenes, indent=1), encoding="utf-8")
    print(f"Total: {sum(scene['length'] for scene in scenes):.0f} s "
          "(the video is a little longer, because pages need time to load)")


if __name__ == "__main__":
    main()
