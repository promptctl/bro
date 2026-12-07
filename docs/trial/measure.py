"""Print, per page, how much of it is hand-built geometry."""
import re
import sys
from pathlib import Path

LAYOUT = re.compile(
    r"\b(position|top|left|right|bottom|inset|z-index|transform|display|grid-template-[a-z]+|grid-(?:column|row|area)"
    r"|flex(?:-[a-z]+)?|justify-[a-z]+|align-[a-z]+|gap|width|height|(?:max|min)-(?:width|height)|margin(?:-[a-z]+)?)\s*:"
)
DECL = re.compile(r"[a-z-]+\s*:[^;{}]+;")
COORD_ATTR = re.compile(r"\b(?:x|y|x1|y1|x2|y2|cx|cy|width|height|r)=\"-?[\d.]+\"")
PATH_D = re.compile(r"\bd=\"([^\"]+)\"")

print(f"{'page':48} {'KB':>5} {'css':>5} {'layout':>6} {'abs':>4} {'svg':>4} {'coords':>6} {'pathpts':>7} {'arrows':>6} {'js-geom':>7}")
for path in sorted(Path(p) for p in sys.argv[1:]):
    s = path.read_text(errors="replace")
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", s, re.S)) + "\n".join(re.findall(r'style="([^"]*)"', s))
    decls = DECL.findall(css + ";")
    layout = sum(1 for d in decls if LAYOUT.match(d))
    absolute = len(re.findall(r"position\s*:\s*absolute", s))
    svgs = len(re.findall(r"<svg\b", s))
    coords = len(COORD_ATTR.findall(s))
    path_points = sum(len(re.findall(r"-?\d+(?:\.\d+)?", d)) for d in PATH_D.findall(s))
    arrows = len(re.findall(r"marker-end|<marker\b|[→←↑↓⟶➜➔]|&rarr;|&darr;", s))
    js_geom = len(re.findall(r"getBoundingClientRect|offset(?:Width|Height|Top|Left)|ResizeObserver", s))
    print(f"{path.name[:48]:48} {len(s)//1024:5} {len(decls):5} {layout:6} {absolute:4} {svgs:4} {coords:6} {path_points:7} {arrows:6} {js_geom:7}")
