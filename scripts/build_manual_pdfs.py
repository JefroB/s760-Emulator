#!/usr/bin/env python3
"""Build publication-quality PDF versions of the Roland S-760 project manuals.

Renders each manual under ``docs/manuals/<slug>/`` into a standalone,
print-ready US Letter PDF under ``docs/manuals/pdf/`` using Markdown-It,
BeautifulSoup, inline SVG for Mermaid flowcharts, and Playwright Chromium.

Usage:
    python scripts/build_manual_pdfs.py
    python scripts/build_manual_pdfs.py --manual os-next s760fx
    python scripts/build_manual_pdfs.py --format A4 --out docs/manuals/pdf
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from bs4 import BeautifulSoup, Tag
from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[1]
MANUALS_DIR = REPO_ROOT / "docs" / "manuals"
DEFAULT_OUT_DIR = MANUALS_DIR / "pdf"


@dataclass(frozen=True)
class ManualSpec:
    slug: str
    pdf_filename: str
    category: str
    accent: str
    accent_dark: str


MANUAL_SPECS: tuple[ManualSpec, ...] = (
    ManualSpec(
        slug="os-next",
        pdf_filename="Roland-S760-OS-Next-Manual.pdf",
        category="OPERATING SYSTEM OWNER'S MANUAL",
        accent="#D97706",
        accent_dark="#92400E",
    ),
    ManualSpec(
        slug="s760fx",
        pdf_filename="Roland-S760FX-Manual.pdf",
        category="AUDIO PROCESSOR OWNER'S MANUAL",
        accent="#0284C7",
        accent_dark="#075985",
    ),
    ManualSpec(
        slug="mame-emulator",
        pdf_filename="Roland-S760-MAME-Emulator-Manual.pdf",
        category="EMULATOR & STANDALONE GUIDE",
        accent="#059669",
        accent_dark="#065F46",
    ),
    ManualSpec(
        slug="vst3-plugin",
        pdf_filename="Roland-S760-VST3-Plugin-Manual.pdf",
        category="DAW PLUGIN REFERENCE",
        accent="#7C3AED",
        accent_dark="#5B21B6",
    ),
    ManualSpec(
        slug="compiler",
        pdf_filename="Roland-S760-MCS96-Compiler-SDK-Manual.pdf",
        category="TOOLCHAIN & SDK REFERENCE",
        accent="#DC2626",
        accent_dark="#991B1B",
    ),
)


def slugify(text: str) -> str:
    """Create a GitHub-style anchor slug from heading text."""
    s = text.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")


def strip_chapter_nav(md_text: str) -> str:
    """Remove top-of-chapter Markdown breadcrumb nav bar and its separator."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        # Match breadcrumb line right after H1, e.g. "[Back to ...](README.md) | [Next: ...]"
        if (
            i <= 4
            and re.match(r"^\s*\[(?:Back to|Previous:|Index)", line)
            and "|" in line
        ):
            i += 1
            # Skip following blank lines and a single horizontal rule
            while i < len(lines) and lines[i].strip() == "":
                i += 1
            if i < len(lines) and lines[i].strip() == "---":
                i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def strip_readme_header_and_toc(md_text: str) -> tuple[str, str, list[str], str]:
    """Extract title, subtitle, ordered chapter filenames, and body from README.md."""
    lines = md_text.splitlines()
    title = ""
    subtitle = ""
    chapters: list[str] = []
    body_lines: list[str] = []

    in_toc = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if not title and line.startswith("# "):
            title = line[2:].strip()
            i += 1
            continue
        if not subtitle and line.startswith("**") and ":**" in line:
            subtitle = line.strip()
            i += 1
            continue
        if re.match(r"^##\s+Table of Contents\s*$", line, re.IGNORECASE):
            in_toc = True
            i += 1
            continue
        if in_toc:
            if line.strip() == "---" or line.startswith("## "):
                in_toc = False
                if line.startswith("## "):
                    body_lines.append(line)
                i += 1
                continue
            m = re.search(r"\]\(([^)]+\.md)\)", line)
            if m:
                chapters.append(m.group(1))
            i += 1
            continue
        # Skip leading horizontal rules before first section
        if not body_lines and line.strip() in ("", "---"):
            i += 1
            continue
        body_lines.append(line)
        i += 1

    return title, subtitle, chapters, "\n".join(body_lines)


def render_mermaid_svg(code: str, accent: str, accent_dark: str) -> str:
    """Render simple Mermaid flowchart LR / TD blocks into crisp inline SVG."""
    lines = [ln.strip() for ln in code.strip().splitlines() if ln.strip()]
    if not lines:
        return ""
    header = lines[0].lower()
    direction = "LR" if "lr" in header else "TD"

    nodes: dict[str, str] = {}
    node_order: list[str] = []
    edges: list[tuple[str, str]] = []

    node_def_re = re.compile(r'([A-Za-z0-9_]+)\s*\["([^"]+)"\]')

    for ln in lines[1:]:
        # Extract any inline node definitions
        for nid, label in node_def_re.findall(ln):
            if nid not in nodes:
                node_order.append(nid)
            nodes[nid] = label
        # Extract edges (supports chained A --> B --> C)
        if "-->" in ln:
            parts = [p.strip() for p in ln.split("-->")]
            ids = []
            for p in parts:
                m = re.match(r"([A-Za-z0-9_]+)", p)
                if m:
                    nid = m.group(1)
                    if nid not in nodes:
                        nodes[nid] = nid
                        node_order.append(nid)
                    ids.append(nid)
            for a, b in zip(ids, ids[1:]):
                edges.append((a, b))

    if not node_order:
        return f"<pre><code>{html.escape(code)}</code></pre>"

    if direction == "LR":
        # Two-row wrapped layout if > 4 nodes so it fits cleanly on US Letter
        cols = 3 if len(node_order) > 4 else len(node_order)
        box_w, box_h = 195, 52
        gap_x, gap_y = 34, 38
        pad = 16
        rows = (len(node_order) + cols - 1) // cols
        width = pad * 2 + cols * box_w + (cols - 1) * gap_x
        height = pad * 2 + rows * box_h + (rows - 1) * gap_y

        coords: dict[str, tuple[float, float]] = {}
        for idx, nid in enumerate(node_order):
            r = idx // cols
            c = idx % cols
            x = pad + c * (box_w + gap_x)
            y = pad + r * (box_h + gap_y)
            coords[nid] = (x, y)

        svg_parts = [
            f'<svg class="mermaid-svg" viewBox="0 0 {width} {height}" '
            f'xmlns="http://www.w3.org/2000/svg" role="img">',
            "<defs>",
            f'<marker id="arrow-lr" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{accent_dark}"/></marker>',
            "</defs>",
        ]

        # Draw edges
        for a, b in edges:
            ax, ay = coords[a]
            bx, by = coords[b]
            if ay == by:
                x1, y1 = ax + box_w, ay + box_h / 2
                x2, y2 = bx - 2, by + box_h / 2
                svg_parts.append(
                    f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                    f'stroke="{accent_dark}" stroke-width="1.8" marker-end="url(#arrow-lr)"/>'
                )
            else:
                # Wrap connector from end of row to start of next row
                x1, y1 = ax + box_w / 2, ay + box_h
                mid_y = ay + box_h + gap_y / 2
                x2, y2 = bx + box_w / 2, by - 2
                d = f"M {x1} {y1} L {x1} {mid_y} L {x2} {mid_y} L {x2} {y2}"
                svg_parts.append(
                    f'<path d="{d}" fill="none" stroke="{accent_dark}" '
                    f'stroke-width="1.8" marker-end="url(#arrow-lr)"/>'
                )

        # Draw nodes
        for nid in node_order:
            x, y = coords[nid]
            label = nodes[nid]
            svg_parts.append(
                f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="7" '
                f'fill="#FFFDF9" stroke="{accent}" stroke-width="1.6"/>'
            )
            # Wrap text into max 2 lines
            words = label.split()
            line1, line2 = label, ""
            if len(label) > 24 and len(words) > 1:
                mid = len(words) // 2
                line1 = " ".join(words[:mid])
                line2 = " ".join(words[mid:])
            cx = x + box_w / 2
            if line2:
                svg_parts.append(
                    f'<text x="{cx}" y="{y + 22}" text-anchor="middle" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="11.5" '
                    f'font-weight="600" fill="#1F2937">{html.escape(line1)}</text>'
                )
                svg_parts.append(
                    f'<text x="{cx}" y="{y + 38}" text-anchor="middle" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="11.5" '
                    f'font-weight="600" fill="#1F2937">{html.escape(line2)}</text>'
                )
            else:
                svg_parts.append(
                    f'<text x="{cx}" y="{y + 30}" text-anchor="middle" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="11.5" '
                    f'font-weight="600" fill="#1F2937">{html.escape(line1)}</text>'
                )

        svg_parts.append("</svg>")
        return "\n".join(svg_parts)

    # TD (top-down) layout — ideal for memory maps
    box_w, box_h = 460, 34
    gap_y = 14
    pad = 16
    width = pad * 2 + box_w
    height = pad * 2 + len(node_order) * box_h + (len(node_order) - 1) * gap_y

    coords = {}
    for idx, nid in enumerate(node_order):
        coords[nid] = (pad, pad + idx * (box_h + gap_y))

    svg_parts = [
        f'<svg class="mermaid-svg mermaid-td" viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg" role="img">',
        "<defs>",
        f'<marker id="arrow-td" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{accent_dark}"/></marker>',
        "</defs>",
    ]

    for a, b in edges:
        ax, ay = coords[a]
        bx, by = coords[b]
        cx = ax + box_w / 2
        svg_parts.append(
            f'<line x1="{cx}" y1="{ay + box_h}" x2="{cx}" y2="{by - 2}" '
            f'stroke="{accent_dark}" stroke-width="1.5" marker-end="url(#arrow-td)"/>'
        )

    for idx, nid in enumerate(node_order):
        x, y = coords[nid]
        label = nodes[nid]
        fill = "#FEF2F2" if idx % 2 == 0 else "#FFFFFF"
        svg_parts.append(
            f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="6" '
            f'fill="{fill}" stroke="{accent}" stroke-width="1.4"/>'
        )
        svg_parts.append(
            f'<text x="{x + box_w / 2}" y="{y + 21}" text-anchor="middle" '
            f'font-family="Consolas, Segoe UI, monospace" font-size="11.5" '
            f'font-weight="600" fill="#1F2937">{html.escape(label)}</text>'
        )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


def image_to_data_uri(img_path: Path) -> str:
    """Encode a local PNG/JPG image as a base64 data URI."""
    suffix = img_path.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }.get(suffix, "application/octet-stream")
    data = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def process_section_html(
    raw_html: str,
    source_dir: Path,
    section_id: str,
    file_id_map: dict[str, str],
    spec: ManualSpec,
) -> tuple[str, list[tuple[int, str, str]]]:
    """Post-process rendered HTML: embed images, rewrite links, render mermaid, collect headings."""
    soup = BeautifulSoup(raw_html, "html.parser")
    headings: list[tuple[int, str, str]] = []
    used_ids: set[str] = set()

    # 1. Assign unique IDs to headings and collect TOC entries
    for h in soup.find_all(["h1", "h2", "h3"]):
        level = int(h.name[1])
        text = h.get_text(" ", strip=True)
        base_slug = slugify(text)
        if level == 1:
            hid = section_id
        else:
            hid = f"{section_id}-{base_slug}"
        if hid in used_ids:
            n = 2
            while f"{hid}-{n}" in used_ids:
                n += 1
            hid = f"{hid}-{n}"
        used_ids.add(hid)
        h["id"] = hid
        # Also keep a data-raw-slug for in-file #anchor resolution
        h["data-raw-slug"] = base_slug
        if level in (1, 2):
            headings.append((level, text, hid))

    raw_slug_to_id = {
        h.get("data-raw-slug"): h.get("id")
        for h in soup.find_all(["h1", "h2", "h3"])
        if h.get("data-raw-slug") and h.get("id")
    }

    # 2. Convert Mermaid code blocks to inline SVG
    for pre in soup.find_all("pre"):
        code = pre.find("code")
        if code and "language-mermaid" in (code.get("class") or []):
            svg_html = render_mermaid_svg(
                code.get_text(), spec.accent, spec.accent_dark
            )
            wrapper = BeautifulSoup(
                f'<div class="diagram-block">{svg_html}</div>', "html.parser"
            )
            pre.replace_with(wrapper)

    # 3. Embed local images as base64 data URIs
    for img in soup.find_all("img"):
        src = img.get("src", "")
        if not src or src.startswith(("http://", "https://", "data:")):
            continue
        img_path = (source_dir / src).resolve()
        if img_path.is_file():
            img["src"] = image_to_data_uri(img_path)
            img["class"] = (img.get("class") or []) + ["manual-img"]
        else:
            print(f"WARNING: Missing image {img_path}", file=sys.stderr)

    # 4. Classify screenshot tables vs. data tables
    for table in soup.find_all("table"):
        imgs = table.find_all("img")
        if imgs:
            table["class"] = (table.get("class") or []) + ["screenshot-grid"]
            # Count columns from first row
            first_row = table.find("tr")
            if first_row:
                col_count = len(first_row.find_all(["th", "td"]))
                table["class"].append(f"cols-{col_count}")
        else:
            table["class"] = (table.get("class") or []) + ["data-table"]
            # Wrap wide tables in a div for clean break handling
            first_row = table.find("tr")
            if first_row:
                col_count = len(first_row.find_all(["th", "td"]))
                if col_count >= 4:
                    table["class"].append("compact-table")

    # 5. Wrap standalone images (not inside tables) as figures with captions
    for p in list(soup.find_all("p")):
        children = [
            c
            for c in p.contents
            if not (isinstance(c, str) and not c.strip())
        ]
        if len(children) == 1 and isinstance(children[0], Tag) and children[0].name == "img":
            img = children[0]
            alt = (img.get("alt") or "").strip()
            fig = soup.new_tag("figure", **{"class": "standalone-figure"})
            img.extract()
            fig.append(img)
            if alt:
                cap = soup.new_tag("figcaption")
                cap.string = alt
                fig.append(cap)
            p.replace_with(fig)

    # 6. Rewrite internal Markdown links to PDF anchors
    for a in soup.find_all("a"):
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("http://", "https://", "mailto:")):
            continue
        if href.startswith("#"):
            target_slug = href[1:]
            if target_slug in raw_slug_to_id:
                a["href"] = f"#{raw_slug_to_id[target_slug]}"
            continue
        target_file = href.split("#")[0]
        if target_file in file_id_map:
            a["href"] = f"#{file_id_map[target_file]}"
        else:
            # Non-bundled relative link (e.g. repo file) -> render as plain styled text
            a["class"] = (a.get("class") or []) + ["external-ref"]
            del a["href"]

    return str(soup), headings


def build_manual_html(
    spec: ManualSpec, build_date: str, page_format: str = "Letter"
) -> tuple[str, str]:
    """Assemble a complete styled HTML document for a single manual."""
    manual_dir = MANUALS_DIR / spec.slug
    readme_path = manual_dir / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8")

    title, subtitle_md, chapter_files, intro_md = strip_readme_header_and_toc(
        readme_text
    )
    md = MarkdownIt("commonmark", {"html": True, "linkify": False}).enable(
        ["table", "strikethrough"]
    )

    subtitle_html = md.renderInline(subtitle_md) if subtitle_md else ""

    # Map filenames -> section anchor IDs
    file_id_map: dict[str, str] = {"README.md": "sec-overview"}
    for fname in chapter_files:
        file_id_map[fname] = f"sec-{Path(fname).stem}"

    all_toc_entries: list[tuple[int, str, str]] = []
    sections_html: list[str] = []

    # Introductory section (from README.md)
    intro_raw = md.render(intro_md)
    intro_html, intro_headings = process_section_html(
        intro_raw, manual_dir, "sec-overview", file_id_map, spec
    )
    all_toc_entries.append((1, "Overview & Introduction", "sec-overview"))
    for lvl, txt, hid in intro_headings:
        if lvl == 2:
            all_toc_entries.append((2, txt, hid))
    sections_html.append(
        f'<section id="sec-overview" class="manual-section overview-section">\n'
        f'<div class="section-kicker">INTRODUCTION</div>\n'
        f"{intro_html}\n"
        f"</section>"
    )

    # Chapters
    chapter_titles_for_cover: list[str] = []
    for idx, fname in enumerate(chapter_files, start=1):
        ch_path = manual_dir / fname
        ch_text = strip_chapter_nav(ch_path.read_text(encoding="utf-8"))
        sec_id = file_id_map[fname]
        ch_raw = md.render(ch_text)
        ch_html, ch_headings = process_section_html(
            ch_raw, manual_dir, sec_id, file_id_map, spec
        )
        for lvl, txt, hid in ch_headings:
            all_toc_entries.append((lvl, txt, hid))
            if lvl == 1:
                chapter_titles_for_cover.append(txt)
        sections_html.append(
            f'<section class="manual-section chapter-section">\n'
            f'<div class="section-kicker">CHAPTER {idx}</div>\n'
            f"{ch_html}\n"
            f"</section>"
        )

    # Build Table of Contents HTML
    toc_items: list[str] = []
    for lvl, txt, hid in all_toc_entries:
        cls = "toc-l1" if lvl == 1 else "toc-l2"
        toc_items.append(
            f'<li class="{cls}"><a href="#{hid}">{html.escape(txt)}</a></li>'
        )
    toc_html = "\n".join(toc_items)

    # Build cover chapter preview list
    cover_chapters_html = "\n".join(
        f"<li>{html.escape(ct)}</li>" for ct in chapter_titles_for_cover
    )

    css = f"""
    @page {{
        size: {page_format.lower()};
        margin: 0.72in 0.68in 0.75in 0.68in;
        @top-left {{
            content: "{title.replace('"', '\\"')}";
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 8pt;
            color: #6B7280;
            border-bottom: 0.5pt solid #E5E7EB;
            padding-bottom: 4pt;
            margin-bottom: 8pt;
        }}
        @top-right {{
            content: "ROLAND S-760 PROJECT";
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 7.5pt;
            font-weight: 600;
            letter-spacing: 0.08em;
            color: {spec.accent_dark};
            border-bottom: 0.5pt solid #E5E7EB;
            padding-bottom: 4pt;
            margin-bottom: 8pt;
        }}
        @bottom-left {{
            content: "Generated {build_date}";
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 8pt;
            color: #9CA3AF;
        }}
        @bottom-right {{
            content: "Page " counter(page) " of " counter(pages);
            font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
            font-size: 8pt;
            font-weight: 600;
            color: #4B5563;
        }}
    }}

    @page :first {{
        margin: 0;
        @top-left {{ content: none; border: none; }}
        @top-right {{ content: none; border: none; }}
        @bottom-left {{ content: none; }}
        @bottom-right {{ content: none; }}
    }}

    * {{
        box-sizing: border-box;
    }}

    body {{
        margin: 0;
        padding: 0;
        font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
        font-size: 9.6pt;
        line-height: 1.5;
        color: #1F2937;
        background: #FFFFFF;
    }}

    /* ---------- Cover Page ---------- */
    .cover-page {{
        width: 100%;
        height: 11in;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        padding: 0.75in 0.8in 0.7in 0.8in;
        background: linear-gradient(180deg, #FFFFFF 0%, #F9FAFB 100%);
        position: relative;
        break-after: page;
        overflow: hidden;
    }}

    .cover-top-stripe {{
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 14px;
        background: linear-gradient(90deg, #111827 0%, #111827 65%, {spec.accent} 65%, {spec.accent} 100%);
    }}

    .cover-brand {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-top: 12px;
        border-bottom: 1.5px solid #E5E7EB;
        padding-bottom: 16px;
    }}

    .brand-mark {{
        font-size: 13pt;
        font-weight: 800;
        letter-spacing: 0.14em;
        color: #111827;
    }}

    .brand-mark span {{
        color: {spec.accent};
    }}

    .brand-tag {{
        font-size: 8.5pt;
        font-weight: 700;
        letter-spacing: 0.12em;
        color: {spec.accent_dark};
        background: #F3F4F6;
        padding: 5px 11px;
        border-radius: 4px;
        border-left: 3px solid {spec.accent};
    }}

    .cover-hero {{
        margin-top: 0.7in;
        margin-bottom: auto;
    }}

    .cover-category {{
        font-size: 9.5pt;
        font-weight: 700;
        letter-spacing: 0.16em;
        color: {spec.accent};
        margin-bottom: 12px;
    }}

    .cover-title {{
        font-size: 31pt;
        font-weight: 800;
        line-height: 1.12;
        color: #111827;
        margin: 0 0 18px 0;
        letter-spacing: -0.02em;
    }}

    .cover-accent-bar {{
        width: 84px;
        height: 5px;
        background: {spec.accent};
        border-radius: 3px;
        margin-bottom: 20px;
    }}

    .cover-subtitle {{
        font-size: 11pt;
        line-height: 1.55;
        color: #4B5563;
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-left: 4px solid {spec.accent};
        padding: 12px 16px;
        border-radius: 6px;
        margin-bottom: 34px;
    }}

    .cover-subtitle code {{
        background: #F3F4F6;
        padding: 1px 5px;
        border-radius: 3px;
        font-size: 9.8pt;
        color: #111827;
    }}

    .cover-chapters-box {{
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 8px;
        padding: 18px 22px;
    }}

    .cover-chapters-label {{
        font-size: 8.5pt;
        font-weight: 700;
        letter-spacing: 0.12em;
        color: #6B7280;
        text-transform: uppercase;
        margin-bottom: 10px;
    }}

    .cover-chapters-list {{
        margin: 0;
        padding-left: 18px;
        color: #374151;
        font-size: 10pt;
        line-height: 1.75;
    }}

    .cover-footer {{
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        border-top: 1px solid #E5E7EB;
        padding-top: 14px;
        font-size: 8.5pt;
        color: #6B7280;
    }}

    /* ---------- Table of Contents Page ---------- */
    .toc-page {{
        break-after: page;
    }}

    .toc-title {{
        font-size: 18pt;
        font-weight: 800;
        color: #111827;
        margin: 0 0 6px 0;
        padding-bottom: 10px;
        border-bottom: 2.5px solid {spec.accent};
    }}

    .toc-list {{
        list-style: none;
        padding: 0;
        margin: 16px 0 0 0;
    }}

    .toc-list li {{
        margin: 0;
    }}

    .toc-list li.toc-l1 {{
        margin-top: 11px;
        padding-top: 7px;
        border-top: 1px solid #F3F4F6;
        font-size: 10.5pt;
        font-weight: 700;
    }}

    .toc-list li.toc-l1:first-child {{
        border-top: none;
        margin-top: 0;
    }}

    .toc-list li.toc-l2 {{
        padding-left: 18px;
        font-size: 9.3pt;
        line-height: 1.55;
        color: #4B5563;
    }}

    .toc-list a {{
        text-decoration: none;
        color: inherit;
    }}

    .toc-list li.toc-l1 a {{
        color: #111827;
    }}

    /* ---------- Manual Body Sections ---------- */
    .chapter-section {{
        break-before: page;
    }}

    .section-kicker {{
        font-size: 8pt;
        font-weight: 700;
        letter-spacing: 0.14em;
        color: {spec.accent};
        text-transform: uppercase;
        margin-bottom: 4px;
    }}

    h1 {{
        font-size: 19pt;
        font-weight: 800;
        color: #111827;
        margin: 0 0 14px 0;
        padding-bottom: 8px;
        border-bottom: 2.5px solid {spec.accent};
        line-height: 1.2;
        break-after: avoid;
    }}

    h2 {{
        font-size: 13pt;
        font-weight: 700;
        color: #111827;
        margin: 20px 0 8px 0;
        padding-bottom: 4px;
        border-bottom: 1px solid #E5E7EB;
        break-after: avoid;
    }}

    h3 {{
        font-size: 10.6pt;
        font-weight: 700;
        color: {spec.accent_dark};
        margin: 14px 0 6px 0;
        break-after: avoid;
    }}

    h4 {{
        font-size: 9.8pt;
        font-weight: 700;
        color: #374151;
        margin: 12px 0 4px 0;
        break-after: avoid;
    }}

    p {{
        margin: 0 0 8px 0;
    }}

    ul, ol {{
        margin: 4px 0 10px 0;
        padding-left: 20px;
    }}

    li {{
        margin-bottom: 3px;
    }}

    hr {{
        border: none;
        border-top: 1px solid #E5E7EB;
        margin: 16px 0;
    }}

    a {{
        color: {spec.accent_dark};
        text-decoration: none;
    }}

    .external-ref {{
        color: #374151;
        font-weight: 500;
    }}

    /* ---------- Inline Code & Code Blocks ---------- */
    code {{
        font-family: "Cascadia Mono", Consolas, "Courier New", monospace;
        font-size: 8.6pt;
        background: #F3F4F6;
        color: #111827;
        padding: 1px 4px;
        border-radius: 3px;
        border: 0.5px solid #E5E7EB;
    }}

    pre {{
        background: #111827;
        color: #F9FAFB;
        padding: 10px 13px;
        border-radius: 6px;
        overflow-x: hidden;
        white-space: pre-wrap;
        word-break: break-word;
        font-size: 8.2pt;
        line-height: 1.45;
        margin: 8px 0 12px 0;
        border-left: 3.5px solid {spec.accent};
        break-inside: avoid;
    }}

    pre code {{
        background: transparent;
        color: inherit;
        padding: 0;
        border: none;
        font-size: inherit;
    }}

    /* ---------- Data Tables ---------- */
    table.data-table {{
        width: 100%;
        border-collapse: collapse;
        margin: 10px 0 14px 0;
        font-size: 8.8pt;
        line-height: 1.4;
    }}

    table.data-table.compact-table {{
        font-size: 8pt;
        line-height: 1.35;
    }}

    table.data-table thead {{
        display: table-header-group;
    }}

    table.data-table tr {{
        break-inside: avoid;
    }}

    table.data-table th {{
        background: #1F2937;
        color: #FFFFFF;
        font-weight: 600;
        text-align: left;
        padding: 6px 8px;
        border: 1px solid #374151;
    }}

    table.data-table td {{
        padding: 5.5px 8px;
        border: 1px solid #E5E7EB;
        vertical-align: top;
    }}

    table.data-table tbody tr:nth-child(even) {{
        background: #F9FAFB;
    }}

    table.data-table code {{
        font-size: 8pt;
        padding: 0.5px 3px;
    }}

    /* ---------- Screenshot Grids & Figures ---------- */
    table.screenshot-grid {{
        width: 100%;
        border-collapse: separate;
        border-spacing: 8px 4px;
        margin: 10px 0 14px 0;
        break-inside: avoid;
        background: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 7px;
        padding: 4px;
    }}

    table.screenshot-grid th {{
        font-size: 8.3pt;
        font-weight: 700;
        color: #374151;
        text-align: center;
        padding: 4px 6px 2px 6px;
        background: transparent;
        border: none;
    }}

    table.screenshot-grid td {{
        text-align: center;
        vertical-align: middle;
        padding: 4px;
        border: none;
        background: transparent;
    }}

    table.screenshot-grid img.manual-img {{
        max-width: 100%;
        max-height: 2.35in;
        width: auto;
        height: auto;
        display: inline-block;
        border-radius: 4px;
        border: 1.5px solid #374151;
        background: #000000;
        box-shadow: 0 2px 5px rgba(0, 0, 0, 0.14);
        image-rendering: pixelated;
    }}

    table.screenshot-grid.cols-3 img.manual-img {{
        max-height: 1.55in;
    }}

    figure.standalone-figure {{
        margin: 12px 0 14px 0;
        padding: 10px;
        background: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 7px;
        text-align: center;
        break-inside: avoid;
    }}

    figure.standalone-figure img.manual-img {{
        max-width: 100%;
        max-height: 4.5in;
        width: auto;
        height: auto;
        border-radius: 4px;
        border: 1.5px solid #374151;
        box-shadow: 0 3px 8px rgba(0, 0, 0, 0.15);
    }}

    figure.standalone-figure figcaption {{
        margin-top: 7px;
        font-size: 8.4pt;
        font-weight: 600;
        color: #4B5563;
    }}

    /* ---------- Mermaid Diagrams ---------- */
    .diagram-block {{
        margin: 12px 0 14px 0;
        padding: 12px;
        background: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 7px;
        text-align: center;
        break-inside: avoid;
    }}

    .mermaid-svg {{
        max-width: 100%;
        height: auto;
        display: inline-block;
    }}

    .mermaid-td {{
        max-width: 5.2in;
    }}

    /* ---------- Blockquotes ---------- */
    blockquote {{
        margin: 10px 0;
        padding: 8px 14px;
        background: #FFFBEB;
        border-left: 3.5px solid {spec.accent};
        border-radius: 0 5px 5px 0;
        color: #374151;
        break-inside: avoid;
    }}
    """

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(title)}</title>
<style>{css}</style>
</head>
<body>
  <div class="cover-page">
    <div class="cover-top-stripe"></div>
    <div class="cover-brand">
      <div class="brand-mark">ROLAND <span>S-760</span></div>
      <div class="brand-tag">PROJECT DOCUMENTATION</div>
    </div>

    <div class="cover-hero">
      <div class="cover-category">{html.escape(spec.category)}</div>
      <h1 class="cover-title" style="border:none;padding:0;">{html.escape(title)}</h1>
      <div class="cover-accent-bar"></div>
      <div class="cover-subtitle">{subtitle_html}</div>

      <div class="cover-chapters-box">
        <div class="cover-chapters-label">Contents Overview</div>
        <ol class="cover-chapters-list">
          {cover_chapters_html}
        </ol>
      </div>
    </div>

    <div class="cover-footer">
      <div>Roland S-760 Reverse-Engineering &amp; Native Toolchain Project</div>
      <div>Edition: {build_date}</div>
    </div>
  </div>

  <div class="toc-page">
    <div class="section-kicker">CONTENTS</div>
    <div class="toc-title">Table of Contents</div>
    <ul class="toc-list">
      {toc_html}
    </ul>
  </div>

  {"".join(sections_html)}
</body>
</html>
"""
    return title, full_html


def render_pdfs(
    specs: Iterable[ManualSpec],
    out_dir: Path,
    page_format: str = "Letter",
) -> list[tuple[ManualSpec, Path]]:
    """Render each ManualSpec to a PDF file using Playwright Chromium."""
    out_dir.mkdir(parents=True, exist_ok=True)
    build_date = dt.date.today().strftime("%Y-%m-%d")
    results: list[tuple[ManualSpec, Path]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            page = browser.new_page()
            for spec in specs:
                title, doc_html = build_manual_html(
                    spec, build_date, page_format=page_format
                )
                page.set_content(doc_html, wait_until="load")
                pdf_path = out_dir / spec.pdf_filename
                page.pdf(
                    path=str(pdf_path),
                    format=page_format,
                    print_background=True,
                    prefer_css_page_size=True,
                )
                size_kb = pdf_path.stat().st_size / 1024.0
                print(f"[OK] {pdf_path.name} ({size_kb:,.1f} KB) — {title}")
                results.append((spec, pdf_path))
        finally:
            browser.close()

    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build PDF versions of the Roland S-760 project manuals."
    )
    parser.add_argument(
        "--manual",
        nargs="+",
        choices=[s.slug for s in MANUAL_SPECS],
        help="Optional subset of manual slugs to build (default: all 5).",
    )
    parser.add_argument(
        "--format",
        default="Letter",
        choices=["Letter", "A4"],
        help="PDF page size (default: Letter).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUT_DIR}).",
    )
    args = parser.parse_args(argv)

    selected = (
        [s for s in MANUAL_SPECS if s.slug in args.manual]
        if args.manual
        else list(MANUAL_SPECS)
    )
    render_pdfs(selected, args.out, page_format=args.format)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
