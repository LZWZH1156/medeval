"""medeval 命令行：gsb / retrieval / agreement / badcase / qc / report。

示例：
  python -m medeval gsb examples/data/gsb.jsonl --out report.md
  python -m medeval retrieval examples/data/retrieval.csv --ks 1,3,5,10
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import agreement as agreement_mod
from . import guideline_sets
from . import html_report
from . import badcase as badcase_mod
from . import gsb as gsb_mod
from . import io as io_mod
from . import qc as qc_mod
from . import report as report_mod
from . import retrieval as retrieval_mod


def _print_json(data) -> None:
    print(report_mod.to_json(data))


def _cmd_gsb(args) -> int:
    rows = io_mod.load_gsb(args.input)
    result = gsb_mod.gsb_summary([r["verdict"] for r in rows], confidence=args.confidence)
    if args.slice:
        result["by_slice"] = gsb_mod.gsb_by_slice(rows, args.slice, args.confidence)
    if args.out:
        io_mod.write_report(args.out, report_mod.build_report("GSB 成对对比报告", [("gsb", report_mod.gsb_section(result))]))
    _print_json(result)
    return 0


def _cmd_retrieval(args) -> int:
    ks = tuple(int(x) for x in args.ks.split(","))
    result = retrieval_mod.evaluate_retrieval(io_mod.load_retrieval(args.input), ks=ks)
    if args.out:
        io_mod.write_report(args.out, report_mod.build_report("检索评测报告", [("retrieval", report_mod.retrieval_section(result))]))
    _print_json({k: v for k, v in result.items() if k != "per_query"})
    return 0


def _cmd_agreement(args) -> int:
    annotations = io_mod.load_annotations(args.input)
    summary = agreement_mod.agreement_summary(annotations)
    if args.out:
        io_mod.write_report(args.out, report_mod.build_report("标注一致性报告", [("agreement", report_mod.agreement_section(summary))]))
    _print_json(summary)
    return 0


def _cmd_badcase(args) -> int:
    categorized = badcase_mod.categorize(io_mod.load_badcases(args.input))
    if args.out:
        io_mod.write_report(args.out, report_mod.build_report("Badcase 归因报告", [("badcase", report_mod.badcase_section(categorized))]))
    _print_json(categorized)
    return 0


def _cmd_qc(args) -> int:
    annotations = io_mod.load_annotations(args.input)
    spot = None
    if args.spot_check:
        spot = [str(v).strip().lower() in ("1", "true", "yes", "ok")
                for v in Path(args.spot_check).read_text(encoding="utf-8").splitlines() if v.strip()]
    config = qc_mod.QCConfig(min_alpha=args.min_alpha, min_agreement=args.min_agreement,
                             min_sample_rate=args.min_sample_rate, max_defect_rate=args.max_defect_rate)
    result = qc_mod.batch_qc(annotations, spot_check=spot, config=config)
    if args.out:
        io_mod.write_report(args.out, report_mod.build_report("批次质控报告", [("qc", report_mod.qc_section(result))]))
    _print_json(result)
    return 0 if result["pass"] else 1



def _cmd_guideline(args) -> int:
    topics = tuple(t.strip() for t in args.topics.split(",")) if args.topics else None
    items = guideline_sets.all_templates(topics)
    if args.export:
        io_mod.write_report(args.export, report_mod.to_json(items))
    _print_json({"n": len(items), "topics": sorted({i["topic"] for i in items}), "items": items})
    return 0


def _cmd_demo(args) -> int:
    """用内置示例数据跑通全流程，生成一份完整报告。"""
    here = Path(__file__).resolve().parent.parent.parent
    data = here / "examples" / "data"
    gsb_result = gsb_mod.gsb_summary([r["verdict"] for r in io_mod.load_gsb(data / "gsb.jsonl")])
    retrieval_result = retrieval_mod.evaluate_retrieval(io_mod.load_retrieval(data / "retrieval.csv"))
    agreement_summary = agreement_mod.agreement_summary(io_mod.load_annotations(data / "annotations.csv"))
    badcase_result = badcase_mod.categorize(io_mod.load_badcases(data / "badcases.jsonl"))
    qc_result = qc_mod.batch_qc(io_mod.load_annotations(data / "annotations.csv"))
    md = report_mod.build_report("医疗大模型评测报告（示例）", [
        ("检索", report_mod.retrieval_section(retrieval_result)),
        ("GSB", report_mod.gsb_section(gsb_result)),
        ("一致性", report_mod.agreement_section(agreement_summary)),
        ("Badcase", report_mod.badcase_section(badcase_result)),
        ("质控", report_mod.qc_section(qc_result)),
    ])
    if args.out:
        io_mod.write_report(args.out, md)
    if getattr(args, "html", None):
        io_mod.write_report(args.html, html_report.render_html("医疗大模型评测报告（示例）", md))
    print(md)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="medeval", description="医疗大模型评测与标注质控工具箱")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("gsb", help="GSB 成对对比统计")
    p.add_argument("input")
    p.add_argument("--slice", default=None, help="按字段分片统计")
    p.add_argument("--confidence", type=float, default=0.95)
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_gsb)

    p = sub.add_parser("retrieval", help="检索指标评测")
    p.add_argument("input")
    p.add_argument("--ks", default="1,3,5,10")
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_retrieval)

    p = sub.add_parser("agreement", help="标注一致性")
    p.add_argument("input")
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_agreement)

    p = sub.add_parser("badcase", help="Badcase 归因汇总")
    p.add_argument("input")
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_badcase)

    p = sub.add_parser("qc", help="批次质控判定")
    p.add_argument("input")
    p.add_argument("--spot-check", default=None, help="每行一个 1/0 的抽检结果文件")
    p.add_argument("--min-alpha", type=float, default=0.8)
    p.add_argument("--min-agreement", type=float, default=0.85)
    p.add_argument("--min-sample-rate", type=float, default=0.1)
    p.add_argument("--max-defect-rate", type=float, default=0.05)
    p.add_argument("--out", default=None)
    p.set_defaults(func=_cmd_qc)


    p = sub.add_parser("guideline", help="指南语料评测集模板")
    p.add_argument("--topics", default=None, help="逗号分隔主题：hypertension,diabetes,ckd")
    p.add_argument("--export", default=None, help="导出为 JSON 文件")
    p.set_defaults(func=_cmd_guideline)

    p = sub.add_parser("demo", help="用示例数据生成完整报告")
    p.add_argument("--out", default=None)
    p.add_argument("--html", default=None, help="同时导出 HTML 报告")
    p.set_defaults(func=_cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"medeval: 错误：{exc}", file=sys.stderr)
        return 2
