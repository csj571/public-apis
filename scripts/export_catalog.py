#!/usr/bin/env python3
"""Export the README.md API catalog into structured JSON and CSV.

Parses the categorized 5-column tables (API, Description, Auth, HTTPS, CORS)
under each ``### Category`` heading and writes ``apis.json`` and ``apis.csv``
to the repository root. The promotional 3-column table at the top of the
README (the "APILayer APIs" section) is skipped because it predates the first
``###`` category heading.
"""

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"

# Markdown link: [text](url) -- capture text and url.
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
CATEGORY_RE = re.compile(r"^###\s+(.+?)\s*$")
ROW_RE = re.compile(r"^\|(.+)\|\s*$")


def clean(cell: str) -> str:
    return cell.strip().strip("`").strip()


def parse(text: str):
    entries = []
    category = None
    for line in text.splitlines():
        cat = CATEGORY_RE.match(line)
        if cat:
            category = cat.group(1).strip()
            continue

        # Only parse rows once we're inside a category section.
        if category is None:
            continue

        m = ROW_RE.match(line)
        if not m:
            continue

        cells = [c.strip() for c in m.group(1).split("|")]
        # Some rows carry a trailing empty cell ("... | |"); drop trailing blanks.
        while len(cells) > 5 and cells[-1] == "":
            cells.pop()
        if len(cells) != 5:
            continue  # skip malformed / non-catalog rows

        name_cell = cells[0]
        link = LINK_RE.search(name_cell)
        if not link:
            continue  # header / separator / non-entry row

        # Skip the separator row (|:---|:---|...) and header row defensively.
        if name_cell.lower() in ("api", ":---", "---"):
            continue

        name = clean(link.group(1))
        url = clean(link.group(2))
        entries.append(
            {
                "name": name,
                "link": url,
                "description": clean(cells[1]),
                "auth": clean(cells[2]) or "No",
                "https": clean(cells[3]),
                "cors": clean(cells[4]),
                "category": category,
            }
        )
    return entries


def main():
    entries = parse(README.read_text(encoding="utf-8"))

    (ROOT / "apis.json").write_text(
        json.dumps(
            {"count": len(entries), "entries": entries},
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    fields = ["name", "link", "description", "auth", "https", "cors", "category"]
    with (ROOT / "apis.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(entries)

    print(f"Exported {len(entries)} APIs to apis.json and apis.csv")
    cats = sorted({e["category"] for e in entries})
    print(f"Categories: {len(cats)}")


if __name__ == "__main__":
    main()
