# -*- coding: utf-8 -*-
"""Generate portable API reference documents from README.md.

This parses the project's README.md (the single source of truth for the
~1,900 public APIs) and writes three self-contained Markdown files into the
`api-reference/` folder:

    all-apis.md   Everything, all columns (Description, Auth, HTTPS, CORS)
    simple.md     Trimmed: API | What it's for | Auth
    no-auth.md    Only APIs that need no key/OAuth (Auth == "No")

Each file is meant to be copied as-is into any other project so you (or an AI
assistant reading it as context) can quickly see what APIs exist for what
purpose and wire up access.

Usage:
    python3 scripts/generate_api_reference.py

No third-party dependencies -- standard library only.
"""

import re
from datetime import date
from pathlib import Path
from typing import Dict, List, NamedTuple

# Parsing constants mirror scripts/validate/format.py so behaviour stays in
# sync with the repo's own validation rules.
ANCHOR = '###'
LINK_RE = re.compile(r'\[(.+)\]\((http.*)\)')
NUM_SEGMENTS = 5

REPO_ROOT = Path(__file__).resolve().parent.parent
README = REPO_ROOT / 'README.md'
OUTPUT_DIR = REPO_ROOT / 'api-reference'


class Entry(NamedTuple):
    name: str
    url: str
    description: str
    auth: str
    https: str
    cors: str


def slugify(category: str) -> str:
    """Match GitHub's anchor generation for a heading."""
    slug = category.strip().lower()
    slug = slug.replace(' ', '-')
    slug = re.sub(r'[^a-z0-9\-]', '', slug)
    return slug


def clean_auth(auth: str) -> str:
    """Strip the markdown backticks the README wraps auth values in."""
    return auth.replace('`', '').strip()


def parse_readme(lines: List[str]) -> Dict[str, List[Entry]]:
    """Return an ordered mapping of category -> list of Entry.

    Rows before the first `###` category header (e.g. the promotional
    "## APILayer APIs" table, which has different columns) are ignored.
    """
    categories: Dict[str, List[Entry]] = {}
    current = None

    for line in lines:
        if line.startswith(ANCHOR):
            current = line[len(ANCHOR):].strip()
            categories.setdefault(current, [])
            continue

        if current is None:
            continue
        if not line.startswith('|') or line.startswith('|---'):
            continue

        # Drop the leading/trailing empty cells produced by surrounding pipes,
        # then keep the first 5 logical columns (extra trailing artifacts such
        # as "... | No | |" are discarded).
        cells = [c.strip() for c in line.split('|')[1:]]
        if cells and cells[-1] == '':
            cells = cells[:-1]
        if len(cells) < NUM_SEGMENTS:
            continue
        cells = cells[:NUM_SEGMENTS]

        title_match = LINK_RE.match(cells[0])
        if not title_match:
            continue

        categories[current].append(Entry(
            name=title_match.group(1).strip(),
            url=title_match.group(2).strip(),
            description=cells[1],
            auth=clean_auth(cells[2]),
            https=cells[3],
            cors=cells[4],
        ))

    return categories


def render_index(categories: Dict[str, List[Entry]]) -> List[str]:
    out = ['## Index', '']
    for category, entries in categories.items():
        if not entries:
            continue
        out.append(f'* [{category}](#{slugify(category)}) ({len(entries)})')
    out.append('')
    return out


def render_header(title: str, intro: str) -> List[str]:
    return [
        f'# {title}',
        '',
        intro,
        '',
        f'> Auto-generated from [`README.md`](../README.md) on {date.today().isoformat()} '
        'by `scripts/generate_api_reference.py`. Do not edit by hand.',
        '',
    ]


def render_table(header_cells: List[str], rows: List[List[str]]) -> List[str]:
    out = ['| ' + ' | '.join(header_cells) + ' |']
    out.append('|' + '|'.join(['---'] * len(header_cells)) + '|')
    for row in rows:
        out.append('| ' + ' | '.join(row) + ' |')
    return out


def render_document(title, intro, categories, header_cells, row_builder):
    """Shared document assembler used by all three variants.

    row_builder(entry) -> list[str] cells, or None to skip the entry.
    """
    # Build per-category rows first so empty categories can be dropped.
    sections: Dict[str, List[List[str]]] = {}
    for category, entries in categories.items():
        rows = []
        for entry in entries:
            cells = row_builder(entry)
            if cells is not None:
                rows.append(cells)
        if rows:
            sections[category] = rows

    visible = {cat: categories[cat] for cat in categories if cat in sections}
    # Replace counts in the index with the visible (post-filter) counts.
    index_source = {cat: sections[cat] for cat in sections}

    lines = render_header(title, intro)
    total = sum(len(rows) for rows in sections.values())
    lines.append(f'**{total} APIs across {len(sections)} categories.**')
    lines.append('')
    lines.extend(render_index(index_source))

    for category, rows in sections.items():
        lines.append(f'### {category}')
        lines.append('')
        lines.extend(render_table(header_cells, rows))
        lines.append('')
        lines.append('**[⬆ Back to Index](#index)**')
        lines.append('')

    return '\n'.join(lines).rstrip() + '\n', total


def linked(entry: Entry) -> str:
    return f'[{entry.name}]({entry.url})'


def build_all(categories):
    return render_document(
        'Public APIs — Full Reference',
        'Every API in the catalog with full details. Copy this file into a '
        'project when you want the complete list to choose from.',
        categories,
        ['API', 'Description', 'Auth', 'HTTPS', 'CORS'],
        lambda e: [linked(e), e.description, e.auth or 'No', e.https, e.cors],
    )


def build_simple(categories):
    return render_document(
        'Public APIs — Quick Reference',
        'A trimmed list for fast scanning: what each API is for and whether it '
        'needs authentication. Click an API name for its docs.',
        categories,
        ['API', 'What it\'s for', 'Auth'],
        lambda e: [linked(e), e.description, e.auth or 'No'],
    )


def build_no_auth(categories):
    return render_document(
        'Public APIs — No Auth Required',
        'APIs you can call immediately with no API key or OAuth. Perfect when '
        'you want zero-setup data access.',
        categories,
        ['API', 'What it\'s for', 'HTTPS', 'CORS'],
        lambda e: ([linked(e), e.description, e.https, e.cors]
                   if e.auth == 'No' else None),
    )


def main() -> None:
    lines = [line.rstrip('\n') for line in README.read_text(encoding='utf-8').splitlines()]
    categories = parse_readme(lines)

    OUTPUT_DIR.mkdir(exist_ok=True)

    builders = {
        'all-apis.md': build_all,
        'simple.md': build_simple,
        'no-auth.md': build_no_auth,
    }

    total_parsed = sum(len(v) for v in categories.values())
    print(f'Parsed {total_parsed} APIs across '
          f'{sum(1 for v in categories.values() if v)} categories.')

    for filename, builder in builders.items():
        content, count = builder(categories)
        (OUTPUT_DIR / filename).write_text(content, encoding='utf-8')
        print(f'  wrote api-reference/{filename:<12} ({count} APIs)')


if __name__ == '__main__':
    main()
