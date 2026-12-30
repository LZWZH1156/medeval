"""数据加载：CSV / JSONL / JSON / XLSX 统一入口。

约定（与文档保持一致）：
  - GSB 记录：每行 {"id", "verdict", ...可选分片字段}
  - 标注记录：每行 {"item_id", "annotator", "label"}
  - 检索记录：每行 {"query", "retrieved": "id1,id2,...", "relevant": "id1,id2"}
  - Badcase：每行 {"id", "category", "severity", ...}
  - XLSX：首行作表头，其余行为记录；列表字段可用逗号分隔字符串。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .xlsx import read_xlsx, write_xlsx


def _read_rows(path) -> list[dict]:
    p = Path(path)
    if p.suffix.lower() == ".xlsx":
        return read_xlsx(p, header=True)
    if p.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else [data]
    if p.suffix.lower() == ".csv":
        with p.open(newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    raise ValueError(f"不支持的文件类型: {p.suffix}")


def load_gsb(path) -> list[dict]:
    rows = _read_rows(path)
    for row in rows:
        if "verdict" not in row:
            raise ValueError("GSB 记录缺少 verdict 字段")
    return rows


def load_annotations(path) -> dict:
    """转为 {item_id: {annotator: label}}。"""
    out: dict = {}
    for row in _read_rows(path):
        for key in ("item_id", "annotator", "label"):
            if key not in row:
                raise ValueError(f"标注记录缺少字段: {key}")
        out.setdefault(str(row["item_id"]), {})[str(row["annotator"])] = row["label"]
    return out


def _split_ids(value) -> list:
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return [part.strip() for part in str(value).split(",") if part.strip()]


def load_retrieval(path) -> list[dict]:
    queries = []
    for row in _read_rows(path):
        item = {"query": row.get("query", ""), "retrieved": _split_ids(row.get("retrieved", ""))}
        if "relevance" in row and row["relevance"]:
            raw = row["relevance"]
            if isinstance(raw, str):
                raw = json.loads(raw)
            item["relevance"] = {str(k): float(v) for k, v in raw.items()}
        elif "relevant" in row:
            item["relevant"] = _split_ids(row["relevant"])
        queries.append(item)
    return queries


def load_badcases(path) -> list[dict]:
    return _read_rows(path)


def write_report(path, content: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def write_table_xlsx(path, headers, rows, sheet_name: str = "Sheet1") -> Path:
    """把表头 + 行数据导出为 .xlsx（零依赖）。"""
    return write_xlsx(path, [list(headers)] + [list(r) for r in rows], sheet_name=sheet_name)
