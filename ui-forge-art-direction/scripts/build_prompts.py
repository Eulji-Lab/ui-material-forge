"""Build local UTF-8 prompt text. No generation API or third-party dependencies."""
import argparse
import json
import sys
from pathlib import Path

RULES = {
    "three": "Horizontal 3-slice. Confine relief to short end caps. Keep a broad central span with straight parallel top and bottom rails and a constant cross-section along its width.",
    "nine": "9-slice. Confine unique carving to compact corner blocks. Run each straight rail uninterrupted at uniform thickness and color between the corners. Keep a broad blank rectangular interior.",
    "fixed": "Independent fixed-aspect sprite with a complete silhouette. No underlying panel, mounting surface or surrounding UI.",
}
SURFACE = ("Use a fully opaque, connected, low-noise face with a quiet center. "
           "Give it a continuous high-contrast rim. Avoid baked motifs, flecks, "
           "hotspots and diagonal glints across stretch regions. Treat decorative "
           "overlays as separate objects.")


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} needs nonempty text")
    return value.strip()


def make(brief, mode="all", only=None, matte=None):
    if not isinstance(brief, dict):
        raise ValueError("expected a JSON object")
    title = text(brief.get("title"), "title")
    style = text(brief.get("style"), "style")
    screens, parts = brief.get("screens"), brief.get("parts")
    if not isinstance(screens, dict) or not screens:
        raise ValueError("define at least one screen")
    if not isinstance(parts, list) or not parts:
        raise ValueError("define at least one part")
    scenes = {text(k, "screen"): text(v, k) for k, v in screens.items()}
    if list(scenes) != list(screens):
        raise ValueError("remove whitespace around screen names")
    by_screen = {k: [] for k in scenes}
    kit, checks = {}, {}
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("expected a part object")
        key = text(part.get("id"), "part id")
        if key in kit:
            raise ValueError(f"duplicate part {key}")
        kind, uses = part.get("kind"), part.get("uses")
        if not isinstance(kind, str) or kind not in RULES:
            raise ValueError(f"{key} needs kind three, nine or fixed")
        if not isinstance(uses, dict) or not uses or not uses.keys() <= scenes.keys():
            raise ValueError(f"{key} needs sizes for known screens")
        design = text(part.get("design"), key)
        for name, size in uses.items():
            if not isinstance(size, list) or len(size) != 2 or any(
                    type(v) is not int or v < 1 for v in size):
                raise ValueError(f"{key}/{name} needs positive integer [width, height]")
            w, h = size
            by_screen[name].append(f"{design} Target {w} x {h} logical pixels." + ((" " + RULES[kind]) if kind != "fixed" else ""))
        w, h = next(iter(uses.values()))
        if kind == "fixed" and any(a*h != b*w for a, b in uses.values()):
            raise ValueError(f"{key} fixed art requires the same aspect ratio")
        if kind == "fixed" and "material" in part:
            raise ValueError(f"{key} needs a sliced base for Forge material extraction")
        kit[key] = f"{design} Approximate source proportion {w}:{h}. {RULES[kind]}"
        if kind != "fixed":
            kit[key] += " " + SURFACE
        checks[key] = {"kind": kind, "test_sizes": uses}
        if "material" in part:
            checks[key]["material_test"] = text(part["material"], key + " material")
    if any(not items for items in by_screen.values()):
        raise ValueError("each screen needs a part")
    if only is not None and (only not in kit or mode != "kit"):
        raise ValueError("--only requires --mode kit and a known part id")
    identity = f"Art direction for {title}. {style}"
    if mode == "concept":
        return {name: "\n".join([
            identity, f"Paint one finished front-facing in-game screen. {goal}",
            "Keep shared components identical across screens. Make all corners "
            "and rails legible. Reserve clear space for live labels, values, icons "
            "and states. Maintain a clean hierarchy and avoid overlaps that hide "
            "where a frame ends. Keep scene lighting separate from UI lighting.",
            *by_screen[name]]) for name, goal in scenes.items()}
    if mode == "kit":
        selected = [kit[only]] if only else list(kit.values())
        background = ("a single flat " + text(matte, "matte") +
                      " matte with no color spill") if matte else "transparent alpha"
        return "\n".join([
            identity, f"Production sprite sheet on {background}. Draw exactly "
            f"{len(selected)} isolated, complete object(s), one per description, "
            "in reading order. Use one consistent default state per sprite. "
            "Match the shapes, colors and lighting of the approved design.",
            "Orthographic front view. Keep generous empty gutters on every side. "
            "No overlaps, touching silhouettes, cast shadows outside sprites, "
            "background scenery, perspective, sample labels, captions, letters, "
            "digits, grids, slice guides, checkerboards or watermarks.",
            *selected])
    return {"concepts": make(brief, "concept"), "kit": make(brief, "kit", matte=matte),
            "review_only": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    parser.add_argument("--mode", choices=["all", "concept", "kit"], default="all")
    parser.add_argument("--only", help="one part id for an isolated repair prompt")
    parser.add_argument("--matte", help="solid key color if alpha is unavailable")
    args = parser.parse_args()
    try:
        data = json.loads(args.brief.read_text(encoding="utf-8-sig"))
        result = make(data, args.mode, args.only, args.matte)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if not isinstance(result, str):
        result = json.dumps(result, ensure_ascii=False, indent=2)
    sys.stdout.buffer.write((result + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
