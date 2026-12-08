#!/usr/bin/env python3
"""
brand.py - the brand profiles every snoozey social skill reads.

One install can run several brands: yours, and each client you set it up for.
Each brand is a folder:

    ~/.claude/snoozey-brands/brands/<slug>/
        brand.md        who it is for, the voice, the positions, the offers
        proof.md        the real results it may use, and exactly how to say them
        brand.json      handle, outputs folder, never-name list, carousel look
        never-name.txt  optional, private: one "Name => what to say instead" per line
        plan.md, log.md, swipe.md   written by the skills as they run

The folder can be a symlink, so a brand kept in a repo stays in sync.
Set SNOOZEY_BRANDS_HOME to keep the profiles somewhere else.

Usage
  python3 brand.py list                     # brands, * marks the active one
  python3 brand.py use acme                 # switch the active brand
  python3 brand.py new acme                 # start a brand from the template
  python3 brand.py link acme ~/clients/acme/brand
  python3 brand.py path                     # the active brand's folder
  python3 brand.py path proof.md            # a file in it (need not exist yet)
  python3 brand.py show                     # what is filled in and what is not
  python3 brand.py check draft.txt          # never-name words, open {{gaps}}
  python3 brand.py --brand acme check -     # any command, for one brand
"""

import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template")
HOME = os.path.expanduser(os.environ.get("SNOOZEY_BRANDS_HOME", "~/.claude/snoozey-brands"))
BRANDS = os.path.join(HOME, "brands")
ACTIVE = os.path.join(HOME, "active")
PROFILE_FILES = ("brand.md", "proof.md", "brand.json")
GAP_RE = re.compile(r"\{\{[^}]*\}\}")


def die(msg):
    print(msg, file=sys.stderr)
    sys.exit(1)


def active_slug():
    try:
        with open(ACTIVE, encoding="utf-8") as fh:
            return fh.read().strip() or None
    except OSError:
        return None


def brand_dir(slug=None):
    slug = slug or active_slug()
    if not slug:
        die("No active brand. Run: brand.py new <slug>, or brand.py use <slug>.")
    path = os.path.join(BRANDS, slug)
    if not os.path.isdir(path):
        die(f"No brand called '{slug}' in {BRANDS}. Run: brand.py list")
    return path


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as e:
        die(f"{path} is not valid JSON: {e}")


def never_names(path):
    """Every term the brand must not print, with what to say instead."""
    out = []
    for item in load_json(os.path.join(path, "brand.json")).get("never_name", []):
        if isinstance(item, str):
            out.append((item, ""))
        else:
            out.append((item.get("term", ""), item.get("use", "")))
    try:
        with open(os.path.join(path, "never-name.txt"), encoding="utf-8") as fh:
            for line in fh:
                line = line.split("#", 1)[0].strip()
                if line:
                    term, _, use = line.partition("=>")
                    out.append((term.strip(), use.strip()))
    except OSError:
        pass
    return [(t, u) for t, u in out if t]


def set_active(slug):
    os.makedirs(HOME, exist_ok=True)
    with open(ACTIVE, "w", encoding="utf-8") as fh:
        fh.write(slug + "\n")


def cmd_list(args):
    if not os.path.isdir(BRANDS) or not os.listdir(BRANDS):
        print(f"No brands yet in {BRANDS}. Run: brand.py new <slug>")
        return
    current = active_slug()
    for slug in sorted(os.listdir(BRANDS)):
        path = os.path.join(BRANDS, slug)
        if not os.path.isdir(path):
            continue
        meta = load_json(os.path.join(path, "brand.json"))
        mark = "*" if slug == current else " "
        link = f"  -> {os.path.realpath(path)}" if os.path.islink(path) else ""
        print(f"{mark} {slug:<16} {meta.get('handle', ''):<20} {meta.get('name', '')}{link}")


def cmd_use(args):
    brand_dir(args.slug)
    set_active(args.slug)
    print(f"Active brand: {args.slug}")


def cmd_new(args):
    path = os.path.join(BRANDS, args.slug)
    if os.path.exists(path):
        die(f"{path} already exists.")
    shutil.copytree(TEMPLATE, path)
    if not active_slug():
        set_active(args.slug)
    print(path)


def cmd_link(args):
    target = os.path.abspath(os.path.expanduser(args.dir))
    if not os.path.isdir(target):
        die(f"{target} is not a folder.")
    os.makedirs(BRANDS, exist_ok=True)
    path = os.path.join(BRANDS, args.slug)
    if os.path.lexists(path):
        die(f"{path} already exists.")
    os.symlink(target, path)
    if not active_slug():
        set_active(args.slug)
    print(f"{path} -> {target}")


def setup_nudge(path):
    """Every skill loads the brand through `path`, so this is where a half-set-up
    brand gets noticed: open gaps in brand.md mean setup comes first."""
    try:
        with open(os.path.join(path, "brand.md"), encoding="utf-8") as fh:
            gaps = sorted(set(GAP_RE.findall(fh.read())))
    except OSError:
        gaps = ["brand.md is missing"]
    if gaps:
        setup = os.path.basename(HERE)
        print(f"SETUP FIRST  brand.md still has {len(gaps)} open gap(s). Before writing anything, "
              f"tell the user and start /{setup} to fill them, one short batch of questions at a time. "
              f"Skip only if the user says so.", file=sys.stderr)


def cmd_path(args):
    path = brand_dir(args.brand)
    setup_nudge(path)
    print(os.path.join(path, args.name) if args.name else path)


def cmd_show(args):
    path = brand_dir(args.brand)
    meta = load_json(os.path.join(path, "brand.json"))
    print(f"{meta.get('name', os.path.basename(path))}  {meta.get('handle', '')}")
    print(f"folder   {path}")
    print(f"outputs  {os.path.expanduser(meta.get('outputs', '')) or '(not set)'}")
    for name in PROFILE_FILES + ("voice.md", "plan.md", "log.md", "swipe.md"):
        file = os.path.join(path, name)
        if not os.path.exists(file):
            print(f"  -     {name}")
            continue
        with open(file, encoding="utf-8") as fh:
            gaps = len(GAP_RE.findall(fh.read()))
        print(f"  ok    {name}" + (f"   {gaps} gap(s) still to fill" if gaps else ""))
    print(f"never-name terms: {len(never_names(path))}")


def rejected_wording(path):
    """Phrases from the wording column of voice.md's "Rejected wording" table."""
    file = os.path.join(path, "voice.md")
    if not os.path.exists(file):
        return []
    with open(file, encoding="utf-8") as fh:
        text = fh.read()
    m = re.search(r"^## Rejected wording\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and line.strip().startswith("|") and cells[1] and cells[1] != "wording" \
                and not set(cells[1]) <= set("-: "):
            out.append(cells[1].strip('"“”'))
    return out


def cmd_check(args):
    path = brand_dir(args.brand)
    text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
    problems = 0
    for term, use in never_names(path):
        hits = len(re.findall(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I))
        if hits:
            problems += 1
            say = f' Say "{use}" instead.' if use else ""
            print(f'FAIL  NEVER NAME   "{term}" appears {hits} time(s).{say}')
    for phrase in rejected_wording(path):
        if phrase.lower() in text.lower():
            print(f'WARN  REJECTED     "{phrase}" was turned down before (voice.md).')
    gaps = GAP_RE.findall(text)
    if gaps:
        print(f"WARN  GAPS         {len(gaps)} still open: {', '.join(sorted(set(gaps)))}")
    dashes = text.count("—") + text.count("–")
    if dashes:
        print(f"WARN  DASHES       {dashes} em or en dash(es). Run snoozey-de-slop.")
    if problems:
        sys.exit(1)
    if not gaps and not dashes:
        print("PASS  nothing this brand cannot say")


def main():
    ap = argparse.ArgumentParser(description="snoozey social brand profiles")
    ap.add_argument("--brand", help="act on this brand instead of the active one")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    p = sub.add_parser("use"); p.add_argument("slug"); p.set_defaults(fn=cmd_use)
    p = sub.add_parser("new"); p.add_argument("slug"); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("link"); p.add_argument("slug"); p.add_argument("dir"); p.set_defaults(fn=cmd_link)
    p = sub.add_parser("path"); p.add_argument("name", nargs="?"); p.set_defaults(fn=cmd_path)
    sub.add_parser("show").set_defaults(fn=cmd_show)
    p = sub.add_parser("check"); p.add_argument("file"); p.set_defaults(fn=cmd_check)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
