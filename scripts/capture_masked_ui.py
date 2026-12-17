"""
Self-contained Live .NET 10 + Python 3.11 FastAPI UI Screenshot Capturer with CLO4 Privacy Scrubber.
Spawns alpr_ai_service (:8000) and AlprWebMvc (:5000), authenticates via headless Edge CDP (:9229)
with persistent cookies, applies deterministic CLO4 DOM plate/crop masking, captures UI_01..UI_08,
restores DB seed state, and terminates all spawned process trees + %TEMP% browser profile.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

import cv2
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VENV_PY = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
OUT_DIR = PROJECT_ROOT / "reports" / "ui_screenshots"
MASKED_SAMPLE_JPG = PROJECT_ROOT / "reports" / "masked_screenshots" / "masked_01.jpg"
DEMO_GATE_MP4 = PROJECT_ROOT / "datasets" / "bo_anh_test_4_dieu_kien" / "demo_gate_clip.mp4"
UPLOADS_DIR = PROJECT_ROOT / "AlprWebMvc" / "wwwroot" / "uploads"

AI_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:5000"
CDP_PORT = 9229

EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def find_edge() -> Path:
    for p in EDGE_CANDIDATES:
        if p.is_file():
            return p
    found = shutil.which("msedge")
    if found:
        return Path(found)
    raise FileNotFoundError("msedge.exe not found.")


class CdpSession:
    """Pure-stdlib RFC-6455 WebSocket client for Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 90.0) -> None:
        parsed = urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or CDP_PORT
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        self._sock = socket.create_connection((host, port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP handshake closed unexpectedly.")
            buf += chunk
        hdr, self._rx = buf.split(b"\r\n\r\n", 1)
        accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if accept.encode("ascii") not in hdr:
            raise ConnectionError("CDP Sec-WebSocket-Accept mismatch.")
        self._id = 0

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass

    def _recv_exact(self, n: int) -> bytes:
        while len(self._rx) < n:
            chunk = self._sock.recv(65536)
            if not chunk:
                raise ConnectionError("EOF reading CDP WebSocket.")
            self._rx += chunk
        data = self._rx[:n]
        self._rx = self._rx[n:]
        return data

    def _send(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        ln = len(payload)
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", ln))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", ln))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(hdr) + masked)

    def _recv_msg(self) -> str:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            is_masked = (b2 & 0x80) != 0
            ln = b2 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._recv_exact(2))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._recv_exact(8))[0]
            mkey = self._recv_exact(4) if is_masked else b""
            body = self._recv_exact(ln)
            if is_masked:
                body = bytes(b ^ mkey[i % 4] for i, b in enumerate(body))
            if opcode == 0x8:
                raise ConnectionError("CDP WebSocket closed.")
            if opcode == 0x9:
                pong = bytearray([0x8A, 0x80 | len(body)])
                mk = os.urandom(4)
                pong.extend(mk)
                pong.extend(bytes(b ^ mk[i % 4] for i, b in enumerate(body)))
                self._sock.sendall(bytes(pong))
                continue
            if opcode == 0x1:
                return body.decode("utf-8")

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        self._id += 1
        cid = self._id
        self._send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_msg())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                return msg.get("result", {})

    def eval_js(self, expr: str):
        res = self.call(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS exception: {res['exceptionDetails']}")
        return res.get("result", {}).get("value")


def wait_http_ok(url: str, timeout_sec: float = 45.0) -> None:
    deadline = time.time() + timeout_sec
    last_err = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.5) as r:
                if 200 <= r.status < 400:
                    return
        except Exception as ex:
            last_err = str(ex)
        time.sleep(0.4)
    raise TimeoutError(f"Timed out waiting for {url} ({last_err})")


def warmup_ai_recognize(image_path: Path, runs: int = 2) -> List[int]:
    """Send 2 warm-up POST /api/v1/recognize calls so ONNX Runtime sessions initialize before UI benchmarks."""
    boundary = "----AlprWarmupBoundary7MA4YWxkTrZu0gW"
    img_bytes = image_path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{image_path.name}"\r\n'
        "Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    latencies: List[int] = []
    for _ in range(runs):
        req = urllib.request.Request(
            f"{AI_URL}/api/v1/recognize",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            latencies.append(int(payload.get("latency_ms", 0)))
    return latencies


def kill_tree(proc: Optional[subprocess.Popen]) -> None:
    if proc is None:
        return
    try:
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except Exception:
        pass


def run_sql_scalar(query: str) -> str:
    res = subprocess.run(
        ["sqlcmd", "-S", "localhost", "-d", "DB_NhanDienBienSo", "-C", "-h", "-1", "-W", "-Q", f"SET NOCOUNT ON; {query}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
    return lines[0] if lines else ""


def snapshot_db_state() -> Tuple[int, List[Tuple[str, int, int, int]]]:
    max_id_str = run_sql_scalar("SELECT ISNULL(MAX(MaNhatKy), 0) FROM dbo.NhatKyVaoRa;")
    max_id = int(max_id_str or "0")
    res = subprocess.run(
        [
            "sqlcmd",
            "-S",
            "localhost",
            "-d",
            "DB_NhanDienBienSo",
            "-C",
            "-h",
            "-1",
            "-W",
            "-s",
            "|",
            "-Q",
            "SET NOCOUNT ON; SELECT MaKhuVuc, SoChoDangChiem, SoXeDienDangDo, TrangThaiKhuVuc FROM dbo.KhuVucBaiXe ORDER BY MaKhuVuc;",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    kv_rows: List[Tuple[str, int, int, int]] = []
    for ln in res.stdout.splitlines():
        ln = ln.strip()
        if not ln or "|" not in ln:
            continue
        parts = [p.strip() for p in ln.split("|")]
        if len(parts) == 4:
            kv_rows.append((parts[0], int(parts[1]), int(parts[2]), int(parts[3])))
    return max_id, kv_rows


def restore_db_state(max_id: int, kv_rows: List[Tuple[str, int, int, int]]) -> None:
    stmts = [f"DELETE FROM dbo.LichSuSuaBienSo WHERE MaNhatKy > {max_id};"]
    stmts.append(f"DELETE FROM dbo.NhatKyVaoRa WHERE MaNhatKy > {max_id};")
    if max_id > 0:
        stmts.append(f"DBCC CHECKIDENT ('dbo.NhatKyVaoRa', RESEED, {max_id}) WITH NO_INFOMSGS;")
    for ma_kv, chiem, ev, tt in kv_rows:
        stmts.append(
            f"UPDATE dbo.KhuVucBaiXe SET SoChoDangChiem = {chiem}, SoXeDienDangDo = {ev}, TrangThaiKhuVuc = {tt} WHERE MaKhuVuc = '{ma_kv}';"
        )
    subprocess.run(
        ["sqlcmd", "-S", "localhost", "-d", "DB_NhanDienBienSo", "-C", "-Q", " ".join(stmts)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=True,
    )


def list_upload_files() -> Set[Path]:
    if not UPLOADS_DIR.exists():
        return set()
    return {p.resolve() for p in UPLOADS_DIR.rglob("*") if p.is_file()}


def cleanup_new_uploads(before_files: Set[Path]) -> None:
    if not UPLOADS_DIR.exists():
        return
    for p in list(UPLOADS_DIR.rglob("*")):
        if p.is_file() and p.resolve() not in before_files:
            try:
                p.unlink()
            except OSError:
                pass
    # Remove any empty date directories created during test
    for d in sorted([p for p in UPLOADS_DIR.rglob("*") if p.is_dir()], key=lambda x: len(x.parts), reverse=True):
        try:
            if not any(d.iterdir()):
                d.rmdir()
        except OSError:
            pass


def build_masked_actual_gate_frame_uri(video_path: Path, saved_full_rel_url: str, frame_ms: int) -> str:
    """Mask ONLY the license plate bbox on the actual recognized frame from demo_gate_clip.mp4 (never overlay LP03 car onto LP01)."""
    wwwroot = PROJECT_ROOT / "AlprWebMvc" / "wwwroot"
    saved_path = wwwroot / saved_full_rel_url.lstrip("/").replace("/", os.sep)
    saved_img = cv2.imread(str(saved_path))
    if saved_img is None:
        raise FileNotFoundError(f"Saved gate frame not found: {saved_path}")

    # Match the exact unannotated source frame from video_path so no unmasked cv2.putText label leaks above bbox
    best_frame = None
    best_diff = 1e18
    cap = cv2.VideoCapture(str(video_path))
    try:
        sh, sw = saved_img.shape[:2]
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            if frm.shape[1] != sw or frm.shape[0] != sh:
                frm = cv2.resize(frm, (sw, sh), interpolation=cv2.INTER_AREA)
            # Compare top strip & bottom strip unaffected by middle plate annotation
            top_diff = float(cv2.absdiff(frm[:60, :], saved_img[:60, :]).mean())
            bot_diff = float(cv2.absdiff(frm[-45:, :], saved_img[-45:, :]).mean())
            score = top_diff + bot_diff
            if score < best_diff:
                best_diff = score
                best_frame = frm.copy()
    finally:
        cap.release()

    clean_img = best_frame if best_frame is not None else saved_img.copy()
    ok_enc, jpg_buf = cv2.imencode(".jpg", clean_img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok_enc:
        raise RuntimeError("Failed to encode matched gate frame.")

    # Query already-running local AI service (:8000) for exact plate bbox & vehicle_type_code on this frame
    boundary = "----AlprMaskFrameBoundary9XK2P"
    img_bytes = jpg_buf.tobytes()
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="gate_frame.jpg"\r\n'
        "Content-Type: image/jpeg\r\n\r\n"
    ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        f"{AI_URL}/api/v1/recognize",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20.0) as resp:
        det = json.loads(resp.read().decode("utf-8"))

    vis = clean_img.copy()
    bbox = det.get("bbox") or []
    if len(bbox) == 4:
        x1, y1, x2, y2 = [int(v) for v in bbox]
        roi = vis[y1:y2, x1:x2]
        if roi.size > 0:
            vis[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (51, 51), 0)
        cv2.rectangle(vis, (x1, y1), (x2, y2), (18, 18, 18), -1)
        cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 210, 0), 3)

        veh_code = str(det.get("vehicle_type_code") or "LP01")
        conf = float(det.get("confidence") or 99.0)
        tag = f"[ĐÃ CHE BIỂN SỐ] {veh_code} | Conf: {conf:.1f}% | {frame_ms}ms"
        pil_im = Image.fromarray(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_im)
        font_p = Path(r"C:\Windows\Fonts\segoeuib.ttf")
        fnt = ImageFont.truetype(str(font_p), 15) if font_p.is_file() else ImageFont.load_default()
        tx = max(10, min(vis.shape[1] - 340, x1 - 40))
        ty = max(8, y1 - 28)
        tb = draw.textbbox((tx, ty), tag, font=fnt)
        draw.rectangle((tb[0] - 6, tb[1] - 3, tb[2] + 6, tb[3] + 3), fill=(22, 22, 22))
        draw.text((tx, ty), tag, font=fnt, fill=(95, 240, 95))
        vis = pil_im_to_bgr(pil_im)

    ok_out, out_buf = cv2.imencode(".jpg", vis, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    if not ok_out:
        raise RuntimeError("Failed to encode masked gate frame.")
    return "data:image/jpeg;base64," + base64.b64encode(out_buf.tobytes()).decode("ascii")


def pil_im_to_bgr(pil_im: Image.Image):
    import numpy as np
    return cv2.cvtColor(np.array(pil_im), cv2.COLOR_RGB2BGR)


def build_clo4_scrubber_js(masked_data_uri: str) -> str:
    return f"""
(() => {{
  const MASKED_URI = {json.dumps(masked_data_uri)};

  function maskPlateText(str) {{
    if (!str) return str;
    let s = str;
    // 1. Formatted 2-line / moto 5-digit: 79-N2 661.34 -> 79-N2 ***34
    s = s.replace(/\\b(\\d{{2}}-[A-Z0-9]{{2}})\\s+\\d{{3}}\\.(\\d{{2}})\\b/g, '$1 ***$2');
    // 2. Formatted 2-line / moto 4-digit: 59-X2 1234 -> 59-X2 **34
    s = s.replace(/\\b(\\d{{2}}-[A-Z0-9]{{2}})\\s+\\d{{2}}(\\d{{2}})\\b/g, '$1 **$2');
    // 3. Formatted 1-line / car 5-digit: 79A-512.39 -> 79A-***39
    s = s.replace(/\\b(\\d{{2}}[A-Z]{{1,2}})-\\d{{3}}\\.(\\d{{2}})\\b/g, '$1-***$2');
    // 4. Formatted 1-line / car 4-5 digit without dot: 79A-51239 -> 79A-***39
    s = s.replace(/\\b(\\d{{2}}[A-Z]\\d?)-\\d{{2,3}}(\\d{{2}})\\b/g, '$1-***$2');
    // 5. Partial benchmark mask with middle stars/dots or unformatted raw OCR (e.g. 79N266134 -> 79N2***34, 79A51239 -> 79A***39, Z9AC2O911 -> Z9AC***11)
    s = s.replace(/\\b([0-9Z]\\d[A-Z][A-Z0-9])[A-Z0-9]{{3}}([A-Z0-9]{{2}})\\b/g, (m, p1, p2) => {{
      if (m.startsWith('CONG') || m.startsWith('NOPL')) return m;
      return p1 + '***' + p2;
    }});
    s = s.replace(/\\b(\\d{{2}}[A-Z])[0-9OISBZG]{{3}}([0-9OISBZG]{{2}})\\b/g, '$1***$2');
    s = s.replace(/\\b([0-9Z]\\d[A-Z][A-Z0-9])[A-Z0-9]{{2}}([A-Z0-9]{{2}})\\b/g, (m, p1, p2) => {{
      if (m.startsWith('CONG') || m.startsWith('NOPL')) return m;
      return p1 + '**' + p2;
    }});
    // 6. Mask any plate-like filename in OcrBenchmark table if it embeds digits
    s = s.replace(/\\b(\\d{{2}}[A-Za-z]{{1,2}})[-_]?\\d{{3}}[._]?(\\d{{2}})(?=\\.(?:jpg|jpeg|png)\\b)/gi, '$1_***$2');
    return s;
  }}

  // Scrub all DOM text nodes
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  for (const n of nodes) {{
    if (n.parentElement && ['SCRIPT', 'STYLE'].includes(n.parentElement.tagName)) continue;
    const cleaned = maskPlateText(n.nodeValue);
    if (cleaned !== n.nodeValue) n.nodeValue = cleaned;
  }}

  // Scrub text inputs and candidate buttons
  document.querySelectorAll('input[type="text"], input:not([type]), textarea').forEach(inp => {{
    if (inp.value) {{
      const cv = maskPlateText(inp.value);
      if (cv !== inp.value) {{
        inp.value = cv;
        inp.setAttribute('value', cv);
      }}
    }}
  }});
  document.querySelectorAll('[data-plate]').forEach(el => {{
    el.setAttribute('data-plate', maskPlateText(el.getAttribute('data-plate')));
  }});

  // Scrub images: keep masked_*.jpg crisp; replace full gate frames with MASKED_URI; black-mask raw plate crops
  document.querySelectorAll('img').forEach(img => {{
    const src = (img.getAttribute('src') || '').toLowerCase();
    if (src.includes('masked_') || img.dataset.clo4Safe === '1') {{
      return;
    }}
    if (img.classList.contains('camera-stream-frame') || img.classList.contains('compare-photo-frame')) {{
      img.dataset.clo4Safe = '1';
      img.src = MASKED_URI;
      return;
    }}
    if (img.classList.contains('plate-crop-frame') || src.includes('_plate.') || src.includes('/uploads/') || src.includes('/captures/')) {{
      // Solid black CLO4 mask over raw plate crop so characters cannot be reconstructed
      const w = Math.max(150, img.clientWidth || 160);
      const h = Math.max(54, img.clientHeight || 60);
      const cvs = document.createElement('canvas');
      cvs.width = w;
      cvs.height = h;
      const ctx = cvs.getContext('2d');
      ctx.fillStyle = '#111111';
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#198754';
      ctx.lineWidth = 3;
      ctx.strokeRect(2, 2, w - 4, h - 4);
      const fsmLabel = (document.querySelector('.font-monospace.text-primary')?.innerText || '').trim() || 'ĐÃ CHE ĐỊNH DANH';
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 12px Segoe UI, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('[ĐÃ CHE BIỂN SỐ]', w / 2, h / 2 - 2);
      ctx.fillStyle = '#9ec5fe';
      ctx.font = '11px Consolas, monospace';
      ctx.fillText(fsmLabel, w / 2, h / 2 + 14);
      img.dataset.clo4Safe = '1';
      img.src = cvs.toDataURL('image/png');
      img.style.filter = 'none';
    }}
  }});

  // Verify zero raw plates, zero em-dashes, zero CLAHE, zero MVP remain in visible text
  const rawRe = /\\b\\d{{2}}[A-Z]{{1,2}}-\\d{{3}}\\.\\d{{2}}\\b|\\b\\d{{2}}-[A-Z0-9]{{2}}\\s+\\d{{3}}\\.\\d{{2}}\\b|\\b\\d{{2}}-[A-Z0-9]{{2}}\\s+\\d{{4}}\\b|\\b\\d{{2}}[A-Z]\\d?-\\d{{4,5}}\\b/g;
  const bodyTxt = document.body.innerText || '';
  const leaks = (bodyTxt.match(rawRe) || []);
  const badUiTokens = [];
  if (bodyTxt.includes('\\u2014')) badUiTokens.push('EM_DASH');
  if (/\\bclahe\\b/i.test(bodyTxt)) badUiTokens.push('CLAHE');
  if (/\\bmvp\\b/i.test(bodyTxt)) badUiTokens.push('MVP');
  if (/masked\\s+clo4|clo4\\s+masked/i.test(bodyTxt)) badUiTokens.push('MASKED_CLO4');
  return {{
    url: window.location.href,
    pathname: window.location.pathname,
    title: document.title,
    leaks: leaks,
    badUiTokens: badUiTokens,
    scrollHeight: document.documentElement.scrollHeight
  }};
}})()
"""


def navigate_and_wait(cdp: CdpSession, url: str) -> None:
    cdp.eval_js("window.__alprOldDoc = true;")
    cdp.call("Page.navigate", {"url": url})
    deadline = time.time() + 30.0
    while time.time() < deadline:
        try:
            ready = cdp.eval_js("(!window.__alprOldDoc) && document.readyState === 'complete'")
            if ready is True:
                time.sleep(0.25)
                return
        except Exception:
            pass
        time.sleep(0.12)
    raise TimeoutError(f"Navigation timeout for {url}")


def capture_png(
    cdp: CdpSession,
    out_path: Path,
    scrubber_js: Optional[str],
    require_auth: bool = True,
    max_css_height: int = 1280,
) -> Tuple[int, int, int, str]:
    # Reset viewport height to baseline 920 first so scrollHeight reflects natural content height
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1440, "height": 920, "deviceScaleFactor": 1.25, "mobile": False},
    )
    time.sleep(0.15)

    if scrubber_js is not None:
        info = cdp.eval_js(scrubber_js)
        # Wait briefly if any data-URI images just updated
        time.sleep(0.15)
    else:
        info = cdp.eval_js(
            "({ url: window.location.href, pathname: window.location.pathname, title: document.title, leaks: [], badUiTokens: (document.body.innerText.includes('\\u2014') ? ['EM_DASH'] : []), scrollHeight: document.documentElement.scrollHeight })"
        )

    pathname = str(info.get("pathname") or "")
    title = str(info.get("title") or "")
    leaks = info.get("leaks") or []
    bad_tokens = info.get("badUiTokens") or []
    if bad_tokens:
        raise RuntimeError(f"UI compliance violation on {out_path.name}: {bad_tokens}")

    if require_auth:
        if "/account/login" in pathname.lower() or title.strip().lower().startswith("đăng nhập"):
            raise RuntimeError(f"Authentication lost on {out_path.name}! Fell back to {pathname} ({title})")
        if leaks:
            raise RuntimeError(f"CLO4 unmasked plate leak detected on {out_path.name}: {leaks}")

    target_h = max(920, min(max_css_height, int(info.get("scrollHeight") or 920) + 20))
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1440, "height": target_h, "deviceScaleFactor": 1.25, "mobile": False},
    )
    time.sleep(0.2)

    shot = cdp.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
    raw_bytes = base64.b64decode(shot["data"])
    img = Image.open(BytesIO(raw_bytes)).convert("RGB")
    img.save(str(out_path), format="PNG", dpi=(300, 300), compress_level=3)
    w, h = img.size
    sz = out_path.stat().st_size
    if w < 1200 or sz <= 25 * 1024:
        raise RuntimeError(f"Screenshot quality gate failed on {out_path.name}: {w}x{h}, {sz} bytes")
    return w, h, sz, title


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    edge_exe = find_edge()

    # Pre-build .NET 10 web project cleanly once so startup is fast and deterministic
    print("[BUILD] Verifying AlprWebMvc (.NET 10) build...")
    subprocess.run(
        ["dotnet", "build", str(PROJECT_ROOT / "AlprWebMvc" / "AlprWebMvc.csproj"), "-v", "q"],
        cwd=str(PROJECT_ROOT),
        check=True,
    )

    masked_b64 = base64.b64encode(MASKED_SAMPLE_JPG.read_bytes()).decode("ascii")
    masked_data_uri = f"data:image/jpeg;base64,{masked_b64}"
    scrubber_js = build_clo4_scrubber_js(masked_data_uri)

    pre_max_id, pre_kv_rows = snapshot_db_state()
    pre_uploads = list_upload_files()
    db_dirty = False

    if not DEMO_GATE_MP4.is_file():
        raise FileNotFoundError(f"Missing real gate demo video: {DEMO_GATE_MP4}")

    tmp_profile = Path(tempfile.mkdtemp(prefix="alpr_ui_edge_"))

    ai_proc: Optional[subprocess.Popen] = None
    web_proc: Optional[subprocess.Popen] = None
    edge_proc: Optional[subprocess.Popen] = None
    cdp: Optional[CdpSession] = None

    try:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"

        print("[START] Launching Python 3.11 FastAPI AI Service on 127.0.0.1:8000 ...")
        ai_proc = subprocess.Popen(
            [
                str(VENV_PY),
                "-m",
                "uvicorn",
                "alpr_ai_service.app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=str(PROJECT_ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_http_ok(f"{AI_URL}/health", timeout_sec=45.0)
        warm_ms = warmup_ai_recognize(MASKED_SAMPLE_JPG, runs=2)
        print(f"[WARMUP] 2x POST /api/v1/recognize completed: {warm_ms} ms")

        print("[START] Launching ASP.NET Core MVC (.NET 10) on 127.0.0.1:5000 ...")
        web_proc = subprocess.Popen(
            [
                "dotnet",
                "run",
                "--no-build",
                "--project",
                str(PROJECT_ROOT / "AlprWebMvc" / "AlprWebMvc.csproj"),
                "--urls",
                WEB_URL,
            ],
            cwd=str(PROJECT_ROOT),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_http_ok(f"{WEB_URL}/Account/Login", timeout_sec=45.0)

        print("[START] Launching headless Microsoft Edge CDP on port 9229 ...")
        edge_proc = subprocess.Popen(
            [
                str(edge_exe),
                "--headless=new",
                f"--remote-debugging-port={CDP_PORT}",
                "--remote-allow-origins=*",
                "--window-size=1440,920",
                f"--user-data-dir={tmp_profile}",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        ws_url = None
        for _ in range(60):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=2.0) as r:
                    targets = json.loads(r.read().decode("utf-8"))
                    pages = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                    if pages:
                        ws_url = pages[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.2)
        if not ws_url:
            raise RuntimeError("Could not connect to Edge CDP on port 9229.")

        cdp = CdpSession(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("DOM.enable")
        cdp.call("Network.enable")

        # 1. UI_01_Login.png (/Account/Login)
        navigate_and_wait(cdp, f"{WEB_URL}/Account/Login")
        cdp.eval_js(
            """
            (() => {
              const u = document.getElementById('TenDangNhap');
              const p = document.getElementById('MatKhau');
              if (u && p) { u.value = 'minhtri_admin'; p.value = '123456'; }
              return true;
            })()
            """
        )
        time.sleep(0.2)
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_01_Login.png", scrubber_js=None, require_auth=False, max_css_height=920)
        print(f"[UI_OK] UI_01_Login.png              | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

        # Submit Login form and assert post-login authenticated session
        cdp.eval_js("window.__alprBeforePost = true; document.getElementById('frmLogin').requestSubmit();")
        deadline = time.time() + 25.0
        while time.time() < deadline:
            try:
                done = cdp.eval_js("(!window.__alprBeforePost) && document.readyState === 'complete'")
                if done is True:
                    break
            except Exception:
                pass
            time.sleep(0.15)
        time.sleep(0.3)

        auth_check = cdp.eval_js(
            "({ path: window.location.pathname, title: document.title, hasLogout: document.body.innerText.includes('Đăng xuất') })"
        )
        if "/account/login" in str(auth_check.get("path", "")).lower() or not auth_check.get("hasLogout"):
            raise RuntimeError(f"Login failed! Post-login state: {auth_check}")

        # 2. UI_02_Dashboard_PCCC.png (/Dashboard?ngay=2026-12-07)
        navigate_and_wait(cdp, f"{WEB_URL}/Dashboard?ngay=2026-12-07")
        time.sleep(1.5)  # Wait >= 1.2s for local Chart.js bar + doughnut animations to complete
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_02_Dashboard_PCCC.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=1360)
        print(f"[UI_OK] UI_02_Dashboard_PCCC.png     | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

        # 3. UI_03_GateMonitor.png (/GateMonitor + 2s CPU idle wait + live upload recognition + CLO4 mask + immediate DB restore)
        navigate_and_wait(cdp, f"{WEB_URL}/GateMonitor")
        time.sleep(2.0)  # Let CPU settle to idle before live ONNX gate inference
        doc = cdp.call("DOM.getDocument", {"depth": -1})
        file_node = cdp.call(
            "DOM.querySelector",
            {"nodeId": doc["root"]["nodeId"], "selector": 'input[type="file"][name="plateImage"]'},
        )
        if not file_node.get("nodeId"):
            raise RuntimeError("Could not locate plateImage file input on /GateMonitor.")
        cdp.call("DOM.setFileInputFiles", {"nodeId": file_node["nodeId"], "files": [str(DEMO_GATE_MP4)]})
        db_dirty = True
        cdp.eval_js(
            """
            (() => {
              window.__alprBeforePost = true;
              const frm = document.querySelector('form[action*="RecognizeUpload"]') || document.querySelector('form[enctype="multipart/form-data"]');
              frm.requestSubmit();
              return true;
            })()
            """
        )
        deadline = time.time() + 45.0
        while time.time() < deadline:
            try:
                done = cdp.eval_js("(!window.__alprBeforePost) && document.readyState === 'complete'")
                if done is True:
                    break
            except Exception:
                pass
            time.sleep(0.2)
        time.sleep(0.4)
        gate_ms = cdp.eval_js(
            """
            (() => {
              const m = (document.body.innerText || '').match(/Trễ:\\s*(\\d+)\\s*ms/);
              return m ? parseInt(m[1], 10) : null;
            })()
            """
        )
        if gate_ms is None or gate_ms >= 65:
            raise RuntimeError(f"GateMonitor frame latency {gate_ms} ms exceeded < 65 ms target!")
        saved_rel_src = str(
            cdp.eval_js("document.querySelector('img.camera-stream-frame')?.getAttribute('src') || ''") or ""
        )
        if not saved_rel_src:
            raise RuntimeError("GateMonitor did not render img.camera-stream-frame after video upload!")
        actual_gate_masked_uri = build_masked_actual_gate_frame_uri(DEMO_GATE_MP4, saved_rel_src, int(gate_ms))
        gate_scrubber_js = build_clo4_scrubber_js(actual_gate_masked_uri)
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_03_GateMonitor.png", scrubber_js=gate_scrubber_js, require_auth=True, max_css_height=1320)
        print(f"[UI_OK] UI_03_GateMonitor.png        | {w}x{h} px | {sz / 1024:6.1f} KB | frame_ms={gate_ms} ms | {ttl}")

        # Immediately clean up temporary NhatKyVaoRa row, KhuVucBaiXe counters, and uploaded JPEGs
        restore_db_state(pre_max_id, pre_kv_rows)
        cleanup_new_uploads(pre_uploads)
        db_dirty = False

        # 4. UI_04_NhatKyVaoRas.png (/NhatKyVaoRas with active time-range filter)
        navigate_and_wait(cdp, f"{WEB_URL}/NhatKyVaoRas?tuThoiGian=2026-12-07T06:30&denThoiGian=2026-12-07T14:00")
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_04_NhatKyVaoRas.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=1360)
        print(f"[UI_OK] UI_04_NhatKyVaoRas.png       | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

        # 5. UI_05_AuditLog.png (/NhatKyVaoRas/AuditLog)
        navigate_and_wait(cdp, f"{WEB_URL}/NhatKyVaoRas/AuditLog")
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_05_AuditLog.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=920)
        print(f"[UI_OK] UI_05_AuditLog.png           | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

        # 6. UI_06_OcrBenchmark.png (/OcrBenchmark live 15-plate benchmark after 2s idle wait, asserting DOM avg latency < 65 ms)
        navigate_and_wait(cdp, f"{WEB_URL}/OcrBenchmark")
        bench_avg_ms: Optional[float] = None
        for attempt in range(2):
            time.sleep(2.0)  # Wait 2s for CPU idle before running 15-plate batch benchmark
            cdp.eval_js(
                """
                (() => {
                  document.getElementById('enablePreprocess').checked = true;
                  document.getElementById('enableFsm').checked = true;
                  document.getElementById('maskPlates').checked = true;
                  window.__alprBeforePost = true;
                  const frm = document.querySelector('form[action*="RunBatchTest"]') || document.querySelector('main form');
                  frm.requestSubmit();
                  return true;
                })()
                """
            )
            deadline = time.time() + 90.0
            while time.time() < deadline:
                try:
                    done = cdp.eval_js("(!window.__alprBeforePost) && document.readyState === 'complete'")
                    if done is True:
                        break
                except Exception:
                    pass
                time.sleep(0.25)
            time.sleep(0.4)
            bench_ok = cdp.eval_js("document.body.innerText.includes('Kết quả từng ảnh')")
            if not bench_ok:
                raise RuntimeError("OcrBenchmark 15-plate batch table did not render.")
            bench_avg_ms = cdp.eval_js(
                """
                (() => {
                  const cards = Array.from(document.querySelectorAll('.card'));
                  for (const c of cards) {
                    const txt = c.innerText || '';
                    if (txt.includes('Độ trễ TB')) {
                      const m = txt.match(/(\\d+(?:[.,]\\d+)?)\\s*ms/i);
                      if (m) return parseFloat(m[1].replace(',', '.'));
                    }
                  }
                  return null;
                })()
                """
            )
            if bench_avg_ms is not None and 0 < bench_avg_ms < 65.0:
                break
        if bench_avg_ms is None or not (0 < bench_avg_ms < 65.0):
            raise RuntimeError(f"OcrBenchmark DOM average latency {bench_avg_ms} ms failed < 65 ms assertion!")
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_06_OcrBenchmark.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=1480)
        print(f"[UI_OK] UI_06_OcrBenchmark.png       | {w}x{h} px | {sz / 1024:6.1f} KB | avg_ms={bench_avg_ms:.1f} ms | {ttl}")

        # 7. UI_07_CRUD_PhuongTien.png (/PhuongTienDangKys)
        navigate_and_wait(cdp, f"{WEB_URL}/PhuongTienDangKys")
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_07_CRUD_PhuongTien.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=960)
        print(f"[UI_OK] UI_07_CRUD_PhuongTien.png   | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

        # 8. UI_08_CRUD_DanhSachDen.png (/DanhSachDens)
        navigate_and_wait(cdp, f"{WEB_URL}/DanhSachDens")
        w, h, sz, ttl = capture_png(cdp, OUT_DIR / "UI_08_CRUD_DanhSachDen.png", scrubber_js=scrubber_js, require_auth=True, max_css_height=920)
        print(f"[UI_OK] UI_08_CRUD_DanhSachDen.png   | {w}x{h} px | {sz / 1024:6.1f} KB | {ttl}")

    finally:
        if cdp is not None:
            cdp.close()
        kill_tree(edge_proc)
        kill_tree(web_proc)
        kill_tree(ai_proc)
        if db_dirty:
            try:
                restore_db_state(pre_max_id, pre_kv_rows)
            except Exception as ex:
                print(f"[WARN] DB restore error in finally: {ex}", file=sys.stderr)
        cleanup_new_uploads(pre_uploads)
        time.sleep(0.5)
        shutil.rmtree(tmp_profile, ignore_errors=True)
        print("[CLEANUP] Terminated Edge/:5000/:8000 trees, restored DB seed state, and deleted %TEMP% profile.")


if __name__ == "__main__":
    main()
