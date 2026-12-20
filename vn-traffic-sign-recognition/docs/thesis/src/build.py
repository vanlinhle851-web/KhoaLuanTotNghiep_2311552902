# -*- coding: utf-8 -*-
"""Dựng báo cáo khóa luận VN-TSR trên biểu mẫu NTTU.

python -X utf8 build.py <template.docx> <out.docx>
Nội dung lấy từ content/*.md (cú pháp riêng, xem parse_blocks).
"""
import copy
import os
import re
import sys

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("VNTSR_ROOT") or os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # gốc repo (docs/thesis/src → ../../..)
FONT = "Times New Roman"
TEXT_W_CM = 21.0 - 3.5 - 2.0  # 15,5 cm

TITLE = ("NGHIÊN CỨU TỐI ƯU ĐA KIẾN TRÚC DEEP LEARNING TRONG HỆ THỐNG "
         "NHẬN DIỆN BIỂN BÁO GIAO THÔNG VIỆT NAM")
PH = {  # thông tin chưa biết: giữ dạng [..] và tô vàng để sinh viên điền
    "sv": "[HỌ VÀ TÊN SINH VIÊN]",
    "mssv": "[MSSV]",
    "gvhd": "[HỌC HÀM, HỌC VỊ, HỌ TÊN GVHD]",
    "khoa": "[KHÓA]",
    "nganh": "[NGÀNH / CHUYÊN NGÀNH]",
    "lop": "[LỚP]",
    "dt": "[SỐ ĐIỆN THOẠI]",
    "email": "[EMAIL]",
}


# ----------------------------------------------------------------- tiện ích XML
def set_font(run, size=None, bold=None, italic=None):
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(a), FONT)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic


def add_field(par, instr, placeholder=" ", size=None, bold=None):
    """Field phức: begin / instrText / separate / kết quả / end."""
    def mk(tag, **attrs):
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        return el
    r1 = par.add_run(); set_font(r1, size, bold)
    r1._r.append(mk("w:fldChar", **{"w:fldCharType": "begin", "w:dirty": "true"}))
    r2 = par.add_run(); set_font(r2, size, bold)
    it = mk("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "
    r2._r.append(it)
    r3 = par.add_run(); set_font(r3, size, bold)
    r3._r.append(mk("w:fldChar", **{"w:fldCharType": "separate"}))
    r4 = par.add_run(placeholder); set_font(r4, size, bold)
    r5 = par.add_run(); set_font(r5, size, bold)
    r5._r.append(mk("w:fldChar", **{"w:fldCharType": "end"}))


def set_cell_shading(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def set_table_borders(table, sz=4):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{edge}")
        b.set(qn("w:val"), "single"); b.set(qn("w:sz"), str(sz)); b.set(qn("w:space"), "0"); b.set(qn("w:color"), "000000")
        borders.append(b)
    tblpr.append(borders)


def set_cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        e = OxmlElement(f"w:{k}"); e.set(qn("w:w"), str(v)); e.set(qn("w:type"), "dxa"); mar.append(e)
    tblpr.append(mar)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trpr.append(h)


def cant_split(row):
    trpr = row._tr.get_or_add_trPr()
    c = OxmlElement("w:cantSplit"); c.set(qn("w:val"), "true"); trpr.append(c)


def text_of(el):
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def replace_par_text(p_el, segments):
    """Giữ run có hình/ngắt trang (bỏ chữ trong đó), xoá run chữ, thêm segments.
    segments: list (text, dict(bold=, size=, hl=, italic=, caps=))."""
    runs = list(p_el.iter(qn("w:r")))
    tmpl_rpr = None
    for r in runs:
        if r.find(qn("w:t")) is not None and tmpl_rpr is None and r.find(qn("w:rPr")) is not None:
            tmpl_rpr = copy.deepcopy(r.find(qn("w:rPr")))
    for r in runs:
        keep = r.find(".//" + qn("w:drawing")) is not None or r.find(qn("w:br")) is not None \
            or r.find(".//" + qn("w:pict")) is not None
        if keep:
            for t in r.findall(qn("w:t")):
                r.remove(t)
            for t in r.findall(qn("w:tab")):
                r.remove(t)
        else:
            r.getparent().remove(r)
    for text, fmt in segments:
        r = OxmlElement("w:r")
        rpr = copy.deepcopy(tmpl_rpr) if tmpl_rpr is not None else OxmlElement("w:rPr")
        for tag in ("w:highlight",):
            for e in rpr.findall(qn(tag)):
                rpr.remove(e)
        r.append(rpr)
        t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = text
        r.append(t)
        p_el.append(r)
        from docx.text.run import Run
        run = Run(r, None)
        set_font(run, fmt.get("size"), fmt.get("bold"), fmt.get("italic"))
        if fmt.get("hl"):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if fmt.get("caps") is not None:
            run.font.all_caps = fmt["caps"]


def ppr_set(p_el, page_break_before=None, keep_next=None):
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr"); p_el.insert(0, ppr)
    if page_break_before:
        e = OxmlElement("w:pageBreakBefore"); ppr.append(e)


# ----------------------------------------------------------------- styles
def ensure_style(doc, name, base="Normal", size=13, bold=False, italic=False, align=None,
                 before=0, after=6, line=1.5, first_indent=None, left_indent=None, keep_next=False,
                 outline=None, page_break=False, caps=False):
    styles = doc.styles
    try:
        st = styles[name]
    except KeyError:
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = styles[base] if base else None
    st.quick_style = True
    f = st.font; f.name = FONT; f.size = Pt(size); f.bold = bold; f.italic = italic; f.all_caps = caps
    f.color.rgb = RGBColor(0, 0, 0)
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    pf = st.paragraph_format
    pf.space_before = Pt(before); pf.space_after = Pt(after)
    pf.line_spacing = line
    if align is not None:
        pf.alignment = align
    if first_indent is not None:
        pf.first_line_indent = Cm(first_indent)
    if left_indent is not None:
        pf.left_indent = Cm(left_indent)
    pf.keep_with_next = keep_next
    pf.widow_control = True
    if page_break:
        pf.page_break_before = True
    ppr = st.element.get_or_add_pPr()
    for e in ppr.findall(qn("w:outlineLvl")):
        ppr.remove(e)
    if outline is not None:
        o = OxmlElement("w:outlineLvl"); o.set(qn("w:val"), str(outline)); ppr.append(o)
    return st


def toc_style(doc, name, indent_cm, bold=False):
    st = ensure_style(doc, name, size=13, bold=bold, line=1.3, after=2, left_indent=indent_cm,
                      align=WD_ALIGN_PARAGRAPH.LEFT)
    ppr = st.element.get_or_add_pPr()
    for e in ppr.findall(qn("w:tabs")):
        ppr.remove(e)
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab"); tab.set(qn("w:val"), "right"); tab.set(qn("w:leader"), "dot")
    tab.set(qn("w:pos"), str(int(TEXT_W_CM / 2.54 * 1440) - 10))
    tabs.append(tab); ppr.append(tabs)
    # thụt treo để dòng thứ hai của mục dài không chạy dưới số trang
    st.paragraph_format.right_indent = Cm(0.6)


def make_styles(doc):
    J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    ensure_style(doc, "Heading 1", size=14, bold=True, align=C, before=0, after=18, line=1.3,
                 keep_next=True, outline=0, page_break=True)
    ensure_style(doc, "Heading 2", size=13, bold=True, align=L, before=12, after=6, line=1.5,
                 keep_next=True, outline=1)
    ensure_style(doc, "Heading 3", size=13, bold=True, italic=True, align=L, before=6, after=6,
                 line=1.5, keep_next=True, outline=2)
    ensure_style(doc, "KL Body", size=13, align=J, after=6, line=1.5, first_indent=1.0)
    ensure_style(doc, "KL Bullet", size=13, align=J, after=3, line=1.5, left_indent=1.0)
    ensure_style(doc, "KL Bang", size=13, align=C, before=6, after=6, line=1.2, keep_next=True)
    ensure_style(doc, "KL Hinh", size=13, align=C, before=3, after=2, line=1.2)
    ensure_style(doc, "KL Nguon", size=11, italic=True, align=C, before=0, after=10, line=1.0)
    ensure_style(doc, "KL Pic", size=13, align=C, before=6, after=0, line=1.0, keep_next=True)
    ensure_style(doc, "KL Cell", size=11, align=L, before=1, after=1, line=1.0)
    ensure_style(doc, "KL Eq", size=13, align=C, before=3, after=3, line=1.3)
    ensure_style(doc, "KL Title", size=14, bold=True, align=C, before=0, after=18, line=1.3,
                 page_break=True)
    ensure_style(doc, "KL Ref", size=13, align=J, after=4, line=1.3, left_indent=1.0)
    ensure_style(doc, "KL Note", size=12, italic=True, align=L, after=6, line=1.3)
    toc_style(doc, "TOC 1", 0.0, bold=True)
    toc_style(doc, "TOC 2", 0.5)
    toc_style(doc, "TOC 3", 1.0)
    toc_style(doc, "TOC 9", 0.0)
    for n in ("TOC 1", "TOC 2", "TOC 3", "TOC 9"):
        st = doc.styles[n]
        st.paragraph_format.space_before = Pt(0)
        # Word chỉ nhận đây là kiểu dựng sẵn "toc N" khi tên viết thường; nếu không, Word tự tạo
        # "toc N" mặc định (Calibri, thụt lề riêng) và bỏ qua định dạng của mình khi cập nhật mục lục.
        st.element.name_val = n.lower()


# ----------------------------------------------------------------- inline markup
INLINE = re.compile(r"(\*\*.+?\*\*|_\{[^}]*\}|\^\{[^}]*\}|\*[^*\s][^*]*?\*|\{\{.+?\}\}|`[^`]+`)")


def add_inline(par, text, size=None, base_bold=False):
    for part in INLINE.split(text):
        if not part:
            continue
        bold, italic, hl, mono, sub, sup = base_bold, False, False, False, False, False
        if part.startswith("_{") and part.endswith("}"):
            inner = part[2:-1]
            for seg in re.split(r"(\*[^*]+\*)", inner):
                if not seg:
                    continue
                it = seg.startswith("*") and seg.endswith("*")
                r = par.add_run(seg[1:-1] if it else seg); set_font(r, size, None, it or None)
                r.font.subscript = True
            continue
        if part.startswith("^{") and part.endswith("}"):
            r = par.add_run(part[2:-1]); set_font(r, size); r.font.superscript = True
            continue
        if part.startswith("**") and part.endswith("**"):
            part, bold = part[2:-2], True
        elif part.startswith("{{") and part.endswith("}}"):
            part, hl = part[2:-2], True
        elif part.startswith("`") and part.endswith("`"):
            part, mono = part[1:-1], True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, italic = part[1:-1], True
        r = par.add_run(part)
        set_font(r, size, bold or None, italic or None)
        if hl:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if mono:
            r.font.name = "Consolas"
            rpr = r._r.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
            for a in ("w:ascii", "w:hAnsi", "w:cs"):
                rf.set(qn(a), "Consolas")
            r.font.size = Pt((size or 13) - 1.5)


# ----------------------------------------------------------------- nội dung
def parse_blocks(text):
    """Khối cách nhau bởi dòng trống. Loại khối:
    # / ## / ### tiêu đề · - gạch đầu dòng · 1) đánh số · TABLE[id]: tiêu đề | nguồn | w1,w2..
    · FIG[id]: đường dẫn | tiêu đề | nguồn | rộng_cm · EQ: công thức | (số) · NOTE: ghi chú tô vàng
    · PAGEBREAK · còn lại là đoạn văn (các dòng nối bằng dấu cách)."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.strip() == "":
            if cur:
                blocks.append(cur); cur = []
        else:
            cur.append(line.rstrip())
    if cur:
        blocks.append(cur)
    out = []
    for b in blocks:
        h = b[0]
        if h.startswith("### "):
            out.append(("h3", h[4:])); rest = b[1:]
        elif h.startswith("## "):
            out.append(("h2", h[3:])); rest = b[1:]
        elif h.startswith("# "):
            out.append(("h1", h[2:])); rest = b[1:]
        else:
            rest = b
        if not rest:
            continue
        h = rest[0]
        if h.startswith("TABLE["):
            m = re.match(r"TABLE\[(.*?)\]:\s*(.*)", h)
            parts = [x.strip() for x in m.group(2).split("|")]
            rows = []
            for ln in rest[1:]:
                cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                rows.append(cells)
            widths = [float(x) for x in parts[2].split(",")] if len(parts) > 2 and parts[2] else None
            out.append(("table", m.group(1), parts[0], parts[1] if len(parts) > 1 else "", widths, rows))
        elif h.startswith("FIG["):
            m = re.match(r"FIG\[(.*?)\]:\s*(.*)", h)
            parts = [x.strip() for x in m.group(2).split("|")]
            out.append(("fig", m.group(1), parts[0], parts[1], parts[2], float(parts[3]) if len(parts) > 3 else 15.0,
                        parts[4] if len(parts) > 4 else "w"))
        elif h.startswith("EQ:"):
            parts = [x.strip() for x in h[3:].split("|")]
            out.append(("eq", parts[0], parts[1]))
            if len(rest) > 1:
                out.append(("p", " ".join(rest[1:])))
        elif h.startswith("NOTE:"):
            out.append(("note", " ".join([h[5:].strip()] + rest[1:])))
        elif h.strip() == "PAGEBREAK":
            out.append(("pb",))
        elif h.startswith("- "):
            items, curi = [], None
            for ln in rest:
                if ln.startswith("- "):
                    if curi is not None:
                        items.append(curi)
                    curi = ln[2:]
                else:
                    curi += " " + ln.strip()
            items.append(curi)
            out.append(("ul", items))
        elif re.match(r"\d+\) ", h):
            items, curi = [], None
            for ln in rest:
                m = re.match(r"(\d+)\) (.*)", ln)
                if m:
                    if curi is not None:
                        items.append(curi)
                    curi = ln
                else:
                    curi += " " + ln.strip()
            items.append(curi)
            out.append(("ol", items))
        else:
            out.append(("p", " ".join(x.strip() for x in rest)))
    return out


class Numberer:
    def __init__(self):
        self.labels = {}

    def scan(self, chapters):
        for ch_no, blocks in chapters:
            t = f = e = 0
            for b in blocks:
                if b[0] == "table":
                    t += 1; self.labels[b[1]] = f"Bảng {ch_no}.{t}"
                elif b[0] == "fig":
                    f += 1; self.labels[b[1]] = f"Hình {ch_no}.{f}"

    def scan_cites(self, chapters):
        self.cites = {}

        def walk(x):
            if isinstance(x, str):
                for m in re.finditer(r"\[@([^\]]+)\]", x):
                    for k in m.group(1).split(","):
                        k = k.strip().lstrip("@")
                        if k not in self.cites:
                            self.cites[k] = len(self.cites) + 1
            elif isinstance(x, (list, tuple)):
                for y in x:
                    walk(y)
        for _, blocks in chapters:
            walk(blocks)

    def sub(self, text):
        def cite(m):
            ks = [k.strip().lstrip("@") for k in m.group(1).split(",")]
            return ", ".join(f"[{self.cites[k]}]" for k in ks)
        text = re.sub(r"\[@([^\]]+)\]", cite, text)

        def rep(m):
            key = m.group(1)
            if key not in self.labels:
                raise KeyError(f"nhãn chưa định nghĩa: {key}")
            return self.labels[key]
        return re.sub(r"\[\[(.+?)\]\]", rep, text)


def render(doc, blocks, num, ch_no):
    for b in blocks:
        kind = b[0]
        if kind == "h1":
            doc.add_paragraph(b[1], style="Heading 1")
        elif kind == "h2":
            doc.add_paragraph(b[1], style="Heading 2")
        elif kind == "h3":
            doc.add_paragraph(b[1], style="Heading 3")
        elif kind == "p":
            p = doc.add_paragraph(style="KL Body"); add_inline(p, num.sub(b[1]))
        elif kind == "note":
            p = doc.add_paragraph(style="KL Note"); add_inline(p, num.sub(b[1]).replace("{{", "").replace("}}", ""), size=12)
            for r_ in p.runs:
                r_.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif kind == "pb":
            p = doc.add_paragraph(); p.paragraph_format.page_break_before = True
        elif kind in ("ul", "ol"):
            for i, it in enumerate(b[1]):
                p = doc.add_paragraph(style="KL Bullet")
                p.paragraph_format.first_line_indent = Cm(-0.6)
                p.paragraph_format.left_indent = Cm(1.6)
                if kind == "ul":
                    add_inline(p, "–\t" + num.sub(it))
                else:
                    m = re.match(r"(\d+)\) (.*)", it)
                    add_inline(p, f"{m.group(1)})\t" + num.sub(m.group(2)))
                tabs = p.paragraph_format.tab_stops; tabs.add_tab_stop(Cm(1.6))
        elif kind == "eq":
            p = doc.add_paragraph(style="KL Eq")
            tabs = p.paragraph_format.tab_stops
            from docx.enum.text import WD_TAB_ALIGNMENT
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            tabs.add_tab_stop(Cm(TEXT_W_CM / 2), WD_TAB_ALIGNMENT.CENTER)
            tabs.add_tab_stop(Cm(TEXT_W_CM), WD_TAB_ALIGNMENT.RIGHT)
            r = p.add_run("\t"); set_font(r)
            add_inline(p, b[1])
            r = p.add_run("\t" + b[2]); set_font(r)
        elif kind == "table":
            _, key, title, source, widths, rows = b
            cap = doc.add_paragraph(style="KL Bang")
            r = cap.add_run(num.labels[key] + ". "); set_font(r, bold=True)
            add_inline(cap, num.sub(title))
            ncol = max(len(r_) for r_ in rows)
            tbl = doc.add_table(rows=len(rows), cols=ncol)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_borders(tbl); set_cell_margins(tbl)
            if not widths:
                lens = [max(len(re.sub(r"[*`{}]", "", r_[c])) if c < len(r_) else 0 for r_ in rows) for c in range(ncol)]
                lens = [min(max(L, 4), 40) for L in lens]
                widths = [L / sum(lens) * TEXT_W_CM for L in lens]
            else:
                s = sum(widths); widths = [w / s * TEXT_W_CM for w in widths]
            tbl.autofit = False
            for ri, row in enumerate(rows):
                tr = tbl.rows[ri]
                cant_split(tr)
                for ci in range(ncol):
                    cell = tr.cells[ci]
                    cell.width = Cm(widths[ci])
                    txt = row[ci] if ci < len(row) else ""
                    p = cell.paragraphs[0]; p.style = doc.styles["KL Cell"]
                    num_like = re.fullmatch(r"[−\-+]?[\d.,]+\s*%?|—|–", txt.strip()) is not None
                    if ri == 0:
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        add_inline(p, num.sub(txt), size=11, base_bold=True)
                        set_cell_shading(cell, "E7E6E6")
                    else:
                        if num_like:
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        add_inline(p, num.sub(txt), size=11)
                if ri == 0:
                    repeat_header(tr)
            # độ rộng cột ở tblGrid
            grid = tbl._tbl.tblGrid
            for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
                gc.set(qn("w:w"), str(int(w / 2.54 * 1440)))
            if source:
                p = doc.add_paragraph(style="KL Nguon"); add_inline(p, "(Nguồn: " + num.sub(source) + ")", size=11)
            else:
                doc.add_paragraph(style="KL Nguon")
        elif kind == "fig":
            _, key, path, title, source, width, mode = b
            full = path if os.path.isabs(path) else os.path.join(ROOT, path)
            if not os.path.exists(full):
                full = os.path.join(HERE, path)
            p = doc.add_paragraph(style="KL Pic")
            r = p.add_run()
            if mode == "h":
                r.add_picture(full, height=Cm(width))
            else:
                r.add_picture(full, width=Cm(width))
            cap = doc.add_paragraph(style="KL Hinh")
            r = cap.add_run(num.labels[key] + ". "); set_font(r, bold=True)
            add_inline(cap, num.sub(title))
            p = doc.add_paragraph(style="KL Nguon"); add_inline(p, "(Nguồn: " + num.sub(source) + ")", size=11)


# ----------------------------------------------------------------- dựng tài liệu
def main(tpl, out):
    doc = Document(tpl)
    body = doc.element.body
    els = list(body.iterchildren())
    assert text_of(els[156]).strip() == "LỜI CẢM ƠN", text_of(els[156])
    assert text_of(els[193]).strip().startswith("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN")
    final_sect = els[-1]
    assert final_sect.tag == qn("w:sectPr")

    make_styles(doc)

    # 1) bìa + bìa lót
    T = TITLE
    for base in (52, 86):
        replace_par_text(els[base], [("BỘ GIÁO DỤC VÀ ĐÀO TẠO", {})])
        replace_par_text(els[base + 2], [("KHOA CÔNG NGHỆ THÔNG TIN", {})])
        replace_par_text(els[base + 13], [])
        replace_par_text(els[base + 17], [(T, {"bold": True, "size": 16})])
        from docx.text.paragraph import Paragraph as _P
        _pf = _P(els[base + 17], None).paragraph_format
        _pf.first_line_indent = Cm(0); _pf.left_indent = Cm(0); _pf.right_indent = Cm(0)
        _P(els[base + 17], None).alignment = WD_ALIGN_PARAGRAPH.CENTER
        replace_par_text(els[base + 20], [])
        replace_par_text(els[base + 24], [("GIẢNG VIÊN HƯỚNG DẪN: ", {}), (PH["gvhd"], {"hl": True})])
        replace_par_text(els[base + 25], [("SINH VIÊN THỰC HIỆN: ", {}), (PH["sv"], {"hl": True})])
        replace_par_text(els[base + 26], [("MSSV: ", {}), (PH["mssv"], {"hl": True})])
        replace_par_text(els[base + 27], [("KHOÁ: ", {}), (PH["khoa"], {"hl": True})])
        replace_par_text(els[base + 28], [("NGÀNH/ CHUYÊN NGÀNH: ", {}), (PH["nganh"], {"hl": True})])
        replace_par_text(els[base + 33], [("Tp HCM, tháng ", {}), ("12", {"hl": True}), (" năm ", {}), ("2026", {"hl": True})])
        # căn giữa tên đề tài, bỏ tab thừa ở 2 dòng trống sau nó
        tp = els[base + 17]
        ppr = tp.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr"); tp.insert(0, ppr)
        for e in ppr.findall(qn("w:jc")):
            ppr.remove(e)
        jc = OxmlElement("w:jc"); jc.set(qn("w:val"), "center"); ppr.append(jc)
        for k in (18, 19):
            replace_par_text(els[base + k], [])

    # 2) nhiệm vụ
    replace_par_text(els[129], [("HỌ VÀ TÊN: ", {}), (PH["sv"], {"hl": True}), ("    MSSV: ", {}), (PH["mssv"], {"hl": True})])
    replace_par_text(els[130], [("CHUYÊN NGÀNH: ", {}), (PH["nganh"], {"hl": True}), ("    LỚP: ", {}), (PH["lop"], {"hl": True})])
    replace_par_text(els[131], [("Điện thoại: ", {}), (PH["dt"], {"hl": True}), ("    Email: ", {}), (PH["email"], {"hl": True})])
    replace_par_text(els[133], [("Tên đề tài: ", {}), ("Nghiên cứu tối ưu đa kiến trúc Deep Learning trong hệ thống nhận diện biển báo giao thông Việt Nam", {"bold": True})])
    replace_par_text(els[134], [("Giảng viên hướng dẫn: ", {}), (PH["gvhd"], {"hl": True})])
    tasks = [
        "Tìm hiểu bài toán phát hiện đối tượng và các họ kiến trúc: một giai đoạn (YOLO), hai giai đoạn (Faster R-CNN), Transformer (RT-DETR).",
        "Khảo sát, kiểm tra chất lượng bộ dữ liệu biển báo Việt Nam VNTS (52 lớp); xây dựng cách chia dữ liệu theo cảnh để chống rò rỉ.",
        "Xây dựng pipeline thực nghiệm tái lập được: cấu hình cố định, seed, nhật ký từng lần chạy, bộ đánh giá thống nhất (pycocotools).",
        "Fine-tune các kiến trúc có sẵn từ trọng số pretrained, so sánh có kiểm soát và kiểm chứng các giả thuyết về augmentation, kiến trúc, độ phân giải, cách chia dữ liệu.",
        "Phân tích lỗi theo lớp, theo kích thước biển; xuất mô hình (ONNX, OpenVINO) và đo độ trễ trên phần cứng phổ thông.",
        "Xây dựng ứng dụng web: nhận diện ảnh, so sánh kiến trúc, webcam thời gian thực, lịch sử, thống kê, quản trị mô hình, trang kết quả nghiên cứu.",
        "Kiểm thử tự động, rà soát bảo mật; viết tài liệu triển khai và báo cáo khóa luận.",
    ]
    for i, k in enumerate(range(136, 148)):
        if i < len(tasks):
            replace_par_text(els[k], [(tasks[i], {})])
        else:
            body.remove(els[k])
    replace_par_text(els[148], [("Thời gian thực hiện từ: ", {}), ("[NGÀY BẮT ĐẦU]", {"hl": True}), ("  đến: ", {}), ("[NGÀY KẾT THÚC]", {"hl": True})])

    # 3) xoá hướng dẫn đầu file (0..51) và các trang mẫu (230..324)
    for el in els[0:52]:
        body.remove(el)
    for el in els[230:325]:
        body.remove(el)

    # 4) lời cảm ơn: bỏ "(Mẫu)", ghi chú, khung nội dung mẫu
    body.remove(els[155]); body.remove(els[157])
    for el in els[158:193]:
        body.remove(el)
    ppr_set(els[156], page_break_before=True)
    if els[154].getparent() is not None:
        body.remove(els[154])  # đoạn chỉ có ngắt trang (đã thay bằng page_break_before)
    # khối nhận xét GVHD: tách ra, thêm lại sau lời cảm ơn + lời mở đầu
    nx = [el for el in els[193:218] if el.getparent() is not None]  # bỏ 12 đoạn trống cuối (đẩy sang trang trắng)
    for el in els[218:230]:
        assert text_of(el).strip() == "", text_of(el)
        if el.getparent() is not None:
            body.remove(el)
    body.remove(els[194])
    nx = [el for el in nx if el is not els[194]]
    for el in nx:
        body.remove(el)

    front = open(os.path.join(HERE, "content", "front.md"), encoding="utf-8").read()
    fb = front.split("\n=====\n")
    num0 = Numberer()
    for i, part in enumerate(fb):
        blocks = parse_blocks(part)
        for b in blocks:
            if b[0] == "h1":
                if i == 0:
                    continue  # tiêu đề LỜI CẢM ƠN đã có trong mẫu
                doc.add_paragraph(b[1], style="KL Title")
            elif b[0] == "p":
                p = doc.add_paragraph(style="KL Body"); add_inline(p, b[1])
                if b[1].startswith("TP. Hồ Chí Minh"):
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    p.paragraph_format.first_line_indent = Cm(0)
                    p.paragraph_format.space_before = Pt(12)
            elif b[0] == "right":
                pass
        if i == 0:
            p = doc.add_paragraph(style="KL Body"); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.first_line_indent = Cm(0)
            r = p.add_run("Sinh viên thực hiện"); set_font(r, italic=True)
            p = doc.add_paragraph(style="KL Body"); p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.first_line_indent = Cm(0)
            r = p.add_run(PH["sv"]); set_font(r, bold=True); r.font.highlight_color = WD_COLOR_INDEX.YELLOW

    # nhận xét GVHD + GVPB
    for el in nx:
        final_sect.addprevious(el)
    ppr_set(nx[0], page_break_before=True)
    clone = [copy.deepcopy(el) for el in nx]
    for el in clone:
        t = text_of(el)
        if t.strip().startswith("NHẬN XÉT CỦA GIẢNG VIÊN HƯỚNG DẪN"):
            replace_par_text(el, [("NHẬN XÉT CỦA GIẢNG VIÊN PHẢN BIỆN", {})])
        elif t.strip() == "Giảng viên hướng dẫn":
            replace_par_text(el, [("Giảng viên phản biện", {})])
        final_sect.addprevious(el)

    # 5) mục lục, danh mục
    doc.add_paragraph("MỤC LỤC", style="KL Title")
    p = doc.add_paragraph(); add_field(p, 'TOC \\o "1-3" \\h \\z \\u', "Nhấn F9 để cập nhật mục lục.")
    doc.add_paragraph("DANH MỤC CHỮ VIẾT TẮT", style="KL Title")
    abbr = [l.split("|") for l in open(os.path.join(HERE, "content", "abbr.txt"), encoding="utf-8").read().strip().splitlines()]
    abbr.sort(key=lambda r: r[0].strip().upper())
    tbl = doc.add_table(rows=len(abbr) + 1, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl); set_cell_margins(tbl)
    ws = [3.0, 6.0, 6.5]
    for ri, row in enumerate([["Chữ viết tắt", "Tiếng Anh", "Tiếng Việt"]] + abbr):
        cant_split(tbl.rows[ri])
        for ci in range(3):
            c = tbl.rows[ri].cells[ci]; c.width = Cm(ws[ci])
            p = c.paragraphs[0]; p.style = doc.styles["KL Cell"]
            add_inline(p, row[ci].strip(), size=12, base_bold=(ri == 0))
            if ri == 0:
                set_cell_shading(c, "E7E6E6"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if ri == 0:
            repeat_header(tbl.rows[ri])
    for gc, w in zip(tbl._tbl.tblGrid.findall(qn("w:gridCol")), ws):
        gc.set(qn("w:w"), str(int(w / 2.54 * 1440)))
    doc.add_paragraph("DANH MỤC BẢNG", style="KL Title")
    p = doc.add_paragraph(); add_field(p, 'TOC \\h \\z \\t "KL Bang,9"', "Nhấn F9 để cập nhật danh mục bảng.")
    doc.add_paragraph("DANH MỤC HÌNH", style="KL Title")
    p = doc.add_paragraph(); add_field(p, 'TOC \\h \\z \\t "KL Hinh,9"', "Nhấn F9 để cập nhật danh mục hình.")

    # ngắt section: hết phần đầu (số La Mã)
    sect_front = copy.deepcopy(final_sect)
    p = doc.add_paragraph(); p._p.get_or_add_pPr().append(sect_front)

    # 6) chương 1..5 + tài liệu tham khảo
    chapters = []
    for n in range(1, 6):
        txt = open(os.path.join(HERE, "content", f"ch{n}.md"), encoding="utf-8").read()
        chapters.append((n, parse_blocks(txt)))
    appx = parse_blocks(open(os.path.join(HERE, "content", "appendix.md"), encoding="utf-8").read())
    num = Numberer(); num.scan(chapters + [("PL", appx)]); num.scan_cites(chapters + [("PL", appx)])
    refs = {}
    for line in open(os.path.join(HERE, "content", "refs.txt"), encoding="utf-8").read().strip().splitlines():
        k, v = line.split("|", 1); refs[k.strip()] = v.strip()
    missing = [k for k in num.cites if k not in refs]
    assert not missing, f"thiếu tài liệu: {missing}"
    unused = [k for k in refs if k not in num.cites]
    if unused:
        print("CẢNH BÁO tài liệu chưa được trích:", unused)
    for n, blocks in chapters:
        render(doc, blocks, num, n)
    doc.add_paragraph("TÀI LIỆU THAM KHẢO", style="Heading 1")
    for k, n in sorted(num.cites.items(), key=lambda kv: kv[1]):
        p = doc.add_paragraph(style="KL Ref")
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))
        r = p.add_run(f"[{n}]\t"); set_font(r)
        add_inline(p, refs[k])

    sect_main = copy.deepcopy(final_sect)
    p = doc.add_paragraph(); p._p.get_or_add_pPr().append(sect_main)

    # 7) phụ lục
    render(doc, appx, num, "PL")

    # 8) section: A4, lề, số trang
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin, s.right_margin = Cm(3.5), Cm(2.0)
        s.top_margin, s.bottom_margin = Cm(2.5), Cm(3.0)
        s.header_distance, s.footer_distance = Cm(1.25), Cm(1.5)
        s.different_first_page_header_footer = False
    secs = doc.sections
    assert len(secs) == 4, len(secs)
    # bìa + bìa lót: giữ lề của mẫu gốc (trên/dưới 2 cm, trái 3 cm) để khung bìa vừa một trang
    secs[0].left_margin, secs[0].right_margin = Cm(3.0), Cm(2.0)
    secs[0].top_margin, secs[0].bottom_margin = Cm(2.0), Cm(2.0)

    def pgnum(sec, fmt, start=1):
        sp = sec._sectPr
        for e in sp.findall(qn("w:pgNumType")):
            sp.remove(e)
        e = OxmlElement("w:pgNumType")
        if fmt:
            e.set(qn("w:fmt"), fmt)
        e.set(qn("w:start"), str(start))
        # pgNumType phải đứng trước cols/docGrid... đặt sau pgMar cho hợp lệ
        pgmar = sp.find(qn("w:pgMar"))
        (pgmar.addnext(e) if pgmar is not None else sp.append(e))

    def clear_hf(part):
        for p in part.paragraphs:
            for r in list(p.runs):
                r._r.getparent().remove(r._r)
        for t in part.tables:
            t._tbl.getparent().remove(t._tbl)

    def page_footer(sec, prefix=""):
        # sectPr sao chép từ mẫu dùng chung một footerReference. Gỡ tham chiếu trực tiếp (giữ quan hệ cũ)
        # để python-docx không tái dùng rId đã xoá, rồi tạo phần chân trang riêng cho section này.
        for ref in sec._sectPr.findall(qn("w:footerReference")):
            sec._sectPr.remove(ref)
        f = sec.footer
        f.is_linked_to_previous = False
        clear_hf(f)
        p = f.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if prefix:
            r = p.add_run(prefix); set_font(r, 13)
        add_field(p, "PAGE", "1", size=13)

    for s in secs:
        s.header.is_linked_to_previous = False
        clear_hf(s.header)
    secs[0].footer.is_linked_to_previous = False
    clear_hf(secs[0].footer)
    page_footer(secs[1]); pgnum(secs[1], "lowerRoman", 1)
    page_footer(secs[2]); pgnum(secs[2], "decimal", 1)
    page_footer(secs[3], "PL"); pgnum(secs[3], "decimal", 1)
    for s in secs[1:]:
        s.header.is_linked_to_previous = True

    doc.core_properties.title = TITLE.capitalize()
    doc.core_properties.author = PH["sv"]
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
