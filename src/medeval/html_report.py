"""HTML 报告：把 Markdown 报告渲染成独立 HTML（内联样式，零依赖）。

支持 medeval 报告用到的 Markdown 子集：标题、表格、列表、段落、粗体。
生成的 HTML 可直接用浏览器打开或发给团队，无需任何前端依赖。
"""
from __future__ import annotations

import html as _html
import re


_CSS = ("body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.6;color:#1a1a1a}"
        "h1{border-bottom:2px solid #2563eb;padding-bottom:.3rem}"
        "h2{margin-top:1.6rem;border-bottom:1px solid #e5e7eb;padding-bottom:.2rem}"
        "table{border-collapse:collapse;width:100%;margin:1rem 0}"
        "th,td{border:1px solid #d1d5db;padding:.4rem .6rem;text-align:left}"
        "th{background:#eff6ff}"
        "code{background:#f3f4f6;padding:.1rem .3rem;border-radius:4px}"
        ".meta{color:#6b7280;font-size:.9rem}")


def _inline(text: str) -> str:
    escaped = _html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def markdown_to_html(markdown: str) -> str:
    lines = markdown.splitlines()
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("# "):
            out.append(f"<h1>{_inline(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            out.append(f"<h2>{_inline(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            out.append(f"<h3>{_inline(stripped[4:])}</h3>")
        elif stripped.startswith("|") and i + 1 < len(lines) and set(lines[i + 1].replace("|", "").replace("-", "").replace(" ", "")) == set():
            header = [c.strip() for c in stripped.strip("|").split("|")]
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in header) + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in cells) + "</tr>")
                i += 1
            out.append("</tbody></table>")
            continue
        elif stripped.startswith("- "):
            out.append("<ul>")
            while i < len(lines) and lines[i].strip().startswith("- "):
                out.append(f"<li>{_inline(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("</ul>")
            continue
        else:
            out.append(f"<p>{_inline(stripped)}</p>")
        i += 1
    return "\n".join(out)


def render_html(title: str, markdown: str) -> str:
    body = markdown_to_html(markdown)
    return (f'<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{_html.escape(title)}</title>\n<style>{_CSS}</style>\n</head>\n'
            f'<body>\n{body}\n</body>\n</html>\n')
