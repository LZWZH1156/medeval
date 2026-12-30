"""XLSX 读写（纯 Python 标准库，零依赖）。

用 zipfile + XML 生成 / 解析最小可用的 .xlsx：
  - 写：sharedStrings + 单 sheet（sheet1），支持字符串、数字、布尔、空值。
  - 读：解析 sharedStrings、inlineStr、数字、布尔、公式缓存值。
这让评测数据可以直接从 Excel 导入、把报告导出回 Excel，
而不需要 openpyxl 之类的第三方依赖——保持 medeval 的零依赖卖点。
"""
from __future__ import annotations

import html
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def _col_letter(index: int) -> str:
    """0-based 列号 -> A, B, ..., Z, AA, ..."""
    letters = ""
    n = index + 1
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _col_index(ref: str) -> int:
    """单元格引用如 B12 -> 1（0-based 列号）。"""
    letters = re.match(r"([A-Z]+)", ref).group(1)
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _xml_escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;"))


def write_xlsx(path, rows, sheet_name: str = "Sheet1") -> Path:
    """把二维表格写成 .xlsx。rows 为 list[list]，首行通常为表头。

    单元格类型：str / int / float / bool / None。
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    strings: list[str] = []
    string_index: dict[str, int] = {}
    def intern(value: str) -> int:
        if value not in string_index:
            string_index[value] = len(strings)
            strings.append(value)
        return string_index[value]
    sheet_rows = []
    for r_idx, row in enumerate(rows, start=1):
        cells = []
        for c_idx, value in enumerate(row):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if value is None or value == "":
                continue
            if isinstance(value, bool):
                cells.append(f'<c r="{ref}" t="b"><v>{1 if value else 0}</v></c>')
            elif isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="s"><v>{intern(str(value))}</v></c>')
        sheet_rows.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
    shared = '\n'.join(f"<si><t xml:space=\"preserve\">{_xml_escape(s)}</t></si>" for s in strings)
    shared_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                  '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
                  f' count="{sum(1 for row in rows for v in row if isinstance(v, str))}" uniqueCount="{len(strings)}">\n'
                  + shared + '\n</sst>\n')
    sheet_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                 '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
                 ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
                 '<sheetData>\n' + '\n'.join(sheet_rows) + '\n</sheetData>\n</worksheet>\n')
    content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
                     '<Default Extension="xml" ContentType="application/xml"/>\n'
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>\n'
                     '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>\n'
                     '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>\n'
                     '</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>\n'
            '</Relationships>\n')
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
                ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
                f'<sheets><sheet name="{_xml_escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets>\n'
                '</workbook>\n')
    workbook_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                     '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                     '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>\n'
                     '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>\n'
                     '</Relationships>\n')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        zf.writestr("xl/sharedStrings.xml", shared_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return path


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    try:
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    out = []
    for si in root.findall("m:si", NS):
        out.append("".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
    return out


def _first_sheet_path(zf: zipfile.ZipFile) -> str:
    """按 workbook.xml + rels 解析第一个 sheet 的实际路径。"""
    try:
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        sheet = wb.find(".//m:sheet", NS)
        rid = sheet.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        for rel in rels.findall("r:Relationship", NS):
            if rel.get("Id") == rid:
                target = rel.get("Target")
                return "xl/" + target if not target.startswith("/") else target.lstrip("/")
    except (KeyError, AttributeError):
        pass
    return "xl/worksheets/sheet1.xml"


def _cell_value(cell, shared: list[str]):
    cell_type = cell.get("t")
    v_elem = cell.find("m:v", NS)
    if cell_type == "inlineStr":
        is_elem = cell.find("m:is", NS)
        if is_elem is not None:
            return "".join(t.text or "" for t in is_elem.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
        return ""
    if v_elem is None or v_elem.text is None:
        return None
    raw = v_elem.text
    if cell_type == "s":
        try:
            return shared[int(raw)]
        except (ValueError, IndexError):
            return raw
    if cell_type == "b":
        return raw == "1"
    if cell_type == "str":
        return raw
    try:
        number = float(raw)
        return int(number) if number.is_integer() else number
    except ValueError:
        return raw


def read_xlsx(path, header: bool = True) -> list[dict] | list[list]:
    """读取第一个 sheet。header=True 时返回 dict 列表（首行为表头）。"""
    with zipfile.ZipFile(path) as zf:
        shared = _read_shared_strings(zf)
        sheet = ET.fromstring(zf.read(_first_sheet_path(zf)))
    rows: list[list] = []
    for row_elem in sheet.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
        values: dict[int, object] = {}
        max_col = -1
        for cell in row_elem.findall("m:c", NS):
            col = _col_index(cell.get("r", "A1"))
            values[col] = _cell_value(cell, shared)
            max_col = max(max_col, col)
        rows.append([values.get(i) for i in range(max_col + 1)])
    if not header:
        return rows
    if not rows:
        return []
    headers = [str(h) if h is not None else f"col_{i}" for i, h in enumerate(rows[0])]
    out = []
    for row in rows[1:]:
        record = {headers[i]: (row[i] if i < len(row) else None) for i in range(len(headers))}
        if any(v is not None and v != "" for v in record.values()):
            out.append(record)
    return out
