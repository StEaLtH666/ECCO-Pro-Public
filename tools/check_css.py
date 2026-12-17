#!/usr/bin/env python3
"""Static checks for the ECCO design stylesheets and for card sources that use them. Standard library only; read only.

    python -I -B -X utf8 tools/check_css.py                       check frontend/ecco-design/src/{tokens,components,scene}.css
    python -I -B -X utf8 tools/check_css.py --cards <path> ...    also scan card sources (files or folders) for the I5 and I14 rules
    python -I -B -X utf8 tools/check_css.py --root <repo>         use another repository root (the tests do)

The package check (UI_SPEC 2.1) proves, for the three stylesheets:
  1. every file exists and is plain ASCII;
  2. braces balance (comments removed) and no closing brace comes early;
  3. every var(--ecco-*) that is read is defined somewhere (tokens, components, scene) or is a documented per-card property that a
     card sets inline;
  4. no raw colour outside tokens.css except the pinned masks and scene constants (a RATCHET: a new raw hex fails until this file is
     changed together with the specification);
  5. no rule reads a Home Assistant surface or text variable (design system 6, I14: a card paints its own surface AND its own text);
  6. a disabled primary or feature button is never drawn with a gradient (I12: never a bright primary while disabled);
  7. the generated module src/ecco-design.css.ts carries the sha256 of the LF-normalised stylesheets it was generated from.
The card scan (--cards, rules I5 and I14) reports, in the given sources, a raw hex colour (a card takes its colours from the tokens;
the drawn fallback scene src/scene/vector.ts is the one allowed exception) and any read of a Home Assistant surface or text variable.

Exit code 0 = clean, 1 = a rule failed, 2 = usage error or a file that cannot be read. Prints one line per finding and a summary.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PKG_SRC = Path("frontend") / "ecco-design" / "src"
FILES = ("tokens.css", "components.css", "scene.css")
GENERATED = "ecco-design.css.ts"

# Per-card custom properties that a card or a modifier class sets inline (documented in the markup contracts); not defined in the
# stylesheets, so reading them is not an error. The Home Assistant font variables are read only inside the font fallback chain.
INLINE = frozenset(
    {
        "--ecco-p", "--ecco-pred", "--ecco-v", "--ecco-from", "--ecco-to", "--ecco-now", "--ecco-share", "--ecco-fill", "--ecco-mark",
        "--ecco-gauge-size", "--ecco-ring-size", "--ecco-ring-w", "--ecco-flow-dur", "--ecco-dash-on", "--ecco-phase", "--ecco-plate-url",
        "--ecco-badge", "--ecco-n", "--ecco-theme-font", "--ecco-theme-accent", "--ecco-theme-radius-card", "--ha-font-family-body",
        "--paper-font-body1_-_font-family", "--at", "--rc", "--sh", "--sx", "--sy", "--pl", "--pt", "--pw", "--v", "--a", "--b", "--n",
        "--p", "--d",
    }
)

# Optional per-element properties: read ONLY with a fallback (var(--ecco-gap, 12px)) and never defined in the stylesheets. Pinned, so a
# misspelt name read with a fallback cannot hide behind its own default.
OPTIONAL_INLINE = frozenset({"--ecco-at", "--ecco-flow-h", "--ecco-gap", "--ecco-min"})

# Raw colours allowed outside tokens.css (lower case): masks and shadows in the components, the scene shell's own constants.
RAW_HEX_ALLOWED = {
    "components.css": frozenset({"#000000", "#ffffff"}),
    "scene.css": frozenset({"#000", "#0a1d17", "#0b1d44", "#0f2a22", "#13294f", "#17305a", "#1d3a52"}),
}

# Home Assistant variables a card must never read (design system section 6): reading any of them is how the light-theme defect of the
# Energy Actions card happened.
HA_SURFACE_VARS = (
    "--primary-color", "--primary-text-color", "--secondary-text-color", "--card-background-color", "--ha-card-background",
    "--ha-card-border-radius", "--divider-color",
)

# Card sources that may carry raw colours (the drawn fallback scene is a picture, not a style).
CARD_HEX_ALLOWED_SUFFIXES = ("src/scene/vector.ts",)

COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
VAR_READ_RE = re.compile(r"var\(\s*(--[A-Za-z0-9_-]+)\s*([,)])")
VAR_DEF_RE = re.compile(r"(--[a-z0-9-]+)\s*:")
HA_VAR_RE = re.compile(r"var\(\s*(" + "|".join(re.escape(v) for v in HA_SURFACE_VARS) + r")\b")
RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}")
CARD_EXT = {".ts", ".js", ".mjs", ".css"}


def lf(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def strip_comments(s: str) -> str:
    return COMMENT_RE.sub("", s)


def blank_comments(text: str, line_comments: bool) -> str:
    """Remove block comments (and, for script sources, // line comments) but keep every newline so line numbers stay true."""
    text = COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    if line_comments:
        text = re.sub(r"(?<![:\w])//[^\n]*", "", text)
    return text


def check_package(root: Path) -> list[str]:
    """Findings for the three stylesheets and the generated module under <root>/frontend/ecco-design/src. Empty = clean."""
    findings: list[str] = []
    src: dict[str, str] = {}
    for name in FILES:
        p = root / PKG_SRC / name
        try:
            src[name] = lf(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as exc:
            findings.append(f"{name}: cannot be read as UTF-8 text ({exc.__class__.__name__})")
    if len(src) != len(FILES):
        return findings

    for name, text in src.items():
        bad = sum(1 for ch in text if ord(ch) > 127)
        if bad:
            findings.append(f"{name}: {bad} non-ASCII character(s)")
        depth = 0
        early = False
        for ch in strip_comments(text):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    early = True
                    depth = 0
        if depth != 0 or early:
            findings.append(f"{name}: braces do not balance (end depth {depth}, early close {early})")

    css = "\n".join(strip_comments(t) for t in src.values())
    defined = set(VAR_DEF_RE.findall(css))
    reads = VAR_READ_RE.findall(css)
    bare = {name for name, end in reads if end == ")"}
    with_fallback = {name for name, end in reads if end == ","}
    missing = sorted(u for u in bare if u not in defined and u not in INLINE)
    missing += sorted(u for u in with_fallback - bare if u not in defined and u not in INLINE and u not in OPTIONAL_INLINE)
    if missing:
        findings.append(f"var() read but never defined: {', '.join(missing)}")

    for name, text in src.items():
        if name == "tokens.css":
            continue
        raw = {m.lower() for m in HEX_RE.findall(strip_comments(text))}
        extra = sorted(raw - RAW_HEX_ALLOWED.get(name, frozenset()))
        if extra:
            findings.append(f"{name}: raw colour(s) outside tokens.css: {', '.join(extra)}")

    for name, text in src.items():
        ha = sorted(set(HA_VAR_RE.findall(strip_comments(text))))
        if ha:
            findings.append(f"{name}: reads Home Assistant variable(s) {', '.join(ha)} (a card paints its own surface and text)")

    for name, text in src.items():
        for sel, body in RULE_RE.findall(strip_comments(text)):
            if ("[disabled]" in sel or "[aria-disabled" in sel) and ("ecco-btn--primary" in sel or "ecco-btn--feature" in sel):
                if "gradient" in body:
                    findings.append(f"{name}: a disabled primary or feature button rule draws a gradient: {' '.join(sel.split())}")

    gen = root / PKG_SRC / GENERATED
    try:
        gtext = lf(gen.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        findings.append(f"{GENERATED}: missing or unreadable (run node frontend/ecco-design/tools/sync_design.mjs --write)")
    else:
        for name in FILES:
            key = name[: -len(".css")]
            want = hashlib.sha256(src[name].encode("utf-8")).hexdigest()
            m = re.search(r"^\s*" + re.escape(key) + r': "([0-9a-f]{64})"', gtext, re.M)
            if not m or m.group(1) != want:
                findings.append(f"{GENERATED}: stale for {name} (run node frontend/ecco-design/tools/sync_design.mjs --write)")
    return findings


def card_files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if p.is_dir():
            out.extend(sorted(f for f in p.rglob("*") if f.is_file() and f.suffix in CARD_EXT and "node_modules" not in f.parts and "dist" not in f.parts))
        elif p.is_file():
            out.append(p)
    return out


def scan_cards(paths: list[Path]) -> list[str]:
    """Findings for card sources: a raw hex colour (I5) or a read of a Home Assistant surface variable (I14)."""
    findings: list[str] = []
    for f in card_files(paths):
        try:
            text = lf(f.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            findings.append(f"{f}: cannot be read as UTF-8 text")
            continue
        posix = f.as_posix()
        allow_hex = posix.endswith(CARD_HEX_ALLOWED_SUFFIXES)
        text = blank_comments(text, line_comments=f.suffix != ".css")
        for n, code in enumerate(text.split("\n"), 1):
            if not allow_hex:
                for m in HEX_RE.finditer(code):
                    findings.append(f"{posix}:{n}: raw colour {m.group(0)} (take it from a --ecco-* token)")
            for m in HA_VAR_RE.finditer(code):
                findings.append(f"{posix}:{n}: reads Home Assistant variable {m.group(1)} (a card paints its own surface and text)")
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Static checks for the ECCO design stylesheets and card sources.")
    ap.add_argument("--root", default=str(REPO), help="repository root (default: this repository)")
    ap.add_argument("--cards", nargs="*", default=None, help="card source files or folders to scan for raw colours and Home Assistant variables")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not (root / PKG_SRC).is_dir():
        print(f"ERROR: {root / PKG_SRC} is not a folder", file=sys.stderr)
        return 2
    findings = [f"package: {x}" for x in check_package(root)]
    scanned = 0
    if args.cards is not None:
        paths = [Path(c) if Path(c).is_absolute() else root / c for c in args.cards]
        scanned = len(card_files(paths))
        findings += [f"cards: {x}" for x in scan_cards(paths)]
    for line in findings:
        print(line)
    tail = f", {scanned} card source file(s) scanned" if args.cards is not None else ""
    print(f"check_css: {'FAIL' if findings else 'OK'} ({len(findings)} finding(s){tail})")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
