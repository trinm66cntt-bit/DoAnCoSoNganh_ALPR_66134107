"""Wave 3.5 Rung 1D polisher: balanced TOC fields, restored Hình 3.9 2-col grid, anti-orphan STT & Phụ lục 1 widths."""
import copy
import io
import pathlib
import re
import struct
import subprocess
import sys
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

try:
    from PIL import Image as PilImage
except Exception:
    PilImage = None

try:
    import cv2
    import numpy as np
except Exception:
    cv2 = None
    np = None

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCX_PATH = ROOT / "reports/BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx"
DIAG_SCRIPT = ROOT / "scripts/generate_bw_diagrams.py"

NS_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS_WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
NS_PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
PROP_FIRST_TAGS = {"w:pPr", "w:rPr", "w:tblPr", "w:trPr", "w:tcPr"}


def p_text(el) -> str:
    return "".join(t.text or "" for t in el.iter(qn("w:t"))).strip()


def has_field_syntax(el) -> bool:
    return (
        el.find(f".//{qn('w:fldChar')}") is not None
        or el.find(f".//{qn('w:instrText')}") is not None
        or el.find(f".//{qn('w:fldSimple')}") is not None
    )


def ensure_child(parent, tag_name: str):
    c = parent.find(qn(tag_name))
    if c is None:
        c = OxmlElement(tag_name)
        if tag_name in PROP_FIRST_TAGS:
            parent.insert(0, c)
        else:
            parent.append(c)
    return c


def get_pre_tab_text(p) -> str:
    parts = []
    for child in p:
        if child.tag == qn("w:pPr"):
            continue
        stop = False
        for node in child.iter():
            if node.tag in (qn("w:tab"), qn("w:ptab")):
                stop = True
                break
            if node.tag == qn("w:t"):
                parts.append(node.text or "")
        if stop:
            break
    return "".join(parts).strip()


def replace_pre_tab_text(p, new_text: str):
    t_nodes = []
    for child in p:
        if child.tag == qn("w:pPr"):
            continue
        stop = False
        for node in child.iter():
            if node.tag in (qn("w:tab"), qn("w:ptab")):
                stop = True
                break
            if node.tag == qn("w:t"):
                t_nodes.append(node)
        if stop:
            break
    if t_nodes:
        t_nodes[0].text = new_text
        t_nodes[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        for extra in t_nodes[1:]:
            extra.text = ""


def strip_theme_attrs(el):
    for attr in ("w:themeColor", "w:themeTint", "w:themeShade", "w:themeFill", "w:themeFillTint", "w:themeFillShade"):
        el.attrib.pop(qn(attr), None)


def force_black_rpr(rpr, min_halfpt: int = 21, bold=None):
    col = ensure_child(rpr, "w:color")
    strip_theme_attrs(col)
    col.set(qn("w:val"), "000000")
    shd = rpr.find(qn("w:shd"))
    if shd is not None:
        rpr.remove(shd)
    for sz_tag in ("w:sz", "w:szCs"):
        sz = rpr.find(qn(sz_tag))
        if sz is not None and qn("w:val") in sz.attrib:
            try:
                if int(sz.get(qn("w:val"))) < min_halfpt:
                    sz.set(qn("w:val"), str(min_halfpt))
            except ValueError:
                pass
    if bold is True:
        b = ensure_child(rpr, "w:b")
        b.attrib.pop(qn("w:val"), None)
    elif bold is False:
        for btag in ("w:b", "w:bCs"):
            bel = rpr.find(qn(btag))
            if bel is not None:
                rpr.remove(bel)


def set_clean_ref_para(p, new_text: str):
    first_r = p.find(f".//{qn('w:r')}")
    base_rpr = (
        copy.deepcopy(first_r.find(qn("w:rPr")))
        if first_r is not None and first_r.find(qn("w:rPr")) is not None
        else OxmlElement("w:rPr")
    )
    rfonts = ensure_child(base_rpr, "w:rFonts")
    for fa in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(fa), "Times New Roman")
    force_black_rpr(base_rpr, min_halfpt=22, bold=False)
    u = base_rpr.find(qn("w:u"))
    if u is not None:
        u.set(qn("w:val"), "none")

    keep_tags = {qn("w:pPr"), qn("w:bookmarkStart"), qn("w:bookmarkEnd")}
    for ch in list(p):
        if ch.tag not in keep_tags:
            p.remove(ch)
    r = OxmlElement("w:r")
    r.append(base_rpr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = new_text
    r.append(t)
    p.append(r)


def set_cell_text(tc, new_text: str, halfpt: int = 21, bold: bool = False, align: str = "left"):
    ps = tc.findall(qn("w:p"))
    p = ps[0] if ps else OxmlElement("w:p")
    if not ps:
        tc.append(p)
    for extra in ps[1:]:
        tc.remove(extra)
    ppr = ensure_child(p, "w:pPr")
    jc = ensure_child(ppr, "w:jc")
    jc.set(qn("w:val"), align)
    sp = ensure_child(ppr, "w:spacing")
    sp.set(qn("w:before"), "4")
    sp.set(qn("w:after"), "4")
    sp.set(qn("w:line"), "218")
    sp.set(qn("w:lineRule"), "auto")

    for ch in list(p):
        if ch.tag != qn("w:pPr"):
            p.remove(ch)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rfonts = ensure_child(rpr, "w:rFonts")
    for fa in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(fa), "Times New Roman")
    force_black_rpr(rpr, min_halfpt=halfpt, bold=bold)
    for sz_tag in ("w:sz", "w:szCs"):
        sz = ensure_child(rpr, sz_tag)
        sz.set(qn("w:val"), str(halfpt))
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = new_text
    r.append(rpr)
    r.append(t)
    p.append(r)


def sanitize_and_measure_image_part(part, force_clean_png: bool = False):
    """Re-encodes image to chunk-stripped 24-bit RGB PNG and returns (w, h)."""
    blob = part._blob
    is_png = blob[:8] == b"\x89PNG\r\n\x1a\n"
    if PilImage is not None:
        with PilImage.open(io.BytesIO(blob)) as im:
            w, h = im.size
            needs_clean = force_clean_png or (
                im.format == "PNG" and (im.mode in ("RGBA", "LA", "P") or "transparency" in im.info or "icc_profile" in im.info)
            )
            if is_png and needs_clean:
                rgba = im.convert("RGBA")
                bg = PilImage.new("RGB", (w, h), (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[3])
                buf = io.BytesIO()
                bg.save(buf, format="PNG")
                part._blob = buf.getvalue()
            return w, h
    if cv2 is not None and np is not None:
        arr = np.frombuffer(blob, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_UNCHANGED)
        if img is not None:
            h, w = img.shape[:2]
            if is_png and (force_clean_png or (len(img.shape) == 3 and img.shape[2] == 4)):
                if len(img.shape) == 3 and img.shape[2] == 4:
                    alpha = img[:, :, 3:4].astype(np.float32) / 255.0
                    bgr = (img[:, :, :3].astype(np.float32) * alpha + 255.0 * (1.0 - alpha)).astype(np.uint8)
                elif len(img.shape) == 2:
                    bgr = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                else:
                    bgr = img[:, :, :3]
                ok, enc = cv2.imencode(".png", bgr)
                if ok:
                    part._blob = enc.tobytes()
            return int(w), int(h)
    if is_png:
        w, h = struct.unpack(">II", blob[16:24])
        return int(w), int(h)
    return 1600, 1000


def normalize_image_grid_table(tbl, doc, target_w: int = 9071):
    """Normalizes 2-column side-by-side image tables with cantSplit rows, clean paragraph wrappers, and fresh RGB PNGs."""
    rows = tbl.findall(qn("w:tr"))
    if not rows:
        return
    max_cols = max(len(tr.findall(qn("w:tc"))) for tr in rows)
    if max_cols < 2:
        return

    col_ws = [target_w // max_cols] * max_cols
    col_ws[-1] += target_w - sum(col_ws)

    tbl_pr = ensure_child(tbl, "w:tblPr")
    tbl_w = ensure_child(tbl_pr, "w:tblW")
    tbl_w.set(qn("w:w"), str(target_w))
    tbl_w.set(qn("w:type"), "dxa")
    jc = ensure_child(tbl_pr, "w:jc")
    jc.set(qn("w:val"), "center")
    ind = tbl_pr.find(qn("w:tblInd"))
    if ind is not None:
        ind.set(qn("w:w"), "0")
        ind.set(qn("w:type"), "dxa")
    lay = ensure_child(tbl_pr, "w:tblLayout")
    lay.set(qn("w:type"), "fixed")

    cmar = ensure_child(tbl_pr, "w:tblCellMar")
    for side, val in (("w:top", "16"), ("w:bottom", "16"), ("w:left", "45"), ("w:right", "45")):
        el = ensure_child(cmar, side)
        el.set(qn("w:w"), val)
        el.set(qn("w:type"), "dxa")

    grid = ensure_child(tbl, "w:tblGrid")
    for old_gc in list(grid.findall(qn("w:gridCol"))):
        grid.remove(old_gc)
    for wv in col_ws:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(wv))
        grid.append(gc)
    if list(tbl).index(grid) > 1:
        tbl.remove(grid)
        tbl.insert(1, grid)

    target_cx = max(1800000, (col_ws[0] - 215) * 635)
    tbl_txt = p_text(tbl)
    is_38_39 = ("Hình 3.8." in tbl_txt and "Hình 3.9." in tbl_txt)
    template_drawing = None

    for tr in rows:
        tr_pr = ensure_child(tr, "w:trPr")
        tr_h = tr_pr.find(qn("w:trHeight"))
        if tr_h is not None:
            tr_pr.remove(tr_h)
        ensure_child(tr_pr, "w:cantSplit")

        tcs = tr.findall(qn("w:tc"))
        for c_idx, tc in enumerate(tcs):
            cw = col_ws[c_idx] if c_idx < len(col_ws) else col_ws[-1]
            tc_pr = ensure_child(tc, "w:tcPr")
            shd = tc_pr.find(qn("w:shd"))
            if shd is not None:
                tc_pr.remove(shd)
            gsp = tc_pr.find(qn("w:gridSpan"))
            if gsp is not None and len(tcs) == max_cols:
                tc_pr.remove(gsp)
            tcw = ensure_child(tc_pr, "w:tcW")
            tcw.set(qn("w:w"), str(cw))
            tcw.set(qn("w:type"), "dxa")
            va = ensure_child(tc_pr, "w:vAlign")
            va.set(qn("w:val"), "top")

            for p_el in tc.findall(qn("w:p")):
                drawings = p_el.findall(f".//{qn('w:drawing')}")
                if drawings:
                    dr = drawings[0]
                    blip = dr.find(f".//{NS_A}blip")
                    rid = blip.get(qn("r:embed")) if blip is not None else None
                    if not rid or rid not in doc.part.related_parts:
                        continue
                    px_w, px_h = sanitize_and_measure_image_part(doc.part.related_parts[rid], force_clean_png=True)
                    target_cy = max(900000, int(round(target_cx * (px_h / float(max(1, px_w))))))

                    if is_38_39 and c_idx == 0 and template_drawing is None:
                        template_drawing = copy.deepcopy(dr)
                    elif is_38_39 and c_idx == 1 and template_drawing is not None:
                        dr = copy.deepcopy(template_drawing)
                        c_blip = dr.find(f".//{NS_A}blip")
                        if c_blip is not None:
                            c_blip.set(qn("r:embed"), rid)
                    else:
                        dr = copy.deepcopy(dr)

                    for ext in dr.findall(f".//{NS_WP}extent"):
                        ext.set("cx", str(target_cx))
                        ext.set("cy", str(target_cy))
                    for aext in dr.findall(f".//{NS_A}xfrm/{NS_A}ext"):
                        aext.set("cx", str(target_cx))
                        aext.set("cy", str(target_cy))
                    for srect in dr.findall(f".//{NS_A}srcRect"):
                        for cattr in ("l", "t", "r", "b"):
                            srect.attrib.pop(cattr, None)

                    for ch_node in list(p_el):
                        p_el.remove(ch_node)
                    clean_ppr = OxmlElement("w:pPr")
                    jc_p = ensure_child(clean_ppr, "w:jc")
                    jc_p.set(qn("w:val"), "center")
                    sp = ensure_child(clean_ppr, "w:spacing")
                    sp.set(qn("w:before"), "60")
                    sp.set(qn("w:after"), "60")
                    sp.set(qn("w:line"), "240")
                    sp.set(qn("w:lineRule"), "auto")
                    clean_r = OxmlElement("w:r")
                    clean_r.append(dr)
                    p_el.append(clean_ppr)
                    p_el.append(clean_r)

                    if is_38_39:
                        b_len = len(doc.part.related_parts[rid]._blob)
                        print(f"[OK] Rebuilt Hình 3.{8 + c_idx} cell={cw}dxa | RGB_PNG={px_w}x{px_h}px ({b_len}B) -> {target_cx}x{target_cy} EMU ({rid}).")
                else:
                    ppr = ensure_child(p_el, "w:pPr")
                    p_ind = ppr.find(qn("w:ind"))
                    if p_ind is not None:
                        ppr.remove(p_ind)
                    jc_p = ensure_child(ppr, "w:jc")
                    jc_p.set(qn("w:val"), "center")
                    sp = ensure_child(ppr, "w:spacing")
                    sp.set(qn("w:before"), "16")
                    sp.set(qn("w:after"), "16")
                    sp.set(qn("w:line"), "235")
                    sp.set(qn("w:lineRule"), "auto")
                    for r in p_el.findall(qn("w:r")):
                        rpr = ensure_child(r, "w:rPr")
                        force_black_rpr(rpr, min_halfpt=21)


def reindex_all_drawing_ids(body) -> int:
    next_id = 1
    for dr in body.findall(f".//{qn('w:drawing')}"):
        for dp in dr.findall(f".//{NS_WP}docPr"):
            dp.set("id", str(next_id))
            dp.set("name", f"Picture {next_id}")
        for cnv in dr.findall(f".//{NS_PIC}cNvPr"):
            cnv.set("id", str(next_id))
            cnv.set("name", f"Picture {next_id}")
        next_id += 1
    return next_id - 1

def sync_bfd_diagram_21_22():
    if not DIAG_SCRIPT.exists():
        return None
    src = DIAG_SCRIPT.read_text(encoding="utf-8")
    pat_a = re.compile(r'(["\'])2\.1(\.?)\s*Quản lý phương tiện[\s\S]{0,110}?PhuongTienDangKy\)(["\'])')
    pat_b = re.compile(r'(["\'])2\.2(\.?)\s*Kiểm tra chặn đăng ký[\s\S]{0,110}?danh sách đen[^"\']*(["\'])')
    ma, mb = pat_a.search(src), pat_b.search(src)
    if ma and mb and ma.start() < mb.start():
        blk_a, blk_b = ma.group(0), mb.group(0)
        src = src[:ma.start()] + blk_b.replace("2.2", "2.1", 1) + src[ma.end():mb.start()] + blk_a.replace("2.1", "2.2", 1) + src[mb.end():]
        with DIAG_SCRIPT.open("w", encoding="utf-8", newline="") as f:
            f.write(src)
    subprocess.run([sys.executable, str(DIAG_SCRIPT)], cwd=str(ROOT), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    m_anchor = re.search(r"2\.1[.\s]+Kiểm tra", src)
    local_pngs = re.findall(r"['\"]([^'\"]+\.png)['\"]", src[m_anchor.start():m_anchor.start() + 2500]) if m_anchor else []
    png_refs = local_pngs + [m for m in re.findall(r"['\"]([^'\"]+\.png)['\"]", src) if any(k in m.lower() for k in ("bfd", "3_1", "3.1", "func"))]
    for rel in png_refs:
        cand = (ROOT / rel).resolve() if not pathlib.Path(rel).is_absolute() else pathlib.Path(rel)
        if cand.exists():
            return cand
    cands = [p for p in ROOT.rglob("*.png") if ".venv" not in p.parts and "datasets" not in p.parts and "bfd" in p.name.lower()]
    cands.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    return cands[0] if cands else None


def build_clean_cover_pgborders():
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


def normalize_cover_info_table(tbl):
    rows = tbl.findall(qn("w:tr"))
    if len(rows) < 4 or "Trần Viết Thi" not in p_text(tbl):
        return False
    col_ws = [3200, 5400]
    tbl_pr = ensure_child(tbl, "w:tblPr")
    tbl_w = ensure_child(tbl_pr, "w:tblW")
    tbl_w.set(qn("w:w"), str(sum(col_ws)))
    tbl_w.set(qn("w:type"), "dxa")
    jc = ensure_child(tbl_pr, "w:jc")
    jc.set(qn("w:val"), "center")
    ind = tbl_pr.find(qn("w:tblInd"))
    if ind is not None:
        ind.set(qn("w:w"), "0")
        ind.set(qn("w:type"), "dxa")
    lay = ensure_child(tbl_pr, "w:tblLayout")
    lay.set(qn("w:type"), "fixed")

    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        gcols = grid.findall(qn("w:gridCol"))
        if len(gcols) == 2:
            for gc, wv in zip(gcols, col_ws):
                gc.set(qn("w:w"), str(wv))
    for tr in rows:
        tcs = tr.findall(qn("w:tc"))
        if len(tcs) == 2:
            for idx, (tc, wv) in enumerate(zip(tcs, col_ws)):
                tc_pr = ensure_child(tc, "w:tcPr")
                tcw = ensure_child(tc_pr, "w:tcW")
                tcw.set(qn("w:w"), str(wv))
                tcw.set(qn("w:type"), "dxa")
                for p_el in tc.findall(qn("w:p")):
                    ppr = ensure_child(p_el, "w:pPr")
                    p_ind = ppr.find(qn("w:ind"))
                    if p_ind is not None:
                        p_ind.set(qn("w:left"), "60" if idx == 1 else "0")
                        p_ind.set(qn("w:right"), "0")
                        p_ind.attrib.pop(qn("w:firstLine"), None)
                        p_ind.attrib.pop(qn("w:hanging"), None)
                    jc_p = ensure_child(ppr, "w:jc")
                    jc_p.set(qn("w:val"), "left")
    return True


def is_code_box_table(tbl) -> bool:
    rows = tbl.findall(qn("w:tr"))
    return len(rows) <= 1 or len(rows[0].findall(qn("w:tc"))) <= 1


def scale_data_table(tbl, target_w: int = 9071, table_hint: str = ""):
    tbl_pr = ensure_child(tbl, "w:tblPr")
    tbl_w = ensure_child(tbl_pr, "w:tblW")
    tbl_w.set(qn("w:w"), str(target_w))
    tbl_w.set(qn("w:type"), "dxa")
    bdrs = ensure_child(tbl_pr, "w:tblBorders")
    for side in ("w:top", "w:left", "w:bottom", "w:right", "w:insideH", "w:insideV"):
        b = ensure_child(bdrs, side)
        if b.get(qn("w:val")) in (None, "none", "nil"):
            b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "000000")
        strip_theme_attrs(b)

    for shd in list(tbl.findall(f".//{qn('w:shd')}")):
        shd.getparent().remove(shd)

    if is_code_box_table(tbl):
        for tr in tbl.findall(qn("w:tr")):
            tr_pr = tr.find(qn("w:trPr"))
            if tr_pr is not None:
                for bad_tag in ("w:tblHeader", "w:cantSplit"):
                    el = tr_pr.find(qn(bad_tag))
                    if el is not None:
                        tr_pr.remove(el)
            for tc in tr.findall(qn("w:tc")):
                tc_pr = ensure_child(tc, "w:tcPr")
                tcw = ensure_child(tc_pr, "w:tcW")
                tcw.set(qn("w:w"), str(target_w))
                tcw.set(qn("w:type"), "dxa")
                for r in tc.findall(f".//{qn('w:r')}"):
                    if r.find(f".//{qn('w:drawing')}") is None:
                        rpr = ensure_child(r, "w:rPr")
                        force_black_rpr(rpr, min_halfpt=20, bold=None)
        return "code_box"

    jc = ensure_child(tbl_pr, "w:jc")
    jc.set(qn("w:val"), "center")
    ind = tbl_pr.find(qn("w:tblInd"))
    if ind is not None:
        ind.set(qn("w:w"), "0")
        ind.set(qn("w:type"), "dxa")
    lay = ensure_child(tbl_pr, "w:tblLayout")
    lay.set(qn("w:type"), "fixed")

    rows = tbl.findall(qn("w:tr"))
    hdr_tcs = rows[0].findall(qn("w:tc"))
    is_pl1_dict = (
        len(hdr_tcs) == 5
        and "Tên thuộc tính" in p_text(hdr_tcs[1])
        and "Kiểu dữ liệu" in p_text(hdr_tcs[2])
    )
    is_b39 = (
        table_hint == "bang_3_9"
        or (len(hdr_tcs) == 4 and "Controller" in p_text(hdr_tcs[1]))
    )

    lr_pad = "36" if (is_pl1_dict or is_b39) else "52"
    tb_pad = "12" if is_pl1_dict else "14"
    cmar = ensure_child(tbl_pr, "w:tblCellMar")
    for side, val in (("w:top", tb_pad), ("w:bottom", tb_pad), ("w:left", lr_pad), ("w:right", lr_pad)):
        el = ensure_child(cmar, side)
        el.set(qn("w:w"), val)
        el.set(qn("w:type"), "dxa")

    grid = tbl.find(qn("w:tblGrid"))
    gcols = grid.findall(qn("w:gridCol")) if grid is not None else []

    if is_b39 and len(hdr_tcs) == 4:
        # STT=580 (1 line), Controller=2880 (PhuongTienDangKysController 1 line), Views=2071, SQL/AI=3540 (sum=9071)
        new_ws = [580, 2880, 2071, 3540]
        kind = "bang_3_9"
    elif is_pl1_dict and len(hdr_tcs) == 5:
        # STT=580 (1 line), Attr=2500 (DuongDanAnhToanCanh 1 line), Type=1880, Constraint=1930, Meaning=2181 (sum=9071)
        new_ws = [580, 2500, 1880, 1930, 2181]
        kind = "phu_luc_1"
    else:
        raw_ws = []
        for gc in gcols:
            try:
                raw_ws.append(max(400, int(gc.get(qn("w:w"), "1500"))))
            except ValueError:
                raw_ws.append(1500)
        if not raw_ws:
            for tc in hdr_tcs:
                tcw = tc.find(f"{qn('w:tcPr')}/{qn('w:tcW')}")
                try:
                    raw_ws.append(max(400, int(tcw.get(qn("w:w"), "1500")) if tcw is not None else 1500))
                except ValueError:
                    raw_ws.append(1500)
        tot = sum(raw_ws) or 1
        new_ws = [max(580, round(w * target_w / tot)) for w in raw_ws]
        if len(hdr_tcs) == len(new_ws):
            for idx, tc in enumerate(hdr_tcs):
                ht = p_text(tc)
                min_need = 620 if ht in ("STT", "SL", "#") else (840 if len(ht) <= 6 else (950 if len(ht) <= 9 else 1060))
                if new_ws[idx] < min_need:
                    new_ws[idx] = min_need
        diff = target_w - sum(new_ws)
        if diff != 0 and new_ws:
            widest = max(range(len(new_ws)), key=lambda k: new_ws[k])
            new_ws[widest] = max(1100, new_ws[widest] + diff)
        kind = "general"

    if grid is not None and len(gcols) == len(new_ws):
        for gc, nw in zip(gcols, new_ws):
            gc.set(qn("w:w"), str(nw))

    line_sp = "214" if is_pl1_dict else "218"
    ba_sp = "3" if is_pl1_dict else "4"
    for r_idx, tr in enumerate(rows):
        col_ptr = 0
        for tc in tr.findall(qn("w:tc")):
            tc_pr = ensure_child(tc, "w:tcPr")
            tc_bdrs = tc_pr.find(qn("w:tcBorders"))
            if tc_bdrs is not None:
                for b in list(tc_bdrs):
                    if b.get(qn("w:val")) not in (None, "none", "nil"):
                        b.set(qn("w:color"), "000000")
                        strip_theme_attrs(b)
            gspan_el = tc_pr.find(qn("w:gridSpan"))
            span = int(gspan_el.get(qn("w:val"), "1")) if gspan_el is not None else 1
            cell_w = sum(new_ws[col_ptr:col_ptr + span]) if col_ptr < len(new_ws) else 1500
            tcw = ensure_child(tc_pr, "w:tcW")
            tcw.set(qn("w:w"), str(cell_w))
            tcw.set(qn("w:type"), "dxa")
            for p_el in tc.findall(qn("w:p")):
                ppr = ensure_child(p_el, "w:pPr")
                sp = ensure_child(ppr, "w:spacing")
                sp.set(qn("w:before"), ba_sp)
                sp.set(qn("w:after"), ba_sp)
                sp.set(qn("w:line"), line_sp)
                sp.set(qn("w:lineRule"), "auto")
                jc_p = ensure_child(ppr, "w:jc")
                if r_idx == 0:
                    jc_p.set(qn("w:val"), "center")
                elif cell_w <= 680 and len(p_text(p_el)) <= 4:
                    jc_p.set(qn("w:val"), "center")
                elif jc_p.get(qn("w:val")) in (None, "both", "distribute"):
                    jc_p.set(qn("w:val"), "left")
                for r in p_el.findall(qn("w:r")):
                    if r.find(f".//{qn('w:drawing')}") is None:
                        rpr = ensure_child(r, "w:rPr")
                        force_black_rpr(rpr, min_halfpt=21, bold=(True if r_idx == 0 else None))
                        for sz_tag in ("w:sz", "w:szCs"):
                            sz = ensure_child(rpr, sz_tag)
                            if int(sz.get(qn("w:val"), "21")) < 21:
                                sz.set(qn("w:val"), "21")
            col_ptr += span
    return kind


def eliminate_spilled_hard_page_breaks(body, idx_muc_luc: int) -> int:
    """Field-safe conversion of hard <w:br w:type='page'/> into <w:pageBreakBefore/> (NEVER deletes w:fldChar!)."""
    converted = 0
    pending_pb = False
    to_remove = []
    children_slice = list(body)[idx_muc_luc:]
    for idx_rel, el in enumerate(children_slice):
        has_sect = (el.tag == qn("w:sectPr")) or (el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None)
        page_brs = [br for br in el.findall(f".//{qn('w:br')}") if br.get(qn("w:type")) == "page"]
        if page_brs:
            for br in page_brs:
                br.getparent().remove(br)
            converted += len(page_brs)
            if not has_sect:
                pending_pb = True

        # If a trailing empty <w:p> only holds TOC closing <w:fldChar w:fldCharType="end"/>, merge that run into previous <w:p>
        if (
            el.tag == qn("w:p")
            and p_text(el) == ""
            and not has_sect
            and el.find(f".//{qn('w:drawing')}") is None
            and el.find(f".//{qn('w:instrText')}") is None
            and el.find(f".//{qn('w:fldChar')}") is not None
        ):
            f_types = [fc.get(qn("w:fldCharType")) for fc in el.findall(f".//{qn('w:fldChar')}")]
            if "begin" not in f_types and "end" in f_types and idx_rel > 0:
                prev_el = children_slice[idx_rel - 1]
                if prev_el.tag == qn("w:p") and prev_el not in to_remove:
                    for ch_node in list(el):
                        if ch_node.tag != qn("w:pPr"):
                            el.remove(ch_node)
                            prev_el.append(ch_node)
                    to_remove.append(el)
                    continue

        is_empty_p = (
            el.tag == qn("w:p")
            and p_text(el) == ""
            and el.find(f".//{qn('w:drawing')}") is None
            and not has_sect
            and el.find(f".//{qn('w:bookmarkStart')}") is None
            and not has_field_syntax(el)
        )
        if is_empty_p and (page_brs or pending_pb):
            to_remove.append(el)
            continue

        if pending_pb and el.tag == qn("w:p") and p_text(el) != "":
            ppr = ensure_child(el, "w:pPr")
            ensure_child(ppr, "w:pageBreakBefore")
            pending_pb = False
        elif pending_pb and el.tag == qn("w:tbl"):
            first_p = el.find(f".//{qn('w:p')}")
            if first_p is not None:
                ppr = ensure_child(first_p, "w:pPr")
                ensure_child(ppr, "w:pageBreakBefore")
            pending_pb = False

        if has_sect:
            pending_pb = False

    for dead in to_remove:
        body.remove(dead)

    cur = list(body)
    for idx in range(len(cur) - 1, idx_muc_luc, -1):
        el = cur[idx]
        if el.tag == qn("w:p") and el.find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}") is not None:
            k = idx - 1
            while k > idx_muc_luc:
                prev = cur[k]
                prev_has_sect = prev.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None
                if (
                    prev.tag == qn("w:p")
                    and p_text(prev) == ""
                    and prev.find(f".//{qn('w:drawing')}") is None
                    and not prev_has_sect
                    and prev.find(f".//{qn('w:bookmarkStart')}") is None
                    and not has_field_syntax(prev)
                ):
                    body.remove(prev)
                    k -= 1
                else:
                    break

    cur = list(body)
    after_sect = True
    for el in cur:
        if el.tag == qn("w:p") and after_sect:
            pbb = el.find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}")
            if pbb is not None:
                pbb.getparent().remove(pbb)
            if p_text(el) != "":
                after_sect = False
        if (el.tag == qn("w:sectPr")) or (el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is not None):
            after_sect = True

    return converted


def main():
    bfd_png = sync_bfd_diagram_21_22()
    doc = Document(str(DOCX_PATH))
    body = doc.element.body

    # 1. Clean styles.xml -> 100% black #000000, white bg, compact TOC 1..3 styles (10.5pt)
    styles_el = doc.styles.element
    for col in styles_el.findall(f".//{qn('w:color')}"):
        strip_theme_attrs(col)
        col.set(qn("w:val"), "000000")
    for shd in list(styles_el.findall(f".//{qn('w:shd')}")):
        shd.getparent().remove(shd)
    for st in styles_el.findall(f".//{qn('w:style')}"):
        sid = st.get(qn("w:styleId"), "")
        sname_el = st.find(qn("w:name"))
        sname = (sname_el.get(qn("w:val"), "") if sname_el is not None else "").lower()
        rpr = st.find(qn("w:rPr"))
        is_toc_st = sid.lower().startswith("toc") or sname.startswith("toc ")
        if rpr is None and is_toc_st:
            rpr = ensure_child(st, "w:rPr")
        if rpr is not None:
            force_black_rpr(rpr, min_halfpt=(21 if is_toc_st else 22))
            if is_toc_st:
                rfonts = ensure_child(rpr, "w:rFonts")
                for fa in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                    rfonts.set(qn(fa), "Times New Roman")
                for sz_tag in ("w:sz", "w:szCs"):
                    sz = ensure_child(rpr, sz_tag)
                    sz.set(qn("w:val"), "21")
        if is_toc_st:
            ppr = ensure_child(st, "w:pPr")
            sp = ensure_child(ppr, "w:spacing")
            sp.set(qn("w:before"), "0")
            sp.set(qn("w:after"), "0")
            sp.set(qn("w:line"), "226")
            sp.set(qn("w:lineRule"), "auto")
        if sid.lower() in ("hyperlink", "followedhyperlink") and rpr is not None:
            u = rpr.find(qn("w:u"))
            if u is not None:
                u.set(qn("w:val"), "none")

    children = list(body)
    idx_muc_luc = next((i for i, el in enumerate(children) if el.tag == qn("w:p") and p_text(el).upper() == "MỤC LỤC"), 0)
    idx_mo_dau_pre = next(
        (i for i, el in enumerate(children) if i > idx_muc_luc and el.tag == qn("w:p") and p_text(el).upper() == "PHẦN MỞ ĐẦU" and "\t" not in p_text(el)),
        idx_muc_luc,
    )

    ml_p = children[idx_muc_luc]
    ml_ppr = ensure_child(ml_p, "w:pPr")
    ml_ol = ml_ppr.find(qn("w:outlineLvl"))
    if ml_ol is not None:
        ml_ppr.remove(ml_ol)
    ml_sp = ensure_child(ml_ppr, "w:spacing")
    ml_sp.set(qn("w:before"), "0")
    ml_sp.set(qn("w:after"), "60")

    # 2. Cover info tables -> [3200, 5400] dxa
    for el in children[:idx_muc_luc]:
        if el.tag == qn("w:tbl"):
            normalize_cover_info_table(el)

    # 3. Embed regenerated Hình 3.1 (BFD) PNG inside Chapter 3 body
    if bfd_png is not None and bfd_png.exists():
        for i in range(idx_mo_dau_pre, len(children)):
            el = children[i]
            if el.tag == qn("w:p") and p_text(el).startswith("Hình 3.1.") and "\t" not in p_text(el):
                for prev in reversed(children[max(idx_mo_dau_pre, i - 3):i + 1]):
                    blips = prev.findall(f".//{NS_A}blip")
                    if blips:
                        rid = blips[0].get(qn("r:embed"))
                        if rid and rid in doc.part.related_parts:
                            doc.part.related_parts[rid]._blob = bfd_png.read_bytes()
                        break
                break

    # 4. Split Cover 1 (black double border) vs Sub-cover 2 (no border) & Roman start=1 ('i')
    b_idxs = [i for i in range(idx_muc_luc) if children[i].tag == qn("w:p") and p_text(children[i]).upper() == "BỘ GIÁO DỤC VÀ ĐÀO TẠO"]
    if len(b_idxs) == 2:
        idx_sub = b_idxs[1]
        sub_sect = children[idx_muc_luc - 1].find(f"{qn('w:pPr')}/{qn('w:sectPr')}")
        if sub_sect is not None:
            for el in children[b_idxs[0]:idx_sub]:
                for br in list(el.findall(f".//{qn('w:br')}")):
                    if br.get(qn("w:type")) == "page":
                        br.getparent().remove(br)
            pb_before = children[idx_sub].find(f"{qn('w:pPr')}/{qn('w:pageBreakBefore')}")
            if pb_before is not None:
                pb_before.getparent().remove(pb_before)
            while (
                idx_sub > b_idxs[0] + 1
                and children[idx_sub - 1].tag == qn("w:p")
                and p_text(children[idx_sub - 1]) == ""
                and children[idx_sub - 1].find(f".//{qn('w:drawing')}") is None
            ):
                body.remove(children[idx_sub - 1])
                children = list(body)
                idx_sub -= 1
            c1_sect = copy.deepcopy(sub_sect)
            for hf_tag in ("w:headerReference", "w:footerReference", "w:pgBorders"):
                for hf in list(c1_sect.findall(qn(hf_tag))):
                    c1_sect.remove(hf)
            st_type = ensure_child(c1_sect, "w:type")
            st_type.set(qn("w:val"), "nextPage")
            c1_sect.append(build_clean_cover_pgborders())
            c1_ppr = ensure_child(children[idx_sub - 1], "w:pPr")
            c1_ppr.append(c1_sect)

    children = list(body)
    idx_muc_luc = next((i for i, el in enumerate(children) if el.tag == qn("w:p") and p_text(el).upper() == "MỤC LỤC"), 0)
    all_sects = []
    for i, el in enumerate(children):
        sp = el if el.tag == qn("w:sectPr") else el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}")
        if sp is not None:
            all_sects.append((i, sp))
    for s_idx, (_, sp) in enumerate(all_sects):
        if s_idx > 0:
            ob = sp.find(qn("w:pgBorders"))
            if ob is not None:
                sp.remove(ob)
        num = sp.find(qn("w:pgNumType"))
        if num is not None and num.get(qn("w:fmt")) == "lowerRoman":
            num.set(qn("w:start"), "1")
        elif s_idx == len(all_sects) - 1:
            num = ensure_child(sp, "w:pgNumType")
            num.set(qn("w:fmt"), "decimal")
            num.set(qn("w:start"), "1")

    # 5. Field-safe page-break cleanup (preserves 100% of w:fldChar begin..separate..end!)
    eliminate_spilled_hard_page_breaks(body, idx_muc_luc)

    children = list(body)
    idx_muc_luc = next((i for i, el in enumerate(children) if el.tag == qn("w:p") and p_text(el).upper() == "MỤC LỤC"), 0)
    idx_dm_hinh = next(
        (i for i, el in enumerate(children) if i > idx_muc_luc and el.tag == qn("w:p") and p_text(el).upper() == "DANH MỤC HÌNH ẢNH" and "\t" not in p_text(el)),
        idx_muc_luc + 1,
    )
    idx_mo_dau = next(
        (i for i, el in enumerate(children) if i > idx_muc_luc and el.tag == qn("w:p") and p_text(el).upper() == "PHẦN MỞ ĐẦU" and "\t" not in p_text(el)),
        idx_muc_luc,
    )
    ensure_child(ensure_child(children[idx_dm_hinh], "w:pPr"), "w:pageBreakBefore")

    # 6. Body content patches + References [4]..[12]
    b12_rows = [
        (
            "Thủ tục lưu trữ (Stored Procedures) & Hàm T-SQL",
            "Hỗ trợ T-SQL biên dịch sẵn kế hoạch thực thi cho 47 Stored Procedures (trả đa tập kết quả qua SqlDataReader) và 03 UDF, cài đặt trực tiếp quy hoạch động fn_TinhKhoangCachLevenshtein trên VARBINARY(16).",
            "Hỗ trợ Stored Procedures theo chuẩn SQL/PSM, nhưng cú pháp xử lý mảng byte nhị phân cục bộ và cơ chế đọc nhiều tập kết quả sang ADO.NET khác mô hình T-SQL.",
            "Truy vấn bằng Aggregation Pipeline trên tài liệu JSON, không có cơ chế Stored Procedure quan hệ SQL để đóng gói giao dịch 08 bảng chuẩn hóa.",
            "Thư viện nhúng mức tệp không lưu Stored Procedure biên dịch sẵn trong CSDL (hàm xử lý chuỗi phải đăng ký từ mã nguồn ứng dụng chủ).",
        ),
        (
            "Trigger kiểm soát giao dịch cổng",
            "Hỗ trợ AFTER Trigger xử lý theo tập hợp (set-based) qua hai bảng ảo inserted và deleted ngay trong giao dịch cổng để cộng trừ chỗ đỗ, đếm trần xe điện PCCC và gọi ROLLBACK TRAN khi vượt ngưỡng.",
            "Chỉ hỗ trợ Trigger kích hoạt từng dòng (FOR EACH ROW), không cung cấp bảng ảo tập hợp inserted/deleted khi kiểm tra tổng hợp nhiều dòng trong một giao dịch.",
            "Theo dõi thay đổi qua Change Streams bất đồng bộ ngoài giao dịch ghi, buộc phải chuyển quy tắc kiểm tra sức chứa bãi và trần PCCC lên tầng ứng dụng.",
            "Chỉ hỗ trợ Trigger mức dòng đơn giản kèm khóa ghi toàn tệp CSDL, hạn chế khi nhiều làn cổng ghi nhật ký và cập nhật bộ đếm bãi đồng thời.",
        ),
        (
            "Phân quyền RBAC bảo vệ vết kiểm toán",
            "Cung cấp DATABASE ROLE, GRANT EXECUTE mức thủ tục và lệnh cấm DENY UPDATE, DELETE có quyền ưu tiên phủ quyết cao hơn GRANT, khóa sửa/xóa bảng hậu kiểm LichSuSuaBienSo ngay ở tầng CSDL.",
            "Hỗ trợ ROLE, GRANT và REVOKE, nhưng không có lệnh phủ quyết tường minh DENY để khóa riêng quyền sửa/xóa khi tài khoản thuộc nhiều nhóm quyền.",
            "Phân quyền RBAC ở mức Database/Collection, không gắn với mô hình chỉ cấp quyền EXECUTE trên từng Stored Procedure giao dịch cổng.",
            "Đọc và ghi trực tiếp trên tệp cục bộ theo quyền của tiến trình hệ điều hành, không có tầng tài khoản và phân quyền RBAC nội tại trong CSDL.",
        ),
        (
            "Chỉ mục vật lý B+Tree phủ truy vấn cổng",
            "Tổ chức chỉ mục rowstore theo cây B+ (B+Tree) hỗ trợ đồng thời mệnh đề cột phủ INCLUDE tại trang lá liên kết kép và Filtered Index (WHERE DangKichHoat = 1), đối sánh lượt vào mở không cần đọc ngược bảng gốc.",
            "Chỉ mục phụ InnoDB cũng dùng cây B+Tree nhưng không hỗ trợ mệnh đề tách cột phủ INCLUDE ngoài khóa sắp xếp và không có cú pháp Filtered Index bằng WHERE.",
            "Hỗ trợ chỉ mục B-Tree và Partial Index trên trường JSON, không thiết kế cho truy vấn kết nối khóa ngoại trên 08 bảng quan hệ 3NF/BCNF.",
            "Hỗ trợ Partial Index (WHERE) nhưng không có mệnh đề tách cột phủ INCLUDE riêng khỏi khóa sắp xếp của cây chỉ mục.",
        ),
        (
            "Tích hợp .NET 10 & Đào tạo chuyên ngành",
            "Kết nối trực tiếp với trình điều khiển gốc Microsoft.Data.SqlClient và Entity Framework Core 10. Phù hợp với các học phần cơ sở dữ liệu trong chương trình đào tạo ngành Công nghệ thông tin.",
            "Kết nối .NET qua trình điều khiển bên thứ ba (Pomelo hoặc MySql.Data), không phải hệ quản trị thực hành chính trong học phần quản trị CSDL tại Khoa.",
            "Hướng tới dữ liệu bán cấu trúc phi quan hệ, không phục vụ mục tiêu thực hành chuẩn hóa 3NF/BCNF, thiết kế lược đồ ERD và lập trình T-SQL của đồ án.",
            "Phù hợp lưu trữ cục bộ đơn trạm hoặc thiết bị nhúng, không đại diện cho mô hình máy chủ CSDL quan hệ tập trung nhiều vai trò trực cổng.",
        ),
    ]

    refs_map = {
        "[4]": "[4] Nguyễn Thị Hương Lý (2025), Bài giảng Phân tích và thiết kế hệ thống thông tin (INS360), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[5]": "[5] Phạm Thị Thu Thúy (2025), Bài giảng Hệ quản trị cơ sở dữ liệu (INS339), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[6]": "[6] Nguyễn Phạm Thế Vinh (2025), Bài giảng Lập trình hướng đối tượng (SOT331), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[7]": "[7] Nguyễn Đức Nghĩa (2013), Giáo trình Cấu trúc dữ liệu và giải thuật, NXB Bách Khoa Hà Nội; Trần Minh Văn và Phạm Thị Kim Ngoan (2025), Học liệu Cấu trúc dữ liệu và giải thuật (INS326) và Kỹ thuật lập trình (SOT320), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[8]": "[8] Nguyễn Văn Rạng và Nguyễn Đình Hoàng Sơn (2025), Bài giảng Phát triển ứng dụng Web (SOT355) và Thiết kế Web (SOT347), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[9]": "[9] Nguyễn Thị Hương Lý (2025), Bài giảng Thống kê máy tính (INS335), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
        "[10]": "[10] Microsoft Corporation (2025), ASP.NET Core MVC in .NET 10 and Entity Framework Core 10 Documentation, https://learn.microsoft.com/en-us/aspnet/core/ (Ngày truy cập: 15/12/2026).",
        "[11]": "[11] Microsoft Corporation (2025), Microsoft SQL Server 2025 Database Engine and Rowstore B+Tree Index Design Guide, https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide (Ngày truy cập: 15/12/2026).",
        "[12]": "[12] ONNX Runtime & OpenCV Contributors (2025), ONNX Runtime CPU Execution Provider and OpenCV 4 Technical Documentation, https://onnxruntime.ai/docs/ (Ngày truy cập: 15/12/2026).",
    }

    in_refs = False
    for i in range(idx_mo_dau, len(children)):
        el = children[i]
        if el.tag != qn("w:p"):
            continue
        txt = p_text(el)
        if txt.upper() == "TÀI LIỆU THAM KHẢO":
            in_refs = True
        elif txt.upper().startswith("PHỤ LỤC "):
            in_refs = False

        if txt.startswith("Bảng 1.2.") and i + 1 < len(children) and children[i + 1].tag == qn("w:tbl"):
            trs = children[i + 1].findall(qn("w:tr"))
            if len(trs) == 6:
                for r_i, row_vals in enumerate(b12_rows, start=1):
                    tcs = trs[r_i].findall(qn("w:tc"))
                    if len(tcs) == 5:
                        for c_i, val in enumerate(row_vals):
                            set_cell_text(tcs[c_i], val, halfpt=21, bold=(c_i == 0), align="left")
        elif txt.startswith("Bảng 3.3.") and i + 1 < len(children) and children[i + 1].tag == qn("w:tbl"):
            for tr in children[i + 1].findall(qn("w:tr")):
                tcs = tr.findall(qn("w:tc"))
                if len(tcs) >= 3 and p_text(tcs[0]) == "2.0":
                    set_cell_text(
                        tcs[2],
                        "2.1 Kiểm tra hợp lệ và chặn đăng ký xe thuộc danh sách đen (Trigger mức >= 2); "
                        "2.2 Quản lý hồ sơ phương tiện đăng ký nội bộ (PhuongTienDangKy); "
                        "2.3 Quản lý danh sách đen cảnh báo (DanhSachDen).",
                        halfpt=21,
                        bold=False,
                        align="left",
                    )
        elif txt.startswith("Từ kết quả đối sánh tại Bảng 1.2,"):
            replace_pre_tab_text(
                el,
                "Từ kết quả đối sánh tại Bảng 1.2, Microsoft SQL Server 2025 (17.0.1000.7) đáp ứng trực tiếp các yêu cầu kỹ thuật của bài toán kiểm soát giao dịch cổng nhiều bảng quan hệ: đóng gói nghiệp vụ đối sánh qua 47 Stored Procedures và 03 UDF, cưỡng chế toàn vẹn chỗ đỗ và định mức PCCC tức thời bằng AFTER Trigger tập hợp trên hai bảng ảo inserted/deleted, bảo vệ nhật ký hậu kiểm bằng cơ chế phân quyền RBAC có lệnh phủ quyết DENY và tăng tốc tra cứu qua chỉ mục vật lý B+Tree kèm INCLUDE, WHERE. Bên cạnh khả năng tích hợp trực tiếp với ứng dụng ASP.NET Core MVC (.NET 10), hệ quản trị này phù hợp với các học phần cơ sở dữ liệu trong chương trình đào tạo ngành Công nghệ thông tin.",
            )
        elif txt.startswith("Biểu đồ Use-case tổng quát (Hình 3.2)"):
            replace_pre_tab_text(el, txt.replace("Biểu đồ Use-case tổng quát (Hình 3.2)", "Sơ đồ Use-case tổng quát (Hình 3.2)"))
        elif txt.startswith("Hình 3.2."):
            replace_pre_tab_text(el, "Hình 3.2. Sơ đồ Use-case tổng quát phân quyền 03 nhóm tác nhân vận hành hệ thống ALPR")
        elif "3.5.1. Mô hình dữ liệu quan niệm (CDM)" in txt:
            replace_pre_tab_text(el, "3.5.1. Sơ đồ thực thể kết hợp mức quan niệm (ERD mức quan niệm) và lược đồ CSDL mức logic, vật lý")
        elif txt.startswith("Hình 3.6."):
            replace_pre_tab_text(el, "Hình 3.6. Sơ đồ thực thể kết hợp (ERD) mức quan niệm gồm 08 thực thể và 10 mối kết hợp")
        elif txt.startswith("Hình 3.7."):
            replace_pre_tab_text(el, "Hình 3.7. Lược đồ cơ sở dữ liệu quan hệ (ERD mức logic và vật lý) gồm 08 bảng của DB_NhanDienBienSo trên MS SQL Server 2025")
        elif txt.startswith("Cơ sở dữ liệu được thiết kế từ mô hình quan niệm dữ liệu chuẩn Merise"):
            replace_pre_tab_text(
                el,
                txt.replace(
                    "từ mô hình quan niệm dữ liệu chuẩn Merise (CDM, Hình 3.6) sang lược đồ quan hệ vật lý (Physical ERD trên MS SQL Server 2025, Hình 3.7; tệp mô hình nguồn SAP PowerDesigner 16.7 lưu tại designs/)",
                    "từ sơ đồ thực thể kết hợp mức quan niệm (ERD mức quan niệm, Hình 3.6) chuyển đổi sang lược đồ cơ sở dữ liệu quan hệ mức logic và mức vật lý trên MS SQL Server 2025 (Hình 3.7; tệp thiết kế mô hình lưu tại thư mục designs/)",
                ),
            )
        elif "CDM Merise, ERD vật lý" in txt:
            replace_pre_tab_text(el, txt.replace("CDM Merise, ERD vật lý", "ERD mức quan niệm, lược đồ quan hệ mức logic và vật lý"))
        elif "CDM, ERD, OOP Big-O" in txt:
            replace_pre_tab_text(el, txt.replace("CDM, ERD, OOP Big-O", "ERD mức quan niệm và mức logic/vật lý, kiến trúc OOP"))
        elif "Trong kiến trúc hệ thống ALPR (Hình 2.1), máy chủ Kestrel" in txt and "TCP/IP" not in txt:
            replace_pre_tab_text(
                el,
                txt.replace("lắng nghe tại http://127.0.0.1:5000", "giao tiếp nội bộ qua giao thức TCP/IP tại http://127.0.0.1:5000").replace(
                    "ghi giao dịch đối sánh xuống MS SQL Server 2025.", "ghi giao dịch đối sánh xuống MS SQL Server 2025 (cổng TCP 1433)."
                ),
            )
        elif txt.startswith("5. Xuất bản giám sát từ xa qua Cloudflare Tunnel") and "DNS" not in txt:
            replace_pre_tab_text(
                el, txt.replace("ánh xạ cổng Web :5000 qua HTTPS tên miền riêng", "kết hợp phân giải tên miền DNS ánh xạ cổng Web :5000 qua HTTPS tên miền riêng")
            )
        elif in_refs:
            for rk, rval in refs_map.items():
                if txt.startswith(rk + " "):
                    set_clean_ref_para(el, rval)
                    break

    # 7. Sync front-matter TOC/Figure/Table titles 1:1 with body captions
    body_title_map = {}
    rx_key = re.compile(r"^(Hình\s+\d+\.\d+[a-d]?\.|Bảng\s+\d+\.\d+\.|\d+\.\d+(?:\.\d+)?\.)\s+\S+")
    for el in children[idx_mo_dau:]:
        if el.tag == qn("w:p"):
            bt = p_text(el)
            m = rx_key.match(bt)
            if m and m.group(1) not in body_title_map:
                body_title_map[m.group(1)] = bt

    for wrapper in children[idx_muc_luc:idx_mo_dau]:
        p_targets = [wrapper] if wrapper.tag == qn("w:p") else list(wrapper.iter(qn("w:p")))
        for fp in p_targets:
            pre_t = get_pre_tab_text(fp)
            m = rx_key.match(pre_t)
            if m and m.group(1) in body_title_map and pre_t != body_title_map[m.group(1)]:
                replace_pre_tab_text(fp, body_title_map[m.group(1)])

    # 8. Pure-black #000000 & table/image-grid normalization (strictly skipping <w:r> with <w:drawing>)
    for col in body.findall(f".//{qn('w:color')}"):
        strip_theme_attrs(col)
        col.set(qn("w:val"), "000000")
    for shd in list(body.findall(f".//{qn('w:shd')}")):
        shd.getparent().remove(shd)
    for hl in body.findall(f".//{qn('w:hyperlink')}"):
        for r in hl.findall(qn("w:r")):
            if r.find(f".//{qn('w:drawing')}") is None:
                rpr = ensure_child(r, "w:rPr")
                force_black_rpr(rpr, min_halfpt=21)
                u = rpr.find(qn("w:u"))
                if u is not None:
                    u.set(qn("w:val"), "none")

    tbl_kinds = {"bang_3_9": 0, "phu_luc_1": 0, "general": 0, "code_box": 0, "img_grid": 0}
    prev_caption = ""
    for el in children[idx_muc_luc:]:
        if el.tag == qn("w:p"):
            prev_caption = p_text(el)
            for r in el.findall(qn("w:r")):
                if r.find(f".//{qn('w:drawing')}") is None:
                    rpr = ensure_child(r, "w:rPr")
                    force_black_rpr(rpr, min_halfpt=21)
        elif el.tag == qn("w:tbl"):
            if el.find(f".//{qn('w:drawing')}") is None:
                hint = "bang_3_9" if prev_caption.startswith("Bảng 3.9.") else ""
                k = scale_data_table(el, target_w=9071, table_hint=hint)
                tbl_kinds[k] = tbl_kinds.get(k, 0) + 1
            else:
                normalize_image_grid_table(el, doc, target_w=9071)
                tbl_kinds["img_grid"] += 1
            prev_caption = ""

    n_imgs = reindex_all_drawing_ids(body)
    flds = [fc.get(qn("w:fldCharType")) for fc in body.findall(f".//{qn('w:fldChar')}")]
    assert flds.count("begin") == flds.count("end"), f"Unbalanced fldChar before COM: {flds.count('begin')} vs {flds.count('end')}"

    doc.save(str(DOCX_PATH))
    print(f"[OK] Saved Wave 3.5 Rung 1D DOCX | Drawings={n_imgs} | fldChar(begin=end={flds.count('begin')}) | Tables={tbl_kinds}")


if __name__ == "__main__":
    main()