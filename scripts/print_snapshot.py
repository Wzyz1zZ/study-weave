"""Plain-text, printable exports. Keep student answers out of raw LaTeX."""

import re
import subprocess
import sys
from pathlib import Path

from render_study_pdf import document_preamble, escape_tex


def typeset(md, loose=False):
    out = [document_preamble()]
    for line in md.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            out.append(r"\chaptertitle{" + escape_tex(line[2:]) + "}")
        elif line.startswith("## "):
            if line == "## 答案与解析":
                out.append(r"\clearpage")
            out.append(r"\section{" + escape_tex(line[3:]) + "}")
        elif match := re.match(r"^\*\*(A\d+)[.]\*\* (.+)", line):
            out.append(
                r"\Needspace{9\baselineskip}\textbf{"
                + escape_tex(match[1])
                + r".} "
                + escape_tex(match[2])
                + r"\par"
            )
        elif line == "<!-- space -->":
            if loose:
                out.append(r"\vspace*{24mm}")
        else:
            out.append(escape_tex(line) + r"\par")
    return "\n".join(out) + r"\end{document}" + "\n"


def print_snapshot(root):
    made = []
    for f in sorted(Path(root).rglob("*.md")):
        if f.stem not in ("知识清单", "备考计划", "本轮练习", "错题本"):
            continue
        md = f.read_text(encoding="utf8")
        layouts = ["紧凑版", "宽松版"] if f.stem == "本轮练习" else [""]
        for layout in layouts:
            name = f.stem + layout
            tex = f.with_name(name + ".tex")
            pdf = f.parent.parent / (name + ".pdf")
            tex.write_text(typeset(md, layout == "宽松版"), encoding="utf8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("compile_study_pdf.py")),
                    str(tex),
                    str(pdf),
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode:
                raise ValueError("PDF 排版失败，已保留文本。" + result.stderr[-750:])
            made.append(str(pdf))
    return made
