"""
Unified 4-Chapter Academic Report Builder for ALPR-NTU (Do An Co So Nganh - 66134107).
Generates reports/BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx strictly complying with:
- Vietnam Decree 30/2020/ND-CP & NTU IT template (A4, T/B/R 2.0cm, L 3.0cm, 100% Times New Roman #000000)
- Body 13pt, 1.5 line spacing, space_after 6pt, first_line_indent 1.0cm; Tables 13pt, 1.15 spacing
- Exact bottom placement of 'Khanh Hoa, thang 12/2026' on Cover (black double border) & Sub-cover (no border)
- Plain student Vietnamese, 0 List Bullet XML, 0 '•', 0 '—', 0 raw plates, 0 STYLE_DRIFT_RE hits
- 15.5-16.0cm centered single-column figures with explicit prose citations before every figure
- In-memory Pillow scrollbar trim on /Dashboard + crisp 4-side black borders on all 6 UI screenshots
- Dynamic DANH MUC CAC TU VIET TAT (only abbreviations appearing in report) & 1 concise Appendix (~2 pages)
"""

from __future__ import annotations

import io
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image, ImageChops, ImageDraw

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
TOC_REGISTRY: List[Tuple[int, str, str]] = []
FIGURE_REGISTRY: List[Tuple[str, str]] = []
TABLE_REGISTRY: List[Tuple[str, str]] = []
PROSE_BUFFER: List[str] = []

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
    "\u2014|"
    "\u2022"
    ")"
)


def extract_ntu_logo_bytes() -> bytes:
    """Read NTU logo word/media/image1.png in memory from sample report without copying sample to repo."""
    if not SAMPLE_DOCX.is_file():
        raise FileNotFoundError(f"Sample report not found at {SAMPLE_DOCX}")
    with zipfile.ZipFile(SAMPLE_DOCX, "r") as zf:
        return zf.read("word/media/image1.png")


def inject_soft_breaks(text: str) -> str:
    """Insert zero-width spaces (\\u200b) after '_', '/' (never splitting '://'), and CamelCase boundaries in identifiers."""
    if not text:
        return text

    def _wrap_token(m: re.Match) -> str:
        tok = m.group(0)
        if len(tok) <= 9 or "Alt+" in tok or "\u2060" in tok:
            return tok
        tok = re.sub(r"(?<!:/)/(?!/)", "/\u200b", tok)
        tok = tok.replace("_", "_\u200b")
        if not tok.startswith("http"):
            tok = re.sub(r"(?<=[a-z])(?=[A-Z])", "\u200b", tok)
        return tok

    return re.sub(r"[A-Za-z0-9_/.:<>-]{10,}", _wrap_token, text)


def normalize_prose_refs(text: str) -> str:
    """Use non-breaking space \\u00a0 in prose refs (Bảng X.Y, Hình X.Y, Chương X) so numbers never orphan on next line."""
    if not text:
        return text
    return re.sub(r"\b(Bảng|Hình|Chương)\s+(\d+(?:\.\d+[a-d]?)?)\b", "\\1\u00a0\\2", text)


def inject_prose_soft_breaks(text: str) -> str:
    """Prevent stretched Justify gaps on long URLs/identifiers without ever splitting between the slashes of '://'."""
    if not text:
        return text
    text = normalize_prose_refs(text)

    def _wrap_long(m: re.Match) -> str:
        tok = m.group(0)
        if len(tok) < 16 or "Alt+" in tok or "\u2060" in tok:
            return tok
        tok = re.sub(r"(?<!:/)/(?!/)", "/\u200b", tok)
        tok = re.sub(r"(?<!\.)\\", "\\\\\u200b", tok)
        tok = tok.replace("_", "_\u200b")
        if not tok.startswith("http"):
            tok = tok.replace("-", "-\u200b")
            tok = re.sub(r"(?<=[a-z])(?=[A-Z])", "\u200b", tok)
        else:
            # Allow break after '-' in URL path segments (after host)
            parts = tok.split("://", 1)
            if len(parts) == 2 and "/" in parts[1]:
                host, rest = parts[1].split("/", 1)
                rest_wrapped = rest.replace("-", "-\u200b")
                tok = f"{parts[0]}://{host}/{rest_wrapped}"
        return tok

    return re.sub(r"[A-Za-z0-9_/.:<>\\-]{16,}", _wrap_long, text)


def force_rpr_times_black(
    rPr,
    size_pt: Optional[float] = None,
    bold: Optional[bool] = None,
    italic: Optional[bool] = None,
) -> None:
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)
    for theme_attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        rFonts.attrib.pop(qn(theme_attr), None)

    color = rPr.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        rPr.append(color)
    color.set(qn("w:val"), "000000")
    for c_attr in ("w:themeColor", "w:themeTint", "w:themeShade"):
        color.attrib.pop(qn(c_attr), None)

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


def append_complex_field(p, instr_text: str, placeholder: str = "", size_pt: float = 13.0, bold: bool = False) -> None:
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


def populate_toc_list(doc: Document, anchor_p, entries: Sequence[Tuple[int, str, str]]) -> None:
    """Insert right-aligned dotted-tab live PAGEREF TOC entries (12.5pt bold/regular) right before anchor_p."""
    anchor_el = anchor_p._p
    indent_map = {1: 0.0, 2: 0.45, 3: 0.90}
    for level, bm_name, heading_text in entries:
        is_l1 = level == 1
        size_pt = 12.5
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(indent_map.get(level, 0.0))
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(3.0 if is_l1 else 1.0)
        p.paragraph_format.space_after = Pt(1.5 if is_l1 else 1.0)
        p.paragraph_format.line_spacing = 1.15

        pPr = p._p.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), "9072")  # 16.0 cm printable width
        tabs.append(tab)
        pPr.append(tabs)

        r_txt = p.add_run(heading_text + "\t")
        style_run(r_txt, size_pt=size_pt, bold=is_l1)
        append_complex_field(p, f"PAGEREF {bm_name} \\h", placeholder="1", size_pt=size_pt, bold=is_l1)
        anchor_el.addprevious(p._p)

    anchor_el.getparent().remove(anchor_el)


def populate_index_list(doc: Document, anchor_p, entries: Sequence[Tuple[str, str]], size_pt: float = 12.5) -> None:
    """Insert right-aligned dotted-tab live PAGEREF lines right before anchor_p, then remove anchor_p."""
    anchor_el = anchor_p._p
    for bm_name, caption_text in entries:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.08

        pPr = p._p.get_or_add_pPr()
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "right")
        tab.set(qn("w:leader"), "dot")
        tab.set(qn("w:pos"), "9072")  # 16.0 cm printable width
        tabs.append(tab)
        pPr.append(tabs)

        r_txt = p.add_run(caption_text + "\t")
        style_run(r_txt, size_pt=size_pt, bold=False)
        append_complex_field(p, f"PAGEREF {bm_name} \\h", placeholder="1", size_pt=size_pt, bold=False)
        anchor_el.addprevious(p._p)

    anchor_el.getparent().remove(anchor_el)


def build_cover_pgborders():
    bdr = OxmlElement("w:pgBorders")
    bdr.set(qn("w:offsetFrom"), "page")
    for side in ("w:top", "w:left", "w:bottom", "w:right"):
        s = OxmlElement(side)
        s.set(qn("w:val"), "double")
        s.set(qn("w:sz"), "12")
        s.set(qn("w:space"), "24")
        s.set(qn("w:color"), "000000")
        bdr.append(s)
    return bdr


def apply_a4_section_geometry(section, cover_border: bool = False) -> None:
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
    if cover_border:
        sectPr.append(build_cover_pgborders())


def set_section_page_numbering(
    section,
    fmt: Optional[str],
    start: Optional[int],
    show_footer: bool,
    cover_border: bool = False,
) -> None:
    apply_a4_section_geometry(section, cover_border=cover_border)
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
        fp.paragraph_format.line_spacing = 1.0
        append_complex_field(fp, "PAGE", placeholder="1", size_pt=13.0, bold=False)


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
        space_after: float = 6.0,
        line_spacing: float = 1.5,
        first_indent_cm: float = 1.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        keep_with_next: bool = False,
    ):
        st = doc.styles[name] if name in doc.styles else doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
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

    ensure_para_style("Normal", 13.0, bold=False, space_before=0, space_after=6.0, line_spacing=1.5, first_indent_cm=1.0)
    ensure_para_style("Heading 1", 14.0, bold=True, space_before=0, space_after=10.0, line_spacing=1.3, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.CENTER, keep_with_next=True)
    ensure_para_style("Heading 2", 13.0, bold=True, space_before=10.0, space_after=4.0, line_spacing=1.3, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
    ensure_para_style("Heading 3", 13.0, bold=True, space_before=8.0, space_after=4.0, line_spacing=1.3, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)
    ensure_para_style("FigureCaption", 13.0, bold=False, italic=True, space_before=2.0, space_after=12.0, line_spacing=1.15, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    ensure_para_style("TableCaption", 13.0, bold=True, italic=False, space_before=8.0, space_after=4.0, line_spacing=1.15, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT, keep_with_next=True)

    ensure_para_style("TOC 1", 12.0, bold=True, space_before=1.5, space_after=0.5, line_spacing=1.08, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc2 = ensure_para_style("TOC 2", 12.0, bold=False, space_before=0.5, space_after=0.5, line_spacing=1.08, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc2.paragraph_format.left_indent = Cm(0.45)
    toc3 = ensure_para_style("TOC 3", 12.0, bold=False, space_before=0.3, space_after=0.3, line_spacing=1.08, first_indent_cm=0.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    toc3.paragraph_format.left_indent = Cm(0.90)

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


def add_cover_or_subcover(doc: Document, logo_bytes: bytes) -> None:
    """Render Cover (Section 0 with black border) or Sub-cover (Section 1 no border) with date pinned at exact bottom."""
    def add_centered_line(text: str, size_pt: float, bold: bool = False, before: float = 0, after: float = 2):
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        style_run(r, size_pt=size_pt, bold=bold)
        return p

    add_centered_line("BỘ GIÁO DỤC VÀ ĐÀO TẠO", 14.0, bold=False, before=8, after=2)
    add_centered_line("TRƯỜNG ĐẠI HỌC NHA TRANG", 15.0, bold=True, before=0, after=2)
    add_centered_line("KHOA CÔNG NGHỆ THÔNG TIN", 14.0, bold=True, before=0, after=20)

    p_logo = doc.add_paragraph(style="Normal")
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(6)
    p_logo.paragraph_format.space_after = Pt(22)
    p_logo.paragraph_format.line_spacing = 1.0
    p_logo.paragraph_format.first_line_indent = Cm(0)
    p_logo.add_run().add_picture(io.BytesIO(logo_bytes), width=Cm(3.4))

    add_centered_line("BÁO CÁO ĐỒ ÁN CƠ SỞ NGÀNH", 16.0, bold=True, before=10, after=10)
    add_centered_line("XÂY DỰNG HỆ THỐNG", 15.0, bold=True, before=0, after=2)
    add_centered_line("NHẬN DIỆN BIỂN SỐ XE RA/VÀO CỔNG (ALPR)", 15.0, bold=True, before=0, after=28)

    meta_rows = [
        ("Học phần:", "Đồ án Cơ sở ngành Công nghệ Thông tin"),
        ("Giảng viên hướng dẫn:", "ThS. Trần Viết Thi"),
        ("Sinh viên thực hiện:", "Nguyễn Minh Trí"),
        ("Mã số sinh viên:", "66134107"),
        ("Lớp:", "66.CNTT-3"),
    ]
    tbl = doc.add_table(rows=len(meta_rows), cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="8600" w:type="dxa"/>'))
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
    widths_dxa = [3200, 5400]
    for r_idx, (k, v) in enumerate(meta_rows):
        row = tbl.rows[r_idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate((k, v)):
            cell = row.cells[c_idx]
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{widths_dxa[c_idx]}" w:type="dxa"/>'))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.25
            p.paragraph_format.first_line_indent = Cm(0)
            run = p.add_run(val)
            style_run(run, size_pt=13.5, bold=(c_idx == 1))

    # Pushes "Khánh Hòa, tháng 12/2026" to exact bottom (~87-89% of A4 height) without overflowing page
    add_centered_line("Khánh Hòa, tháng 12/2026", 14.0, bold=True, before=226, after=0)


def add_h1(doc: Document, text: str, page_break_before: bool = False):
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.page_break_before = page_break_before
    r = p.add_run(text)
    style_run(r, size_pt=14.0, bold=True)
    bm_toc = attach_bookmark(p, "_TocRef")
    TOC_REGISTRY.append((1, bm_toc, text))
    PROSE_BUFFER.append(text)
    return p


def add_h2(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 2")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=13.0, bold=True)
    bm_toc = attach_bookmark(p, "_TocRef")
    TOC_REGISTRY.append((2, bm_toc, text))
    PROSE_BUFFER.append(text)
    return p


def add_h3(doc: Document, text: str):
    p = doc.add_paragraph(style="Heading 3")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=13.0, bold=True)
    bm_toc = attach_bookmark(p, "_TocRef")
    TOC_REGISTRY.append((3, bm_toc, text))
    PROSE_BUFFER.append(text)
    return p


def add_appendix_subh(doc: Document, text: str):
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size_pt=13.0, bold=True)
    PROSE_BUFFER.append(text)
    return p


def add_p(
    doc: Document,
    text: str,
    indent: bool = True,
    italic: bool = False,
    space_before: float = 0.0,
    space_after: float = 6.0,
) -> None:
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(inject_prose_soft_breaks(text))
    style_run(r, size_pt=13.0, italic=italic)
    PROSE_BUFFER.append(text)


def add_list_item(
    doc: Document,
    prefix: str,
    lead_bold: str,
    rest: str,
    space_after: float = 6.0,
    keep_with_next: bool = False,
) -> None:
    """Plain ND30 list item using '- ' or '1. ' WITHOUT List Bullet XML (zero '•' anywhere)."""
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Cm(1.0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = keep_with_next
    if prefix:
        rp = p.add_run(prefix)
        style_run(rp, size_pt=13.0, bold=bool(prefix[0].isdigit()))
    if lead_bold:
        rb = p.add_run(lead_bold)
        style_run(rb, size_pt=13.0, bold=True)
    rr = p.add_run(inject_prose_soft_breaks(rest))
    style_run(rr, size_pt=13.0, bold=False)
    PROSE_BUFFER.append(f"{prefix}{lead_bold}{rest}")


def add_cmd_line(doc: Document, cmd: str, space_after: float = 2.0) -> None:
    """Render an indented, left-aligned 13pt Times New Roman command line without chat comments or borders."""
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Cm(1.4)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(inject_prose_soft_breaks(cmd))
    style_run(r, size_pt=13.0, bold=False)
    PROSE_BUFFER.append(cmd)


def add_cli_box(doc: Document, code_text: str, title: Optional[str] = None) -> None:
    """Render a compact 100% Times New Roman 12pt bordered command/tree box inside the Appendix."""
    if title:
        pt = doc.add_paragraph(style="Normal")
        pt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pt.paragraph_format.first_line_indent = Cm(0)
        pt.paragraph_format.space_before = Pt(4)
        pt.paragraph_format.space_after = Pt(2)
        pt.paragraph_format.line_spacing = 1.2
        pt.paragraph_format.keep_with_next = True
        rt = pt.add_run(title)
        style_run(rt, size_pt=13.0, bold=True)

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="9072" w:type="dxa"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )
    row = tbl.rows[0]
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    cell = row.cells[0]
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="9072" w:type="dxa"/>'))
    tcMar = OxmlElement("w:tcMar")
    for side, dxa in (("top", "55"), ("bottom", "55"), ("left", "105"), ("right", "95")):
        m = OxmlElement(f"w:{side}")
        m.set(qn("w:w"), dxa)
        m.set(qn("w:type"), "dxa")
        tcMar.append(m)
    tcPr.append(tcMar)

    cell.text = ""
    first_para = True
    for ln in code_text.strip("\r\n").splitlines():
        if not ln.strip():
            continue
        p = cell.paragraphs[0] if first_para else cell.add_paragraph(style="Normal")
        first_para = False
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.0)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(ln)
        style_run(r, size_pt=13.0, bold=False)
    PROSE_BUFFER.append(code_text)


def add_bw_table(
    doc: Document,
    caption: Optional[str],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths_cm: Sequence[float],
    register_in_lot: bool = True,
    insert_before_el=None,
    caption_page_break_before: bool = False,
    keep_together: bool = False,
    pad_v_dxa: str = "12",
) -> None:
    """Create a 13pt Times New Roman ND30 black-and-white table (1.15 line spacing, cantSplit, tblHeader)."""
    cap_p = None
    if caption:
        cap_p = doc.add_paragraph(style="TableCaption")
        cap_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cap_p.paragraph_format.first_line_indent = Cm(0)
        cap_p.paragraph_format.space_before = Pt(0 if caption_page_break_before else 8)
        cap_p.paragraph_format.space_after = Pt(4)
        cap_p.paragraph_format.line_spacing = 1.15
        cap_p.paragraph_format.keep_with_next = True
        cap_p.paragraph_format.page_break_before = caption_page_break_before
        rc = cap_p.add_run(caption)
        style_run(rc, size_pt=13.0, bold=True)
        if register_in_lot:
            bm_tbl = attach_bookmark(cap_p, "_TblRef")
            TABLE_REGISTRY.append((bm_tbl, caption))
        PROSE_BUFFER.append(caption)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tbl.autofit = False

    dxa_cols = [int(round(w * 567)) for w in col_widths_cm]
    total_dxa = sum(dxa_cols)
    if abs(total_dxa - 9072) <= 20 and dxa_cols:
        dxa_cols[-1] += 9072 - total_dxa
        total_dxa = 9072

    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblLayout", "w:tblW", "w:tblBorders"):
        for old_el in list(tblPr.findall(qn(tag))):
            tblPr.remove(old_el)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>'))
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )

    old_grid = tbl._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    new_grid = OxmlElement("w:tblGrid")
    for dxa_w in dxa_cols:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(dxa_w))
        new_grid.append(gc)
    tblPr.addnext(new_grid)

    def format_cell(cell, val: str, is_hdr: bool, dxa_w: int, center_col: bool, keep_next: bool = False) -> None:
        tcPr = cell._tc.get_or_add_tcPr()
        for tag in ("w:tcW", "w:shd", "w:tcMar"):
            for old_el in list(tcPr.findall(qn(tag))):
                tcPr.remove(old_el)
        tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="{dxa_w}" w:type="dxa"/>'))
        tcMar = OxmlElement("w:tcMar")
        for side, dxa in (("top", pad_v_dxa), ("bottom", pad_v_dxa), ("left", "46"), ("right", "46")):
            m = OxmlElement(f"w:{side}")
            m.set(qn("w:w"), dxa)
            m.set(qn("w:type"), "dxa")
            tcMar.append(m)
        tcPr.append(tcMar)

        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (is_hdr or center_col) else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(0.0 if pad_v_dxa == "4" else 0.5)
        p.paragraph_format.space_after = Pt(0.0 if pad_v_dxa == "4" else 0.5)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.keep_with_next = keep_next
        display_val = val if is_hdr else inject_soft_breaks(val)
        r = p.add_run(display_val)
        style_run(r, size_pt=13.0, bold=is_hdr)

    hdr_row = tbl.rows[0]
    trPr_h = hdr_row._tr.get_or_add_trPr()
    trPr_h.append(OxmlElement("w:cantSplit"))
    trPr_h.append(OxmlElement("w:tblHeader"))
    for c_idx, h_text in enumerate(headers):
        format_cell(hdr_row.cells[c_idx], h_text, is_hdr=True, dxa_w=dxa_cols[c_idx], center_col=True, keep_next=keep_together)
    PROSE_BUFFER.extend(headers)

    total_data_rows = len(rows)
    for r_idx, row_vals in enumerate(rows, start=1):
        row = tbl.rows[r_idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        row_keep_next = keep_together and (r_idx < total_data_rows)
        for c_idx, val in enumerate(row_vals):
            is_short_code = (c_idx == 0 and len(val) <= 8) or (len(headers) == 6 and c_idx == 3 and len(val) <= 3)
            format_cell(row.cells[c_idx], val, is_hdr=False, dxa_w=dxa_cols[c_idx], center_col=is_short_code, keep_next=row_keep_next)
            PROSE_BUFFER.append(val)

    if insert_before_el is not None:
        if cap_p is not None:
            insert_before_el.addprevious(cap_p._p)
        insert_before_el.addprevious(tbl._tbl)


def apply_picture_border_05pt(run) -> None:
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


def prepare_ui_image_bytes(image_path: Path) -> Tuple[io.BytesIO, int, int]:
    """Load UI screenshot into memory, trim /Dashboard right scrollbar & excess bottom void, draw crisp 4-side black border."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Missing UI screenshot: {image_path}")
    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        # /Dashboard exceeded max_css_height during capture so Edge rendered a 22px right scrollbar + 16px half-clipped row #8 at bottom
        if image_path.name == "UI_02_Dashboard_PCCC.png" and w >= 1200:
            rgb = rgb.crop((0, 0, w - 22, h - 16))
            w, h = rgb.size
        # /Account/Login and /NhatKyVaoRas/AuditLog have large empty #F8F9FA viewport space below their content cards
        if image_path.name in ("UI_01_Login.png", "UI_05_AuditLog.png"):
            bg_col = rgb.getpixel((10, h - 10))
            diff = ImageChops.difference(rgb, Image.new("RGB", (w, h), bg_col))
            bbox = diff.getbbox()
            if bbox and bbox[3] + 65 < h:
                rgb = rgb.crop((0, 0, w, bbox[3] + 65))
                w, h = rgb.size
        bordered = Image.new("RGB", (w + 4, h + 4), (255, 255, 255))
        bordered.paste(rgb, (2, 2))
        draw = ImageDraw.Draw(bordered)
        draw.rectangle([0, 0, w + 3, h + 3], outline=(0, 0, 0), width=2)
        buf = io.BytesIO()
        bordered.save(buf, format="PNG", dpi=(300, 300), compress_level=3)
        buf.seek(0)
        return buf, bordered.size[0], bordered.size[1]


def add_diagram_figure(doc: Document, image_path: Path, caption: str, width_cm: float = 15.8) -> None:
    """Embed monochrome diagram at 15.5-16.0 cm width, centered, space_before>=12pt, keep_with_next, caption space_after>=12pt."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Missing diagram: {image_path}")
    with Image.open(image_path) as im:
        px_w, px_h = im.size
    final_w = width_cm
    final_h = final_w * (px_h / max(1, px_w))

    p_img = doc.add_paragraph(style="Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(12)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(image_path), width=Cm(round(final_w, 2)), height=Cm(round(final_h, 2)))

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.paragraph_format.line_spacing = 1.15
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=13.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def add_ui_figure(doc: Document, image_path: Path, caption: str, width_cm: float = 15.5) -> None:
    """Embed curated UI screenshot 1 per line at 15.5 cm width with crisp 4-side black borders."""
    img_buf, px_w, px_h = prepare_ui_image_bytes(image_path)
    final_w = width_cm
    final_h = final_w * (px_h / max(1, px_w))

    p_img = doc.add_paragraph(style="Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(12)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    r_pic = p_img.add_run()
    r_pic.add_picture(img_buf, width=Cm(round(final_w, 2)), height=Cm(round(final_h, 2)))
    apply_picture_border_05pt(r_pic)

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.paragraph_format.line_spacing = 1.15
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=13.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def add_masked_grid_figure(doc: Document, img_paths: Sequence[Path], caption: str) -> None:
    """Embed the 4 masked detection sample photos in a clean 2x2 grid spanning 16.0 cm total width (7.2 cm photos)."""
    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    for tag in ("w:tblLayout", "w:tblW", "w:tblBorders"):
        for old_el in list(tblPr.findall(qn(tag))):
            tblPr.remove(old_el)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {nsdecls("w")} w:w="9072" w:type="dxa"/>'))  # 16.0 cm
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:left w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:right w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '<w:insideV w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            "</w:tblBorders>"
        )
    )
    old_grid = tbl._tbl.find(qn("w:tblGrid"))
    if old_grid is not None:
        tbl._tbl.remove(old_grid)
    grid = OxmlElement("w:tblGrid")
    for _ in range(2):
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), "4536")
        grid.append(gc)
    tblPr.addnext(grid)

    labels = [
        "(a) Mẫu kiểm thử 1 (đã che biển số)",
        "(b) Mẫu kiểm thử 2 (đã che biển số)",
        "(c) Mẫu kiểm thử 3 (đã che biển số)",
        "(d) Mẫu kiểm thử 4 (đã che biển số)",
    ]
    for idx, img_p in enumerate(img_paths[:4]):
        r, c = divmod(idx, 2)
        row = tbl.rows[r]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        cell = row.cells[c]
        tcPr = cell._tc.get_or_add_tcPr()
        for tag in ("w:tcW", "w:shd", "w:tcMar"):
            for old_el in list(tcPr.findall(qn(tag))):
                tcPr.remove(old_el)
        tcPr.append(parse_xml(f'<w:tcW {nsdecls("w")} w:w="4536" w:type="dxa"/>'))
        tcMar = OxmlElement("w:tcMar")
        for side, dxa in (("top", "55"), ("bottom", "55"), ("left", "55"), ("right", "55")):
            m = OxmlElement(f"w:{side}")
            m.set(qn("w:w"), dxa)
            m.set(qn("w:type"), "dxa")
            tcMar.append(m)
        tcPr.append(tcMar)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(img_p), width=Cm(7.2))

        p_sub = cell.add_paragraph(style="Normal")
        p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_sub.paragraph_format.first_line_indent = Cm(0)
        p_sub.paragraph_format.space_before = Pt(2)
        p_sub.paragraph_format.space_after = Pt(3)
        p_sub.paragraph_format.line_spacing = 1.1
        if r == 1:
            p_sub.paragraph_format.keep_with_next = True
        rs = p_sub.add_run(labels[idx])
        style_run(rs, size_pt=13.0, italic=True)

    p_cap = doc.add_paragraph(style="FigureCaption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.first_line_indent = Cm(0)
    p_cap.paragraph_format.space_before = Pt(8)
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.paragraph_format.line_spacing = 1.15
    rc = p_cap.add_run(caption)
    style_run(rc, size_pt=13.0, italic=True)
    bm_fig = attach_bookmark(p_cap, "_FigRef")
    FIGURE_REGISTRY.append((bm_fig, caption))


def build_front_matter(doc: Document):
    sec_front = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_numbering(sec_front, fmt="lowerRoman", start=1, show_footer=True, cover_border=False)

    p_toc_title = doc.add_paragraph(style="Normal")
    p_toc_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_toc_title.paragraph_format.first_line_indent = Cm(0)
    p_toc_title.paragraph_format.space_before = Pt(0)
    p_toc_title.paragraph_format.space_after = Pt(4)
    p_toc_title.paragraph_format.line_spacing = 1.2
    rt = p_toc_title.add_run("MỤC LỤC")
    style_run(rt, size_pt=14.0, bold=True)

    p_toc_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "DANH MỤC CÁC TỪ VIẾT TẮT", page_break_before=True)
    p_abbr_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "DANH MỤC HÌNH ẢNH", page_break_before=True)
    p_lof_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "DANH MỤC BẢNG", page_break_before=True)
    p_lot_anchor = doc.add_paragraph(style="Normal")

    add_h1(doc, "PHẦN MỞ ĐẦU", page_break_before=True)
    for para in rcd.PREFACE_PARAGRAPHS:
        add_p(doc, para)

    return p_toc_anchor, p_abbr_anchor, p_lof_anchor, p_lot_anchor


def build_chapter_1(doc: Document) -> None:
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_numbering(sec_body, fmt="decimal", start=1, show_footer=True, cover_border=False)

    add_h1(doc, "CHƯƠNG 1. TỔNG QUAN", page_break_before=False)

    add_h2(doc, "1.1. Lý do chọn đề tài")
    add_p(
        doc,
        "Tại Trường Đại học Nha Trang, các bãi giữ xe phục vụ hàng nghìn lượt xe mô tô, xe máy điện và ô tô mỗi ngày. "
        "Qua khảo sát quy trình kiểm soát thủ công bằng thẻ tại cổng, em nhận thấy 6 bất cập chính về tốc độ thông hành, "
        "an ninh chống tráo biển, theo dõi xe điện PCCC và chi phí đầu tư như tổng hợp tại Bảng 1.1.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_1_PAIN_POINTS["caption"],
        rcd.TABLE_1_1_PAIN_POINTS["headers"],
        rcd.TABLE_1_1_PAIN_POINTS["rows"],
        rcd.TABLE_1_1_PAIN_POINTS["widths"],
    )
    add_p(
        doc,
        "Từ 6 bất cập tại Bảng 1.1, việc xây dựng hệ thống nhận diện biển số xe ra/vào cổng (ALPR) chạy trên CPU phổ thông "
        "kết hợp cơ sở dữ liệu quan hệ chuẩn hóa là cần thiết và phù hợp với phạm vi Đồ án Cơ sở ngành Công nghệ Thông tin.",
    )

    add_h2(doc, "1.2. Mục tiêu của đề tài")
    add_h3(doc, "1.2.1. Mục tiêu chung")
    add_p(
        doc,
        "Xây dựng phần mềm kiểm soát phương tiện ra/vào cổng bằng hình ảnh camera. Hệ thống kết nối đồng bộ giữa dịch vụ nhận diện "
        "trên CPU, cơ sở dữ liệu MS SQL Server 2025 và ứng dụng Web quản trị phân quyền 3 vai trò.",
    )
    add_h3(doc, "1.2.2. Mục tiêu cụ thể")
    add_list_item(
        doc, "- ", "Xác định bài toán và ràng buộc thực tế (CLO1): ",
        "Nhận ảnh tĩnh (.jpg, .png) và video cổng (.mp4, .avi, .mov), xuất biển số chuẩn hóa theo Thông tư 58/2020/TT-BCA [1] "
        "và Thông tư 24/2023/TT-BCA [2], giờ qua cổng, ảnh chụp và kết quả đối chiếu dưới 4 điều kiện ngày, đêm, nghiêng, bẩn.",
    )
    add_list_item(
        doc, "- ", "Thiết kế mô-đun AI, CSDL 3NF và giao diện tra cứu (CLO2): ",
        "Thiết kế dịch vụ Python 3.11 theo 6 lớp trừu tượng (ABC), xây dựng CSDL DB_NhanDienBienSo (8 bảng 3NF/BCNF, "
        "4 chỉ mục B+Tree, 3 Trigger, 47 SP, 3 UDF) và giao diện tra cứu theo biển số, khoảng thời gian.",
    )
    add_list_item(
        doc, "- ", "Hiện thực, kiểm thử và hướng dẫn vận hành (CLO3): ",
        "Tích hợp AlprWebMvc (.NET 10, EF Core 10) với ONNX Runtime CPU (< 60 ms/ảnh), đạt 35/35 bài kiểm thử đơn vị; "
        "đo Ablation 4 điều kiện, cài sửa biển số nhanh bằng phím tắt Alt+1..3 và viết hướng dẫn sử dụng tại Phụ lục.",
    )
    add_list_item(
        doc, "- ", "Báo cáo chuẩn biểu mẫu và phản biện lỗi OCR (CLO4): ",
        "Trình bày báo cáo 4 chương đúng biểu mẫu Khoa CNTT; phân tích lỗi nhầm cùng miền ký tự và giới hạn của hậu xử lý FSM "
        "qua 60 lượt đo Ablation cùng 5 ca biên thực tế.",
    )

    add_h2(doc, "1.3. Đối tượng và phạm vi nghiên cứu")
    add_p(
        doc,
        "Đối tượng nghiên cứu gồm: quy chuẩn biển số dân sự Việt Nam 1 dòng và 2 dòng theo Thông tư 58/2020/TT-BCA [1] "
        "và 24/2023/TT-BCA [2], xử lý ảnh kết hợp suy luận ONNX trên CPU [12], chuẩn hóa CSDL 3NF/BCNF trên MS SQL Server 2025 [3], [11] "
        "và ứng dụng Web ASP.NET Core MVC (.NET 10) [10].",
    )
    add_p(
        doc,
        "Phạm vi đồ án tập trung vào kiểm soát và đối chiếu xe tại làn cổng bằng hình ảnh camera, không sử dụng thẻ RFID. "
        "Biển số mờ nặng hoặc biển nước ngoài được chuyển bảo vệ xác minh thủ công; đề tài chưa kết nối mạch điều khiển thanh chắn barrier "
        "và chưa tích hợp thu phí gửi xe.",
    )

    add_h2(doc, "1.4. Phương pháp nghiên cứu và lựa chọn công nghệ")
    add_h3(doc, "1.4.1. Phương pháp nghiên cứu")
    add_p(
        doc,
        "Đề tài kết hợp 4 phương pháp: tổng hợp quy định biển số [1], [2] và kiến thức các môn cơ sở ngành; phân tích thiết kế "
        "có cấu trúc (BFD, DFD 3 mức, ERD) [4] cùng thiết kế OOP [6]; thực nghiệm đối chứng Ablation bật/tắt từng bước [9]; và "
        "đánh giá giới hạn qua 5 ca biên thực tế.",
    )
    add_h3(doc, "1.4.2. Lựa chọn công nghệ và hệ quản trị cơ sở dữ liệu")
    add_p(
        doc,
        "Ứng dụng Web dùng ASP.NET Core MVC (.NET 10) và Entity Framework Core 10 tại cổng 5000 [10]. Dịch vụ nhận diện dùng "
        "Python 3.11 FastAPI chạy ONNX Runtime CPU tại cổng 8000 [12]. Tầng dữ liệu chọn MS SQL Server 2025 [11] dựa trên kết quả "
        "so sánh 4 tiêu chí chính tại Bảng 1.2.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_2_DBMS_COMPARISON["caption"],
        rcd.TABLE_1_2_DBMS_COMPARISON["headers"],
        rcd.TABLE_1_2_DBMS_COMPARISON["rows"],
        rcd.TABLE_1_2_DBMS_COMPARISON["widths"],
    )
    add_p(doc, rcd.DBMS_CONCLUSION_PARAGRAPH)

    add_h2(doc, "1.5. Ý nghĩa thực tiễn và dự toán chi phí")
    add_p(
        doc,
        "Hệ thống đạt thời gian đọc dưới 60 ms/ảnh trên CPU và sửa tay dưới 3 giây, góp phần giảm ùn tắc cổng trường "
        "và hỗ trợ theo dõi mật độ xe điện PCCC. Dự toán triển khai thử nghiệm cho một cụm cổng hai làn khoảng 14,7 triệu đồng "
        "như chi tiết tại Bảng 1.3.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_1_3_BOM["caption"],
        rcd.TABLE_1_3_BOM["headers"],
        rcd.TABLE_1_3_BOM["rows"],
        rcd.TABLE_1_3_BOM["widths"],
    )

    add_h2(doc, "1.6. Bố cục báo cáo")
    add_p(
        doc,
        "Báo cáo gồm 4 chương chính, Tài liệu tham khảo và Phụ lục hướng dẫn cài đặt, sử dụng. Chương 1 trình bày tổng quan, "
        "mục tiêu, lựa chọn công nghệ và dự toán; Chương 2 tóm tắt cơ sở lý thuyết nền tảng; Chương 3 trình bày phân tích thiết kế, "
        "giao diện Web và thực nghiệm đánh giá OCR; Chương 4 tổng kết kết quả, hạn chế và hướng phát triển.",
    )


def build_chapter_2(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 2. CƠ SỞ LÝ THUYẾT", page_break_before=True)

    add_h2(doc, "2.1. Kiến trúc ASP.NET Core MVC (.NET 10) và mô hình 3 tầng")
    add_p(
        doc,
        "ASP.NET Core MVC (.NET 10) tách ứng dụng Web thành ba phần rõ ràng theo mẫu thiết kế Web hiện đại [8], [10]: Model chứa dữ liệu, "
        "View dựng trang HTML bằng Razor Views kết hợp Bootstrap 5 và Chart.js cục bộ, còn Controller tiếp nhận yêu cầu HTTP và kiểm tra phiên Cookie SHA-256.",
    )
    add_p(
        doc,
        "Kiến trúc tổng thể 3 tầng của hệ thống ALPR được minh họa trên Hình 2.1. Khi nhân viên tải ảnh hoặc video tại cổng 5000, "
        "lớp AlprAiClient gửi yêu cầu sang dịch vụ Python FastAPI tại cổng 8000, lưu ảnh cắt dạng tệp JPEG vào ổ đĩa rồi ghi "
        "kết quả khớp lượt vào MS SQL Server 2025 tại cổng 1433.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_2_1_KienTrucHeThong.png",
        "Hình 2.1. Kiến trúc 3 tầng giữa Web .NET 10, AI và SQL Server 2025",
        width_cm=15.8,
    )

    add_h2(doc, "2.2. Truy cập dữ liệu bằng Entity Framework Core 10 và SqlDataReader")
    add_p(
        doc,
        "Tầng dữ liệu AlprWebMvc kết hợp Entity Framework Core 10 (AppDbContext) và SqlDataReader [10]. Các chức năng danh mục CRUD, "
        "đăng nhập và kiểm toán gọi thủ tục lưu trữ qua FromSqlRaw kèm SqlParameter để tránh lỗi SQL Injection; các thủ tục thống kê "
        "trả về nhiều bảng kết quả dùng SqlDataReader đọc tuần tự như tóm tắt tại Bảng 2.1.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_2_1_DATA_ACCESS["caption"],
        rcd.TABLE_2_1_DATA_ACCESS["headers"],
        rcd.TABLE_2_1_DATA_ACCESS["rows"],
        rcd.TABLE_2_1_DATA_ACCESS["widths"],
    )

    add_h2(doc, "2.3. Chuẩn hóa 3NF/BCNF, chỉ mục B+Tree và bảo toàn dữ liệu")
    add_p(
        doc,
        "Theo lý thuyết thiết kế cơ sở dữ liệu quan hệ [3], lược đồ đạt chuẩn 3NF khi mỗi cột chỉ chứa giá trị đơn và không có cột không khóa "
        "nào phụ thuộc bắc cầu vào khóa chính. Khi mọi thuộc tính xác định (như mã định danh, số điện thoại, tên đăng nhập, biển số đăng ký) "
        "đều được khai báo khóa chính hoặc ràng buộc UNIQUE làm siêu khóa, bảng đạt luôn dạng chuẩn BCNF.",
    )
    add_p(
        doc,
        "Trên MS SQL Server 2025 [5], [11], hệ thống dùng 4 cơ chế bảo đảm tốc độ và tính đúng đắn dữ liệu: chỉ mục cây B+Tree kèm cột phủ "
        "INCLUDE và lọc WHERE giúp tìm lượt xe mở theo O(log D); AFTER Trigger kiểm tra bảng ảo inserted/deleted để hoàn tác nếu quá "
        "sức chứa hoặc chạm trần PCCC; 47 Stored Procedures và 3 UDF đóng gói nghiệp vụ; cùng phân quyền ROLE, GRANT và lệnh cấm DENY.",
    )

    add_h2(doc, "2.4. Phương pháp lập trình hướng đối tượng (OOP) và giao diện ABC")
    add_p(
        doc,
        "Lập trình hướng đối tượng (OOP) là một phương pháp lập trình tổ chức mã nguồn theo các đối tượng gồm dữ liệu và hành vi, "
        "không phải tên của một ngôn ngữ lập trình [6]. Phương pháp này có 4 tính chất là trừu tượng hóa, đóng gói, kế thừa và đa hình.",
    )
    add_p(
        doc,
        "Trong Python 3.11, dịch vụ AI dùng lớp trừu tượng ABC để tách 6 giao diện độc lập: IVideoFrameBuffer (đệm khung hình), "
        "ISessionFilter (gộp phiên video), IPlateDetector (tìm biển số và màu xe), IPlatePreprocessor (đánh giá và chỉnh ảnh), "
        "IPlateOcrEngine (đọc ký tự) và IPlatePostProcessor (chuẩn hóa biển Việt Nam). Lớp AlprGatePipeline nhận 6 thành phần này "
        "qua hàm khởi tạo để dễ thay thế và kiểm thử riêng từng phần.",
    )

    add_h2(doc, "2.5. Nhận diện biển số ONNX CPU và các giải thuật tự cài đặt")
    add_p(
        doc,
        "Để chạy nhanh dưới 60 ms/ảnh mà không cần card GPU rời, hệ thống dùng ONNX Runtime CPU và OpenCV [12] nạp sẵn 2 mô hình nhẹ: "
        "yolo-v9-t-384 (khoảng 7,4 MB) phát hiện khung biển số và cct-xs-v2 (khoảng 3,2 MB) đọc trực tiếp cả biển 1 dòng lẫn 2 dòng. "
        "Xung quanh hai mô hình là các cấu trúc dữ liệu và giải thuật do em tự cài đặt [7]:",
    )
    add_list_item(
        doc, "- ", "",
        "Bộ đệm khung hình và gộp phiên video: FrameRingBuffer giữ đúng 1 khung hình mới nhất theo thời gian O(1); "
        "PlateSessionCooldownFilter gom các lượt đọc trùng trong cửa sổ 7,0 giây (kể cả lệch 1 ký tự theo Levenshtein) và chọn kết quả có độ tin cậy cao nhất.",
    )
    add_list_item(
        doc, "- ", "",
        "Lọc khung trùng Greedy NMS và trích màu sơn HSV: tính độ chồng lấp IoU giữa các khung dự đoán và loại khung trùng có IoU > 0,45; "
        "vùng thân xe phía trên biển số được chuyển sang hệ màu HSV để lấy màu sơn chính phục vụ kiểm tra chống tráo biển.",
    )
    add_list_item(
        doc, "- ", "",
        "Đo độ mờ Laplacian, chỉnh nghiêng Canny và chỉnh sáng Gamma LUT: tính phương sai Laplacian trên ảnh xám để phát hiện ảnh mờ "
        "(phương sai < 55,0 gán DieuKienAnh = 5); ảnh nghiêng được dò biên Canny và xoay thử 10 góc (\u201115 đến +15 độ); ảnh tối hoặc lóa được chỉnh sáng qua bảng tra Gamma 256 mức.",
    )
    add_list_item(
        doc, "- ", "",
        "Chuẩn hóa biển Việt Nam (Positional FSM) và tìm mờ Levenshtein: bộ lọc FSM duyệt từng vị trí ký tự theo Thông tư 58/2020 [1] và 24/2023 [2], "
        "loại 5 chữ cấm I, J, O, Q, W ở phần seri và sửa lỗi nhầm khác nhóm (O/D/Q → 0, B ↔ 8, S ↔ 5); thuật toán quy hoạch động Levenshtein "
        "được cài trên cả Python và T-SQL để gợi ý 3 biển số gần nhất (sai khác ≤ 2 ký tự).",
    )


def build_chapter_3(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 3. PHÂN TÍCH THIẾT KẾ HỆ THỐNG VÀ THỰC NGHIỆM", page_break_before=True)

    add_h2(doc, "3.1. Phân tích yêu cầu hệ thống")
    add_h3(doc, "3.1.1. Yêu cầu chức năng và phân quyền")
    add_p(
        doc,
        "Hệ thống chia người dùng thành 3 vai trò gồm Quản trị viên (Admin), Giám sát an ninh PCCC (SecuritySupervisor) "
        "và Bảo vệ trực cổng (Guard) như Bảng 3.1. Các nghiệp vụ vận hành tuân theo 6 nhóm quy tắc chính tại Bảng 3.2.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_1_RBAC_MATRIX["caption"],
        rcd.TABLE_3_1_RBAC_MATRIX["headers"],
        rcd.TABLE_3_1_RBAC_MATRIX["rows"],
        rcd.TABLE_3_1_RBAC_MATRIX["widths"],
        pad_v_dxa="6",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_2_BUSINESS_RULES["caption"],
        rcd.TABLE_3_2_BUSINESS_RULES["headers"],
        rcd.TABLE_3_2_BUSINESS_RULES["rows"],
        rcd.TABLE_3_2_BUSINESS_RULES["widths"],
        keep_together=True,
        pad_v_dxa="6",
    )

    add_h3(doc, "3.1.2. Yêu cầu phi chức năng")
    add_list_item(doc, "- ", "", "Tốc độ: thời gian suy luận trên CPU đạt dưới 60 ms/ảnh; truy vấn khớp lượt SQL phản hồi trong vài mili-giây.")
    add_list_item(doc, "- ", "", "Toàn vẹn dữ liệu: cập nhật sức chứa bãi, số xe điện PCCC và sửa tay thực thi trong giao dịch có Trigger tự hoàn tác khi lỗi.")
    add_list_item(doc, "- ", "", "Bảo mật và vận hành cục bộ: xác thực Cookie SHA-256, lệnh DENY khóa lịch sử sửa trong SQL; thư viện Web và ONNX vận hành cục bộ không phụ thuộc Internet.")

    add_h2(doc, "3.2. Sơ đồ phân rã chức năng (BFD)")
    add_p(
        doc,
        "Áp dụng quy trình phân tích có cấu trúc [4], hệ thống được phân rã thành 4 nhánh chức năng mức 1 (Quản lý truy cập và danh mục; "
        "Hồ sơ xe nội bộ và danh sách đen; Nhận diện AI, đối chiếu vào/ra và kiểm toán; Tra cứu nhật ký, thống kê PCCC và thực nghiệm OCR) "
        "gồm 15 chức năng lá như thể hiện chi tiết trên Hình 3.1.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_1_BFD.png",
        "Hình 3.1. Sơ đồ phân rã chức năng nghiệp vụ BFD (4 nhánh, 15 lá)",
        width_cm=15.8,
    )

    add_h2(doc, "3.3. Sơ đồ Use-case hệ thống")
    add_p(
        doc,
        "Sơ đồ Use-case tổng quát trên Hình 3.2 mô tả phạm vi thao tác của 3 nhóm tác nhân cùng quan hệ <<include>> "
        "tới bước Đăng nhập. Luồng xử lý của 5 ca sử dụng chính được tóm tắt tại Bảng 3.3.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_2_UseCase.png",
        "Hình 3.2. Sơ đồ Use-case tổng quát theo 3 vai trò người dùng",
        width_cm=15.6,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_4_USECASES["caption"],
        rcd.TABLE_3_4_USECASES["headers"],
        rcd.TABLE_3_4_USECASES["rows"],
        rcd.TABLE_3_4_USECASES["widths"],
    )

    add_h2(doc, "3.4. Sơ đồ luồng dữ liệu (DFD) các mức")
    add_h3(doc, "3.4.1. Sơ đồ DFD Mức 0 và DFD Mức 1")
    add_p(
        doc,
        "Sơ đồ DFD Mức 0 trên Hình 3.3 [4] mô tả 12 luồng thông tin vào/ra (F1 đến F12) trao đổi giữa 3 tác nhân ngoài "
        "và Tiến trình 0 của hệ thống ALPR.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_3_DFD_Muc0.png",
        "Hình 3.3. Sơ đồ luồng dữ liệu mức bối cảnh (DFD Mức 0)",
        width_cm=15.8,
    )
    add_p(
        doc,
        "Phân rã từ Tiến trình 0, sơ đồ DFD Mức 1 trên Hình 3.4 tách rõ 4 tiến trình chính tương ứng BFD, giữ nguyên 12 luồng "
        "F1..F12 và kết nối tới 8 kho dữ liệu D1..D8 ứng với 8 bảng cơ sở dữ liệu.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_4_DFD_Muc1.png",
        "Hình 3.4. Sơ đồ luồng dữ liệu mức đỉnh (DFD Mức 1)",
        width_cm=15.8,
    )

    add_h3(doc, "3.4.2. Sơ đồ luồng dữ liệu chi tiết (DFD Mức 2)")
    add_p(
        doc,
        "Nhánh 1 của DFD Mức 2 được trình bày trên Hình 3.5a, phân rã Tiến trình 1 thành 4 bước xác thực Cookie SHA-256 "
        "và quản lý các danh mục nhân viên, bãi xe, cổng kiểm soát, loại phương tiện (kho D1..D4).",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_5a_DFD_Muc2_Nhanh1.png",
        "Hình 3.5a. Sơ đồ DFD Mức 2 - Nhánh 1: Truy cập và danh mục",
        width_cm=15.8,
    )
    add_p(
        doc,
        "Nhánh 2 được minh họa trên Hình 3.5b, mô tả quy trình kiểm tra chặn xe thuộc danh sách đen trước khi lưu hồ sơ "
        "phương tiện đăng ký nội bộ và cập nhật danh sách cảnh báo an ninh.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_5b_DFD_Muc2_Nhanh2.png",
        "Hình 3.5b. Sơ đồ DFD Mức 2 - Nhánh 2: Xe nội bộ và danh sách đen",
        width_cm=15.8,
    )
    add_p(
        doc,
        "Nhánh 3 được trình bày trên Hình 3.5c, thể hiện luồng nhận diện YOLOv9-t, đọc OCR và chuẩn hóa FSM, đối chiếu vào/ra "
        "3 lớp qua sp_GhiNhanVaDoiSanhVaoRa và thao tác sửa tay ghi vết vào kho D8 (LichSuSuaBienSo).",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_5c_DFD_Muc2_Nhanh3.png",
        "Hình 3.5c. Sơ đồ DFD Mức 2 - Nhánh 3: Nhận diện và đối sánh cổng",
        width_cm=15.8,
    )
    add_p(
        doc,
        "Nhánh 4 được minh họa trên Hình 3.5d, mô tả 4 tiến trình tra cứu nhật ký đa năng (kèm tìm mờ Levenshtein và xuất CSV), "
        "thống kê mật độ 24 giờ theo trần PCCC, phát hiện xe đỗ quá hạn và thực nghiệm kiểm thử 15 ảnh OCR.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_5d_DFD_Muc2_Nhanh4.png",
        "Hình 3.5d. Sơ đồ DFD Mức 2 - Nhánh 4: Tra cứu, PCCC và thực nghiệm",
        width_cm=15.8,
    )

    add_h2(doc, "3.5. Thiết kế cơ sở dữ liệu trên MS SQL Server 2025")
    add_h3(doc, "3.5.1. Sơ đồ thực thể kết hợp (ERD) mức quan niệm và mức vật lý")
    add_p(
        doc,
        "Cơ sở dữ liệu DB_NhanDienBienSo được thiết kế từ sơ đồ ERD mức quan niệm (Hình 3.6) gồm 8 thực thể và 10 mối kết hợp [3]. "
        "Riêng thực thể NHAT_KY_VAO_RA có liên kết tự tham chiếu nối mỗi lượt RA về đúng lượt VÀO đang mở.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_6_CDM_Merise.png",
        "Hình 3.6. Sơ đồ thực thể kết hợp mức quan niệm (8 thực thể)",
        width_cm=15.6,
    )
    add_p(
        doc,
        "Từ mô hình quan niệm, hệ thống chuyển sang lược đồ quan hệ vật lý trên MS SQL Server 2025 như Hình 3.7 (tệp thiết kế lưu tại designs/). "
        "Quá trình chuẩn hóa xác định khóa ứng viên dựa trên tập phụ thuộc hàm (FD) [3], bảo đảm cả 8 bảng đều dùng khóa chính đơn, "
        "tách thuộc tính mô tả về bảng danh mục gốc (đạt 3NF) và gắn ràng buộc UNIQUE cho mọi thuộc tính xác định (đạt BCNF). "
        "Riêng hai cột SoChoDangChiem và SoXeDienDangDo trong bảng KhuVucBaiXe là các bộ đếm trạng thái có kiểm soát, được đồng bộ tức thì "
        "bằng Trigger giao dịch nhằm tránh phải quét toàn bộ bảng nhật ký mỗi khi có xe qua cổng.",
    )
    add_diagram_figure(
        doc,
        DIAG_DIR / "Hinh_3_7_ERD_VatLy.png",
        "Hình 3.7. Lược đồ quan hệ vật lý 8 bảng của DB_NhanDienBienSo",
        width_cm=15.6,
    )

    add_h3(doc, "3.5.2. Tóm tắt bảng dữ liệu, chỉ mục B+Tree, Trigger và thủ tục lưu trữ")
    add_p(
        doc,
        "Bảng 3.4 tóm tắt khóa và nhiệm vụ của 8 bảng. Hệ thống cài đặt 4 chỉ mục B+Tree (Bảng 3.5) [11], 3 Trigger giao dịch "
        "(Bảng 3.6) [5], 47 Stored Procedures (41 thủ tục CRUD dạng <TenBang>_DS/_CT/_Them/_Sua/_Xoa cộng CongKiemSoat_Theo_KhuVuc "
        "và 6 thủ tục nghiệp vụ) cùng 3 UDF (fn_ChuanHoaChuoiBienSo, fn_TinhKhoangCachLevenshtein, fn_DanhSachXeDangTrongBai). "
        f"Toàn bộ định nghĩa cột và mã T\u2011SQL chi tiết nằm trong tệp DB_NhanDienBienSo.sql trên kho GitHub ({rcd.REPO_URL}).",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_5_DB_OVERVIEW["caption"],
        rcd.TABLE_3_5_DB_OVERVIEW["headers"],
        rcd.TABLE_3_5_DB_OVERVIEW["rows"],
        rcd.TABLE_3_5_DB_OVERVIEW["widths"],
        caption_page_break_before=True,
        keep_together=True,
        pad_v_dxa="6",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_6_INDEXES["caption"],
        rcd.TABLE_3_6_INDEXES["headers"],
        rcd.TABLE_3_6_INDEXES["rows"],
        rcd.TABLE_3_6_INDEXES["widths"],
        keep_together=True,
        pad_v_dxa="6",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_7_TRIGGERS["caption"],
        rcd.TABLE_3_7_TRIGGERS["headers"],
        rcd.TABLE_3_7_TRIGGERS["rows"],
        rcd.TABLE_3_7_TRIGGERS["widths"],
        keep_together=True,
        pad_v_dxa="6",
    )

    add_h2(doc, "3.6. Thiết kế lớp OOP tầng AI và giao diện Web .NET 10")
    add_h3(doc, "3.6.1. Độ phức tạp giải thuật AI và ánh xạ tuyến Web MVC")
    add_p(
        doc,
        "Tại dịch vụ alpr_ai_service, 6 lớp thực thi các giao diện ABC có độ phức tạp thời gian và bộ nhớ phân tích theo chuẩn giải thuật [7] "
        "tổng hợp tại Bảng 3.7. Tại ứng dụng AlprWebMvc (.NET 10) [8], [10], 12 Controllers kết nối giữa giao diện Razor Views với SQL Server "
        "và dịch vụ AI như Bảng 3.8.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_8_BIG_O["caption"],
        rcd.TABLE_3_8_BIG_O["headers"],
        rcd.TABLE_3_8_BIG_O["rows"],
        rcd.TABLE_3_8_BIG_O["widths"],
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_9_WEB_ROUTES["caption"],
        rcd.TABLE_3_9_WEB_ROUTES["headers"],
        rcd.TABLE_3_9_WEB_ROUTES["rows"],
        rcd.TABLE_3_9_WEB_ROUTES["widths"],
        keep_together=True,
        pad_v_dxa="6",
    )

    add_h3(doc, "3.6.2. Minh họa 6 giao diện vận hành chính")
    add_p(
        doc,
        "Giao diện đăng nhập (/Account/Login) trên Hình 3.8 kiểm tra tài khoản qua hàm băm SHA-256 và cấp Cookie phân quyền cho đúng vai trò sử dụng.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_01_Login.png",
        "Hình 3.8. Giao diện đăng nhập Cookie và băm mật khẩu SHA-256",
        width_cm=15.5,
    )
    add_p(
        doc,
        "Giao diện trực cổng (/GateMonitor) trên Hình 3.9 cho phép tải ảnh hoặc video (Cooldown 7 giây), hiện ảnh đã che biển, màu xe HSV, "
        "kết quả khớp lượt 3 lớp và hỗ trợ phím tắt Alt+1..3 sửa tay nhanh.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_03_GateMonitor.png",
        "Hình 3.9. Giao diện trực cổng xử lý ảnh/video và sửa tay nhanh",
        width_cm=15.5,
    )
    add_p(
        doc,
        "Giao diện tra cứu nhật ký (/NhatKyVaoRas) trên Hình 3.10 hỗ trợ lọc theo biển số, khoảng thời gian, bật tìm mờ Levenshtein (d ≤ 2) "
        "và xuất tệp CSV cho cán bộ quản lý.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_04_NhatKyVaoRas.png",
        "Hình 3.10. Giao diện tra cứu nhật ký theo biển số và thời gian",
        width_cm=15.5,
    )
    add_p(
        doc,
        "Giao diện bảng điều khiển (/Dashboard) trên Hình 3.11 vẽ biểu đồ lưu lượng 24 giờ bằng Chart.js cục bộ [8], hiển thị tỷ lệ xe điện, "
        "mức trần PCCC từng khu vực và danh sách xe đỗ quá hạn 24 giờ.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_02_Dashboard_PCCC.png",
        "Hình 3.11. Giao diện bảng điều khiển lưu lượng 24 giờ và PCCC",
        width_cm=15.5,
    )
    add_p(
        doc,
        "Giao diện thực nghiệm OCR (/OcrBenchmark) trên Hình 3.12 cho phép bật/tắt Tiền xử lý và FSM trên 15 ảnh mẫu (mặc định che số giữa) "
        "kèm bảng thống kê sai số theo 5 điều kiện ảnh từ SQL Server.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_06_OcrBenchmark.png",
        "Hình 3.12. Giao diện thực nghiệm 15 ảnh mẫu và sai số OCR",
        width_cm=15.5,
    )
    add_p(
        doc,
        "Giao diện kiểm toán ca trực (/NhatKyVaoRas/AuditLog) trên Hình 3.13 liệt kê đầy đủ các lần sửa biển số thủ công từ bảng LichSuSuaBienSo "
        "(biển trước sửa, sau sửa, lý do và thời gian thao tác) để kiểm soát chống gian lận.",
    )
    add_ui_figure(
        doc,
        UI_DIR / "UI_05_AuditLog.png",
        "Hình 3.13. Giao diện nhật ký hậu kiểm sửa biển số thủ công",
        width_cm=15.5,
    )

    add_h2(doc, "3.7. Thực nghiệm định lượng và phân tích lỗi OCR (CLO3 & CLO4)")
    add_h3(doc, "3.7.1. Đối chứng lựa chọn mô hình OCR trên CPU")
    add_p(
        doc,
        "Em đo đối chứng trực tiếp hai mô hình OCR chạy trên ONNX CPU là fast-alpr (cct-xs-v2) và RapidOCR trên cùng 15 ảnh "
        "biển số Việt Nam [12]. Kết quả tại Bảng 3.9 cho thấy cct-xs-v2 nhanh hơn 8 đến 10 lần và đọc đúng 15/15 ảnh cả 1 dòng lẫn 2 dòng.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_10_OCR_BENCHMARK["caption"],
        rcd.TABLE_3_10_OCR_BENCHMARK["headers"],
        rcd.TABLE_3_10_OCR_BENCHMARK["rows"],
        rcd.TABLE_3_10_OCR_BENCHMARK["widths"],
    )
    add_p(
        doc,
        "Cần phân biệt phạm vi đo thời gian giữa các thực nghiệm: mức 29,6–42,9 ms tại Bảng 3.9 là độ trễ suy luận OCR thuần trên 15 ảnh chuẩn, "
        "mức 37,67–56,13 ms tại Bảng 3.10 là độ trễ trung bình toàn pipeline AI cho 60 mẫu 4 điều kiện, còn con số 49,8 ms trên Hình 3.12 "
        "là độ trễ khứ hồi cả vòng Web tại /OcrBenchmark (nơi bảng thống kê bên dưới lấy từ 14 bản ghi SQL mẫu khởi tạo, tách biệt với tập 60 ảnh Ablation).",
    )

    add_h3(doc, "3.7.2. Thực nghiệm Ablation 60 lượt đo trên 4 điều kiện ảnh")
    add_p(
        doc,
        "Hệ thống chạy thử nghiệm Ablation và thống kê tỷ lệ lỗi ký tự CER [9] trên 60 mẫu thuộc 4 điều kiện ảnh (01_BanNgay, 02_BanDem, "
        "03_BienNghieng, 04_BienBan_CheKhuat) kèm video luồng 2 xe demo_gate_clip.mp4 và vượt qua đủ 35/35 bài kiểm thử đơn vị "
        "(test_fsm_and_algorithms.py). Kết quả đo chi tiết được trình bày tại Bảng 3.10.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_11_ABLATION["caption"],
        rcd.TABLE_3_11_ABLATION["headers"],
        rcd.TABLE_3_11_ABLATION["rows"],
        rcd.TABLE_3_11_ABLATION["widths"],
        keep_together=True,
        pad_v_dxa="4",
    )
    add_p(
        doc,
        "Từ Bảng 3.10, em rút ra 3 nhận xét đánh giá định lượng theo CLO4:",
        space_before=9.0,
        space_after=5.0,
    )
    add_list_item(
        doc, "- ", "",
        "Positional FSM nâng tỷ lệ đúng khuôn dạng Việt Nam từ 0% lên 100% ở ảnh ban ngày (CER = 0,00%, 52,27 ms) và giữ đúng quy cách trên mọi mẫu đọc đúng.",
        space_after=5.0,
    )
    add_list_item(
        doc, "- ", "",
        "Trên ảnh nghiêng 8,5 độ, cơ chế chỉ bật xoay Canny khi góc > 12 độ và chênh tin cậy > +5% giúp tránh nhiễu nội suy, giữ vững 73,3% (CER 16,00%, 37,67 ms).",
        space_after=5.0,
    )
    add_list_item(
        doc, "- ", "",
        "Các cặp nhầm nhiều nhất khi ảnh xấu là 2 → 7 (4 lần), 3 → 5, F → G, 1 → 0, 7 → 6, Y → V (cùng 3 lần) đều cùng miền số hoặc chữ nên FSM không thể tự sửa, "
        "khẳng định vai trò của tìm mờ Levenshtein (d ≤ 2) và sửa tay lưu vết.",
        space_after=6.0,
    )
    add_p(
        doc,
        "Bốn mẫu ảnh minh họa kết quả định vị và nhận diện đã được làm mờ, che biển số thật để bảo vệ quyền riêng tư như trên Hình 3.14.",
        space_after=6.0,
    )
    doc.paragraphs[-1].paragraph_format.keep_with_next = True
    masked_imgs = sorted(MASKED_DIR.glob("masked_*.jpg"))[:4]
    add_masked_grid_figure(
        doc,
        masked_imgs,
        "Hình 3.14. Minh họa 4 mẫu nhận diện đã che biển số thật",
    )

    add_h3(doc, "3.7.3. Đánh giá giới hạn qua 5 ca biên thực tế ngoài tập chuẩn (CLO4)").paragraph_format.page_break_before = True
    add_p(
        doc,
        "Để kiểm chứng giới hạn OCR và FSM, em thử thêm 5 ca biên (ốc vít che nét, băng keo dán số cuối, góc xiên, biển nước ngoài và 2 xe nghiêng 38°) tại Bảng 3.11.",
        space_after=6.0,
    )
    add_bw_table(
        doc,
        rcd.TABLE_3_12_EDGE_CASES["caption"],
        rcd.TABLE_3_12_EDGE_CASES["headers"],
        rcd.TABLE_3_12_EDGE_CASES["rows"],
        rcd.TABLE_3_12_EDGE_CASES["widths"],
        keep_together=True,
        pad_v_dxa="8",
    )
    add_p(
        doc,
        "Bảng 3.11 cho thấy hệ thống chặn an toàn Ca 1 (mã 02 không hợp lệ), biển Nhật 2955 và đọc đúng 43-G1 ***.34 nghiêng 38° trong 55 ms. "
        "Tuy nhiên Ca 2 (tin cậy ảo 99,95% dù thiếu 1 số) và Ca 3 (51H thành 11H hợp lệ) chứng minh vẫn cần đối chiếu loại xe, màu HSV, Levenshtein và bảo vệ xác minh thủ công.",
        space_before=9.0,
        space_after=6.0,
    )


def build_chapter_4(doc: Document) -> None:
    add_h1(doc, "CHƯƠNG 4. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN", page_break_before=True)

    add_h2(doc, "4.1. Kết quả đạt được")
    add_p(
        doc,
        "Hệ thống đã hoàn thành các mục tiêu đề ra và đáp ứng đủ 4 chuẩn đầu ra học phần như tổng hợp tại Bảng 4.1:",
    )
    add_list_item(
        doc, "- ", "",
        "Cơ sở dữ liệu MS SQL Server 2025: xây dựng DB_NhanDienBienSo.sql gồm 8 bảng chuẩn 3NF/BCNF, 4 chỉ mục B+Tree, 3 Trigger giao dịch, "
        "47 Stored Procedures, 3 UDF và phân quyền RBAC khóa sửa/xóa lịch sử kiểm toán.",
    )
    add_list_item(
        doc, "- ", "",
        "Dịch vụ nhận diện Python 3.11 ONNX CPU: thiết kế theo phương pháp OOP với 6 giao diện ABC, đạt độ trễ 29,6 đến 42,9 ms/ảnh trên CPU; "
        "tự cài đặt RingBuffer, CooldownFilter, IoU/NMS, HSV, Laplacian, Canny Deskew, Gamma LUT, Positional FSM và Levenshtein DP (đạt 35/35 unit tests).",
    )
    add_list_item(
        doc, "- ", "",
        "Ứng dụng Web ASP.NET Core MVC (.NET 10) và EF Core 10: hoàn thiện 12 Controllers, xác thực Cookie SHA-256 theo 3 vai trò, màn hình trực cổng "
        "ảnh/video phím tắt Alt+1..3, tra cứu biển số và thời gian, lưu vết sửa tay, thống kê PCCC (Chart.js cục bộ), OcrBenchmark và 6 danh mục CRUD.",
    )
    add_list_item(
        doc, "- ", "",
        "Thực nghiệm định lượng và bảo mật dữ liệu (CLO4): đo Ablation 60 lượt trên 4 điều kiện ảnh, phân tích 5 ca biên chỉ rõ giới hạn hậu xử lý "
        "và che kín toàn bộ biển số thật trong báo cáo cũng như kho mã nguồn GitHub.",
    )
    add_bw_table(
        doc,
        rcd.TABLE_4_1_CLO_RUBRIC["caption"],
        rcd.TABLE_4_1_CLO_RUBRIC["headers"],
        rcd.TABLE_4_1_CLO_RUBRIC["rows"],
        rcd.TABLE_4_1_CLO_RUBRIC["widths"],
    )

    add_h2(doc, "4.2. Hạn chế thực tế")
    add_p(
        doc,
        "Quá trình thực nghiệm ghi nhận 4 hạn chế chính cần tiếp tục cải tiến:",
    )
    add_list_item(
        doc, "- ", "",
        "Độ chính xác trên ảnh ban đêm (73,3%) và biển mờ bẩn, che khuất (66,7%) còn chịu giới hạn của mô hình nhẹ trên CPU với các cặp ký tự dễ nhầm cùng miền (2→7, 3→5, F→G).",
    )
    add_list_item(
        doc, "- ", "",
        "Khi vật cản che mất ký tự nhưng chuỗi còn lại vẫn khớp mã tỉnh hợp lệ (Ca 2 tin cậy ảo 99,95% hoặc Ca 3 góc xiên 51H → 11H), FSM không thể tự phát hiện nếu thiếu đối chiếu lớp 3.",
    )
    add_list_item(
        doc, "- ", "",
        "Xoay phẳng 2D chưa xử lý được ảnh chụp xiên phối cảnh góc hẹp khiến chữ số bị co nét.",
    )
    add_list_item(
        doc, "- ", "",
        "Hệ thống mới nhận tệp ảnh và video tải lên, chưa chạy luồng camera RTSP 24/7 kết nối mạch điều khiển barrier phần cứng.",
    )

    add_h2(doc, "4.3. Hướng phát triển")
    add_list_item(
        doc, "1. ", "Tinh chỉnh (fine-tune) OCR trên dữ liệu cổng trường: ",
        "Thu thập thêm mẫu ban đêm, ngược sáng và biển dính bùn tại bãi xe NTU để tinh chỉnh mô hình OCR nhẹ, giảm tỷ lệ lỗi ký tự CER xuống dưới 5%.",
    )
    add_list_item(
        doc, "2. ", "Bỏ phiếu đa khung hình chống tin cậy ảo trên video: ",
        "Kết hợp bỏ phiếu đa khung hình (temporal voting) trong cửa sổ 7 giây với độ dài hình học biển để loại bỏ ca tin cậy ảo 99,95% khi vật cản che thoáng qua.",
    )
    add_list_item(
        doc, "3. ", "Hiệu chỉnh phối cảnh 4 góc biển số: ",
        "Phát hiện 4 đỉnh viền biển số để kéo thẳng phối cảnh trước khi đọc OCR, hạn chế lỗi co nét chữ số 5 thành 1 khi chụp xiên.",
    )
    add_list_item(
        doc, "4. ", "Thu luồng Camera IP RTSP 24/7 và điều khiển Barrier: ",
        "Tái sử dụng FrameRingBuffer và PlateSessionCooldownFilter (7 giây) để đọc trực tiếp luồng RTSP từ camera cổng và gửi "
        "tín hiệu đóng mở thanh chắn tự động.",
    )


def build_references_and_appendix(doc: Document) -> None:
    add_h1(doc, "TÀI LIỆU THAM KHẢO", page_break_before=True)
    for ref in rcd.REFERENCES_LIST:
        p = doc.add_paragraph(style="Normal")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.9)
        p.paragraph_format.first_line_indent = Cm(-0.9)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4.0)
        p.paragraph_format.line_spacing = 1.25
        r = p.add_run(inject_prose_soft_breaks(ref))
        style_run(r, size_pt=13.0)

    # SINGLE CONCISE APPENDIX (STRICTLY 2 PAGES FOR CLO3, SYNCED WITH README.md)
    add_h1(doc, "PHỤ LỤC. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG HỆ THỐNG", page_break_before=True)
    add_p(doc, rcd.APPENDIX_INTRO, space_after=4.0)

    add_appendix_subh(doc, "1. Yêu cầu môi trường, khởi tạo CSDL và khởi chạy")
    for req_txt in rcd.APPENDIX_PREREQS:
        add_list_item(doc, "- ", "", req_txt, space_after=3.0)
    for step_desc, cmds in rcd.APPENDIX_INSTALL_STEPS:
        add_list_item(doc, "- ", "", step_desc, space_after=1.5)
        for idx_c, cmd in enumerate(cmds):
            add_cmd_line(doc, cmd, space_after=(3.0 if idx_c == len(cmds) - 1 else 1.0))

    add_appendix_subh(doc, "2. Tài khoản mẫu theo phân quyền RBAC (/Account/Login)")
    for idx_a, acc_txt in enumerate(rcd.APPENDIX_ACCOUNTS):
        add_list_item(
            doc, "- ", "", acc_txt,
            space_after=3.0,
            keep_with_next=(idx_a < len(rcd.APPENDIX_ACCOUNTS) - 1),
        )

    add_appendix_subh(doc, "3. Cấu trúc bộ ảnh kiểm thử 4 điều kiện")
    for ds_txt in rcd.APPENDIX_DATASET_BULLETS:
        add_list_item(doc, "- ", "", ds_txt, space_after=3.0)

    add_appendix_subh(doc, "4. Quy trình thao tác chính theo vai trò")
    for lead, rest in rcd.APPENDIX_WORKFLOWS:
        add_list_item(doc, "", lead, rest, space_after=3.0)


def populate_filtered_abbreviations(doc: Document, anchor_p) -> int:
    """Populate DANH MUC CAC TU VIET TAT with ONLY abbreviations that appear in the generated report text."""
    full_prose = "\n".join(PROSE_BUFFER)
    used_rows: List[List[str]] = []
    for abbr, full_en, desc_vi in rcd.ABBREVIATIONS_CANDIDATES:
        tokens = [t.strip() for t in abbr.split("/") if t.strip()]
        found = any(re.search(rf"(?<![A-Za-z0-9]){re.escape(tok)}(?![A-Za-z0-9])", full_prose) for tok in tokens)
        if found:
            used_rows.append([abbr, full_en, desc_vi])
    add_bw_table(
        doc,
        caption=None,
        headers=["Viết tắt", "Cụm từ gốc", "Giải thích trong đồ án"],
        rows=used_rows,
        col_widths_cm=[2.1, 6.2, 7.7],
        register_in_lot=False,
        insert_before_el=anchor_p._p,
        pad_v_dxa="66",
    )
    anchor_p._p.getparent().remove(anchor_p._p)
    return len(used_rows)


def enforce_post_table_breathing_space(doc: Document, min_before_pt: float = 10.0) -> int:
    """Guarantee >= 9-10pt breathing space on the paragraph immediately following every bordered table."""
    min_twips = int(round(min_before_pt * 20))
    body = doc.element.body
    children = list(body)
    updated = 0
    for idx, el in enumerate(children[:-1]):
        if el.tag != qn("w:tbl"):
            continue
        # Skip borderless cover/sub-cover metadata tables
        tblPr = el.find(qn("w:tblPr"))
        if tblPr is not None:
            bdr = tblPr.find(qn("w:tblBorders"))
            if bdr is not None:
                top_b = bdr.find(qn("w:top"))
                if top_b is not None and top_b.get(qn("w:val")) == "none":
                    continue
        nxt = children[idx + 1]
        if nxt.tag != qn("w:p"):
            continue
        pPr = nxt.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            nxt.insert(0, pPr)
        # Skip if next paragraph starts a new page (pageBreakBefore)
        if pPr.find(qn("w:pageBreakBefore")) is not None:
            continue
        spacing = pPr.find(qn("w:spacing"))
        if spacing is None:
            spacing = OxmlElement("w:spacing")
            pPr.append(spacing)
        cur_before = int(spacing.get(qn("w:before")) or 0)
        if cur_before < min_twips:
            spacing.set(qn("w:before"), str(min_twips))
            updated += 1
    return updated


def self_audit_docx(docx_path: Path) -> None:
    """Verify 0 raw plates, 0 landmines, 0 drift words, 0 bullets/em-dashes, Cover-only pgBorders, 100% figure citations."""
    W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paras: List[str] = []
    empty_spacer_paras = 0
    list_bullet_paras = 0
    pg_border_count = 0

    with zipfile.ZipFile(docx_path, "r") as zf:
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        for xml_name in zf.namelist():
            if xml_name.startswith("word/") and xml_name.endswith(".xml"):
                if "document" in xml_name or "header" in xml_name or "footer" in xml_name:
                    tree = ET.fromstring(zf.read(xml_name))
                    if xml_name == "word/document.xml":
                        pg_border_count = len(list(tree.iter(f"{W_NS}pgBorders")))
                        body_el = tree.find(f"{W_NS}body")
                        if body_el is not None:
                            for p_el in body_el.findall(f"{W_NS}p"):
                                pstyle = p_el.find(f"{W_NS}pPr/{W_NS}pStyle")
                                if pstyle is not None and "List" in (pstyle.get(f"{W_NS}val") or ""):
                                    list_bullet_paras += 1
                                t_str = "".join(t_el.text or "" for t_el in p_el.iter(f"{W_NS}t")).strip()
                                if not t_str:
                                    has_special = (
                                        bool(p_el.findall(f".//{W_NS}drawing"))
                                        or bool(p_el.findall(f".//{W_NS}br"))
                                        or bool(p_el.findall(f".//{W_NS}fldChar"))
                                        or bool(p_el.findall(f".//{W_NS}sectPr"))
                                    )
                                    if not has_special:
                                        empty_spacer_paras += 1
                    for p_el in tree.iter(f"{W_NS}p"):
                        t_str = "".join(t_el.text or "" for t_el in p_el.iter(f"{W_NS}t")).strip()
                        if t_str:
                            paras.append(t_str)

    if pg_border_count != 1:
        raise AssertionError(f"Expected pgBorders ONLY on Section 0 (Cover), got {pg_border_count}!")
    if empty_spacer_paras > 0:
        raise AssertionError(f"Found {empty_spacer_paras} empty spacer paragraph(s)!")
    if list_bullet_paras > 0:
        raise AssertionError(f"Found {list_bullet_paras} List Bullet XML paragraph(s)!")

    full_txt = "\n".join(paras).replace("\u200b", "")
    raw_plates = RAW_PLATE_RE.findall(full_txt)
    if raw_plates:
        raise AssertionError(f"Raw plate violation: {raw_plates}")

    zero_hits = [ln for ln in paras if ZERO_PT_RE.search(ln.replace("\u200b", ""))]
    if zero_hits:
        raise AssertionError(f"ZERO_PT_RE hit: {zero_hits[:3]}")

    drift_hits = [
        (STYLE_DRIFT_RE.search(ln.replace("\u200b", "")).group(0), ln[:90])
        for ln in paras
        if STYLE_DRIFT_RE.search(ln.replace("\u200b", ""))
    ]
    if drift_hits:
        raise AssertionError(f"STYLE_DRIFT_RE hit: {drift_hits[:5]}")

    # Check bibliography contains zero raw local filenames
    in_refs = False
    for ln in paras:
        clean_ln = ln.replace("\u200b", "")
        if clean_ln == "TÀI LIỆU THAM KHẢO":
            in_refs = True
            continue
        if in_refs and clean_ln.startswith("PHỤ LỤC"):
            break
        if in_refs and re.search(r"(?i)\.(?:pdf|pptx|docx|md)\b", clean_ln):
            raise AssertionError(f"Raw filename in References: {clean_ln}")

    # Check EVERY registered figure is explicitly cited in prose BEFORE its caption
    clean_paras = [p.replace("\u200b", "").replace("\u00a0", " ") for p in paras]
    body_start = max(i for i, t in enumerate(clean_paras) if t == "CHƯƠNG 1. TỔNG QUAN")
    body_paras = clean_paras[body_start:]
    missing_cites = []
    for _, cap in FIGURE_REGISTRY:
        m = re.match(r"^(Hình\s+\d+\.\d+[a-d]?)\.", cap)
        if not m:
            continue
        fig_id = m.group(1)
        cap_idx = next((i for i, t in enumerate(body_paras) if t.startswith(fig_id + ".")), None)
        if cap_idx is None:
            missing_cites.append(fig_id)
            continue
        preceding = "\n".join(body_paras[max(0, cap_idx - 6) : cap_idx])
        if fig_id not in preceding:
            missing_cites.append(fig_id)
    if missing_cites:
        raise AssertionError(f"Figures missing explicit prose citation right before them: {missing_cites}")

    # Check ALL 12 references [1]..[12] are cited inline in Chapters 1-3
    ch4_idx = next(i for i, t in enumerate(body_paras) if t == "CHƯƠNG 4. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    ch1_3_txt = "\n".join(body_paras[:ch4_idx])
    missing_refs = [f"[{n}]" for n in range(1, 13) if f"[{n}]" not in ch1_3_txt]
    if missing_refs:
        raise AssertionError(f"References uncited in Chapters 1-3: {missing_refs}")

    print(
        f"[SELF-AUDIT PASS] {docx_path.name}: {len(paras)} paras, {len(media_files)} media, "
        f"Figs={len(FIGURE_REGISTRY)} (100% cited), LOT={len(TABLE_REGISTRY)}, "
        f"pgBorders=1(cover), 0 ListBullet, 0 empty spacers, 0 drift, 0 raw plates."
    )



def _polish_figure_intro_flow(doc) -> None:
    """Keep figure intro paragraphs glued to their figures and slightly tune 3 figure widths so 0 extra pages are added."""
    from docx.oxml.ns import qn
    target_intros = ("Hình 3.4", "Hình 3.4", "Hình 3.5c", "Hình 3.5c", "Hình 3.5d", "Hình 3.5d", "Hình 3.6", "Hình 3.6", "Hình 3.7", "Hình 3.7", "Hình 3.9", "Hình 3.9", "Hình 3.10", "Hình 3.10", "Hình 3.11", "Hình 3.11", "Hình 3.12", "Hình 3.12")
    target_widths_cm = {"Hình 3.3.": 13.2, "Hình 3.4.": 14.6, "Hình 3.7.": 14.3, "Hình 3.12.": 14.7}
    paras = doc.paragraphs
    kwn_applied = 0
    resized = []
    for idx in range(len(paras) - 1):
        p_cur = paras[idx]
        p_nxt = paras[idx + 1]
        has_img_next = len(p_nxt._p.xpath('.//w:drawing')) > 0
        if has_img_next and any(t in p_cur.text for t in target_intros):
            p_cur.paragraph_format.keep_with_next = True
            kwn_applied += 1
        if len(p_cur._p.xpath('.//w:drawing')) > 0:
            cap_txt = p_nxt.text.strip()
            for cap_prefix, new_w_cm in target_widths_cm.items():
                if cap_txt.startswith(cap_prefix):
                    new_cx = int(round(new_w_cm * 360000))
                    for ext in p_cur._p.xpath('.//wp:extent'):
                        old_cx = int(ext.get('cx'))
                        old_cy = int(ext.get('cy'))
                        new_cy = int(round(old_cy * new_cx / old_cx))
                        ext.set('cx', str(new_cx))
                        ext.set('cy', str(new_cy))
                    for aext in p_cur._p.xpath('.//pic:spPr/a:xfrm/a:ext'):
                        old_cx = int(aext.get('cx'))
                        old_cy = int(aext.get('cy'))
                        new_cy = int(round(old_cy * new_cx / old_cx))
                        aext.set('cx', str(new_cx))
                        aext.set('cy', str(new_cy))
                    resized.append(f"{cap_prefix}={new_w_cm}cm")
    assert kwn_applied == 9, f"Expected 9 figure intros hooked, got {kwn_applied}"
    assert len(resized) == 4, f"Expected 4 figures resized, got {resized}"
    print(f"[FLOW-POLISH OK] keep_with_next={kwn_applied} | resized={resized}")


def main() -> None:
    global BM_COUNTER
    BM_COUNTER = 0
    TOC_REGISTRY.clear()
    FIGURE_REGISTRY.clear()
    TABLE_REGISTRY.clear()
    PROSE_BUFFER.clear()

    logo_bytes = extract_ntu_logo_bytes()
    doc = Document()
    configure_document_styles(doc)
    enable_update_fields_on_open(doc)

    # Section 0: Cover (black double border, unnumbered)
    sec_cover = doc.sections[0]
    set_section_page_numbering(sec_cover, fmt=None, start=None, show_footer=False, cover_border=True)
    add_cover_or_subcover(doc, logo_bytes)

    # Section 1: Sub-cover (no border, unnumbered)
    sec_sub = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_page_numbering(sec_sub, fmt=None, start=None, show_footer=False, cover_border=False)
    add_cover_or_subcover(doc, logo_bytes)

    # Section 2: Front-matter (Roman i..)
    p_toc_anchor, p_abbr_anchor, p_lof_anchor, p_lot_anchor = build_front_matter(doc)

    # Section 3: Main body (Arabic 1..)
    build_chapter_1(doc)
    build_chapter_2(doc)
    build_chapter_3(doc)
    build_chapter_4(doc)
    build_references_and_appendix(doc)

    populate_toc_list(doc, p_toc_anchor, TOC_REGISTRY)
    abbr_cnt = populate_filtered_abbreviations(doc, p_abbr_anchor)
    populate_index_list(doc, p_lof_anchor, FIGURE_REGISTRY, size_pt=12.5)
    populate_index_list(doc, p_lot_anchor, TABLE_REGISTRY, size_pt=12.5)
    post_tbl_gaps = enforce_post_table_breathing_space(doc, min_before_pt=10.0)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    _polish_figure_intro_flow(doc)
    doc.save(str(OUT_DOCX))
    print(
        f"[BUILD OK] Wrote {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes) | "
        f"TOC={len(TOC_REGISTRY)} | Abbrs={abbr_cnt} | Figures={len(FIGURE_REGISTRY)} | "
        f"Tables={len(TABLE_REGISTRY)} | PostTblGaps={post_tbl_gaps}"
    )
    self_audit_docx(OUT_DOCX)


if __name__ == "__main__":
    main()
