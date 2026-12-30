"""评测报告生成：把结构化结果渲染成 Markdown / JSON。

报告是评测岗最常交付的东西——本模块保证同一批数据每次生成的
报告口径一致、可复现、可直接贴进周报或评审文档。
"""
from __future__ import annotations

import json
from typing import Mapping, Sequence


def _fmt(value, digits: int = 3) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _table(headers: Sequence[str], rows: Sequence[Sequence]) -> str:
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return chr(10).join(lines)


def retrieval_section(result: Mapping) -> str:
    means = result["mean"]
    rows = []
    for k in result["ks"]:
        rows.append([f"@{k}", _fmt(means.get(f"recall@{k}")),
                     _fmt(means.get(f"precision@{k}")),
                     _fmt(means.get(f"hit@{k}")), _fmt(means.get(f"ndcg@{k}"))])
    head = "## 检索指标" + chr(10) + chr(10) + f"查询数：{result['n_queries']}" + chr(10) + chr(10)
    return head + _table(["k", "Recall", "Precision", "Hit", "NDCG"], rows) + chr(10) + chr(10) + f"MRR：{_fmt(means.get('mrr'))}"


def gsb_section(result: Mapping) -> str:
    wilson = result.get("wilson_A") or (None, None)
    lines = ["## GSB 成对对比", "",
             f"- 判定总数：{result['n']}（A 胜 {result['A']} / B 胜 {result['B']} / 平局 {result['tie']}）",
             f"- A 胜率（全体）：{_fmt(result['win_rate_A'])}（Wilson 95% CI: {_fmt(wilson[0])} ~ {_fmt(wilson[1])}）",
             f"- A 胜率（仅计胜负）：{_fmt(result.get('win_rate_A_decided'))}",
             f"- 符号检验 p 值：{_fmt(result['sign_test_p'], 4)}"]
    if result["sign_test_p"] < 0.05:
        lines.append("- 结论：胜负差异在 0.05 水平显著。")
    else:
        lines.append("- 结论：胜负差异未达 0.05 显著性，不能据此下结论。")
    return chr(10).join(lines)


def agreement_section(summary: Mapping) -> str:
    lines = ["## 标注一致性", "",
             f"- 样本数：{summary['n_items']}",
             f"- 完全一致率：{_fmt(summary.get('percent_agreement'))}"]
    alpha = summary.get("krippendorff_alpha")
    if isinstance(alpha, dict) and "alpha" in alpha:
        lines.append(f"- Krippendorff α（{alpha.get('level', 'nominal')}）：{_fmt(alpha['alpha'])}")
    fleiss = summary.get("fleiss_kappa")
    if isinstance(fleiss, dict) and "kappa" in fleiss:
        lines.append(f"- Fleiss κ：{_fmt(fleiss['kappa'])}")
    return chr(10).join(lines)


def badcase_section(categorized: Mapping) -> str:
    rows = []
    for cat, counts in sorted(categorized.get("category_x_severity", {}).items()):
        rows.append([cat, counts.get("critical", 0), counts.get("major", 0),
                     counts.get("minor", 0), sum(counts.values())])
    critical_ids = categorized.get("critical_ids", [])
    head = "## Badcase 归因" + chr(10) + chr(10) + f"Badcase 总数：{categorized['n']}" + chr(10) + chr(10)
    tail = chr(10) + chr(10) + "严重（critical）样本 ID：" + (", ".join(critical_ids) if critical_ids else "无")
    return head + _table(["类别", "critical", "major", "minor", "合计"], rows) + tail


def qc_section(result: Mapping) -> str:
    status = "通过" if result["pass"] else "未通过"
    lines = ["## 批次质控（" + status + "）", ""]
    for name, ok in result["checks"].items():
        mark = "通过" if ok else "未通过"
        lines.append("- " + name + ": " + mark)
    spot = result.get("spot_check", {})
    if isinstance(spot, dict) and "defect_rate" in spot:
        lines.append(f"- 抽检：{spot['n_checked']} 条，缺陷 {spot['n_defects']} 条，缺陷率 {_fmt(spot['defect_rate'])}")
    return chr(10).join(lines)


def build_report(title: str, sections: Sequence[tuple[str, str]]) -> str:
    parts = ["# " + title, ""]
    for _heading, body in sections:
        parts.append(body)
        parts.append("")
    return chr(10).join(parts).rstrip() + chr(10)


def to_json(data: Mapping, indent: int = 2) -> str:
    """报告 JSON 序列化：把 tuple 转成 list，保证可 round-trip。"""
    def default(obj):
        if isinstance(obj, tuple):
            return list(obj)
        raise TypeError(f"不可序列化: {type(obj)}")
    return json.dumps(data, ensure_ascii=False, indent=indent, default=default)
