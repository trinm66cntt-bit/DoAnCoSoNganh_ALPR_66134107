"""
Unified 4-Chapter Academic Report Builder for ALPR-NTU (Do An Co So Nganh - 66134107).
Generates reports/BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx matching NTU 4-chapter
template & A4 typography with Wave-3.2 advisor compliance, calibrated figure heights,
compact 10.5pt single-spaced Appendices A/B/C, and strict lexical/Gate-5 self-auditing.
"""

from __future__ import annotations

import io
import re
import sys
import zipfile
from pathlib import Path
from typing import List, Optional, Sequence

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import report_content_data as rcd  # noqa: E402

OUT_DOCX = ROOT / "reports" / "BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx"
SAMPLE_DOCX = Path(r"C:\Users\ADMIN\Downloads\Baocao_65130306.docx")
DIAG_DIR = ROOT / "reports" / "diagrams"
UI_DIR = ROOT / "reports" / "ui_screenshots"
MASKED_DIR = ROOT / "reports" / "masked_screenshots"

BLACK = RGBColor(0, 0, 0)
FONT_NAME = "Times New Roman"

BM_COUNTER = 0
FIGURE_REGISTRY: List[tuple[str, str]] = []
TABLE_REGISTRY: List[tuple[str, str]] = []


def attach_bookmark(p, prefix: str) -> str:
    global BM_COUNTER
    BM_COUNTER += 1
    bm_name = f"{prefix}_{BM_COUNTER:03d}"
    bm_id = str(BM_COUNTER)
    bm_start = OxmlElement("w:bookmarkStart")
    bm_start.set(qn("w:id"), bm_id)
    bm_start.set(qn("w:name"), bm_name)
    bm_end = OxmlElement("w:bookmarkEnd")
    bm_end.set(qn("w:id"), bm_id)
    p._p.insert(0, bm_start)
    p._p.append(bm_end)
    return bm_name


def populate_index_list(doc: Document, anchor_p, entries: Sequence[tuple[str, str]], size_pt: float = 10.5) -> None:
    """Insert right-aligned dotted-tab live PAGEREF lines right before anchor_p, then remove anchor_p."""
    anchor_el = anchor_p._p
    for bm_name, caption_text in entries:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.0)
        p.paragraph_format.line_spacing = 1.03

        pPr = p._p.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), "9072")  # 16.0 cm exact printable width
        tabs.append(tab)
        pPr.append(tabs)

        r_txt = p.add_run(caption_text + "\t")
        style_run(r_txt, size_pt=size_pt, bold=False)
        append_complex_field(p, f"PAGEREF {bm_name} \\h", placeholder="1", size_pt=size_pt, bold=False)
        anchor_el.addprevious(p._p)

    anchor_el.getparent().remove(anchor_el)


# Gate-5 + Wave-3.2 strict audit regexes
RAW_PLATE_RE = re.compile(r"\b\d{2}[A-Z]{1,2}-\d{3}\.\d{2}\b|\b\d{2}[A-Z]\d?-\d{4,5}\b")
ZERO_PT_RE = re.compile(
    "(?i)("
    "khung\\s+ch\u00e8n\\s+h\u00ecnh|"
    "khung\\s+ch\u1edd\\s+d\u00e1n\\s+s\u01a1\\s+\u0111\u1ed3|"
    "h\u01b0\u1edbng\\s+d\u1eabn\\s+(?:ch\u00e8n\\s+h\u00ecnh|v\u1ebd)|"
    "\\[\\s*ch\u00e8n\\s+h\u00ecnh|"
    "\\[\\s*khung\\s+ch\u1edd|"
    "\\[\\s*h\u00ecnh\\s*\\d|"
    "\\[\\s*insert\\b|"
    "<td\\s+colspan=|"
    "\\+={10,}\\+|"
    "testdataset_200anh|"
    "200/200\\s+\u1ea3nh|"
    "th\u1ea7y\\s+r\u1ea1ng|"
    "b\u1ea1n\\s+c\u00f3\\s+mu\u1ed1n\\s+m\u00ecnh|"
    "vi\u1ebft\\s+th\u00eam\\s+g\u00ec\\s+kh\u00f4ng|"
    "c\u1ea7n\\s+m\u00ecnh\\s+h\u1ed7\\s+tr\u1ee3|"
    "hy\\s+v\u1ecdng\\s+t\u00e0i\\s+li\u1ec7u"
    ")"
)
STYLE_DRIFT_RE = re.compile(
    "(?i)("
    "c\u1ed9ng\\s+h\u00f2a\\s+x\u00e3\\s+h\u1ed9i|"
    "k\u00ednh\\s+g\u1eedi\\b|"
    "\\bc\u1ed1t\\s+l\u00f5i\\b|"
    "\\bho\u00e0n\\s+to\u00e0n\\b|"
    "\\btuy\u1ec7t\\s+\u0111\u1ed1i\\b|"
    "\\btr\u1ecdng\\s+t\u00e2m\\b|"
    "\\bsi\u00eau\\s+g\u1ecdn\\b|"
    "\\bs\u00e2u\\s+s\u1eafc\\b|"
    "\\bto\u00e0n\\s+di\u1ec7n\\b|"
    "\\bt\u1ed1i\\s+\u01b0u\\s+g\u1ed1c\\b|"
    "\\bnghi\u00eam\\s+t\u00fac\\b|"
    "\\bm\u1ea1nh\\b|"
    "\\bclahe\\b|"
    "xera/v\u00e0o|"
    "\\.net\\s*8/9|"
    "lichsusuabiensoscontroller|"
    "trg_nhatkyvaora_kiemtrasucchuavapccc|"
    "ix_nhatkyvaora_bienso_thoigian|"
    "manualfix|"
    "18\\s+ch\u1ee9c\\s+n\u0103ng\\s+l\u00e1|"
    "l\u01b0\u1ee3ng\\s+t\u1eed\\s+h\u00f3a|"
    "t\u1ed1i\\s+\u01b0u\\s+\u0111\u1ed3\\s+th\u1ecb|"
    "thanh\\s+ghi\\s+(?:nh\u1ecb\\s+ph\u00e2n|varbinary)|"
    "l\u1edbp\\s+m\u1eb7t\\s+ti\u1ec1n|"
    "softmax|"
    "compact\\s+convolutional\\s+transformer|"
    "b\u1ea5t\\s+bi\u1ebfn\\s+h\u00ecnh\\s+h\u1ecdc|"
    "ma\\s+tr\u1eadn\\s+\u0111\u1ed3ng\\s+nh\u1ea5t|"
    "bi\u1ebfn\\s+\u0111\u1ed5i\\s+phi\\s+tuy\u1ebfn|"
    "nhi\u1ec5u\\s+c\u1ea3m\\s+bi\u1ebfn|"
    "\\bm\u00f4\\s+ph\u1ecfng\\b|"
    "\u2014"
    ")"
)


def extract_ntu_logo_bytes() -> bytes:
    """Read NTU logo word/media/image1.png in memory from TA sample without copying sample to repo."""
    if not SAMPLE_DOCX.is_file():
        raise FileNotFoundError(f"Sample report not found at {SAMPLE_DOCX}")
    with zipfile.ZipFile(SAMPLE_DOCX, "r") as zf:
        return zf.read("word/media/image1.png")


def force_rpr_times_black(rPr, size_pt: Optional[float] = None, bold: Optional[bool] = None, italic: Optional[bool] = None) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if qn(theme_attr) in rFonts.attrib:
            del rFonts.attrib[qn(theme_attr)]

    color = rPr.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        rPr.append(color)
    color.set(qn("w:val"), "000000")
    for c_attr in ("w:themeColor", "w:themeTint", "w:themeShade"):
        if qn(c_attr) in color.attrib:
            del color.attrib[qn(c_attr)]

    u_el = rPr.find(qn("w:u"))
    if u_el is not None:
        u_el.set(qn("w:val"), "none")

    if size_pt is not None:
        val = str(int(round(size_pt * 2)))
        for tag in ("w:sz", "w:szCs"):
            el = rPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set(qn("w:val"), val)

    if bold is not None:
        for tag in ("w:b", "w:bCs"):
            el = rPr.find(qn(tag))
            if bold:
                if el is None:
                    rPr.append(OxmlElement(tag))
            elif el is not None:
                rPr.remove(el)

    if italic is not None:
        for tag in ("w:i", "w:iCs"):
            el = rPr.find(qn(tag))
            if italic:
                if el is None:
                    rPr.append(OxmlElement(tag))
            elif el is not None:
                rPr.remove(el)


def style_run(run, size_pt: float = 13.0, bold: bool = False, italic: bool = False) -> None:
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    run.font.underline = False
    force_rpr_times_black(run._r.get_or_add_rPr(), size_pt=size_pt, bold=bold, italic=italic)


def style_code_run(run, size_pt: float = 9.5, bold: bool = False) -> None:
    code_font = "Consolas"
    run.font.name = code_font
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = False
    run.font.color.rgb = BLACK
    run.font.underline = False
    rPr = run._r.get_or_add_rPr()
    force_rpr_times_black(rPr, size_pt=size_pt, bold=bold, italic=False)
    rFonts = rPr.find(qn("w:rFonts"))
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), code_font)


def apply_picture_border_05pt(run) -> None:
    """Attach a crisp native 0.5pt (6350 EMU) #000000 solid border to pic:spPr of an inline picture."""
    PIC_NS = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
    A_NS = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for spPr in run._r.iter(f"{PIC_NS}spPr"):
        for old_ln in list(spPr.findall(f"{A_NS}ln")):
            spPr.remove(old_ln)
        spPr.append(
            parse_xml(
                '<a:ln w="6350" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
                "</a:ln>"
            )
        )


def apply_a4_section_geometry(section) -> None:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    sectPr = section._sectPr
    for bdr in list(sectPr.findall(qn("w:pgBorders"))):
        sectPr.remove(bdr)


def set_section_page_numbering(section, fmt: Optional[str], start: Optional[int], show_footer: bool) -> None:
    apply_a4_section_geometry(section)
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False

    for p in section.header.paragraphs:
        p.text = ""
    for p in section.footer.paragraphs:
        p.text = ""

    sectPr = section._sectPr
    for old_pg in list(sectPr.findall(qn("w:pgNumType"))):
        sectPr.remove(old_pg)

    if fmt is not None or start is not None:
        pgNum = OxmlElement("w:pgNumType")
        if fmt is not None:
            pgNum.set(qn("w:fmt"), fmt)
        if start is not None:
            pgNum.set(qn("w:start"), str(start))
        sectPr.append(pgNum)

    if show_footer:
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(0)
        fp.paragraph_format.space_after = Pt(0)
        fp.paragraph_format.first_line_indent = Cm(0)
        append_complex_field(fp, "PAGE", placeholder="1", size_pt=12.0, bold=False)


def configure_document_styles(doc: Document) -> None:
    styles_el = doc.styles.element
    docDefaults = styles_el.find(qn("w:docDefaults"))
    if docDefaults is not None:
        rPrDef = docDefaults.find(qn("w:rPrDefault"))
        if rPrDef is not None:
            rPr = rPrDef.find(qn("w:rPr"))
            if rPr is None:
                rPr = OxmlElement("w:rPr")
                rPrDef.append(rPr)
            force_rpr_times_black(rPr, size_pt=13.0)

    def ensure_para_style(
        name: str,
        size_pt: float,
        bold: bool = False,
        italic: bool = False,
        space_before: float = 0.0,
        space_after: float = 2.0,
        line_spacing: float = 1.15,
        first_indent_cm: float = 0.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        keep_with_next: bool = False,
    ):
        if name in doc.styles:
            st = doc.styles[name]
        else:
            st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.font.name = FONT_NAME
        st.font.size = Pt(size_pt)
        st.font.bold = bold
        st.font.italic = italic
        st.font.color.rgb = BLACK
        force_rpr_times_black(st.element.get_or_add_rPr(), size_pt=size_pt, bold=bold, italic=italic)
        pf = st.paragraph_format
        pf.alignment = align
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)
        pf.line_spacing = line_spacing
        pf.first_line_indent = Cm(first_indent_cm)
        pf.keep_with_next = keep_with_next
        return st

    ensure_para_style("Normal", 13.0, bold=False, space_before=0, space_after=2.0, line_spacing=1.16, first_indent_cm=0.0)
    ensure_para_style("Heading 1", 14.0, bold=True, space_before=2, space_after=5, line_spacing=1.18, align=WD_ALIGN_PARAGRAPH.CENTER, keep_with_next=True)
    ensure_para_style("Heading 2", 13.5, bold=True, space_before=5.5, space_after=2.5, line_spacing=1.16, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
    ensure_para_style("Heading 3", 13.0, bold=True, space_before=4, space_after=1.5, line_spacing=1.15, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
    ensure_para_style("Heading 4", 13.0, bold=True, italic=True, space_before=2.5, space_after=1, line_spacing=1.12, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
    ensure_para_style("List Bullet", 13.0, bold=False, space_before=0, space_after=1.4, line_spacing=1.11, align=WD_ALIGN_PARAGRAPH.JUSTIFY)

    ensure_para_style("FigureCaption", 11.0, bold=False, italic=True, space_before=1, space_after=3, line_spacing=1.06, align=WD_ALIGN_PARAGRAPH.CENTER)
    ensure_para_style("TableCaption", 11.0, bold=True, italic=False, space_before=2.5, space_after=1, line_spacing=1.06, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)

    ensure_para_style("TOC 1", 11.0, bold=True, space_before=1, space_after=0.5, line_spacing=1.02, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc2 = ensure_para_style("TOC 2", 10.5, bold=False, space_before=0, space_after=0.3, line_spacing=1.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc2.paragraph_format.left_indent = Cm(0.45)
    toc3 = ensure_para_style("TOC 3", 10.5, bold=False, space_before=0, space_after=0.3, line_spacing=1.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc3.paragraph_format.left_indent = Cm(0.90)
    ensure_para_style("table of figures", 10.5, bold=False, space_before=0, space_after=0.8, line_spacing=1.03, align=WD_ALIGN_PARAGRAPH.LEFT)

    if "Hyperlink" in doc.styles:
        hl = doc.styles["Hyperlink"]
    else:
        hl = doc.styles.add_style("Hyperlink", WD_STYLE_TYPE.CHARACTER)
    hl.font.name = FONT_NAME
    hl.font.color.rgb = BLACK
    hl.font.underline = False
    rPr_hl = hl.element.get_or_add_rPr()
    force_rpr_times_black(rPr_hl)
    u_el = rPr_hl.find(qn("w:u"))
    if u_el is None:
        u_el = OxmlElement("w:u")
        rPr_hl.append(u_el)
    u_el.set(qn("w:val"), "none")


def append_complex_field(p, instr_text: str, placeholder: str = "", size_pt: float = 12.0, bold: bool = False) -> None:
    r_begin = p.add_run()
    style_run(r_begin, size_pt=size_pt, bold=bold)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    fld_begin.set(qn("w:dirty"), "true")
    r_begin._r.append(fld_begin)

    r_instr = p.add_run()
    style_run(r_instr, size_pt=size_pt, bold=bold)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instr_text} "
    r_instr._r.append(instr)

    r_sep = p.add_run()
    style_run(r_sep, size_pt=size_pt, bold=bold)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fld_sep)

    if placeholder:
        r_val = p.add_run(placeholder)
        style_run(r_val, size_pt=size_pt, bold=bold)

    r_end = p.add_run()
    style_run(r_end, size_pt=size_pt, bold=bold)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fld_end)


def enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        uf = OxmlElement("w:updateFields")
        uf.set(qn("w:val"), "true")
        settings.append(uf)
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat")
        settings.append(compat)
    for cs in list(compat.findall(qn("w:compatSetting"))):
        if cs.get(qn("w:name")) == "compatibilityMode":
            compat.remove(cs)
    cs15 = OxmlElement("w:compatSetting")
    cs15.set(qn("w:name"), "compatibilityMode")
    cs15.set(qn("w:uri"), "http://schemas.microsoft.com/office/word")
    cs15.set(qn("w:val"), "15")
    compat.append(cs15)


def add_cover_or_subcover(doc: Document, logo_bytes: bytes, is_subcover: bool = False) -> None:
    def add_centered_line(text: str, size_pt: float, bold: bool = False, before: float = 0, after: float = 2):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        style_run(r, size_pt=size_pt, bold=bold)
        return p

    add_centered_line("BỘ GIÁO DỤC VÀ ĐÀO TẠO", 14.0, bold=False, before=6, after=2)
    add_centered_line("TRƯỜNG ĐẠI HỌC NHA TRANG", 15.0, bold=True, before=0, after=2)
    add_centered_line("KHOA CÔNG NGHỆ THÔNG TIN", 14.0, bold=True, before=0, after=20)

    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(6)
    p_logo.paragraph_format.space_after = Pt(22)
    p_logo.paragraph_format.first_line_indent = Cm(0)
    r_logo = p_logo.add_run()
    r_logo.add_picture(io.BytesIO(logo_bytes), width=Cm(3.3))

    add_centered_line("BÁO CÁO ĐỒ ÁN CƠ SỞ NGÀNH", 16.0, bold=True, before=10, after=8)
    # Two distinct centered lines so XML concatenation NEVER produces "XERA/VÀO"
    add_centered_line("XÂY DỰNG HỆ THỐNG", 15.0, bold=True, before=0, after=2)
    add_centered_line("NHẬN DIỆN BIỂN SỐ XE RA/VÀO CỔNG (ALPR)", 15.0, bold=True, before=0, after=26)

    meta_rows = [
        ("Học phần:", "Đồ án Cơ sở ngành Công nghệ Thông tin"),
        ("Giảng viên hướng dẫn:", "ThS. Trần Viết Thi"),
        ("Sinh viên thực hiện:", "Nguyễn Minh Trí"),
        ("Mã số sinh viên:", "66134107"),
        ("Lớp:", "66.CNTT-3"),
    ]
    tbl = doc.add_table(rows=len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
            "</w:tblBorders>"
        )
    )
    widths = [Cm(5.2), Cm(7.6)]
    for r_idx, (k, v) in enumerate(meta_rows):
        row = tbl.rows[r_idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate((k, v)):
            cell = row.cells[c_idx]
            cell.width = widths[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.first_line_indent = Cm(0)
            run = p.add_run(val)
            style_run(run, size_pt=13.5, bold=(c_idx == 1 or (is_subcover and c_idx == 1)))

    add_centered_line("Khánh Hòa, tháng 12/2026", 14.0, bold=True, before=72, after=0)


def add_h1(doc: Document, text: str, page_break_before: bool = False) -> None:
    if page_break_before:
        doc.add_page_break()
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=14.5, bold=True)


def add_h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(5.5)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=13.5, bold=True)


def add_h3(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=13.0, bold=True)


def add_p(
    doc: Document,
    text: str,
    indent: bool = True,
    size_pt: float = 13.0,
    line_spacing: float = 1.16,
    italic: bool = False,
) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(0.8) if indent else Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2.0)
    p.paragraph_format.line_spacing = line_spacing
    r = p.add_run(text)
    style_run(r, size_pt=size_pt, italic=italic)


def add_bullet(doc: Document, lead_bold: str, rest: str, size_pt: float = 13.0, line_spacing: float = 1.15) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1.8)
    p.paragraph_format.line_spacing = line_spacing
    if lead_bold:
        rb = p.add_run(lead_bold)
        style_run(rb, size_pt=size_pt, bold=True)
    rr = p.add_run(rest)
    style_run(rr, size_pt=size_pt, bold=False)


def add_appendix_subh(doc: Document, text: str) -> None:
    """Bold subsection heading inside Appendices (uses Normal style so main TOC stays compact on 1 page)."""
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(5.0)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.12
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=12.0, bold=True)


def add_code_box(doc: Document, code_text: str, title: Optional[str] = None, keep_together: bool = False) -> None:
    """Render a clean 0.5pt-bordered academic code/CLI block in Consolas 9.5pt #000000."""
    if title:
        pt = doc.add_paragraph(style="Normal")
        pt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pt.paragraph_format.first_line_indent = Cm(0)
        pt.paragraph_format.space_before = Pt(4.0)
        pt.paragraph_format.space_after = Pt(1.5)
        pt.paragraph_format.line_spacing = 1.10
        pt.paragraph_format.keep_with_next = True
        rt = pt.add_run(title)
        style_run(rt, size_pt=11.5, bold=True)

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="9072" w:type="dxa"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )
    row = tbl.rows[0]
    if keep_together:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = row.cells[0]
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="9072" w:type="dxa"/>'))
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))
    tcMar = OxmlElement("w:tcMar")
    for side, dxa in (("top", "55"), ("bottom", "55"), ("left", "115"), ("right", "95")):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), dxa)
        m.set(qn("w:type"), "dxa")
        tcMar.append(m)
    tcPr.append(tcMar)

    raw_lines = code_text.strip("\r\n").splitlines()
    cell.text = ""
    first_para = True
    prev_p = None
    for ln in raw_lines:
        if not ln.strip():
            if prev_p is not None:
                prev_p.paragraph_format.space_after = Pt(2.5)
            continue
        p = cell.paragraphs[0] if first_para else cell.add_paragraph(style="Normal")
        first_para = False
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.02
        r = p.add_run(ln)
        style_code_run(r, size_pt=9.5)
        prev_p = p


def add_bw_table(
    doc: Document,
    caption: Optional[str],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths_cm: Optional[Sequence[float]] = None,
    font_pt: float = 10.5,
    compact_appendix: bool = False,
    appendix_readable: bool = False,
    register_in_lot: bool = True,
) -> None:
    if caption:
        cap_p = doc.add_paragraph(style="TableCaption")
        cap_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap_p.paragraph_format.first_line_indent = Cm(0)
        cap_p.paragraph_format.space_before = Pt(1.5 if compact_appendix else 3.5)
        cap_p.paragraph_format.space_after = Pt(0.5 if compact_appendix else 1.5)
        cap_p.paragraph_format.keep_with_next = True
        rc = cap_p.add_run(caption)
        style_run(rc, size_pt=11.0 if compact_appendix else 11.5, bold=True)
        if register_in_lot:
            bm_tbl = attach_bookmark(cap_p, "_TblRef")
            TABLE_REGISTRY.append((bm_tbl, caption))

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tbl.autofit = False

    tblPr = tbl._tbl.tblPr
    for old_l in list(tblPr.findall(qn("w:tblLayout"))):
        tblPr.remove(old_l)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    if col_widths_cm:
        dxa_cols = [int(round(w * 567)) for w in col_widths_cm]
        total_dxa = sum(dxa_cols)
        for old_w in list(tblPr.findall(qn("w:tblW"))):
            tblPr.remove(old_w)
        tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
        old_grid = tbl._tbl.find(qn("w:tblGrid"))
        if old_grid is not None:
            tbl._tbl.remove(old_grid)
        new_grid = OxmlElement("w:tblGrid")
        for dxa_w in dxa_cols:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(dxa_w))
            new_grid.append(gc)
        tblPr.addnext(new_grid)
    for old_b in list(tblPr.findall(qn("w:tblBorders"))):
        tblPr.remove(old_b)
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )

    if appendix_readable:
        pad_v = "20"
        pad_h = "55"
        cell_ls = 1.10
        cell_sp = 0.2
    elif compact_appendix:
        pad_v = "0"
        pad_h = "28"
        cell_ls = 0.94
        cell_sp = 0.0
    else:
        pad_v = "16"
        pad_h = "50"
        cell_ls = 1.02
        cell_sp = 0.2

    def format_cell(cell, val: str, is_hdr: bool, width_cm: Optional[float], center_col: bool):
        tcPr = cell._tc.get_or_add_tcPr()
        if width_cm is not None:
            for old_cw in list(tcPr.findall(qn("w:tcW"))):
                tcPr.remove(old_cw)
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(round(width_cm * 567))}" w:type="dxa"/>'))
        for sh in list(tcPr.findall(qn("w:shd"))):
            tcPr.remove(sh)
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))

        tcMar = OxmlElement("w:tcMar")
        for side, dxa in (("top", pad_v), ("bottom", pad_v), ("left", pad_h), ("right", pad_h)):
            m = OxmlElement(f"w:{side}")
            m.set(qn("w:w"), dxa)
            m.set(qn("w:type"), "dxa")
            tcMar.append(m)
        tcPr.append(tcMar)

        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or center_col) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(cell_sp)
        p.paragraph_format.space_after = Pt(cell_sp)
        p.paragraph_format.line_spacing = cell_ls
        r = p.add_run(val)
        style_run(r, size_pt=font_pt, bold=is_hdr)

    hdr_row = tbl.rows[0]
    trPr_h = hdr_row._tr.get_or_add_trPr()
    trPr_h.append(OxmlElement("w:cantSplit"))
    trPr_h.append(OxmlElement("w:tblHeader"))
    for c_idx, h_text in enumerate(headers):
        w_cm = col_widths_cm[c_idx] if col_widths_cm else None
        format_cell(hdr_row.cells[c_idx], h_text, is_hdr=True, width_cm=w_cm, center_col=True)

    for r_idx, row_vals in enumerate(rows, start=1):
        row = tbl.rows[r_idx]
        trPr = row._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row_vals):
            w_cm = col_widths_cm[c_idx] if col_widths_cm else None
            is_short_code = c_idx == 0 and len(val) <= 8
            format_cell(row.cells[c_idx], val, is_hdr=False, width_cm=w_cm, center_col=is_short_code)


def add_figure(
    doc: Document,
    image_path: Path,
    caption: str,
    height_cm: float = 7.2,
    max_width_cm: float = 15.2,
) -> None:
    if not image_path.is_file():
        raise FileNotFoundError(f"Missing visual asset: {image_path}")
    with Image.open(image_path) as im:
        px_w, px_h = im.size
    aspect = px_w / max(1, px_h)
    final_h = height_cm
    final_w = final_h * aspect
    if final_w > max_width_cm:
        final_w = max_width_cm
        final_h = final_w / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(3)
    p_img.paragraph_format.space_after = Pt(1)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(image_path), width=Cm(round(final_w, 2)), height=Cm(round(final_h, 2)))

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(3.5)
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=11.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def add_ui_single_figure(
    doc: Document,
    image_path: Path,
    caption: str,
    width_cm: float = 13.4,
) -> None:
    """Render a primary operational Web UI screenshot centered at readable single-column width with a clean 0.5pt border."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Missing UI asset: {image_path}")
    with Image.open(image_path) as im:
        px_w, px_h = im.size
    aspect = px_w / max(1, px_h)
    final_w = width_cm
    final_h = final_w / aspect

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(3.5)
    p_img.paragraph_format.space_after = Pt(1.5)
    p_img.paragraph_format.keep_with_next = True
    r_pic = p_img.add_run()
    r_pic.add_picture(str(image_path), width=Cm(round(final_w, 2)), height=Cm(round(final_h, 2)))
    apply_picture_border_05pt(r_pic)

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(4.0)
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=11.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def add_paired_ui_figures(doc: Document, pair_specs: Sequence[tuple[Path, str]]) -> None:
    """Place pairs of compact secondary Web UI screenshots side-by-side at 7.5cm width each with a clean 0.5pt border."""
    for idx in range(0, len(pair_specs), 2):
        chunk = pair_specs[idx : idx + 2]
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tblPr = tbl._tbl.tblPr
        for old_b in list(tblPr.findall(qn("w:tblBorders"))):
            tblPr.remove(old_b)
        tblPr.append(
            parse_xml(
                f'<w:tblBorders {nsdecls("w")}>'
                '<w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                '<w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                '<w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                '<w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                '<w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                '<w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
                "</w:tblBorders>"
            )
        )
        row = tbl.rows[0]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, (img_path, caption) in enumerate(chunk):
            if not img_path.is_file():
                raise FileNotFoundError(f"Missing UI asset: {img_path}")
            with Image.open(img_path) as im:
                px_w, px_h = im.size
            aspect = px_w / max(1, px_h)
            w_cm = 7.5
            h_cm = w_cm / aspect
            if h_cm > 7.4:
                h_cm = 7.4
                w_cm = h_cm * aspect

            cell = row.cells[c_idx]
            cell.width = Cm(8.0)
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))
            tcMar = OxmlElement("w:tcMar")
            for side, dxa in (("top", "20"), ("bottom", "20"), ("left", "36"), ("right", "36")):
                m = OxmlElement(f"w:{side}")
                m.set(qn("w:w"), dxa)
                m.set(qn("w:type"), "dxa")
                tcMar.append(m)
            tcPr.append(tcMar)

            p_img = cell.paragraphs[0]
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.first_line_indent = Cm(0)
            p_img.paragraph_format.space_before = Pt(2)
            p_img.paragraph_format.space_after = Pt(1)
            p_img.paragraph_format.keep_with_next = True
            r_pic = p_img.add_run()
            r_pic.add_picture(str(img_path), width=Cm(round(w_cm, 2)), height=Cm(round(h_cm, 2)))
            apply_picture_border_05pt(r_pic)

            p_cap = cell.add_paragraph(style="FigureCaption")
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.first_line_indent = Cm(0)
            p_cap.paragraph_format.space_before = Pt(1)
            p_cap.paragraph_format.space_after = Pt(2)
            p_cap.paragraph_format.line_spacing = 1.05
            rc = p_cap.add_run(caption)
            style_run(rc, size_pt=10.5, italic=True)
            bm_fig = attach_bookmark(p_cap, "_FigRef")
            FIGURE_REGISTRY.append((bm_fig, caption))


def add_masked_grid_figure(doc: Document, img_paths: Sequence[Path], caption: str) -> None:
    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tblPr = tbl._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )
    labels = [
        "(a) Mẫu kiểm thử 01 (đã che biển số)",
        "(b) Mẫu kiểm thử 02 (đã che biển số)",
        "(c) Mẫu kiểm thử 03 (đã che biển số)",
        "(d) Mẫu kiểm thử 04 (đã che biển số)",
    ]
    for idx, img_p in enumerate(img_paths[:4]):
        r, c = divmod(idx, 2)
        row = tbl.rows[r]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        cell = row.cells[c]
        cell.width = Cm(7.6)
        tcPr = cell._tc.get_or_add_tcPr()
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFFFFF"/>'))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(1)
        p.add_run().add_picture(str(img_p), width=Cm(5.1))
        p_sub = cell.add_paragraph()
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.first_line_indent = Cm(0)
        p_sub.paragraph_format.space_before = Pt(0.5)
        p_sub.paragraph_format.space_after = Pt(2)
        rs = p_sub.add_run(labels[idx])
        style_run(rs, size_pt=10.0, italic=True)

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(3.5)
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=11.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def build_front_matter(doc: Document) -> tuple:
    sec_front = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_numbering(sec_front, fmt="lowerRoman", start=2, show_footer=True)

    p_toc_title = doc.add_paragraph(style="Normal")
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.first_line_indent = Cm(0)
    p_toc_title.paragraph_format.space_before = Pt(2)
    p_toc_title.paragraph_format.space_after = Pt(6)
    rt = p_toc_title.add_run("MỤC LỤC")
    style_run(rt, size_pt=14.5, bold=True)

    p_toc_field = doc.add_paragraph(style="Normal")
    p_toc_field.paragraph_format.first_line_indent = Cm(0)
    append_complex_field(p_toc_field, 'TOC \\o "1-3" \\h \\z \\u', placeholder="(Mục lục tự động cập nhật qua Microsoft Word)")

    add_h1(doc, "DANH MỤC HÌNH ẢNH", page_break_before=True)
    p_lof_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "DANH MỤC BẢNG", page_break_before=True)
    p_lot_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "PHẦN MỞ ĐẦU", page_break_before=True)
    for para in rcd.PREFACE_PARAGRAPHS:
        add_p(doc, para)

    return p_lof_anchor, p_lot_anchor


def build_chapter_1(doc: Document) -> None:
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_numbering(sec_body, fmt="decimal", start=1, show_footer=True)

    add_h1(doc, "CHƯƠNG 1. TỔNG QUAN", page_break_before=False)

    add_h2(doc, "1.1. Lý do chọn đề tài")
    add_p(
        doc,
        "Tại các trường đại học quy mô lớn như Trường Đại học Nha Trang, hệ thống bãi xe phục vụ hàng nghìn lượt "
        "xe mô tô, xe máy điện và xe ô tô mỗi ngày. Khảo sát quy trình kiểm soát thủ công tại các cổng ra vào cho "
        "thấy sáu nhóm bất cập về tốc độ thông hành, an ninh phương tiện và an toàn phòng cháy chữa cháy (PCCC): "
        "(1) ùn tắc giờ giao ca sáng, trưa khi dừng xe kiểm tra thẻ mất 8 đến 15 giây/lượt; (2) thiếu đối sánh chống "
        "quay vòng lượt (Anti-Passback) và đối chiếu biển số với loại xe, màu sơn; (3) lưu hành song song biển 5 số "
        "(Thông tư 58/2020/TT-BCA), biển định danh (Thông tư 24/2023/TT-BCA) và biển 4 số cũ dưới ánh sáng phức tạp; "
        "(4) xe điện tăng nhanh nhưng chưa có bộ đếm riêng theo định mức trần PCCC từng khu vực; (5) thiếu vết kiểm "
        "toán số hóa khi bảo vệ xử lý biển số bẩn, che khuất; và (6) chi phí đầu tư cao nếu trang bị cổng RFID kèm máy trạm GPU rời.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_1_PAIN_POINTS["caption"],
        rcd.TABLE_1_1_PAIN_POINTS["headers"],
        rcd.TABLE_1_1_PAIN_POINTS["rows"],
        rcd.TABLE_1_1_PAIN_POINTS["widths"],
        font_pt=10.5,
    )
    add_p(
        doc,
        "Từ sáu bất cập trên (Bảng 1.1), việc xây dựng hệ thống nhận diện biển số xe ra/vào cổng (ALPR) chạy trên "
        "CPU phổ thông kết hợp quản trị giao dịch trên hệ quản trị cơ sở dữ liệu quan hệ là thiết thực và phù hợp "
        "với phạm vi đồ án cơ sở ngành Công nghệ Thông tin.",
    )

    add_h2(doc, "1.2. Mục tiêu của đề tài")
    add_h3(doc, "1.2.1. Mục tiêu chung")
    add_p(
        doc,
        "Xây dựng hệ thống phần mềm kiểm soát phương tiện qua cổng bằng hình ảnh camera, kết nối đồng bộ giữa dịch "
        "vụ nhận diện trên CPU, cơ sở dữ liệu quan hệ chuẩn hóa và ứng dụng Web quản trị phân quyền theo vai trò.",
    )
    add_h3(doc, "1.2.2. Mục tiêu cụ thể")
    add_bullet(
        doc,
        "Xác định bài toán ảnh/video và ràng buộc thực tế (CLO1): ",
        "Tiếp nhận ảnh tĩnh (.jpg, .png) và video cổng (.mp4, .avi, .mov), trích xuất chuỗi biển số chuẩn hóa theo "
        "Thông tư 58/2020/TT-BCA và Thông tư 24/2023/TT-BCA, thời điểm qua cổng, ảnh toàn cảnh, ảnh cắt biển số và "
        "kết quả đối sánh dưới 04 điều kiện ngày, đêm, nghiêng, bẩn hoặc che khuất.",
    )
    add_bullet(
        doc,
        "Thiết kế mô-đun AI, nhật ký CSDL 3NF và giao diện tra cứu biển số, thời gian (CLO2): ",
        "Thiết kế tầng Python 3.11 FastAPI theo 06 giao diện trừu tượng (ABC); xây dựng CSDL DB_NhanDienBienSo trên "
        "MS SQL Server 2025 (08 bảng 3NF/BCNF, 04 chỉ mục B+Tree, 03 Trigger, 47 SP, 03 UDF) và giao diện Web tra cứu "
        "theo biển số (chính xác hoặc mờ Levenshtein) kết hợp khoảng thời gian.",
    )
    add_bullet(
        doc,
        "Hiện thực pipeline, kiểm thử theo điều kiện ảnh, sửa thủ công và hướng dẫn sử dụng (CLO3): ",
        "Tích hợp AlprWebMvc (.NET 10, EF Core 10, RBAC 3 vai trò) với ONNX Runtime CPU (< 60 ms/ảnh) và bộ lọc phiên "
        "video PlateSessionCooldownFilter (21/21 unit tests); tổ chức bộ ảnh kiểm thử 04 điều kiện đo CER và độ trễ; "
        "cài đặt sửa biển số thủ công phím tắt Alt+1..3 lưu vết kiểm toán và biên soạn hướng dẫn vận hành tại Phụ lục 3.",
    )
    add_bullet(
        doc,
        "Trình bày báo cáo đúng biểu mẫu và phân tích phản biện lỗi OCR, giới hạn hậu xử lý (CLO4): ",
        "Biên soạn báo cáo 04 chương theo biểu mẫu quy định chung của Khoa Công nghệ Thông tin, Trường Đại học Nha Trang; "
        "phân tích định lượng lỗi nhận dạng OCR cùng miền ký tự và chỉ rõ giới hạn của bước hậu xử lý FSM qua 60 lượt đo "
        "Ablation cùng 05 ca biên thực tế.",
    )

    add_h2(doc, "1.3. Đối tượng và phạm vi nghiên cứu")
    add_h3(doc, "1.3.1. Đối tượng nghiên cứu")
    add_p(
        doc,
        "Đề tài nghiên cứu: (1) quy chuẩn biển số xe cơ giới dân sự Việt Nam 1 dòng và 2 dòng theo Thông tư 58/2020/TT-BCA "
        "và Thông tư 24/2023/TT-BCA; (2) giải thuật tiền xử lý ảnh, suy luận ONNX trên CPU và hậu xử lý chuỗi gần đúng; "
        "(3) chuẩn hóa CSDL quan hệ 3NF/BCNF, chỉ mục vật lý B+Tree, Trigger, Stored Procedure và kiến trúc ASP.NET Core MVC (.NET 10).",
    )
    add_h3(doc, "1.3.2. Phạm vi đề tài")
    add_p(
        doc,
        "Hệ thống giải quyết bài toán kiểm soát và đối sánh xe tại làn cổng bằng hình ảnh camera, không sử dụng thẻ từ RFID. "
        "Phạm vi nhận diện gồm biển số xe mô tô, xe máy điện và xe ô tô dân sự phổ biến tại trường học, kèm quy trình chuyển "
        "nhân viên trực cổng hậu kiểm đối với biển số bị che khuất hoặc biển số nước ngoài. Hệ thống chưa kết nối mạch rơ-le "
        "thanh chắn barrier phần cứng và chưa tích hợp thanh toán phí gửi xe.",
    )

    add_h2(doc, "1.4. Phương pháp nghiên cứu và lựa chọn công nghệ")
    add_h3(doc, "1.4.1. Phương pháp nghiên cứu")
    add_p(
        doc,
        "Đề tài áp dụng bốn phương pháp: (1) tổng hợp quy định pháp lý và giáo trình các học phần cơ sở ngành CNTT để lập "
        "tập quy tắc nghiệp vụ; (2) phân tích thiết kế có cấu trúc (BFD, DFD 3 mức, CDM Merise, ERD vật lý) kết hợp thiết "
        "kế OOP 06 giao diện ABC; (3) thực nghiệm đối chứng Ablation bật/tắt từng mô-đun trên tập nhãn kiểm soát; và "
        "(4) phân tích phản biện các ca biên quang học để xác định giới hạn của OCR và hậu xử lý.",
    )
    add_h3(doc, "1.4.2. Lựa chọn công nghệ và đối sánh hệ quản trị cơ sở dữ liệu")
    add_p(
        doc,
        "Hệ thống sử dụng ASP.NET Core MVC (.NET 10) và Entity Framework Core 10 tại cổng 5000, dịch vụ Python 3.11 FastAPI "
        "chạy ONNX Runtime CPU tại cổng 8000, cùng hệ quản trị cơ sở dữ liệu Microsoft SQL Server 2025 Standard Developer "
        "Edition (17.0.1000.7). Về mặt kiến trúc lưu trữ, chỉ mục rowstore B-Tree trên SQL Server 2025 được cài đặt vật lý "
        "dưới dạng cây B+ (B+Tree): các trang gốc và trang trung gian chỉ giữ khóa định hướng tìm kiếm, còn tầng trang lá "
        "liên kết kép lưu con trỏ bản ghi kèm các cột phủ khai báo qua mệnh đề INCLUDE, kết hợp được với Filtered Index "
        "(mệnh đề WHERE) để rút gọn chiều cao và dung lượng cây chỉ mục. Bảng 1.2 đối sánh kiến trúc giữa MS SQL Server 2025 "
        "với MySQL 8.x, MongoDB và SQLite 3 trên năm tiêu chí kỹ thuật của bài toán cổng kiểm soát.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_2_DBMS_COMPARISON["caption"],
        rcd.TABLE_1_2_DBMS_COMPARISON["headers"],
        rcd.TABLE_1_2_DBMS_COMPARISON["rows"],
        rcd.TABLE_1_2_DBMS_COMPARISON["widths"],
        font_pt=10.0,
    )
    add_p(doc, rcd.DBMS_CONCLUSION_PARAGRAPH)

    add_h2(doc, "1.5. Ý nghĩa thực tiễn và dự toán chi phí triển khai (BOM)")
    add_p(
        doc,
        "Hệ thống duy trì thời gian nhận diện trung bình dưới 60 ms/ảnh trên CPU và hỗ trợ sửa tay qua phím tắt dưới 3 giây, "
        "giúp giảm ùn tắc giờ cao điểm và cung cấp số liệu giám sát trần xe điện PCCC trực quan cho bộ phận an ninh. Nhờ không "
        "phụ thuộc cổng từ RFID và card GPU rời, chi phí dự toán cho một cụm cổng hai làn (Bảng 1.3) vào khoảng 14,7 triệu đồng.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_3_BOM["caption"],
        rcd.TABLE_1_3_BOM["headers"],
        rcd.TABLE_1_3_BOM["rows"],
        rcd.TABLE_1_3_BOM["widths"],
        font_pt=10.5,
    )

    add_h2(doc, "1.6. Bố cục đồ án")
    add_p(
        doc,
        "Ngoài Phần mở đầu, Tài liệu tham khảo và ba Phụ lục (Phụ lục 1 từ điển dữ liệu 08 bảng CSDL, Phụ lục 2 quy ước thủ tục lưu trữ kèm trích dẫn T-SQL và Phụ lục 3 hướng dẫn "
        "cài đặt, vận hành), nội dung chính của báo cáo gồm 04 chương: Chương 1 trình bày tổng quan bài toán, mục tiêu, phạm "
        "vi, lựa chọn công nghệ và dự toán; Chương 2 trình bày cơ sở lý thuyết về ASP.NET Core MVC (.NET 10), EF Core 10, "
        "chuẩn hóa 3NF/BCNF, cấu trúc B+Tree trên SQL Server 2025, phương pháp OOP và các giải thuật xử lý ảnh, chuỗi; "
        "Chương 3 trình bày phân tích thiết kế hệ thống (BFD 15 chức năng lá, Use-case, DFD 3 mức, CDM, ERD, OOP Big-O, giao "
        "diện Web) cùng kết quả thực nghiệm Ablation và phản biện 05 ca biên; Chương 4 tổng kết kết quả, hạn chế và hướng phát triển.",
    )


def build_chapter_2(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT", page_break_before=True)

    add_h2(doc, "2.1. Kiến trúc ASP.NET Core MVC (.NET 10) và Razor Views")
    add_p(
        doc,
        "ASP.NET Core MVC (.NET 10) tổ chức ứng dụng Web theo ba thành phần tách biệt gồm Model, View và Controller (học phần "
        "SOT355). Tầng Model biểu diễn thực thể dữ liệu và ràng buộc kiểm tra hợp lệ; tầng View dựng giao diện HTML phía máy "
        "chủ bằng Razor Views (.cshtml) kết hợp Bootstrap 5 và thư viện biểu đồ Chart.js lưu cục bộ (học phần SOT347); tầng "
        "Controller tiếp nhận yêu cầu HTTP, kiểm tra Cookie xác thực SHA-256 và điều phối luồng nghiệp vụ.",
    )
    add_p(
        doc,
        "Trong kiến trúc hệ thống ALPR (Hình 2.1), máy chủ Kestrel của AlprWebMvc lắng nghe tại http://127.0.0.1:5000. Khi "
        "nhân viên tải ảnh tĩnh hoặc video qua biểu mẫu multipart/form-data, lớp AlprAiClient chuyển luồng dữ liệu sang dịch "
        "vụ Python 3.11 FastAPI tại http://127.0.0.1:8000 (POST /api/v1/recognize cho ảnh tĩnh, POST /api/v1/recognize-video "
        "cho video cổng), giải mã ảnh cắt Base64 lưu thành tệp JPEG trong wwwroot/uploads/plates rồi ghi giao dịch đối sánh "
        "xuống MS SQL Server 2025.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_2_1_KienTrucHeThong.png",
        "Hình 2.1. Kiến trúc tổng thể hệ thống nhận diện biển số xe ra/vào cổng (ALPR) kết nối .NET 10, Python AI và SQL Server 2025",
        height_cm=6.6,
    )

    add_h2(doc, "2.2. Cơ chế truy cập dữ liệu lai Entity Framework Core 10 và SqlDataReader")
    add_p(
        doc,
        "Tầng dữ liệu của AlprWebMvc kết hợp lớp AppDbContext (Entity Framework Core 10) với trình đọc tuần tự SqlDataReader "
        "(Microsoft.Data.SqlClient). Các thao tác danh sách, chi tiết, thêm, sửa, xóa trên 06 phân hệ danh mục, đăng nhập và "
        "tra cứu vết hậu kiểm đều gọi Stored Procedure qua FromSqlRaw và ExecuteSqlRawAsync kèm tham số SqlParameter định kiểu "
        "để phòng chống SQL Injection. Với các thủ tục trả về nhiều tập kết quả có cấu trúc cột khác nhau trong một lần gọi "
        "(như sp_ThongKeKhungGioQuaTaiVaPCCC và sp_PhatHienXeRaVaoBatThuong), hệ thống dùng SqlDataReader cùng NextResultAsync "
        "để đọc tuần tự từng bảng kết quả với chi phí bộ nhớ thấp (Bảng 2.1).",
    )
    add_bw_table(
        doc,
        rcd.TABLE_2_1_DATA_ACCESS["caption"],
        rcd.TABLE_2_1_DATA_ACCESS["headers"],
        rcd.TABLE_2_1_DATA_ACCESS["rows"],
        rcd.TABLE_2_1_DATA_ACCESS["widths"],
        font_pt=10.5,
    )

    add_h2(doc, "2.3. Chuẩn hóa 3NF/BCNF, chỉ mục vật lý B+Tree và bảo toàn dữ liệu trên MS SQL Server 2025")
    add_p(
        doc,
        "Theo lý thuyết cơ sở dữ liệu quan hệ (học phần INS330), lược đồ R đạt dạng chuẩn 3NF khi đã đạt 2NF và không có thuộc "
        "tính không khóa nào phụ thuộc bắc cầu vào khóa chính; chặt hơn, R đạt dạng chuẩn Boyce-Codd (BCNF) khi mọi phụ thuộc "
        "hàm không tầm thường X -> Y đều có vế trái X là siêu khóa. Việc khai báo khóa chính PRIMARY KEY cùng ràng buộc UNIQUE "
        "cho mọi khóa ứng viên giúp lược đồ thỏa mãn đồng thời 3NF và BCNF.",
    )
    add_p(
        doc,
        "Trên MS SQL Server 2025 (17.0.1000.7, học phần INS339), bốn cơ chế vật lý đảm bảo hiệu năng và tính toàn vẹn cho cổng "
        "kiểm soát gồm: (1) chỉ mục rowstore B-Tree được tổ chức vật lý theo cấu trúc cây B+ (B+Tree), trong đó các nút nội bộ "
        "chỉ lưu khóa dẫn đường còn tầng nút lá liên kết hai chiều lưu địa chỉ dòng và các cột phủ INCLUDE (Covering Index) giúp "
        "truy xuất O(log D) không cần đọc ngược bảng gốc, kết hợp Filtered Index (mệnh đề WHERE) chỉ lập chỉ mục trên tập bản ghi "
        "hiệu lực; (2) AFTER Trigger trên sự kiện FOR INSERT, UPDATE truy cập hai bảng ảo tập hợp inserted và deleted ngay trong "
        "giao dịch để kiểm tra sức chứa và gọi ROLLBACK TRAN khi vi phạm; (3) Stored Procedure và hàm UDF lưu kế hoạch thực thi "
        "biên dịch sẵn; và (4) phân quyền RBAC qua ROLE, GRANT và lệnh cấm ưu tiên phủ quyết DENY.",
    )

    add_h2(doc, "2.4. Phương pháp lập trình hướng đối tượng (OOP) và thiết kế giao diện trừu tượng ABC")
    add_p(
        doc,
        "Lập trình hướng đối tượng (OOP, học phần SOT331) là một phương pháp lập trình tổ chức phần mềm xoay quanh các đối tượng "
        "kết hợp dữ liệu trạng thái và hành vi xử lý, không phải tên của một ngôn ngữ lập trình cụ thể. Phương pháp này dựa trên "
        "bốn tính chất: trừu tượng hóa (tách đặc tả giao diện khỏi cài đặt), đóng gói (ẩn trạng thái nội bộ), kế thừa (tái sử dụng "
        "lớp cơ sở) và đa hình (thực thi hành vi riêng của từng lớp dẫn xuất qua cùng một giao diện).",
    )
    add_p(
        doc,
        "Vận dụng mô-đun abc.ABC trong Python 3.11, dịch vụ AI định nghĩa 06 giao diện trừu tượng: IVideoFrameBuffer (đệm khung "
        "hình), ISessionFilter (gộp phiên xe theo thời gian trễ), IPlateDetector (định vị biển số và trích màu xe), "
        "IPlatePreprocessor (tiền xử lý và phân loại điều kiện ảnh), IPlateOcrEngine (nhận dạng ký tự) và IPlatePostProcessor "
        "(chuẩn hóa FSM biển Việt Nam và gợi ý mờ). Lớp điều phối AlprGatePipeline nhận các đối tượng thực thi qua hàm khởi tạo, "
        "cho phép hoán đổi hoặc kiểm thử đơn vị từng thành phần độc lập.",
    )

    add_h2(doc, "2.5. Nhận diện biển số trên ONNX Runtime CPU và các giải thuật xử lý ảnh, chuỗi tự cài đặt")
    add_p(
        doc,
        "Để duy trì độ trễ dưới 60 ms/ảnh trên máy trạm không có GPU rời, dịch vụ AI sử dụng ONNX Runtime CPU nạp trực tiếp hai "
        "tệp trọng số định dạng ONNX huấn luyện sẵn: mô hình phát hiện biển số yolo-v9-t-384-license-plate-end2end (đầu vào "
        "384x384, ~7,4 MB) và mô hình nhận dạng ký tự cct-xs-v2-global-model thuộc thư viện fast-alpr (~3,2 MB, đọc trực tiếp cả "
        "biển 1 dòng và biển 2 dòng). Kết nối quanh hai mô hình này là các cấu trúc dữ liệu và giải thuật cơ sở ngành (SOT320, "
        "INS326, INS335) tự cài đặt trong mã nguồn:",
    )
    add_bullet(
        doc,
        "Bộ đệm vòng dung lượng 1 (FrameRingBuffer) và Bộ lọc gộp phiên (PlateSessionCooldownFilter): ",
        "FrameRingBuffer giữ 1 ô tham chiếu bảo vệ bằng threading.Lock, ghi đè O(1) để luôn lấy khung hình mới nhất. "
        "PlateSessionCooldownFilter dùng bảng băm lưu biển số trong cửa sổ 7,0 giây kết hợp gộp mờ Levenshtein <= 1 ký tự "
        "để giữ lại bản đọc có độ tin cậy cao nhất cho mỗi lượt xe.",
    )
    add_bullet(
        doc,
        "Độ chồng lấp IoU, Tham lam Greedy NMS và Phân loại màu sơn HSV: ",
        "YoloOnnxPlateDetector tự cài đặt compute_iou và greedy_nms (ngưỡng tin cậy 0,35; ngưỡng IoU 0,45; độ phức tạp "
        "O(M log M + M^2)) để khử khung trùng lặp. Hàm extract_core_hsv_color lấy mẫu vùng thân xe phía trên biển số, chuyển "
        "sang không gian màu HSV và lấy trung vị ba kênh H, S, V phân thành 7 nhóm màu sơn phục vụ đối sánh lớp 3.",
    )
    add_bullet(
        doc,
        "Phương sai Laplacian, Nắn nghiêng chiếu ngang biên Canny và Bảng tra Gamma LUT 256 mức: ",
        "PlatePreprocessor đo độ sắc nét bằng toán tử đạo hàm bậc hai Laplacian cv2.Laplacian(gray, cv2.CV_64F).var(), so sánh "
        "độ chênh sáng của từng điểm ảnh với 4 điểm ảnh lân cận (trên, dưới, trái, phải); khi phương sai < 55,0, ảnh được gắn "
        "nhãn mờ nhòe (DieuKienAnh = 5). Hàm deskew_plate dò biên Canny(50, 150), xoay thử 10 góc (-15..+15 độ, bước 3 độ) và "
        "chỉ xoay ảnh khi phương sai tổng chiếu ngang tăng trên 12% so với góc 0 độ. Với ảnh thiếu sáng (DieuKienAnh = 2) hoặc "
        "lóa sáng (DieuKienAnh = 3), hệ thống tra mảng tĩnh Gamma LUT 256 mức tính sẵn (gamma = 0,60 hoặc 1,55) theo thời gian O(1)/điểm ảnh.",
    )
    add_bullet(
        doc,
        "Máy trạng thái hữu hạn vị trí (Positional FSM) và Quy hoạch động Levenshtein: ",
        "VnPlateFsmPostProcessor duyệt chuỗi 7 đến 9 ký tự: ép chữ số tại mã tỉnh (11..99), lọc 5 chữ cái cấm I, J, O, Q, W tại "
        "seri theo Thông tư 58/2020/TT-BCA và Thông tư 24/2023/TT-BCA, sửa lỗi nhầm khác miền (O/D/Q -> 0, B <-> 8, S <-> 5, "
        "Z <-> 2/7) và sinh cặp ứng viên kép ở vị trí thứ tư của biển mô tô 9 ký tự. Giải thuật quy hoạch động Levenshtein hai "
        "hàng trượt O(m) được cài đặt trên cả Python (levenshtein_dp gợi ý Top-3 biển đang đỗ có d <= 2) và T-SQL "
        "(fn_TinhKhoangCachLevenshtein thao tác trên mảng 16 byte nhị phân VARBINARY(16)).",
    )


def build_chapter_3(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 3. PHÂN TÍCH THIẾT KẾ HỆ THỐNG VÀ THỰC NGHIỆM", page_break_before=True)

    add_h2(doc, "3.1. Phân tích yêu cầu hệ thống")
    add_h3(doc, "3.1.1. Yêu cầu chức năng và phân quyền 03 vai trò")
    add_p(
        doc,
        "Hệ thống chia người dùng thành 03 vai trò vận hành: Quản trị viên (Admin, VaiTro = 1) quản trị danh mục, nhân sự và "
        "báo cáo; Cán bộ giám sát an ninh PCCC (SecuritySupervisor, VaiTro = 3) quản lý danh sách đen, xe đăng ký, bãi xe, theo "
        "dõi thống kê PCCC, hậu kiểm sửa tay và xuất CSV nhưng không quản trị tài khoản nhân viên; Bảo vệ trực cổng (Guard, "
        "VaiTro = 2) vận hành màn hình trực cổng và tra cứu nhật ký thông hành (Bảng 3.1). Các luồng xử lý tuân thủ 10 quy tắc "
        "nghiệp vụ chính tại Bảng 3.2.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_1_RBAC_MATRIX["caption"],
        rcd.TABLE_3_1_RBAC_MATRIX["headers"],
        rcd.TABLE_3_1_RBAC_MATRIX["rows"],
        rcd.TABLE_3_1_RBAC_MATRIX["widths"],
        font_pt=10.5,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_2_BUSINESS_RULES["caption"],
        rcd.TABLE_3_2_BUSINESS_RULES["headers"],
        rcd.TABLE_3_2_BUSINESS_RULES["rows"],
        rcd.TABLE_3_2_BUSINESS_RULES["widths"],
        font_pt=10.5,
    )

    add_h3(doc, "3.1.2. Yêu cầu phi chức năng")
    add_bullet(doc, "Hiệu năng xử lý: ", "Suy luận trên CPU dưới 60 ms/ảnh; truy vấn đối sánh lượt vào phản hồi ở mức mili-giây nhờ chỉ mục phủ vật lý B+Tree.")
    add_bullet(doc, "Toàn vẹn giao dịch: ", "Cập nhật chỗ đỗ, bộ đếm xe điện PCCC và đồng bộ biển số sửa tay thực thi nguyên tử trong giao dịch ACID có Trigger kiểm soát.")
    add_bullet(doc, "Bảo mật và quyền riêng tư: ", "Xác thực Cookie kết hợp SHA-256 ở tầng Web, lệnh DENY xóa nhật ký/sửa lịch sử ở tầng SQL Server và che biển số thật trong tài liệu công bố.")
    add_bullet(doc, "Vận hành cục bộ ổn định: ", "Thư viện Bootstrap 5, jQuery, Chart.js và tệp trọng số ONNX đều nạp cục bộ, không phụ thuộc kết nối Internet ngoài khi trực cổng.")

    add_h2(doc, "3.2. Sơ đồ phân rã chức năng (BFD)")
    add_p(
        doc,
        "Theo phương pháp phân tích có cấu trúc (học phần INS360), hệ thống được phân rã thành 04 nhánh chức năng mức 1 gồm: "
        "(1) Quản lý truy cập & danh mục hệ thống, (2) Quản lý hồ sơ xe nội bộ & danh sách đen, (3) Nhận diện AI, đối sánh vào/ra "
        "& hậu kiểm cổng, và (4) Tra cứu nhật ký, thống kê PCCC & thực nghiệm OCR, với tổng cộng 15 chức năng lá ở mức 2 như thể "
        "hiện trên Hình 3.1 và đặc tả tại Bảng 3.3.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_1_BFD.png",
        "Hình 3.1. Sơ đồ phân rã chức năng nghiệp vụ (BFD) gồm 04 nhánh mức 1 và 15 chức năng lá",
        height_cm=6.5,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_3_BFD_FUNCTIONS["caption"],
        rcd.TABLE_3_3_BFD_FUNCTIONS["headers"],
        rcd.TABLE_3_3_BFD_FUNCTIONS["rows"],
        rcd.TABLE_3_3_BFD_FUNCTIONS["widths"],
        font_pt=10.5,
    )

    add_h2(doc, "3.3. Sơ đồ Use-case hệ thống")
    add_p(
        doc,
        "Biểu đồ Use-case tổng quát (Hình 3.2) xác định phạm vi quyền hạn của 03 tác nhân (Guard, SecuritySupervisor, Admin) "
        "cùng quan hệ <<include>> tới ca sử dụng Đăng nhập. Tóm tắt luồng sự kiện của 05 ca sử dụng chính được trình bày tại Bảng 3.4.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_2_UseCase.png",
        "Hình 3.2. Biểu đồ Use-case tổng quát phân quyền 03 nhóm tác nhân vận hành hệ thống ALPR",
        height_cm=6.9,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_4_USECASES["caption"],
        rcd.TABLE_3_4_USECASES["headers"],
        rcd.TABLE_3_4_USECASES["rows"],
        rcd.TABLE_3_4_USECASES["widths"],
        font_pt=10.5,
    )

    add_h2(doc, "3.4. Sơ đồ luồng dữ liệu (DFD) các mức")
    add_h3(doc, "3.4.1. Sơ đồ luồng dữ liệu mức bối cảnh (DFD Mức 0) và mức đỉnh (DFD Mức 1)")
    add_p(
        doc,
        "Tuân thủ quy tắc bảo toàn luồng dữ liệu theo ký hiệu Gane & Sarson (học phần INS360), hệ thống được mô hình hóa qua ba "
        "mức DFD. Tại DFD Mức 0 (sơ đồ bối cảnh, Hình 3.3), Tiến trình 0 trao đổi 12 luồng thông tin vào/ra F1..F12 với 03 tác "
        "nhân ngoài và không đặt kho dữ liệu nội bộ.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_3_DFD_Muc0.png",
        "Hình 3.3. Sơ đồ luồng dữ liệu mức bối cảnh (DFD Mức 0) giữa 03 tác nhân ngoài và Tiến trình 0",
        height_cm=6.4,
    )
    add_p(
        doc,
        "Tại DFD Mức 1 (Hình 3.4), Tiến trình 0 được phân rã đúng theo thứ tự 04 tiến trình chính của sơ đồ BFD, tách rõ chiều "
        "luồng vào/ra (F1 với F4, F2 với F5, F3 với F6, F7 với F9, F8 với F10, F11 với F12) và kết nối với 08 kho dữ liệu D1..D8 "
        "tương ứng 08 bảng vật lý.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_4_DFD_Muc1.png",
        "Hình 3.4. Sơ đồ luồng dữ liệu mức đỉnh (DFD Mức 1) gồm 04 tiến trình chính và 08 kho dữ liệu D1..D8",
        height_cm=6.7,
    )
    add_h3(doc, "3.4.2. Phân rã sơ đồ luồng dữ liệu chi tiết (DFD Mức 2)")
    add_p(
        doc,
        "Ở DFD Mức 2 (Hình 3.5a đến Hình 3.5d), bốn tiến trình mức 1 tiếp tục phân rã chi tiết thành 15 tiến trình lá: Nhánh 1 "
        "(1.1..1.4) xử lý xác thực SHA-256 và danh mục nhân viên, bãi xe, cổng, loại xe; Nhánh 2 (2.1..2.3) kiểm tra chéo và cập "
        "nhật hồ sơ xe nội bộ cùng danh sách đen; Nhánh 3 (3.1..3.4) thực thi phát hiện biển số YOLOv9-t, đọc OCR/FSM, đối sánh "
        "vào/ra 3 lớp và sửa tay ghi vết; Nhánh 4 (4.1..4.4) đảm nhiệm tra cứu nhật ký đa năng, thống kê PCCC 24 giờ, phát hiện "
        "xe quá hạn và kiểm thử lô 15 ảnh OCR.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_5a_DFD_Muc2_Nhanh1.png",
        "Hình 3.5a. Sơ đồ DFD Mức 2, Nhánh 1: Quản lý truy cập & danh mục hệ thống (1.1 đến 1.4)",
        height_cm=5.9,
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_5b_DFD_Muc2_Nhanh2.png",
        "Hình 3.5b. Sơ đồ DFD Mức 2, Nhánh 2: Quản lý hồ sơ xe nội bộ & danh sách đen (2.1 đến 2.3)",
        height_cm=5.3,
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_5c_DFD_Muc2_Nhanh3.png",
        "Hình 3.5c. Sơ đồ DFD Mức 2, Nhánh 3: Nhận diện AI, đối sánh vào/ra & hậu kiểm cổng (3.1 đến 3.4)",
        height_cm=6.1,
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_5d_DFD_Muc2_Nhanh4.png",
        "Hình 3.5d. Sơ đồ DFD Mức 2, Nhánh 4: Tra cứu nhật ký, thống kê PCCC & thực nghiệm OCR (4.1 đến 4.4)",
        height_cm=6.1,
    )

    add_h2(doc, "3.5. Thiết kế cơ sở dữ liệu trên MS SQL Server 2025")
    add_h3(doc, "3.5.1. Mô hình dữ liệu quan niệm (CDM) và lược đồ quan hệ vật lý (Physical ERD)")
    add_p(
        doc,
        "Cơ sở dữ liệu được thiết kế từ mô hình quan niệm dữ liệu chuẩn Merise (CDM, Hình 3.6) sang lược đồ quan hệ vật lý "
        "(Physical ERD trên MS SQL Server 2025, Hình 3.7; tệp mô hình nguồn SAP PowerDesigner 16.7 lưu tại designs/) gồm 08 "
        "thực thể và 10 mối kết hợp, trong đó NhatKyVaoRa có liên kết tự tham chiếu MaLuotVaoLienKet nối lượt RA về đúng lượt VÀO đang mở.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_6_CDM_Merise.png",
        "Hình 3.6. Mô hình dữ liệu quan niệm (CDM chuẩn Merise) gồm 08 thực thể và 10 mối kết hợp",
        height_cm=8.1,
    )
    add_p(
        doc,
        "Kiểm chứng dạng chuẩn 3NF và BCNF trên 08 bảng vật lý: (1) mọi cột đều chứa giá trị nguyên tử đơn trị (đạt 1NF); "
        "(2) cả 08 bảng đều dùng khóa chính đơn nên không tồn tại phụ thuộc hàm bộ phận (đạt 2NF); (3) các thuộc tính mô tả "
        "như TenKhuVuc, HeSoChiemCho, HoTen nhân viên và MauSacDangKy được tách về đúng bảng danh mục gốc, loại bỏ phụ thuộc "
        "bắc cầu (đạt 3NF; hai cột SoChoDangChiem và SoXeDienDangDo là bộ đếm trạng thái của thực thể KhuVucBaiXe được đồng bộ "
        "tức thời qua Trigger giao dịch); (4) mọi thuộc tính định danh ngoài khóa chính (TenLoaiPT, TenKhuVuc, DienThoai, "
        "TenDangNhap, BienSoDangKy, BienSoCanhBao) đều gắn ràng buộc UNIQUE làm siêu khóa, thỏa mãn BCNF.",
    )
    add_figure(
        doc,
        DIAG_DIR / "Hinh_3_7_ERD_VatLy.png",
        "Hình 3.7. Lược đồ quan hệ vật lý (Physical ERD) gồm 08 bảng của DB_NhanDienBienSo trên MS SQL Server 2025",
        height_cm=9.4,
    )
    add_h3(doc, "3.5.2. Mô tả các bảng thực thể, chỉ mục B+Tree và Trigger giao dịch")
    add_p(
        doc,
        "Bảng 3.5 tóm tắt cấu trúc khóa và vai trò lưu trữ của 08 bảng thực thể. Hệ thống cài đặt 04 chỉ mục vật lý B+Tree "
        "(Bảng 3.6), 03 Trigger giao dịch (Bảng 3.7), 47 Stored Procedures (41 thủ tục danh mục và 06 thủ tục nghiệp vụ) cùng "
        "03 UDF (Phụ lục 2) và phân quyền RBAC gồm Role_QuanTriVien, Role_NhanVienTrucCong (cấp GRANT EXECUTE thủ tục cổng, "
        "áp DENY DELETE trên NhatKyVaoRa và DENY UPDATE, DELETE trên LichSuSuaBienSo).",
    )
    add_p(
        doc,
        "Ghi chú: Đặc tả từ điển dữ liệu chi tiết về kiểu dữ liệu, miền giá trị và ràng buộc toàn vẹn của đầy đủ 67 thuộc tính "
        "thuộc 08 bảng cơ sở dữ liệu được trình bày tại Phụ lục 1.",
        italic=True,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_5_DB_OVERVIEW["caption"],
        rcd.TABLE_3_5_DB_OVERVIEW["headers"],
        rcd.TABLE_3_5_DB_OVERVIEW["rows"],
        rcd.TABLE_3_5_DB_OVERVIEW["widths"],
        font_pt=10.5,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_6_INDEXES["caption"],
        rcd.TABLE_3_6_INDEXES["headers"],
        rcd.TABLE_3_6_INDEXES["rows"],
        rcd.TABLE_3_6_INDEXES["widths"],
        font_pt=10.5,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_7_TRIGGERS["caption"],
        rcd.TABLE_3_7_TRIGGERS["headers"],
        rcd.TABLE_3_7_TRIGGERS["rows"],
        rcd.TABLE_3_7_TRIGGERS["widths"],
        font_pt=10.5,
    )

    add_h2(doc, "3.6. Thiết kế kiến trúc OOP tầng AI và giao diện ứng dụng Web .NET 10 thực tế")
    add_h3(doc, "3.6.1. Thiết kế các lớp OOP dịch vụ AI và ánh xạ tuyến điều khiển Web MVC")
    add_p(
        doc,
        "Tại dịch vụ alpr_ai_service, 06 lớp cụ thể (FrameRingBuffer, PlateSessionCooldownFilter, YoloOnnxPlateDetector, "
        "PlatePreprocessor, OnnxPlateOcr, VnPlateFsmPostProcessor) hiện thực hóa 06 giao diện ABC ở Mục 2.4 với độ phức tạp "
        "tiệm cận Big-O tổng hợp tại Bảng 3.8. Tại ứng dụng AlprWebMvc (.NET 10), 12 Controllers ánh xạ tới hệ thống Razor "
        "Views (.cshtml) tại Bảng 3.9, kết nối đồng bộ dịch vụ FastAPI (:8000) và hệ thống Stored Procedure trên MS SQL Server 2025.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_8_BIG_O["caption"],
        rcd.TABLE_3_8_BIG_O["headers"],
        rcd.TABLE_3_8_BIG_O["rows"],
        rcd.TABLE_3_8_BIG_O["widths"],
        font_pt=10.5,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_9_WEB_ROUTES["caption"],
        rcd.TABLE_3_9_WEB_ROUTES["headers"],
        rcd.TABLE_3_9_WEB_ROUTES["rows"],
        rcd.TABLE_3_9_WEB_ROUTES["widths"],
        font_pt=10.5,
    )

    add_h3(doc, "3.6.2. Thiết kế và minh họa các giao diện vận hành thực tế")
    add_p(
        doc,
        "Nhóm giao diện xác thực và hậu kiểm đảm nhiệm kiểm soát phiên đăng nhập cùng tra cứu lịch sử hiệu chỉnh biển số sau ca "
        "trực (Hình 3.8 và Hình 3.9). Trang /Account/Login đối chiếu mật khẩu băm SHA-256 để cấp Cookie phân quyền 03 vai trò, "
        "còn trang /NhatKyVaoRas/AuditLog trích xuất từ bảng LichSuSuaBienSo các thông tin biển trước sửa, sau sửa, lý do và "
        "thời gian thao tác ở chế độ chỉ đọc đối với ca trực.",
    )
    add_paired_ui_figures(
        doc,
        [
            (UI_DIR / "UI_01_Login.png", "Hình 3.8. Giao diện đăng nhập xác thực Cookie và mã băm SHA-256 (/Account/Login)"),
            (UI_DIR / "UI_05_AuditLog.png", "Hình 3.9. Giao diện nhật ký hậu kiểm sửa biển số thủ công (/NhatKyVaoRas/AuditLog)"),
        ],
    )
    add_p(
        doc,
        "Nhóm giao diện vận hành làn cổng phục vụ nhân viên trực cổng xử lý phương tiện thời gian thực và tra cứu lịch sử thông "
        "hành (Hình 3.10 và Hình 3.11). Tại /GateMonitor, hệ thống nhận ảnh tĩnh hoặc video cổng (lấy mẫu ~3 FPS, gộp phiên "
        "Cooldown 7 giây), tự động lấy nguồn động lực xăng/điện EV từ PhuongTienDangKy cho xe nội bộ, đối sánh Vào/Ra 3 lớp và "
        "hỗ trợ phím tắt Alt+1..3 sửa tay nhanh; tại /NhatKyVaoRas, bộ lọc theo biển số, tìm mờ Levenshtein (d <= 2) và khoảng "
        "thời gian khai thác trực tiếp chỉ mục phủ B+Tree.",
    )
    add_ui_single_figure(
        doc,
        UI_DIR / "UI_03_GateMonitor.png",
        "Hình 3.10. Giao diện trực cổng xử lý ảnh/video Cooldown 7s (/GateMonitor)",
        width_cm=12.6,
    )
    add_ui_single_figure(
        doc,
        UI_DIR / "UI_04_NhatKyVaoRas.png",
        "Hình 3.11. Giao diện tra cứu nhật ký theo biển số và thời gian (/NhatKyVaoRas)",
        width_cm=12.6,
    )
    add_p(
        doc,
        "Nhóm giao diện giám sát điều hành và thực nghiệm cung cấp số liệu mật độ bãi đỗ cùng công cụ kiểm thử mô hình trực quan "
        "cho cán bộ an ninh PCCC và quản trị viên (Hình 3.12 và Hình 3.13). Trang /Dashboard dựng biểu đồ lưu lượng 24 giờ bằng "
        "Chart.js cục bộ kèm thanh cảnh báo trần xe điện PCCC từng khu vực, còn trang /OcrBenchmark cho phép bật/tắt Tiền xử lý, "
        "Hậu xử lý FSM trên 15 ảnh mẫu (che số giữa biển) và đối chiếu thống kê sai số từ 14 lượt nhật ký CSDL mẫu.",
    )
    add_ui_single_figure(
        doc,
        UI_DIR / "UI_02_Dashboard_PCCC.png",
        "Hình 3.12. Giao diện thống kê lưu lượng 24 giờ và cảnh báo PCCC (/Dashboard)",
        width_cm=12.6,
    )
    add_ui_single_figure(
        doc,
        UI_DIR / "UI_06_OcrBenchmark.png",
        "Hình 3.13. Giao diện thực nghiệm Ablation 15 ảnh mẫu (/OcrBenchmark)",
        width_cm=12.6,
    )
    add_p(
        doc,
        "Nhóm giao diện quản trị danh mục cho phép cập nhật hồ sơ phương tiện nội bộ dài hạn và danh sách biển số cảnh báo an "
        "ninh qua các thủ tục lưu trữ CRUD chuẩn hóa (Hình 3.14 và Hình 3.15). Trang /PhuongTienDangKys quản lý thông tin chủ "
        "xe, loại xe, màu sơn, nguồn động lực xăng/điện EV và tự động bắt thông báo chặn từ Trigger nếu biển số đang thuộc danh "
        "sách đen mức từ 2 trở lên tại /DanhSachDens.",
    )
    add_paired_ui_figures(
        doc,
        [
            (UI_DIR / "UI_07_CRUD_PhuongTien.png", "Hình 3.14. Giao diện quản trị phương tiện đăng ký nội bộ (/PhuongTienDangKys)"),
            (UI_DIR / "UI_08_CRUD_DanhSachDen.png", "Hình 3.15. Giao diện quản trị biển số cảnh báo Danh sách đen (/DanhSachDens)"),
        ],
    )

    add_h2(doc, "3.7. Thực nghiệm định lượng và phản biện lỗi nhận dạng OCR (CLO3 & CLO4)")
    add_h3(doc, "3.7.1. Đối chứng lựa chọn mô hình nhận diện OCR trên CPU")
    add_p(
        doc,
        "Đồ án đo đối chứng trực tiếp hai mô hình OCR chạy trên ONNX Runtime CPU gồm fast-alpr (cct-xs-v2-global-model) và "
        "RapidOCR trên cùng 15 ảnh biển số Việt Nam thực tế đã đối chiếu nhãn chuẩn. Kết quả tại Bảng 3.10 cho thấy cct-xs-v2 "
        "đạt độ trễ trung bình 29,6 đến 42,9 ms/ảnh (nhanh hơn RapidOCR từ 8 đến 10 lần) và đọc đúng 15/15 mẫu cả biển 1 dòng "
        "lẫn biển xe máy 2 dòng.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_10_OCR_BENCHMARK["caption"],
        rcd.TABLE_3_10_OCR_BENCHMARK["headers"],
        rcd.TABLE_3_10_OCR_BENCHMARK["rows"],
        rcd.TABLE_3_10_OCR_BENCHMARK["widths"],
        font_pt=10.5,
    )

    add_h3(doc, "3.7.2. Thực nghiệm Ablation 60 lượt đo trên bộ dữ liệu 04 điều kiện ảnh")
    add_p(
        doc,
        "Hệ thống thực hiện phép thử Ablation trực tiếp trên bộ dữ liệu 04 điều kiện ảnh lưu cục bộ tại "
        "datasets/bo_anh_test_4_dieu_kien/ gồm 01_BanNgay (15 ảnh ban ngày rõ nét), 02_BanDem (15 ảnh thiếu sáng gamma 2,3), "
        "03_BienNghieng (15 ảnh xoay nghiêng góc 8,5 độ) và 04_BienBan_CheKhuat (15 ảnh làm mờ và bùn che khuất cục bộ), đối "
        "chiếu với tệp nhãn chuẩn ground_truth.csv qua 04 cấu hình bật/tắt Tiền xử lý và Hậu xử lý FSM (60 mẫu x 4 chế độ) kèm "
        "video kiểm thử luồng 02 xe qua cổng demo_gate_clip.mp4. Bộ kiểm thử đơn vị test_fsm_and_algorithms.py vượt qua đủ 21/21 bài kiểm thử.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_11_ABLATION["caption"],
        rcd.TABLE_3_11_ABLATION["headers"],
        rcd.TABLE_3_11_ABLATION["rows"],
        rcd.TABLE_3_11_ABLATION["widths"],
        font_pt=10.0,
    )
    add_p(
        doc,
        "Từ số liệu Bảng 3.11 và mẫu kết quả đã che thông tin định danh phương tiện (Hình 3.16), ba nhận xét phản biện theo "
        "chuẩn CLO4 được rút ra: (1) Positional FSM nâng tỷ lệ chuẩn hóa đúng khuôn dạng dấu gạch, dấu chấm biển Việt Nam từ 0% "
        "lên 100% ở nhóm 01_BanNgay (CER = 0,00%, trễ 42,73 ms), 73,3% ở 02_BanDem và giữ đúng quy cách trên mọi mẫu đọc đúng "
        "ở cả 04 điều kiện; (2) lớp PlatePreprocessor đảm nhiệm vai trò kép gồm định lượng chỉ số chất lượng DieuKienAnh (1..5) "
        "lưu vào NhatKyVaoRa phục vụ thống kê sai số SQL (sp_ThongKeSaiSoOCRTheoDieuKienAnh) và biến đổi bù sáng Gamma LUT, nắn "
        "nghiêng Canny có ngưỡng kiểm soát (AlprGatePipeline chỉ chọn ảnh tăng cường khi độ tin cậy OCR vượt ảnh gốc trên 1,5%). "
        "Do mô hình đầu-cuối cct-xs-v2 đã học đặc trưng đa độ sáng khi huấn luyện nên cơ chế gác cổng theo ngưỡng tin cậy giúp "
        "bảo toàn kết quả trên 01_BanNgay, 02_BanDem và 04_BienBan_CheKhuat, riêng trên 03_BienNghieng một mẫu bị nhiễu nội suy "
        "xoay ảnh vượt nhẹ ngưỡng chọn làm độ chính xác giảm từ 73,3% (chỉ FSM, CER = 16,00%) xuống 66,7% (CER = 16,80%); "
        "(3) các cặp nhầm nhiều nhất khi ảnh xấu gồm 2 -> 7 (4 lần), 3 -> 5 (3 lần), F -> G (3 lần), 1 -> 0 (3 lần), 7 -> 6 "
        "(3 lần) và Y -> V (3 lần) đều thuộc cùng miền số hoặc cùng miền chữ nên vượt quá giới hạn tự sửa của FSM cú pháp, khẳng "
        "định vai trò cần thiết của tìm mờ Levenshtein (d <= 2) và sửa tay lưu vết kiểm toán.",
    )
    masked_imgs = sorted(MASKED_DIR.glob("masked_*.jpg"))[:4]
    add_masked_grid_figure(
        doc,
        masked_imgs,
        "Hình 3.16. Minh họa 04 mẫu định vị và nhận diện phương tiện đã làm mờ và che biển số bảo mật thông tin định danh",
    )

    add_h3(doc, "3.7.3. Phân tích phản biện 05 ca biên thực tế ngoài tập chuẩn (CLO4)")
    add_p(
        doc,
        "Để kiểm chứng giới hạn của mô hình OCR và bộ hậu xử lý FSM trước các nhiễu vật lý ngoài tập chuẩn, hệ thống được kiểm "
        "thử thêm trên 05 ca biên thực tế (đinh vít rỉ sét, băng keo đen dán che số cuối, góc chụp xiên ngang, biển số nước "
        "ngoài và khung hình 2 xe nghiêng 38 độ) như tổng hợp tại Bảng 3.12.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_12_EDGE_CASES["caption"],
        rcd.TABLE_3_12_EDGE_CASES["headers"],
        rcd.TABLE_3_12_EDGE_CASES["rows"],
        rcd.TABLE_3_12_EDGE_CASES["widths"],
        font_pt=10.0,
    )
    add_p(
        doc,
        "Kết quả tại Bảng 3.12 chỉ rõ ranh giới kỹ thuật liên tầng: hệ thống chặn an toàn biển số Nhật Bản 2955 (valid_vn = False) "
        "và kết hợp Greedy NMS với mô hình cct-xs-v2 đọc đúng biển 43-G1 ***.34 nghiêng 38 độ trong 55 ms. Tuy nhiên, Ca 1 "
        "(62-F3 0**2 -> 02F-3**2 làm Trigger trừ 4 chỗ LP03), Ca 2 (băng keo che số cuối vẫn báo độ tin cậy 99,95%) và Ca 3 "
        "(góc xiên biến 51H-***.87 thành mã tỉnh hợp lệ 11H-***.87) cho thấy không nên phụ thuộc đơn lẻ vào đầu ra mạng nơ-ron "
        "hay luật cú pháp FSM, mà cần kết hợp đối sánh loại xe, màu sơn HSV, gợi ý Levenshtein và hậu kiểm con người lưu vào LichSuSuaBienSo.",
    )


def build_chapter_4(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 4. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", page_break_before=True)

    add_h2(doc, "4.1. Kết quả đạt được")
    add_p(
        doc,
        "Đối chiếu với mục tiêu đề tài và bộ chuẩn đầu ra học phần Đồ án Cơ sở ngành Công nghệ Thông tin, hệ thống đã hoàn "
        "thành các hạng mục chính như sau (Bảng 4.1):",
    )
    add_bullet(
        doc,
        "Cơ sở dữ liệu chuẩn 3NF/BCNF trên MS SQL Server 2025 (17.0.1000.7): ",
        "Xây dựng kịch bản DB_NhanDienBienSo.sql gồm 08 bảng, 04 chỉ mục vật lý B+Tree (có INCLUDE và Filtered Index "
        "IX_DanhSachDen_DangKichHoat), 03 Trigger kiểm soát sức chứa, trần PCCC xe điện, đồng bộ sửa tay và chặn xe danh sách "
        "đen, cùng 47 Stored Procedures, 03 UDF và phân quyền RBAC khóa xóa nhật ký, lịch sử hậu kiểm.",
    )
    add_bullet(
        doc,
        "Dịch vụ nhận diện Python 3.11 OOP trên ONNX Runtime CPU: ",
        "Thiết kế alpr_ai_service theo 06 giao diện ABC, nạp trọng số YOLOv9-t và cct-xs-v2 đạt độ trễ 29,6 đến 52,0 ms/ảnh trên "
        "CPU; tự cài đặt FrameRingBuffer, PlateSessionCooldownFilter, IoU, Greedy NMS, trích màu HSV, phương sai Laplacian, nắn "
        "nghiêng Canny 10 góc, Gamma LUT 256 mức, Positional FSM (TT58/2020, TT24/2023) và Levenshtein DP (21/21 unit tests).",
    )
    add_bullet(
        doc,
        "Ứng dụng Web quản trị ASP.NET Core MVC (.NET 10) & EF Core 10: ",
        "Xây dựng AlprWebMvc gồm 12 Controllers kết hợp EF Core 10 (FromSqlRaw) và SqlDataReader, xác thực Cookie SHA-256 cho "
        "03 vai trò, hoàn thiện màn hình trực cổng ảnh/video phím tắt Alt+1..3, tra cứu biển số và thời gian, hậu kiểm sửa tay, "
        "thống kê PCCC (Chart.js cục bộ), thực nghiệm OcrBenchmark và 06 danh mục CRUD.",
    )
    add_bullet(
        doc,
        "Thực nghiệm định lượng, phản biện giới hạn hậu xử lý (CLO4) và bảo mật dữ liệu: ",
        "Tổ chức bộ kiểm thử 04 điều kiện kèm video luồng 02 xe qua cổng, thực hiện 60 lượt đo Ablation và phản biện 05 ca biên "
        "chỉ rõ giới hạn của OCR và FSM cú pháp, trình bày báo cáo thống nhất 04 chương kèm Phụ lục 3 hướng dẫn vận hành và che "
        "ẩn biển số thật trên toàn bộ tài liệu công bố.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_4_1_CLO_RUBRIC["caption"],
        rcd.TABLE_4_1_CLO_RUBRIC["headers"],
        rcd.TABLE_4_1_CLO_RUBRIC["rows"],
        rcd.TABLE_4_1_CLO_RUBRIC["widths"],
        font_pt=10.0,
    )

    add_h2(doc, "4.2. Hạn chế thực tế")
    add_p(
        doc,
        "Quá trình kiểm thử chỉ ra bốn hạn chế cần tiếp tục cải thiện: (1) trên nhóm ảnh biển số nghiêng 8,5 độ (03_BienNghieng), "
        "bước xoay nắn phẳng Canny làm giảm nhẹ độ chính xác từ 73,3% (chỉ FSM) xuống 66,7% khi một mẫu bị nhiễu nội suy vượt "
        "ngưỡng chọn tin cậy +1,5% của mô hình đầu-cuối cct-xs-v2; "
        "(2) nhánh chuỗi 8 ký tự của FSM còn khả năng va chạm giữa mô tô 2 dòng 4 số cũ và ô tô 1 dòng 5 số khi ký tự đầu bị ốc "
        "vít che thành mã giả 02; (3) phép xoay phẳng 2D (-15..+15 độ) chưa khôi phục được biến dạng phối cảnh xiên ngang góc "
        "lớn; và (4) hệ thống mới xử lý tệp ảnh/video tải lên theo phiên, chưa chạy tiến trình thu luồng RTSP nền 24/7 nối rơ-le barrier.",
    )

    add_h2(doc, "4.3. Hướng phát triển cụ thể")
    add_bullet(
        doc,
        "1. Siết ngưỡng kích hoạt tiền xử lý có điều kiện cho mô hình OCR đầu-cuối: ",
        "Tăng ngưỡng chênh lệch độ tin cậy chọn ảnh xoay nắn từ +1,5% lên +5,0% và chỉ kích hoạt xoay Canny khi góc lệch ước "
        "lượng vượt 12 độ hoặc độ sáng ngoài dải [70..215], giữ nguyên ảnh cắt gốc ở góc nghiêng nhỏ để bảo toàn mức 73,3% trên 03_BienNghieng.",
    )
    add_bullet(
        doc,
        "2. Kết hợp tỷ số khung bao W/H và danh sách đúng 63 mã tỉnh Việt Nam: ",
        "Thay dải kiểm tra 11..99 bằng tập hằng số 63 mã tỉnh/thành phố hợp lệ (loại các mã trống như 01..10, 13, 42, 44..46, "
        "87, 91, 96) kết hợp tỷ số khung bao W/H < 1,65 của biển vuông 2 dòng từ YOLO để tách rõ mô tô 4 số và ô tô 5 số.",
    )
    add_bullet(
        doc,
        "3. Hiệu chỉnh phối cảnh tứ giác 4 đỉnh: ",
        "Phát hiện 4 góc viền biển số và áp phép biến đổi phối cảnh 4 điểm (cv2.getPerspectiveTransform) đưa vùng biển số chụp "
        "xiên về khung chữ nhật trực diện trước khi nhận dạng OCR, giảm lỗi co nét 5 -> 1.",
    )
    add_bullet(
        doc,
        "4. Mở rộng sang Worker thu luồng Camera IP RTSP 24/7 và điều khiển Barrier: ",
        "Tái sử dụng trực tiếp FrameRingBuffer O(1) và PlateSessionCooldownFilter (cửa sổ 7,0 giây) để chạy dịch vụ nền đọc "
        "luồng RTSP trực tiếp từ camera làn cổng và xuất tín hiệu mở thanh chắn.",
    )
    add_bullet(
        doc,
        "5. Xuất bản giám sát từ xa qua Cloudflare Tunnel (.id.vn): ",
        "Dùng tiến trình cloudflared ánh xạ cổng Web :5000 qua HTTPS tên miền riêng phục vụ giám sát bảng điều khiển PCCC từ xa, "
        "giữ dịch vụ Python AI (:8000) và MS SQL Server (:1433) cô lập trong mạng cục bộ chốt cổng.",
    )


def extract_verbatim_tsql_excerpts() -> tuple[str, str, str]:
    """Read 3 verbatim T-SQL excerpts directly from DB_NhanDienBienSo.sql so Appendix 2 never drifts from source."""
    sql_lines = (ROOT / "DB_NhanDienBienSo.sql").read_text(encoding="utf-8").splitlines()

    def slice_block(start_prefix: str, end_go_after_prefix: Optional[str] = None) -> List[str]:
        s_idx = next(i for i, ln in enumerate(sql_lines) if ln.strip().startswith(start_prefix))
        cur = s_idx
        if end_go_after_prefix:
            cur = next(i for i in range(s_idx, len(sql_lines)) if sql_lines[i].strip().startswith(end_go_after_prefix))
        e_idx = next(i for i in range(cur, len(sql_lines)) if sql_lines[i].strip() == "GO")
        return sql_lines[s_idx : e_idx + 1]

    idx_1 = slice_block("CREATE NONCLUSTERED INDEX IX_NhatKyVaoRa_DoiSanhBienSo")
    idx_4 = slice_block("CREATE NONCLUSTERED INDEX IX_DanhSachDen_DangKichHoat")
    excerpt_indexes = "\n".join(idx_1 + [""] + idx_4)

    trg_block = slice_block("CREATE OR ALTER TRIGGER trg_KiemTraSucChuaVaCapNhatBaiXe", "END;")
    excerpt_trigger = "\n".join(trg_block)

    udf_block = slice_block("CREATE OR ALTER FUNCTION fn_TinhKhoangCachLevenshtein", "END;")
    excerpt_levenshtein = "\n".join(udf_block)

    return excerpt_indexes, excerpt_trigger, excerpt_levenshtein


def build_references_and_appendices(doc: Document) -> None:
    add_h1(doc, "TÀI LIỆU THAM KHẢO", page_break_before=True)
    for ref in rcd.REFERENCES_LIST:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.85)
        p.paragraph_format.first_line_indent = Cm(-0.85)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(ref)
        style_run(r, size_pt=12.0)

    # PHỤ LỤC 1
    add_h1(doc, "PHỤ LỤC 1. TỪ ĐIỂN DỮ LIỆU CHI TIẾT CỦA 08 BẢNG CƠ SỞ DỮ LIỆU", page_break_before=True)
    add_p(doc, rcd.APPENDIX_1_INTRO, indent=True, size_pt=12.0, line_spacing=1.15)
    app_1_headers = ["STT", "Tên thuộc tính", "Kiểu dữ liệu", "Ràng buộc toàn vẹn", "Ý nghĩa lưu trữ"]
    app_1_widths = [0.9, 3.0, 2.8, 3.9, 5.4]
    for t_spec in rcd.APPENDIX_1_TABLES:
        add_appendix_subh(doc, t_spec["subheading"])
        add_bw_table(
            doc,
            None,
            app_1_headers,
            t_spec["rows"],
            app_1_widths,
            font_pt=11.0,
            appendix_readable=True,
            register_in_lot=False,
        )

    # PHỤ LỤC 2
    add_h1(doc, "PHỤ LỤC 2. QUY ƯỚC THỦ TỤC LƯU TRỮ VÀ TRÍCH DẪN MÃ NGUỒN T-SQL TIÊU BIỂU", page_break_before=True)
    add_appendix_subh(doc, "2.1. Quy ước 41 thủ tục CRUD chuẩn và tóm tắt 06 thủ tục nghiệp vụ, 03 hàm UDF")
    add_p(doc, rcd.APPENDIX_2_CRUD_PARAGRAPH, indent=True, size_pt=12.0, line_spacing=1.15)
    add_bw_table(
        doc,
        None,
        rcd.APPENDIX_2_SP_SUMMARY["headers"],
        rcd.APPENDIX_2_SP_SUMMARY["rows"],
        rcd.APPENDIX_2_SP_SUMMARY["widths"],
        font_pt=10.5,
        appendix_readable=True,
        register_in_lot=False,
    )

    add_appendix_subh(doc, "2.2. Trích dẫn nguyên văn các cấu trúc cài đặt T-SQL tiêu biểu từ DB_NhanDienBienSo.sql")
    ex_idx, ex_trg, ex_udf = extract_verbatim_tsql_excerpts()
    add_code_box(
        doc,
        ex_idx,
        title="Trích đoạn 2.2.1. Chỉ mục phủ B+Tree (IX_NhatKyVaoRa_DoiSanhBienSo) và Filtered Index (IX_DanhSachDen_DangKichHoat):",
        keep_together=True,
    )
    add_code_box(
        doc,
        ex_trg,
        title="Trích đoạn 2.2.2. Trigger giao dịch kiểm soát sức chứa quy đổi và trần xe điện PCCC (trg_KiemTraSucChuaVaCapNhatBaiXe):",
        keep_together=False,
    )
    add_code_box(
        doc,
        ex_udf,
        title="Trích đoạn 2.2.3. Hàm quy hoạch động khoảng cách chỉnh sửa Levenshtein trên VARBINARY(16) (fn_TinhKhoangCachLevenshtein):",
        keep_together=True,
    )

    # PHỤ LỤC 3
    add_h1(doc, "PHỤ LỤC 3. HƯỚNG DẪN CÀI ĐẶT, KHỞI CHẠY VÀ VẬN HÀNH HỆ THỐNG", page_break_before=True)
    add_p(doc, rcd.APPENDIX_3_INTRO, indent=True, size_pt=12.0, line_spacing=1.15)

    add_appendix_subh(doc, "3.1. Yêu cầu môi trường và khởi tạo CSDL")
    for lead, rest in rcd.APPENDIX_3_PREREQS:
        add_bullet(doc, lead, rest, size_pt=12.0, line_spacing=1.15)
    add_code_box(
        doc,
        rcd.APPENDIX_3_CLI_DB_SETUP,
        title="Trình tự lệnh PowerShell 5.1 khởi tạo CSDL và kiểm tra biên dịch:",
        keep_together=True,
    )

    add_appendix_subh(doc, "3.2. Khởi chạy dịch vụ AI và ứng dụng Web")
    add_p(
        doc,
        "Hệ thống hoạt động theo mô hình hai tiến trình cục bộ giao tiếp qua giao thức HTTP REST: dịch vụ nhận diện Python 3.11 "
        "FastAPI cần được khởi chạy trước tại cổng 8000 (kiểm tra trạng thái trực tuyến tại http://127.0.0.1:8000/health), sau đó "
        "khởi chạy ứng dụng Web quản trị AlprWebMvc tại cổng 5000:",
        indent=True,
        size_pt=12.0,
        line_spacing=1.15,
    )
    add_code_box(
        doc,
        rcd.APPENDIX_3_CLI_STARTUP,
        title="Lệnh khởi chạy hệ thống (tự động hoặc tách 02 cửa sổ dịch vụ):",
        keep_together=True,
    )
    add_p(
        doc,
        "Sau khi máy chủ Kestrel báo lắng nghe tại http://127.0.0.1:5000, mở trình duyệt truy cập trang /Account/Login và sử dụng "
        "một trong ba tài khoản mẫu theo đúng phân quyền RBAC đã nạp sẵn trong bảng NhanVien:",
        indent=True,
        size_pt=12.0,
        line_spacing=1.15,
    )
    for lead, rest in rcd.APPENDIX_3_ACCOUNTS:
        add_bullet(doc, lead, rest, size_pt=12.0, line_spacing=1.15)

    add_appendix_subh(doc, "3.3. Cấu trúc bộ dữ liệu kiểm thử 04 điều kiện")
    add_p(
        doc,
        "Để phục vụ thực nghiệm đối chứng Ablation (Mục 3.7) mà vẫn tuân thủ quy tắc không đẩy ảnh biển số thật chưa che lên kho "
        "mã nguồn công khai, bộ dữ liệu kiểm thử cục bộ được tổ chức theo cây thư mục sau:",
        indent=True,
        size_pt=12.0,
        line_spacing=1.15,
    )
    add_code_box(doc, rcd.APPENDIX_3_DATASET_TREE, keep_together=True)
    add_p(
        doc,
        "Khi cần tái lập phép đo hàng loạt từ dòng lệnh, người vận hành kích hoạt dịch vụ FastAPI (:8000) và chạy kịch bản "
        ".\\.venv\\Scripts\\python.exe .\\scripts\\run_benchmark.py hoặc sử dụng trực tiếp giao diện trực quan tại tuyến /OcrBenchmark.",
        indent=True,
        size_pt=12.0,
        line_spacing=1.15,
    )

    add_appendix_subh(doc, "3.4. Hướng dẫn thao tác vận hành theo vai trò")
    for lead, rest in rcd.APPENDIX_3_ROLE_WORKFLOWS:
        p_step = doc.add_paragraph(style="Normal")
        p_step.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_step.paragraph_format.first_line_indent = Cm(0)
        p_step.paragraph_format.space_before = Pt(2.0)
        p_step.paragraph_format.space_after = Pt(2.5)
        p_step.paragraph_format.line_spacing = 1.15
        r_lead = p_step.add_run(lead)
        style_run(r_lead, size_pt=12.0, bold=True)
        r_rest = p_step.add_run(rest)
        style_run(r_rest, size_pt=12.0, bold=False)


def self_audit_docx(docx_path: Path) -> None:
    """Run strict Gate-5 + Wave-3.2 XML scanner against the generated report before finishing."""
    import xml.etree.ElementTree as ET

    W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paras: List[str] = []
    empty_spacer_paras = 0
    with zipfile.ZipFile(docx_path, "r") as zf:
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        for xml_name in zf.namelist():
            if xml_name.startswith("word/") and xml_name.endswith(".xml"):
                if "document" in xml_name or "header" in xml_name or "footer" in xml_name:
                    tree = ET.fromstring(zf.read(xml_name))
                    for p_el in tree.iter(f"{W_NS}p"):
                        t_str = "".join(t_el.text or "" for t_el in p_el.iter(f"{W_NS}t")).strip()
                        if t_str:
                            paras.append(t_str)
                    if xml_name == "word/document.xml":
                        body_el = tree.find(f"{W_NS}body")
                        if body_el is not None:
                            for p_el in body_el.findall(f"{W_NS}p"):
                                t_str = "".join(t_el.text or "" for t_el in p_el.iter(f"{W_NS}t")).strip()
                                if not t_str:
                                    has_draw_or_br_or_fld = (
                                        bool(p_el.findall(f".//{W_NS}drawing"))
                                        or bool(p_el.findall(f".//{W_NS}br"))
                                        or bool(p_el.findall(f".//{W_NS}fldChar"))
                                        or bool(p_el.findall(f".//{W_NS}sectPr"))
                                    )
                                    if not has_draw_or_br_or_fld:
                                        empty_spacer_paras += 1
                    if list(tree.iter(f"{W_NS}pgBorders")):
                        raise AssertionError(f"Forbidden pgBorders found in {xml_name}!")

    if empty_spacer_paras > 0:
        raise AssertionError(f"Found {empty_spacer_paras} empty spacer paragraph(s) in word/document.xml!")

    full_txt = "\n".join(paras)
    raw_plates = RAW_PLATE_RE.findall(full_txt)
    if raw_plates:
        raise AssertionError(f"Raw plate violation in unified report: {raw_plates}")

    zero_hits = [line for line in paras if ZERO_PT_RE.search(line)]
    if zero_hits:
        raise AssertionError(f"ZERO_PT_RE hit in unified report: {zero_hits[:3]}")

    drift_hits = [
        (STYLE_DRIFT_RE.search(line).group(0), line[:90])
        for line in paras
        if STYLE_DRIFT_RE.search(line)
    ]
    if drift_hits:
        raise AssertionError(f"STYLE_DRIFT_RE hit in unified report: {drift_hits[:5]}")

    # Check bibliography lines contain zero raw local filenames (.pdf, .pptx, .docx, .md)
    in_refs = False
    for line in paras:
        if line == "TÀI LIỆU THAM KHẢO":
            in_refs = True
            continue
        if in_refs and line.startswith("PHỤ LỤC "):
            break
        if in_refs and re.search(r"(?i)\.(?:pdf|pptx|docx|md)\b", line):
            raise AssertionError(f"Raw filename leaked inside TÀI LIỆU THAM KHẢO: {line}")

    if len(TABLE_REGISTRY) != 17 or any(not cap.startswith(("Bảng 1.", "Bảng 2.", "Bảng 3.", "Bảng 4.")) for _, cap in TABLE_REGISTRY):
        raise AssertionError(f"DANH MỤC BẢNG registry must hold only main-body tables Bảng 1.1..4.1, got: {[c for _, c in TABLE_REGISTRY]}")

    print(
        f"[SELF-AUDIT PASS] {docx_path.name}: {len(paras)} paragraphs, "
        f"{len(media_files)} media files, LOT={len(TABLE_REGISTRY)} main-body tables, "
        f"0 empty spacers, 0 landmines, 0 drift/pompous words, 0 raw plates."
    )


def main() -> None:
    global BM_COUNTER
    BM_COUNTER = 0
    FIGURE_REGISTRY.clear()
    TABLE_REGISTRY.clear()

    logo_bytes = extract_ntu_logo_bytes()
    doc = Document()
    configure_document_styles(doc)
    enable_update_fields_on_open(doc)

    sec_cover = doc.sections[0]
    set_section_page_numbering(sec_cover, fmt=None, start=None, show_footer=False)
    add_cover_or_subcover(doc, logo_bytes, is_subcover=False)
    doc.add_page_break()
    add_cover_or_subcover(doc, logo_bytes, is_subcover=True)

    p_lof_anchor, p_lot_anchor = build_front_matter(doc)
    build_chapter_1(doc)
    build_chapter_2(doc)
    build_chapter_3(doc)
    build_chapter_4(doc)
    build_references_and_appendices(doc)

    populate_index_list(doc, p_lof_anchor, FIGURE_REGISTRY, size_pt=11.0)
    populate_index_list(doc, p_lot_anchor, TABLE_REGISTRY, size_pt=10.5)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(
        f"[BUILD OK] Wrote {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes) | "
        f"Figures={len(FIGURE_REGISTRY)} | Tables={len(TABLE_REGISTRY)}"
    )
    self_audit_docx(OUT_DOCX)


if __name__ == "__main__":
    main()
