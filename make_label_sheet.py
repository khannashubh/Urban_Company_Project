"""Build an Excel labelling sheet with dropdowns from data/validation/to_label.csv.

    python make_label_sheet.py

Writes data/validation/to_label.xlsx. Each human_* column is a validated dropdown
backed by the codebook in engine/schema.py. Single-select fields reject invalid
values; multi-label fields accept several codes separated by "|".
"""
import csv
from pathlib import Path

import yaml
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from engine.schema import (
    CATEGORIES, CHANNELS, HOUSEHOLDS, NEED_TRIGGERS, RETURN_STATUS,
)

ROOT = Path(__file__).resolve().parent

INFO_FIELDS = ["post_id", "source", "parent_context", "title", "text"]

SINGLE = {
    "human_relevant": ["true", "false"],
    "human_category": list(CATEGORIES),
    "human_return_status": list(RETURN_STATUS),
    "human_discovery_channel": list(CHANNELS),
    "human_household_type": list(HOUSEHOLDS),
}
MULTI = {
    "human_need_triggers": list(NEED_TRIGGERS),
}
COLUMNS = list(SINGLE) + list(MULTI)

DESCRIPTIONS = {
    "human_relevant": ("boolean", {
        "true": "On-topic customer post about a UC booking",
        "false": "Spam, ad, job-seeker, supply-side, or unrelated",
    }),
    "human_category": ("single", CATEGORIES),
    "human_return_status": ("single", RETURN_STATUS),
    "human_discovery_channel": ("single", CHANNELS),
    "human_household_type": ("single", HOUSEHOLDS),
    "human_need_triggers": ("multi", NEED_TRIGGERS),
}

HEAD_FILL_INFO = PatternFill("solid", fgColor="1F3864")
HEAD_FILL_SINGLE = PatternFill("solid", fgColor="2E7D32")
HEAD_FILL_MULTI = PatternFill("solid", fgColor="C05621")
HEAD_FONT = Font(color="FFFFFF", bold=True)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def load_rows():
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text()) if (ROOT / "config.yaml").exists() else {}
    data_dir = ROOT / cfg.get("paths", {}).get("data_dir", "data")
    src = data_dir / "validation" / "to_label.csv"
    with src.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return data_dir, reader.fieldnames, list(reader)


def add_options(ws, start_col, field, values):
    letter = get_column_letter(start_col)
    ws[f"{letter}1"] = field
    for i, v in enumerate(values, start=2):
        ws[f"{letter}{i}"] = v
    ws.column_dimensions[letter].hidden = True
    return f"${letter}$2:${letter}${len(values) + 1}"


def add_validation(ws, ref, source, strict, prompt):
    dv = DataValidation(type="list", formula1=source, allow_blank=True)
    dv.showInputMessage = True
    dv.promptTitle = "Allowed values"
    dv.prompt = prompt
    if strict:
        dv.showErrorMessage = True
        dv.errorStyle = "stop"
        dv.errorTitle = "Invalid value"
        dv.error = "Pick one of the dropdown values."
    else:
        dv.showErrorMessage = False
    ws.add_data_validation(dv)
    dv.add(ref)


def build_instructions(wb):
    ws = wb.create_sheet("Instructions", 0)
    ws.column_dimensions["A"].width = 110
    lines = [
        ("Golden-set human labelling", True, 14),
        ("", False, 11),
        ("Each row is one public post. Fill every human_* column on the 'Label' sheet.", False, 11),
        ("Use the in-cell dropdown on each human_* cell.", False, 11),
        ("", False, 11),
        ("Single-select columns (strict): human_relevant, human_category, human_return_status,", True, 11),
        ("human_discovery_channel, human_household_type. Pick exactly one value.", False, 11),
        ("", False, 11),
        ("Multi-label column: human_need_triggers. Pick from the dropdown, then type '|' to add", True, 11),
        ("more, e.g.  breakdown_or_failure|periodic_schedule", False, 11),
        ("", False, 11),
        ("Label blind: do not open data/coded/coded.csv while labelling.", False, 11),
        ("", False, 11),
        ("After labelling, export the 'Label' sheet to CSV so the scorer can read it:", True, 11),
        ("File > Save As > CSV UTF-8, save over data/validation/to_label.csv,", False, 11),
        ("then run:  python -m engine.validate score", False, 11),
        ("", False, 11),
        ("Allowed values are defined in engine/schema.py (see the 'Codebook' sheet).", False, 11),
    ]
    for r, (text, bold, size) in enumerate(lines, start=1):
        c = ws.cell(row=r, column=1, value=text)
        c.font = Font(bold=bold, size=size)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return ws


def build_codebook(wb):
    ws = wb.create_sheet("Codebook")
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 70
    for col, title in enumerate(("Field", "Code", "Description"), start=1):
        c = ws.cell(row=1, column=col, value=title)
        c.font = HEAD_FONT
        c.fill = HEAD_FILL_INFO
        c.border = BORDER
    r = 2
    for field, (kind, options) in DESCRIPTIONS.items():
        for code, desc in options.items():
            ws.cell(row=r, column=1, value=field).border = BORDER
            ws.cell(row=r, column=2, value=code).border = BORDER
            c = ws.cell(row=r, column=3, value=desc)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = BORDER
            r += 1
    ws.freeze_panes = "A2"
    return ws


def main():
    data_dir, _, rows = load_rows()
    fields = INFO_FIELDS + COLUMNS
    wb = Workbook()
    ws = wb.active
    ws.title = "Label"

    for ci, name in enumerate(fields, start=1):
        c = ws.cell(row=1, column=ci, value=name)
        c.font = HEAD_FONT
        c.border = BORDER
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        if name in SINGLE:
            c.fill = HEAD_FILL_SINGLE
        elif name in MULTI:
            c.fill = HEAD_FILL_MULTI
        else:
            c.fill = HEAD_FILL_INFO

    for ri, row in enumerate(rows, start=2):
        for ci, name in enumerate(fields, start=1):
            c = ws.cell(row=ri, column=ci, value=row.get(name, ""))
            c.border = BORDER
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[ri].height = 60

    widths = {
        "post_id": 16, "source": 20, "parent_context": 40, "title": 32, "text": 55,
        "human_relevant": 14, "human_category": 26, "human_return_status": 18,
        "human_discovery_channel": 24, "human_household_type": 22, "human_need_triggers": 30,
    }
    for ci, name in enumerate(fields, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = widths.get(name, 22)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(fields))}{len(rows) + 1}"

    start = len(fields) + 2
    col = start
    for field in fields:
        if field in SINGLE:
            source = add_options(ws, col, field, SINGLE[field])
            add_validation(ws, f"{get_column_letter(fields.index(field) + 1)}2:"
                               f"{get_column_letter(fields.index(field) + 1)}{len(rows) + 1}",
                           source, True, "Choose one value.")
            col += 1
        elif field in MULTI:
            source = add_options(ws, col, field, MULTI[field])
            add_validation(ws, f"{get_column_letter(fields.index(field) + 1)}2:"
                               f"{get_column_letter(fields.index(field) + 1)}{len(rows) + 1}",
                           source, False, "Pick one, then type | to add more (a|b).")
            col += 1
    ws.column_dimensions[get_column_letter(len(fields) + 1)].hidden = True

    build_instructions(wb)
    build_codebook(wb)

    out = data_dir / "validation" / "to_label.xlsx"
    wb.save(out)
    print(f"[make_label_sheet] wrote {out} ({len(rows)} posts, {len(SINGLE) + len(MULTI)} dropdown columns)")


if __name__ == "__main__":
    main()
