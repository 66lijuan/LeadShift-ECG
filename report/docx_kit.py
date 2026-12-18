# -*- coding: utf-8 -*-
"""python-docx 排版辅助：中文字体、三线表、图题、页眉页脚、自动目录。"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BODY_CN = "宋体"
BODY_EN = "Times New Roman"
HEAD_CN = "黑体"


def set_run_font(run, cn=BODY_CN, en=BODY_EN, size=None, bold=None, color=None):
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor(*color)
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    rfonts.set(qn("w:eastAsia"), cn)


def _spacing(p, line=1.5, before=0, after=0):
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)


def init_document():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.3), Cm(2.3)
    sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.5)
    sec.header_distance, sec.footer_distance = Cm(1.5), Cm(1.5)

    st = doc.styles["Normal"]
    st.font.name = BODY_EN
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_CN)
    st.paragraph_format.line_spacing = 1.3
    st.paragraph_format.space_after = Pt(0)

    spec = {"Heading 1": (16, 18, 12), "Heading 2": (14, 12, 6), "Heading 3": (12, 8, 4)}
    for name, (size, before, after) in spec.items():
        s = doc.styles[name]
        s.font.name = BODY_EN
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_CN)
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.line_spacing = 1.35
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.first_line_indent = Pt(0)
    return doc


def header_footer(doc, header_text):
    sec = doc.sections[0]
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run(header_text)
    set_run_font(r, cn=BODY_CN, size=9, color=(110, 110, 110))
    pPr = hp._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "BFBFBF")
    borders.append(bottom)
    pPr.append(borders)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = fp.add_run("— ")
    set_run_font(r1, size=9, color=(110, 110, 110))
    run = fp.add_run()
    set_run_font(run, size=9, color=(110, 110, 110))
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    r2 = fp.add_run(" —")
    set_run_font(r2, size=9, color=(110, 110, 110))


def enable_update_fields(doc):
    """打开文档时由 Word 自动刷新目录与页码。"""
    settings = doc.settings.element
    for el in settings.findall(qn("w:updateFields")):
        settings.remove(el)
    el = OxmlElement("w:updateFields")
    el.set(qn("w:val"), "true")
    settings.append(el)


def add_toc(doc, title="目  录"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title)
    set_run_font(r, cn=HEAD_CN, size=16, bold=True)
    p.paragraph_format.space_after = Pt(16)

    p = doc.add_paragraph()
    _spacing(p, 1.5)
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-2" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "（在此处右键选择“更新域”，或按 Ctrl+A 后 F9，即可生成目录）"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def body(doc, text, indent=True, size=10.5, line=1.3, before=0, after=0, align=None,
         bold_prefix=None):
    p = doc.add_paragraph()
    _spacing(p, line, before, after)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align is None else align
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    if bold_prefix:
        r = p.add_run(bold_prefix)
        set_run_font(r, cn=HEAD_CN, size=size, bold=True)
    r = p.add_run(text)
    set_run_font(r, size=size)
    return p


def h(doc, text, level):
    p = doc.add_heading(level=level)
    r = p.add_run(text)
    set_run_font(r, cn=HEAD_CN, size={1: 16, 2: 14, 3: 12}[level], bold=True,
                 color=(0, 0, 0))
    return p


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph()
    _spacing(p, 1.25, 0, 2)
    p.paragraph_format.left_indent = Pt(size * 2.2)
    p.paragraph_format.first_line_indent = Pt(-size * 2.2)
    if text[0] not in "（(①②③④⑤⑥":
        r = p.add_run("·\u2002")
        set_run_font(r, size=size)
    r = p.add_run(text)
    set_run_font(r, size=size)
    return p


def caption(doc, text, size=10.5, before=2, after=10):
    p = doc.add_paragraph()
    _spacing(p, 1.15, before, after)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    set_run_font(r, cn=BODY_CN, size=size, bold=True)
    return p


def figure(doc, path, width_cm=14.6):
    p = doc.add_paragraph()
    _spacing(p, 1.0, 8, 0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width_cm))
    return p


def _cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge, sz in (("top", top), ("bottom", bottom)):
        if sz:
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(sz))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "000000")
            borders.append(el)
    tcPr.append(borders)


def _cell_shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def table(doc, header, rows, widths, caption_text=None, font_size=9, first_col_left=False,
          header_shade="F2F2F2", note=None):
    if caption_text:
        p = doc.add_paragraph()
        _spacing(p, 1.15, 10, 3)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        r = p.add_run(caption_text)
        set_run_font(r, cn=BODY_CN, size=10.5, bold=True)

    n_cols = len(header)
    total = sum(widths)
    if total > 16.0:
        widths = [w * 16.0 / total for w in widths]
    t = doc.add_table(rows=1 + len(rows), cols=n_cols)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)

    for j, w in enumerate(widths):
        t.columns[j].width = Cm(w)
        for row in t.rows:
            row.cells[j].width = Cm(w)

    def fill(cell, text, bold=False, align=None):
        cell.text = ""
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.1
        p.alignment = align or WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(str(text))
        set_run_font(r, size=font_size, bold=bold)

    hdr = t.rows[0]
    for j, text in enumerate(header):
        fill(hdr.cells[j], text, bold=True)
        _cell_shade(hdr.cells[j], header_shade)
        _cell_borders(hdr.cells[j], top=12, bottom=6)
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.LEFT if (first_col_left and j == 0) else None
            fill(t.rows[i + 1].cells[j], text, align=align)
            if i == len(rows) - 1:
                _cell_borders(t.rows[i + 1].cells[j], bottom=12)
    if len(rows) <= 6:
        for row in t.rows[:-1]:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True

    trPr = t.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trPr.append(tbl_header)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        cant.set(qn("w:val"), "true")
        trPr.append(cant)
    if note:
        p = doc.add_paragraph()
        _spacing(p, 1.1, 3, 10)
        r = p.add_run(note)
        set_run_font(r, cn=BODY_CN, size=9, color=(70, 70, 70))
    else:
        p = doc.add_paragraph()
        _spacing(p, 1.0, 0, 6)
    return t


def page_break(doc):
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


def formula(doc, segs, number=None):
    """按“（文本, 是否下标）”序列排一个居中公式。"""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _spacing(p, 1.25, 4, 4)
    for text, sub in segs:
        r = p.add_run(text)
        if sub:
            r.font.subscript = True
        set_run_font(r, size=11)
    if number:
        r = p.add_run("        (" + str(number) + ")")
        set_run_font(r, size=11)
    return p
