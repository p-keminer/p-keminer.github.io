"""Generate selectable inline SVG segments without changing the source artwork.

Run from any directory with Python 3.10+: python scripts/generate_profile_text_graphics.py
Use --check to verify the checked-in module without writing it. The upstream
graphics are already split into two SVGs per language. This generator checks
their markup and viewBoxes and preserves the visible drawing and SMIL.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "public" / "ueber-mich" / "assets"
OUTPUT = ROOT / "public" / "ueber-mich" / "profile-text-graphics.js"
SVG = "{http://www.w3.org/2000/svg}"
SEGMENTS = ("intro", "rest")
ALLOWED_TAGS = {"svg", "title", "metadata", "rect", "g", "text", "line", "animate"}
ET.register_namespace("", SVG[1:-1])


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_markup(root: ET.Element) -> None:
    for element in root.iter():
        require(element.tag.startswith(SVG), "Unexpected non-SVG element")
        require(element.tag[len(SVG):] in ALLOWED_TAGS, "Unexpected SVG element")
        for key, value in element.attrib.items():
            require(not key.lower().startswith("on"), "Event handler is not permitted")
            require(key not in {"style", "href", "src"} and "href" not in key,
                    "Inline styles and resource references are not permitted")
            require("url(" not in value.lower(), "Referenced SVG resources need an explicit review")
        if element.tag == SVG + "animate":
            require(element.get("attributeName") == "opacity", "Unexpected animation target")
            require(re.fullmatch(r"\d+(?:\.\d+)?s", element.get("begin", "")) is not None,
                    "ID-dependent animation timing needs an explicit review")


def vertical_bounds(element: ET.Element) -> tuple[float, float]:
    """Conservative cut checks for the small, known source artwork vocabulary.

    Text uses a font-size ascent plus half a font-size descent envelope. This is
    a source-layout guard, not a measurement of platform-specific glyph outlines.
    Coordinates, fonts, glyph scaling and clipping are never altered on output.
    """
    tag = element.tag[len(SVG):]
    if tag == "text":
        require("transform" not in element.attrib, "Transformed text needs a bounds review")
        y, size = float(element.attrib["y"]), float(element.attrib["font-size"])
        return y - size, y + size * 0.5
    if tag == "rect":
        require("transform" not in element.attrib, "Transformed rectangle needs a bounds review")
        y = float(element.get("y", "0"))
        return y, y + float(element.attrib["height"])
    if tag == "line":
        require("transform" not in element.attrib, "Transformed line needs a bounds review")
        half_stroke = float(element.get("stroke-width", "1")) / 2
        y1, y2 = float(element.attrib["y1"]), float(element.attrib["y2"])
        return min(y1, y2) - half_stroke, max(y1, y2) + half_stroke
    if tag == "g":
        require("transform" not in element.attrib, "Transformed group needs a bounds review")
        bounds = [vertical_bounds(child) for child in element if child.tag != SVG + "animate"]
        require(bool(bounds), "Empty drawing group")
        return min(x[0] for x in bounds), max(x[1] for x in bounds)
    raise ValueError(f"Cannot classify drawing element {tag}")


def generate_language(language: str) -> tuple[list[str], dict]:
    paths = [ASSETS / f"profile-{language}-{segment}.svg" for segment in SEGMENTS]
    roots = [ET.parse(path).getroot() for path in paths]
    previous_bottom = 0.0
    source_hash = roots[0].findtext(SVG + "metadata")

    strings, counts = [], []
    for segment, root in zip(SEGMENTS, roots):
        validate_markup(root)
        require(root.tag == SVG + "svg" and root.get("lang") == language,
                "Unexpected source SVG or language")
        require([node.tag for node in root[:3]] == [SVG + name for name in ("title", "metadata", "rect")],
                "Unexpected root drawing structure")
        require(len(root) > 3 and all(node.tag == SVG + "g" for node in root[3:]),
                "Unexpected drawing elements")
        require(source_hash and root.findtext(SVG + "metadata") == source_hash,
                "Source segments are from different profile versions")

        x, top, width, height = map(float, root.attrib["viewBox"].split())
        bottom = top + height
        require(x == 0 and width == float(root.attrib["width"]) == 1200, "Unexpected horizontal viewBox")
        require(top == previous_bottom and height == float(root.attrib["height"]), "ViewBox gap or overlap")
        for group in root[3:]:
            low, high = vertical_bounds(group)
            require(top <= low <= high <= bottom,
                    f"{language}/{segment}: drawing crosses the viewBox ({low}, {high})")
        previous_bottom = bottom

        root.remove(root[0])
        root.attrib.pop("role", None)
        root.attrib.pop("aria-labelledby", None)
        root.set("class", "profile-readme__segment")
        root.set("aria-hidden", "true")
        root.set("focusable", "false")
        require(not any("id" in node.attrib for node in root.iter()), "Unexpected source ID")
        strings.append(ET.tostring(root, encoding="unicode"))
        counts.append({
            "segment": segment,
            "viewBox": root.attrib["viewBox"],
            "textNodes": len(list(root.iter(SVG + "text"))),
            "animations": len(list(root.iter(SVG + "animate"))),
        })

    require(all(float(root.find(SVG + "rect").attrib["height"]) == previous_bottom for root in roots),
            "ViewBoxes do not cover the full drawing")
    return strings, {"segments": counts, "sourceBytes": sum(path.stat().st_size for path in paths),
                     "cutBoundaryChecksPassed": True}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check the generated module without writing")
    args = parser.parse_args()
    graphics, report = {}, {}
    for language in ("de", "en"):
        graphics[language], report[language] = generate_language(language)
    module = (
        "// Generated by scripts/generate_profile_text_graphics.py; do not edit by hand.\n"
        "// Same source coordinates, fonts and SMIL; one copy of each visible text element.\n"
        "export const profileTextGraphics = " + json.dumps(graphics, ensure_ascii=False, indent=2) + ";\n"
    )
    if args.check:
        require(OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == module,
                "Generated module is out of date; run this script without --check")
    else:
        OUTPUT.write_text(module, encoding="utf-8", newline="\n")
    report["moduleBytes"] = len(module.encode("utf-8"))
    report["moduleSha256"] = hashlib.sha256(module.encode("utf-8")).hexdigest()
    report["mode"] = "check" if args.check else "generate"
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
