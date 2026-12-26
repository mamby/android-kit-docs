"""Import selected public usage documentation, never library implementation files."""

import argparse
import html
import posixpath
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

GUIDES = {
    "theme": ("Themes and colors", "Configure the palette and supported colors while preserving Kit's shared design.", "Foundations"),
    "navigation": ("Navigation", "Connect host-owned routes and back stacks to Kit's immediate page renderer.", "Foundations"),
    "button": ("Buttons", "Choose a text button variant and configure its colors.", "Components"),
    "list": ("Lists and selection", "Declare list and grid items, context actions, swipe deletion and bulk selection.", "Components"),
    "filters": ("Filters", "Edit choices and ranges in a sheet opened from any host control.", "Components"),
    "section-card": ("Section cards", "Present actions, switches, sliders and information through typed entries.", "Components"),
    "settings": ("Settings", "Declare one complete settings catalog with persistent values and global search.", "Components"),
    "search-page": ("Search pages", "Search typed application content with shared chrome and page-scoped history.", "Components"),
    "floating-search": ("Floating search", "Use controlled search input with supported submission modes and device speech input.", "Components"),
    "action-flyout": ("Action flyouts", "Declare anchored menus and submenus using Kit's typed action DSL.", "Components"),
    "context-menu": ("Context menus", "Open item actions with touch, mouse, keyboard and accessibility input.", "Components"),
    "floating-tooltip": ("Tooltips", "Present text and optional actions inside Material's tooltip positioning and state.", "Components"),
    "lock-page": ("Lock pages", "Present unlock, progress and retry states while your application owns authentication.", "Components"),
    "support-prompt": ("Support prompts", "Add an optional support card to page content with host-owned eligibility and callbacks.", "Components"),
}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, required=True)
parser.add_argument("--check", action="store_true", help="Validate guide sources and links without writing files")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]

# Keep examples out of both the heading index and link rewriting.
BLOCK = re.compile(
    r"^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}(?P=fence)[`~]*[ \t]*$|\Z)"
    r"|<!--.*?-->", re.MULTILINE | re.DOTALL,
)
LINK = re.compile(
    BLOCK.pattern
    + r"|(?P<ticks>`+).*?(?P=ticks)"
    r"|(?P<prefix>\]\(\s*|^ {0,3}\[[^\]\n]+\]:[ \t]*)"
    r"(?P<href><[^>\n]+>|(?:[^\s()]|\([^()\s]*\))+)", re.MULTILINE | re.DOTALL,
)
HEADING = re.compile(
    r"^(?:#{1,6}[ \t]+(.+)|([^ \t\n].*)\n(?:=+|-+)[ \t]*$)", re.MULTILINE,
)


def heading_ids(body):
    """Mirror the site's Kramdown GFM IDs for guide headings."""
    counts = Counter()
    ids = set()
    for match in HEADING.finditer(BLOCK.sub("", body)):
        text = (match[1] or match[2]).strip()
        explicit = re.search(r"\s+\{#([^\s}]+)\}$", text)
        if explicit:
            ids.add(explicit[1])
            continue
        text = re.sub(r"\s+#+$", "", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)|<[^>]+>", r"\1", text)
        # GFM replaces each space separately and numbers repeated IDs from 1.
        slug = re.sub(r"[^\w \t-]", "", html.unescape(text).lower())
        slug = re.sub(r"[ \t]", "-", slug)
        ids.add(f"{slug}-{counts[slug]}" if counts[slug] else slug)
        counts[slug] += 1
    return ids


def convert_links(source, body, headings):
    def convert(match):
        if not match["href"]:
            return match[0]
        href = match["href"].removeprefix("<").removesuffix(">")
        url = urlsplit(href)
        if url.scheme or url.netloc or url.path.startswith(("/", "{")):
            return match[0]
        path = unquote(url.path)
        if path and not path.lower().endswith(".md"):
            return match[0]
        target = posixpath.normpath(path) if path else source
        if target not in headings:
            parser.error(f"{source}: Unpublished documentation link: {href}")
        if url.fragment and unquote(url.fragment) not in headings[target]:
            parser.error(f"{source}: Missing heading: {href}")
        if not path:
            return match[0]
        link = "{{ site.baseurl }}{% link guides/" + target + " %}" + href[len(url.path):]
        return match["prefix"] + (f"<{link}>" if match["href"].startswith("<") else link)

    return LINK.sub(convert, body)


# Index the incoming bodies first, including forward references. The layout
# renders the removed title without an ID. Only editorial guides use site files.
bodies = {}
for name in GUIDES:
    filename = f"{name}.md"
    content = (args.source / "docs" / filename).read_text(encoding="utf-8")
    bodies[filename] = re.sub(r"\A# [^\n]+(?:\n+|$)", "", content)
headings = {filename: heading_ids(body) for filename, body in bodies.items()}
for filename in ("localization.md", "component-contract.md"):
    content = (root / "guides" / filename).read_text(encoding="utf-8")
    headings[filename] = heading_ids(re.sub(r"\A---\n.*?\n---\n", "", content, flags=re.DOTALL))

pages = {}
for name, (title, description, section) in GUIDES.items():
    filename = f"{name}.md"
    content = convert_links(filename, bodies[filename], headings)
    header = f"---\ntitle: {title}\ndescription: {description}\npermalink: /guides/{name}/\nsection: {section}\n---\n"
    pages[root / "guides" / f"{name}.md"] = header + content

notices = (args.source / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
notices = notices.replace(
    "(compose/src/main/resources/META-INF/LICENSE-MATERIAL-SYMBOLS)",
    "(https://www.apache.org/licenses/LICENSE-2.0)",
)
pages[root / "THIRD_PARTY_NOTICES.md"] = notices
license_text = (root / "LICENSE").read_text(encoding="utf-8")
license_header = """---
title: License and notices
description: MIT licensing for Android Kit and applicable third-party notices.
permalink: /license/
section: Distribution
---
Android Kit binaries, these documents and usage examples are distributed under
the MIT license. The implementation repository is maintained privately; MIT does
not require source publication.

Retain the copyright and permission notice when redistributing Kit. The notices
below also apply to the identified third-party material and do not change the
license of an application's own code.

## Android Kit

```text
"""
notices = notices.replace("# Third-party notices", "## Third-party notices", 1).replace("## Lucide", "### Lucide", 1)
pages[root / "license.md"] = license_header + license_text.rstrip() + "\n```\n\n" + notices
if args.check:
    print(f"Validated {len(GUIDES)} usage guides and third-party notices.")
else:
    for path, content in pages.items():
        path.write_text(content, encoding="utf-8", newline="\n")
    print(f"Imported {len(GUIDES)} usage guides and third-party notices.")
