#!/usr/bin/env python3
"""
Generate a formatted equity research 1-pager .docx from a structured JSON synthesis.

Usage:
    python3 generate_1pager.py --input .tmp/equity_ADBE_synthesis.json

Input JSON schema:
{
  "ticker": "ADBE",
  "company": "Adobe",
  "date": "2026-04-20",
  "news":  [{"headline": str, "detail": str, "refs": [{"label": str, "url": str}]}],
  "bulls": [{"headline": str, "detail": str, "refs": [{"label": str, "url": str}]}],
  "bears": [{"headline": str, "detail": str, "refs": [{"label": str, "url": str}]}]
}

Output: .tmp/equity_{TICKER}_1pager.docx
"""

import argparse
import json
import sys
from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def add_hyperlink(paragraph, text, url):
    """Insert a clickable hyperlink run into a paragraph."""
    part = paragraph.part
    r_id = part.relate_to(
        url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True,
    )
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)
    run_elem = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '1155CC')
    rPr.append(color)
    u = OxmlElement('w:u')
    u.set(qn('w:val'), 'single')
    rPr.append(u)
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), '14')  # 7pt × 2
    rPr.append(sz)
    run_elem.append(rPr)
    t = OxmlElement('w:t')
    t.text = text
    run_elem.append(t)
    hyperlink.append(run_elem)
    paragraph._p.append(hyperlink)


def add_items_to_cell(cell, items):
    """Write bullet items (headline bold + detail + ref links) into a table cell."""
    for item in items:
        # Bullet line: bold headline + plain detail
        p = cell.add_paragraph(style='Normal')
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.12)
        br = p.add_run(f"• {item['headline']}   ")
        br.bold = True
        br.font.size = Pt(8.5)
        dr = p.add_run(item['detail'])
        dr.font.size = Pt(8)

        # Reference links line
        refs = item.get('refs', [])
        if refs:
            ref_p = cell.add_paragraph(style='Normal')
            ref_p.paragraph_format.space_before = Pt(1)
            ref_p.paragraph_format.space_after = Pt(2)
            ref_p.paragraph_format.left_indent = Inches(0.25)
            arrow = ref_p.add_run('↳ ')
            arrow.font.size = Pt(7)
            for i, ref in enumerate(refs):
                if i > 0:
                    sep = ref_p.add_run('  ·  ')
                    sep.font.size = Pt(7)
                    sep.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
                add_hyperlink(ref_p, ref['label'], ref['url'])
        else:
            # Empty spacer so rows look consistent
            spacer = cell.add_paragraph(style='Normal')
            spacer.paragraph_format.space_before = Pt(1)
            spacer.paragraph_format.space_after = Pt(2)


def generate(data: dict, out_path: Path):
    ticker  = data['ticker']
    company = data['company']
    date    = data['date']
    news    = data['news']
    bulls   = data['bulls']
    bears   = data['bears']

    doc = Document()

    # ── Page setup ──────────────────────────────────────────────────────────
    section = doc.sections[0]
    section.top_margin    = Inches(0.5)
    section.bottom_margin = Inches(0.4)
    section.left_margin   = Inches(0.6)
    section.right_margin  = Inches(0.6)

    normal = doc.styles['Normal']
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after  = Pt(0)

    # ── Title ────────────────────────────────────────────────────────────────
    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(2)
    tr = title.add_run(f'{company} ({ticker}) — Equity Research')
    tr.bold = True
    tr.font.size = Pt(13)

    sub = doc.add_paragraph()
    sub.paragraph_format.space_after = Pt(5)
    sr = sub.add_run(f'Sources: Reddit + Twitter/X  |  Past 6 months  |  {date}')
    sr.font.size = Pt(8)
    sr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    # ── Table: 3 rows × 2 cols ───────────────────────────────────────────────
    table = doc.add_table(rows=3, cols=2)
    table.style = 'Table Grid'

    # Row 0 — "Major News" header (merged)
    row0 = table.rows[0]
    row0.cells[0].merge(row0.cells[1])
    hdr_p = row0.cells[0].paragraphs[0]
    hdr_p.paragraph_format.space_before = Pt(3)
    hdr_p.paragraph_format.space_after  = Pt(3)
    hr = hdr_p.add_run('📰  Major News')
    hr.bold = True
    hr.font.size = Pt(10)

    # Row 1 — Major News content (merged)
    row1 = table.rows[1]
    row1.cells[0].merge(row1.cells[1])
    news_cell = row1.cells[0]
    news_cell.paragraphs[0]._element.clear()
    add_items_to_cell(news_cell, news)

    # Row 2 — Bulls | Bears (two columns)
    row2 = table.rows[2]
    for col_idx, (label, items) in enumerate([
        ('🐂  Bulls', bulls),
        ('🐻  Bears', bears),
    ]):
        cell = row2.cells[col_idx]
        cell.paragraphs[0]._element.clear()
        lbl_p = cell.add_paragraph()
        lbl_p.paragraph_format.space_before = Pt(3)
        lbl_p.paragraph_format.space_after  = Pt(3)
        lr = lbl_p.add_run(label)
        lr.bold = True
        lr.font.size = Pt(10)
        add_items_to_cell(cell, items)

    # ── Disclaimer ───────────────────────────────────────────────────────────
    disc = doc.add_paragraph()
    disc.paragraph_format.space_before = Pt(5)
    disc.paragraph_format.space_after  = Pt(0)
    dr = disc.add_run(
        '⚠️  Disclaimer: Based entirely on Reddit + Twitter/X retail sentiment. '
        'NOT financial advice. Always do your own due diligence.'
    )
    dr.italic = True
    dr.font.size = Pt(7)
    dr.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.save(str(out_path))
    print(f'Saved: {out_path}')


def main():
    parser = argparse.ArgumentParser(description='Generate equity research 1-pager .docx')
    parser.add_argument('--input',  required=True, help='Path to synthesis JSON file')
    parser.add_argument('--output', default=None,  help='Output .docx path (default: auto from ticker)')
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f'ERROR: input file not found: {input_path}', file=sys.stderr)
        sys.exit(1)

    with open(input_path) as f:
        data = json.load(f)

    ticker = data['ticker']
    out_path = Path(args.output) if args.output else input_path.parent / f'equity_{ticker}_1pager.docx'

    generate(data, out_path)


if __name__ == '__main__':
    main()
