"""
Deterministic 300-DPI Monochrome (B&W) System & Database Diagram Generator for ALPR-NTU.
Renders 11 publication-grade SVG/HTML diagrams (#000000 on #FFFFFF, zero overlaps, orthogonal routing,
closed 4-border DFD data stores, enlarged readable typography, generous 4-side white margins)
via headless Microsoft Edge CDP at deviceScaleFactor=2 + Pillow tight auto-crop (64px white padding).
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
import tempfile
import time
import urllib.request
from html import escape
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlparse

from PIL import Image, ImageChops

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "reports" / "diagrams"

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
    raise FileNotFoundError("msedge.exe not found on this machine.")


class MiniCdpClient:
    """Minimal RFC-6455 WebSocket client over stdlib socket for local Edge CDP."""

    def __init__(self, ws_url: str, timeout: float = 30.0) -> None:
        parsed = urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 9228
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
                raise ConnectionError("CDP WebSocket handshake closed prematurely.")
            buf += chunk
        header_bytes, self._rx_buf = buf.split(b"\r\n\r\n", 1)
        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.encode("ascii") not in header_bytes:
            raise ConnectionError("Invalid Sec-WebSocket-Accept from CDP.")
        self._msg_id = 0

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass

    def _recv_exact(self, n: int) -> bytes:
        while len(self._rx_buf) < n:
            chunk = self._sock.recv(65536)
            if not chunk:
                raise ConnectionError("Unexpected EOF reading CDP WebSocket frame.")
            self._rx_buf += chunk
        out = self._rx_buf[:n]
        self._rx_buf = self._rx_buf[n:]
        return out

    def _send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask_key = os.urandom(4)
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask_key)
        masked = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def _recv_frame(self) -> str:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            payload = self._recv_exact(length)
            if masked:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
            if opcode == 0x8:
                raise ConnectionError("CDP WebSocket closed by browser.")
            if opcode == 0x9:
                pong = bytearray([0x8A, 0x80 | len(payload)])
                mk = os.urandom(4)
                pong.extend(mk)
                pong.extend(bytes(b ^ mk[i % 4] for i, b in enumerate(payload)))
                self._sock.sendall(bytes(pong))
                continue
            if opcode == 0x1:
                return payload.decode("utf-8")

    def call(self, method: str, params: Optional[dict] = None) -> dict:
        self._msg_id += 1
        cid = self._msg_id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_frame())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error in {method}: {msg['error']}")
                return msg.get("result", {})


# ==============================================================================
# SVG PRIMITIVES (PURE MONOCHROME #000000 ON #FFFFFF, LARGE READABLE TYPOGRAPHY)
# ==============================================================================


class SvgBuilder:
    def __init__(self, width: int, height: int, title: str, subtitle: str = "") -> None:
        self.width = width
        self.height = height
        self.title = title
        self.subtitle = subtitle
        self.edge_elements: List[str] = []
        self.elements: List[str] = []
        self.pill_elements: List[str] = []
        self.box_registry: List[Tuple[str, float, float, float, float]] = []

    def _register_box(self, tag: str, x: float, y: float, w: float, h: float) -> None:
        self.box_registry.append((tag, x, y, x + w, y + h))

    def add_raw(self, s: str) -> None:
        self.elements.append(s)

    def rect_box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        lines: Sequence[str],
        header: Optional[str] = None,
        rx: float = 3,
        stroke_w: float = 1.5,
        dashed: bool = False,
        font_size: float = 15.5,
        header_font_size: Optional[float] = None,
        bold_first: bool = False,
        align_left: bool = False,
        register: bool = True,
        double_border: bool = False,
    ) -> None:
        if register:
            self._register_box(header or (lines[0] if lines else "box"), x, y, w, h)
        node_cls = ' class="node-box"' if register else ' class="container-box"'
        dash_attr = ' stroke-dasharray="7,4.5"' if dashed else ""
        self.elements.append(
            f'<rect{node_cls} x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="{stroke_w}"{dash_attr}/>'
        )
        if double_border:
            self.elements.append(
                f'<rect x="{x + 3.5}" y="{y + 3.5}" width="{w - 7}" height="{h - 7}" rx="{max(0, rx - 1)}" '
                f'fill="none" stroke="#111111" stroke-width="0.9"/>'
            )

        body_y = y
        body_h = h
        if header is not None:
            hfs = header_font_size if header_font_size is not None else font_size
            hh = max(32, int(round(hfs + 17)))
            if not dashed and not double_border:
                self.elements.append(
                    f'<rect x="{x + 0.8}" y="{y + 0.8}" width="{w - 1.6}" height="{hh - 0.8}" rx="{max(0, rx - 0.5)}" '
                    f'fill="#F2F3F5" stroke="none"/>'
                )
            self.elements.append(
                f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.2"/>'
            )
            self.elements.append(
                f'<text x="{x + w / 2}" y="{y + hh / 2 + hfs * 0.34:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{hfs}" '
                f'font-weight="700" fill="#000000">{escape(header)}</text>'
            )
            body_y = y + hh
            body_h = h - hh

        if lines:
            lh = font_size + 6.5
            total_th = len(lines) * lh
            start_y = body_y + (body_h - total_th) / 2 + font_size - 1
            for i, ln in enumerate(lines):
                fw = "700" if (bold_first and i == 0) else "500"
                if align_left:
                    tx = x + 13
                    anchor = "start"
                else:
                    tx = x + w / 2
                    anchor = "middle"
                self.elements.append(
                    f'<text x="{tx}" y="{start_y + i * lh:.1f}" text-anchor="{anchor}" '
                    f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                    f'font-weight="{fw}" fill="#000000">{escape(ln)}</text>'
                )

    def gane_sarson_process(
        self, x: float, y: float, w: float, h: float, proc_id: str, lines: Sequence[str], font_size: float = 16.0
    ) -> None:
        self._register_box(f"P{proc_id}", x, y, w, h)
        hh = 30
        r = 10
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.6"/>'
        )
        self.elements.append(
            f'<path d="M {x + 0.8},{y + hh} L {x + 0.8},{y + r} A {r - 0.8},{r - 0.8} 0 0 1 {x + r},{y + 0.8} '
            f'L {x + w - r},{y + 0.8} A {r - 0.8},{r - 0.8} 0 0 1 {x + w - 0.8},{y + r} L {x + w - 0.8},{y + hh} Z" '
            f'fill="#F2F3F5" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.2"/>'
        )
        self.elements.append(
            f'<text x="{x + w / 2}" y="{y + 21}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="15.5" font-weight="700" fill="#000000">{escape(proc_id)}</text>'
        )
        lh = font_size + 6.5
        body_h = h - hh
        start_y = y + hh + (body_h - len(lines) * lh) / 2 + font_size - 1
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{x + w / 2}" y="{start_y + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(ln)}</text>'
            )

    def gane_sarson_external(self, x: float, y: float, w: float, h: float, lines: Sequence[str], font_size: float = 16.0) -> None:
        self._register_box(f"EXT:{lines[0]}", x, y, w, h)
        self.elements.append(
            f'<rect x="{x + 3.5}" y="{y + 3.5}" width="{w}" height="{h}" fill="#F0F1F3" stroke="#333333" stroke-width="1.0"/>'
        )
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="#111111" stroke-width="1.6"/>'
        )
        lh = font_size + 6.5
        start_y = y + (h - len(lines) * lh) / 2 + font_size - 1
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{x + w / 2}" y="{start_y + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="700" fill="#000000">{escape(ln)}</text>'
            )

    def gane_sarson_store(self, x: float, y: float, w: float, h: float, store_id: str, name: str, font_size: float = 15.0) -> None:
        """Closed 4-side rectangle data store: | D1 | LoaiPhuongTien | (never looks clipped on the right)."""
        self._register_box(f"DS:{store_id}", x, y, w, h)
        id_w = 46
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="#111111" stroke-width="1.5"/>'
        )
        self.elements.append(
            f'<rect x="{x + 0.8}" y="{y + 0.8}" width="{id_w - 0.8}" height="{h - 1.6}" fill="#F2F3F5" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x + id_w}" y1="{y}" x2="{x + id_w}" y2="{y + h}" stroke="#111111" stroke-width="1.2"/>'
        )
        self.elements.append(
            f'<text x="{x + id_w / 2}" y="{y + h / 2 + font_size * 0.34:.1f}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" font-weight="700" fill="#000000">{escape(store_id)}</text>'
        )
        self.elements.append(
            f'<text x="{x + id_w + 10}" y="{y + h / 2 + font_size * 0.34:.1f}" text-anchor="start" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" font-weight="600" fill="#000000">{escape(name)}</text>'
        )

    def ortho_arrow(
        self,
        pts: Sequence[Tuple[float, float]],
        label: Optional[str] = None,
        label_pos: Optional[Tuple[float, float]] = None,
        bidir: bool = False,
        dashed: bool = False,
        arrow_end: bool = True,
        open_arrow: bool = False,
        font_size: float = 13.5,
        stroke_w: float = 1.4,
        pill_border: bool = False,
        label_anchor: str = "middle",
        pill_fill: str = "#FFFFFF",
    ) -> None:
        pts_str = " ".join(f"{px},{py}" for px, py in pts)
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        end_marker = ""
        if arrow_end:
            end_marker = ' marker-end="url(#arrow-open)"' if open_arrow else ' marker-end="url(#arrow-solid)"'
        start_marker = ' marker-start="url(#arrow-solid-rev)"' if bidir else ""
        self.edge_elements.append(
            f'<polyline points="{pts_str}" fill="none" stroke="#111111" '
            f'stroke-width="{stroke_w}" stroke-linejoin="miter"{dash_attr}{start_marker}{end_marker}/>'
        )
        if label:
            if label_pos is None:
                mid_idx = len(pts) // 2 - 1
                p1, p2 = pts[max(0, mid_idx)], pts[min(len(pts) - 1, max(1, mid_idx + 1))]
                lx, ly = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            else:
                lx, ly = label_pos
            self.label_pill(
                lx,
                ly,
                label,
                font_size=font_size,
                border=pill_border,
                anchor=label_anchor,
                fill=pill_fill,
            )

    def label_pill(
        self,
        cx: float,
        cy: float,
        text: str,
        font_size: float = 13.5,
        border: bool = False,
        anchor: str = "middle",
        fill: str = "#FFFFFF",
    ) -> None:
        lines = text.split("\n")
        max_chars = max(len(s) for s in lines)
        pad_x = 10 if border else 6
        pw = max(26, max_chars * (font_size * 0.54) + pad_x)
        lh = font_size + 3.5
        ph = len(lines) * lh + (4 if border else 2)
        if anchor == "start":
            px = cx - 3
            tx = cx
        elif anchor == "end":
            px = cx - pw + 3
            tx = cx
        else:
            px = cx - pw / 2
            tx = cx
        py = cy - ph / 2
        stroke_attr = ' stroke="#444444" stroke-width="0.8"' if border else ' stroke="none"'
        self.pill_elements.append(
            f'<rect class="edge-label-pill" x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="2" '
            f'fill="{fill}"{stroke_attr}/>'
        )
        sy = py + font_size + (0.5 if border else 0)
        for i, ln in enumerate(lines):
            self.pill_elements.append(
                f'<text x="{tx:.1f}" y="{sy + i * lh:.1f}" text-anchor="{anchor}" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="500" fill="#000000">{escape(ln)}</text>'
            )

    def junction_dot(self, x: float, y: float, r: float = 2.6) -> None:
        self.edge_elements.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#111111"/>')

    def uml_actor(self, cx: float, top_y: float, name_lines: Sequence[str], font_size: float = 15.5) -> None:
        self._register_box(f"ACTOR:{name_lines[0]}", cx - 64, top_y, 128, 114)
        r = 13
        hy = top_y + r
        self.elements.append(f'<circle cx="{cx}" cy="{hy}" r="{r}" fill="#FFFFFF" stroke="#111111" stroke-width="1.6"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r}" x2="{cx}" y2="{hy + r + 32}" stroke="#111111" stroke-width="1.6"/>')
        self.elements.append(f'<line x1="{cx - 22}" y1="{hy + r + 11}" x2="{cx + 22}" y2="{hy + r + 11}" stroke="#111111" stroke-width="1.6"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r + 32}" x2="{cx - 18}" y2="{hy + r + 56}" stroke="#111111" stroke-width="1.6"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r + 32}" x2="{cx + 18}" y2="{hy + r + 56}" stroke="#111111" stroke-width="1.6"/>')
        ty = hy + r + 76
        for i, ln in enumerate(name_lines):
            self.elements.append(
                f'<text x="{cx}" y="{ty + i * 20}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="700" fill="#000000">{escape(ln)}</text>'
            )

    def uml_usecase(self, cx: float, cy: float, rx: float, ry: float, lines: Sequence[str], font_size: float = 15.5) -> None:
        self._register_box(f"UC:{lines[0]}", cx - rx, cy - ry, 2 * rx, 2 * ry)
        self.elements.append(
            f'<ellipse class="node-box" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.5"/>'
        )
        lh = font_size + 5
        sy = cy - (len(lines) * lh) / 2 + font_size - 2
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{cx}" y="{sy + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(ln)}</text>'
            )

    def merise_entity(
        self, x: float, y: float, w: float, title: str, pk: str, attrs: Sequence[str], font_size: float = 13.5
    ) -> float:
        lh = font_size + 6
        hh = 32
        r = 6
        h = hh + (1 + len(attrs)) * lh + 13
        self._register_box(f"ENT:{title}", x, y, w, h)
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.45"/>'
        )
        self.elements.append(
            f'<path d="M {x + 0.7},{y + hh} L {x + 0.7},{y + r} A {r - 0.7},{r - 0.7} 0 0 1 {x + r},{y + 0.7} '
            f'L {x + w - r},{y + 0.7} A {r - 0.7},{r - 0.7} 0 0 1 {x + w - 0.7},{y + r} L {x + w - 0.7},{y + hh} Z" '
            f'fill="#F0F1F3" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.2"/>'
        )
        self.elements.append(
            f'<text x="{x + w / 2}" y="{y + 21.5}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="15" font-weight="700" fill="#000000">{escape(title)}</text>'
        )
        sy = y + hh + font_size + 5
        self.elements.append(
            f'<text x="{x + 12}" y="{sy:.1f}" text-anchor="start" text-decoration="underline" '
            f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" font-weight="700" fill="#000000">{escape(pk)}</text>'
        )
        for i, attr in enumerate(attrs, 1):
            self.elements.append(
                f'<text x="{x + 12}" y="{sy + i * lh:.1f}" text-anchor="start" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" font-weight="500" fill="#111111">{escape(attr)}</text>'
            )
        return h

    def merise_assoc(self, cx: float, cy: float, rx: float, ry: float, name: str, font_size: float = 13.0) -> None:
        self._register_box(f"ASSOC:{name}", cx - rx, cy - ry, 2 * rx, 2 * ry)
        self.elements.append(
            f'<rect class="node-box" x="{cx - rx}" y="{cy - ry}" width="{2 * rx}" height="{2 * ry}" rx="{ry}" '
            f'fill="#FAFAFA" stroke="#111111" stroke-width="1.35"/>'
        )
        div_y = cy + ry - 7
        dx_chord = max(8.0, (max(0.0, 1.0 - ((ry - 7) / ry) ** 2) ** 0.5) * rx)
        self.elements.append(
            f'<line x1="{cx - dx_chord + 1:.1f}" y1="{div_y:.1f}" x2="{cx + dx_chord - 1:.1f}" y2="{div_y:.1f}" '
            f'stroke="#444444" stroke-width="0.9"/>'
        )
        lines = name.split("\n")
        lh = font_size + 3.0
        top_cy = cy - 3.5
        sy = top_cy - (len(lines) * lh) / 2 + font_size - 1.5
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{cx}" y="{sy + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(ln)}</text>'
            )

    def _draw_key_glyph(self, cx: float, cy: float, scale: float = 1.15) -> None:
        r = 2.8 * scale
        bx = cx - 3.8 * scale
        sx1 = bx + r
        sx2 = cx + 5.2 * scale
        self.elements.append(
            f'<circle cx="{bx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#FFFFFF" stroke="#111111" stroke-width="{1.2 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<circle cx="{bx:.1f}" cy="{cy:.1f}" r="{0.9 * scale:.1f}" fill="#111111"/>'
        )
        self.elements.append(
            f'<line x1="{sx1:.1f}" y1="{cy:.1f}" x2="{sx2:.1f}" y2="{cy:.1f}" stroke="#111111" stroke-width="{1.25 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<line x1="{sx2 - 2.3 * scale:.1f}" y1="{cy:.1f}" x2="{sx2 - 2.3 * scale:.1f}" y2="{cy + 2.7 * scale:.1f}" stroke="#111111" stroke-width="{1.15 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<line x1="{sx2 - 0.3 * scale:.1f}" y1="{cy:.1f}" x2="{sx2 - 0.3 * scale:.1f}" y2="{cy + 2.7 * scale:.1f}" stroke="#111111" stroke-width="{1.15 * scale:.2f}"/>'
        )

    def ssms_table(
        self,
        x: float,
        y: float,
        w: float,
        table_name: str,
        cols: Sequence[Tuple[str, str, str]],
        font_size: float = 13.5,
    ) -> Tuple[float, Dict[str, float]]:
        hh = 32
        lh = font_size + 8.5
        h = hh + len(cols) * lh + 3
        self._register_box(f"TBL:{table_name}", x, y, w, h)

        self.elements.append(
            f'<rect x="{x + 2}" y="{y + 2}" width="{w}" height="{h}" fill="#E8E8E8" stroke="none"/>'
        )
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="#FFFFFF" stroke="#1A1A1A" stroke-width="1.35"/>'
        )
        self.elements.append(
            f'<rect x="{x + 0.7}" y="{y + 0.7}" width="{w - 1.4}" height="{hh - 0.7}" fill="#EFEFEF" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#222222" stroke-width="1.2"/>'
        )
        ix, iy = x + 9, y + 9.5
        self.elements.append(
            f'<rect x="{ix}" y="{iy}" width="13" height="13" fill="#FFFFFF" stroke="#222222" stroke-width="1.1"/>'
        )
        self.elements.append(
            f'<line x1="{ix}" y1="{iy + 4.2}" x2="{ix + 13}" y2="{iy + 4.2}" stroke="#222222" stroke-width="0.9"/>'
        )
        self.elements.append(
            f'<line x1="{ix + 4.8}" y1="{iy + 4.2}" x2="{ix + 4.8}" y2="{iy + 13}" stroke="#222222" stroke-width="0.8"/>'
        )
        self.elements.append(
            f'<text x="{x + 29}" y="{y + 21.5}" text-anchor="start" '
            f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="15" font-weight="700" fill="#000000">{escape(table_name)}</text>'
        )

        gutter_x = x + 30
        dtype_div_x = x + w - 118
        self.elements.append(
            f'<rect x="{x + 0.7}" y="{y + hh + 0.7}" width="29.3" height="{h - hh - 1.4}" fill="#F7F7F7" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{gutter_x}" y1="{y + hh}" x2="{gutter_x}" y2="{y + h}" stroke="#CCCCCC" stroke-width="0.9"/>'
        )
        self.elements.append(
            f'<line x1="{dtype_div_x}" y1="{y + hh}" x2="{dtype_div_x}" y2="{y + h}" stroke="#D4D4D4" stroke-width="0.9"/>'
        )

        row_y: Dict[str, float] = {}
        for i, (role, cname, ctype) in enumerate(cols):
            row_top = y + hh + 1 + i * lh
            mid_y = row_top + lh / 2
            cy = row_top + font_size + 3.0
            row_y[cname] = mid_y
            if i > 0:
                self.elements.append(
                    f'<line x1="{gutter_x}" y1="{row_top:.1f}" x2="{x + w - 0.7}" y2="{row_top:.1f}" stroke="#EAEAEA" stroke-width="0.75"/>'
                )
            if "PK" in role:
                self._draw_key_glyph(x + 15, mid_y - 0.5, scale=1.08)
            elif "FK" in role:
                self.elements.append(
                    f'<text x="{x + 15}" y="{cy - 0.5:.1f}" text-anchor="middle" '
                    f'font-family="Tahoma, \'Segoe UI\', sans-serif" font-size="10.5" font-weight="700" fill="#222222">FK</text>'
                )
            fw = "700" if "PK" in role else "500"
            self.elements.append(
                f'<text x="{gutter_x + 7}" y="{cy:.1f}" text-anchor="start" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" font-weight="{fw}" fill="#000000">{escape(cname)}</text>'
            )
            self.elements.append(
                f'<text x="{dtype_div_x + 7}" y="{cy:.1f}" text-anchor="start" '
                f'font-family="Tahoma, \'Segoe UI\', sans-serif" font-size="13" fill="#111111">{escape(ctype)}</text>'
            )
        return h, row_y

    def fk_crows_foot(
        self,
        pts: Sequence[Tuple[float, float]],
        pk_dir: str,
        fk_dir: str,
        draw_pk: bool = True,
    ) -> None:
        pts_str = " ".join(f"{px},{py}" for px, py in pts)
        self.edge_elements.append(
            f'<polyline points="{pts_str}" fill="none" stroke="#1A1A1A" stroke-width="1.35"/>'
        )
        px, py = pts[0]
        if draw_pk:
            if pk_dir in ("L", "R"):
                dx = -11 if pk_dir == "L" else 11
                self.elements.append(
                    f'<line x1="{px}" y1="{py - 4.5}" x2="{px}" y2="{py + 4.5}" stroke="#1A1A1A" stroke-width="1.6"/>'
                )
                self._draw_key_glyph(px + dx, py - 8.5, scale=0.95)
            else:
                dy = -11 if pk_dir == "U" else 11
                self.elements.append(
                    f'<line x1="{px - 4.5}" y1="{py}" x2="{px + 4.5}" y2="{py}" stroke="#1A1A1A" stroke-width="1.6"/>'
                )
                self._draw_key_glyph(px + 12, py + dy, scale=0.95)
        else:
            self.junction_dot(px, py, r=2.4)

        fx, fy = pts[-1]
        self.elements.append(f'<circle cx="{fx}" cy="{fy}" r="2.6" fill="#1A1A1A"/>')
        if fk_dir in ("L", "R"):
            tx = fx + (-12 if fk_dir == "L" else 12)
            self.elements.append(
                f'<text x="{tx}" y="{fy - 5}" text-anchor="middle" font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="15" font-weight="700" fill="#000000">∞</text>'
            )
        else:
            ty = fy + (-9 if fk_dir == "U" else 17)
            self.elements.append(
                f'<text x="{fx + 11}" y="{ty}" text-anchor="middle" font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="15" font-weight="700" fill="#000000">∞</text>'
            )

    def to_html(self) -> str:
        body = "\n".join(self.elements + self.edge_elements + self.pill_elements)
        return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<style>
  html, body {{
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    color: #000000;
  }}
  svg {{
    display: block;
    background: #FFFFFF;
  }}
</style>
</head>
<body>
<svg id="rootSvg" xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}">
  <defs>
    <marker id="arrow-solid" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.8" markerHeight="6.8" orient="auto">
      <path d="M 0 1.3 L 10 5 L 0 8.7 z" fill="#111111"/>
    </marker>
    <marker id="arrow-solid-rev" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="6.8" markerHeight="6.8" orient="auto">
      <path d="M 10 1.3 L 0 5 L 10 8.7 z" fill="#111111"/>
    </marker>
    <marker id="arrow-open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7.5" markerHeight="7.5" orient="auto">
      <polyline points="1.5,1.5 9,5 1.5,8.5" fill="none" stroke="#111111" stroke-width="1.6"/>
    </marker>
  </defs>
  {body}
</svg>
</body>
</html>"""


# ==============================================================================
# 11 DIAGRAM SPECIFICATIONS (ENLARGED FONTS, CLOSED D1..D8, NO CLOUDFLARE FLUFF)
# ==============================================================================


def build_hinh_2_1() -> SvgBuilder:
    svg = SvgBuilder(
        1280,
        830,
        "HÌNH 2.1. KIẾN TRÚC TỔNG THỂ HỆ THỐNG ALPR 3 TẦNG",
    )

    # Tier 1: Presentation Tier (single clean centered browser block, no Cloudflare fluff)
    svg.rect_box(
        30,
        24,
        1220,
        136,
        [],
        header="TẦNG 1: TRÌNH DUYỆT NGƯỜI DÙNG (PRESENTATION TIER)",
        rx=4,
        dashed=True,
        header_font_size=16,
        register=False,
    )
    svg.rect_box(
        140,
        72,
        1000,
        74,
        [
            "Giao diện Razor Views + Bootstrap 5 + Chart.js nội bộ (không cần Internet ngoài)",
            "Phiên đăng nhập Cookie SHA-256 phân quyền 3 vai trò (Admin / An ninh PCCC / Bảo vệ)",
        ],
        header="Trình duyệt Web tại máy trạm trực cổng và phòng quản lý",
        rx=4,
        font_size=14.5,
        header_font_size=15,
    )

    # Tier 2A: ASP.NET Core MVC (.NET 10 :5000)
    svg.rect_box(
        30,
        228,
        1220,
        228,
        [],
        header="TẦNG 2A: ỨNG DỤNG WEB ASP.NET CORE MVC (.NET 10 - http://127.0.0.1:5000)",
        rx=4,
        double_border=True,
        header_font_size=16,
        register=False,
    )
    svg.rect_box(
        56,
        278,
        364,
        158,
        [
            "- AccountController (SHA-256, Cookie)",
            "- GateMonitor, NhatKyVaoRas, Dashboard",
            "- OcrBenchmark, ThongKe + 6 CRUD",
            "- Phân quyền [Authorize(Roles)]",
        ],
        header="Khối Điều phối MVC (12 Controllers)",
        rx=3,
        font_size=14,
        header_font_size=14.5,
        align_left=True,
    )
    svg.rect_box(
        458,
        278,
        364,
        158,
        [
            "- AppDbContext (EF Core 10: FromSqlRaw)",
            "- AlprSqlRepository (SqlDataReader)",
            "- Gọi 47 Stored Procedures & 3 UDF",
            "- Đọc đa bảng thống kê PCCC và OCR",
        ],
        header="Khối Truy cập CSDL (EF Core + ADO.NET)",
        rx=3,
        font_size=14,
        header_font_size=14.5,
        align_left=True,
    )
    svg.rect_box(
        860,
        278,
        364,
        158,
        [
            "- AlprAiClient (HTTP REST Timeout 120s)",
            "- Gửi ảnh tĩnh / video cổng + DS xe đỗ",
            "- Giải mã ảnh Base64 lưu tệp JPEG vào",
            "  wwwroot/uploads/plates/ (không BLOB)",
        ],
        header="Khối Kết nối AI & Lưu tệp ảnh",
        rx=3,
        font_size=14,
        header_font_size=14.5,
        align_left=True,
    )
    svg.ortho_arrow([(420, 357), (458, 357)], bidir=True)
    svg.ortho_arrow([(822, 357), (860, 357)], bidir=True)

    # Vertical Browser <-> Web MVC (offset transparent label right of shaft so shaft stays 100% uncut)
    svg.ortho_arrow(
        [(640, 160), (640, 228)],
        label="HTTP GET / POST\n(TCP/IP nội bộ, Cookie, HTML / CSV)",
        label_pos=(654, 194),
        bidir=True,
        font_size=13.5,
        label_anchor="start",
        pill_fill="none",
    )

    # Tier 3 (Left): MS SQL Server 2025 (:1433)
    svg.rect_box(
        30,
        526,
        595,
        274,
        [],
        header="TẦNG 3: MS SQL SERVER 2025 (:1433 - DB_NhanDienBienSo)",
        rx=4,
        double_border=True,
        header_font_size=15.5,
        register=False,
    )
    svg.rect_box(
        52,
        576,
        272,
        204,
        [
            "1. LoaiPhuongTien",
            "2. KhuVucBaiXe",
            "3. CongKiemSoat",
            "4. NhanVien",
            "5. PhuongTienDangKy",
            "6. DanhSachDen",
            "7. NhatKyVaoRa  8. LichSuSua",
        ],
        header="8 Bảng 3NF/BCNF + 4 B+Tree",
        rx=3,
        font_size=13.5,
        header_font_size=14,
        align_left=True,
    )
    svg.rect_box(
        340,
        576,
        264,
        204,
        [
            "- sp_GhiNhanVaDoiSanhVaoRa",
            "- sp_SuaBienSoThuCong",
            "- sp_TraCuuNhatKyDaNang",
            "- sp_ThongKeKhungGio...PCCC",
            "- 3 Triggers & 3 UDF",
            "- RBAC: ROLE / GRANT / DENY",
        ],
        header="47 SP, 3 Trigger & RBAC",
        rx=3,
        font_size=13.5,
        header_font_size=14,
        align_left=True,
    )

    # Tier 2B (Right): Python 3.11 FastAPI AI Service (:8000)
    svg.rect_box(
        655,
        526,
        595,
        274,
        [],
        header="TẦNG 2B: DỊCH VỤ AI PYTHON 3.11 FASTAPI (:8000 - ONNX CPU)",
        rx=4,
        double_border=True,
        header_font_size=15.5,
        register=False,
    )
    svg.rect_box(
        677,
        576,
        264,
        204,
        [
            "- GET /health",
            "- POST /api/v1/recognize",
            "- POST /api/v1/recognize-video",
            "- POST /api/v1/benchmark",
            "- AlprGatePipeline (6 ABC)",
            "- RingBuffer + Cooldown 7s",
        ],
        header="FastAPI & Lớp OOP (6 ABC)",
        rx=3,
        font_size=13.5,
        header_font_size=14,
        align_left=True,
    )
    svg.rect_box(
        957,
        576,
        272,
        204,
        [
            "1. YOLOv9-t ONNX + Greedy NMS",
            "2. Phân loại màu thân xe HSV",
            "3. Laplacian, Canny, Gamma LUT",
            "4. OCR cct-xs-v2 chạy thuần CPU",
            "5. Positional FSM (TT58/TT24)",
            "6. Gợi ý mờ Levenshtein DP",
        ],
        header="Chuỗi Xử lý Ảnh & Hậu xử lý",
        rx=3,
        font_size=13.5,
        header_font_size=14,
        align_left=True,
    )

    # Arrows Tier 2A <-> Tier 3 and Tier 2A <-> Tier 2B (offset transparent labels right of uncut shafts)
    svg.ortho_arrow(
        [(330, 456), (330, 526)],
        label="TDS / SqlClient:\nGọi Stored Procedure & Đọc kết quả",
        label_pos=(344, 491),
        bidir=True,
        font_size=13.5,
        label_anchor="start",
        pill_fill="none",
    )
    svg.ortho_arrow(
        [(955, 456), (955, 526)],
        label="HTTP REST / JSON\n(Ảnh/Video → Biển FSM + Base64)",
        label_pos=(969, 491),
        bidir=True,
        font_size=13.5,
        label_anchor="start",
        pill_fill="none",
    )
    return svg


def build_hinh_3_1_bfd() -> SvgBuilder:
    svg = SvgBuilder(
        1360,
        820,
        "HÌNH 3.1. SƠ ĐỒ PHÂN RÃ CHỨC NĂNG NGHIỆP VỤ (BFD)",
    )

    svg.rect_box(
        320,
        24,
        720,
        66,
        ["0. HỆ THỐNG NHẬN DIỆN BIỂN SỐ XE RA VÀO CỔNG (ALPR)"],
        rx=3,
        bold_first=True,
        double_border=True,
        font_size=17,
    )

    cols = [
        (
            24,
            "1. Quản lý truy cập &\ndanh mục hệ thống",
            [
                "1.1. Đăng nhập SHA-256 &\nphiên xác thực Cookie",
                "1.2. Quản lý nhân viên &\nphân quyền (NhanVien)",
                "1.3. Quản lý khu vực bãi &\nđịnh mức PCCC (KhuVuc)",
                "1.4. Quản lý cổng kiểm soát\n& loại xe (Cong, LoaiPT)",
            ],
        ),
        (
            356,
            "2. Quản lý hồ sơ xe\nnội bộ & danh sách đen",
            [
                "2.1. Kiểm tra chặn đăng ký\nxe thuộc danh sách đen",
                "2.2. Quản lý phương tiện\nđăng ký (PhuongTienDK)",
                "2.3. Quản lý danh sách đen\ncảnh báo (DanhSachDen)",
            ],
        ),
        (
            688,
            "3. Nhận diện AI, đối sánh\nvào/ra & hậu kiểm cổng",
            [
                "3.1. Nhận ảnh/video & phát\nhiện biển (YOLOv9-t)",
                "3.2. Tiền xử lý, đọc OCR &\nhậu xử lý FSM TT58/TT24",
                "3.3. Đối sánh vào/ra 3 lớp,\nAnti-Passback & DS đen",
                "3.4. Sửa biển số thủ công &\nghi vết (LichSuSuaBienSo)",
            ],
        ),
        (
            1020,
            "4. Tra cứu nhật ký, thống kê\nPCCC & thực nghiệm OCR",
            [
                "4.1. Tra cứu nhật ký, tìm mờ\nLevenshtein & xuất CSV",
                "4.2. Dashboard 24h, sức chứa\n& trần PCCC xe điện",
                "4.3. Phát hiện xe quá hạn &\ntổng hợp lượt bất thường",
                "4.4. Kiểm thử 15 ảnh mẫu &\nthống kê sai số OCR",
            ],
        ),
    ]

    bus_y = 122
    svg.ortho_arrow([(680, 90), (680, bus_y)], arrow_end=False, stroke_w=1.6)
    centers = [x + 158 for x, _, _ in cols]
    svg.ortho_arrow([(centers[0], bus_y), (centers[-1], bus_y)], arrow_end=False, stroke_w=1.6)

    for x, l1_title, leaves in cols:
        cx = x + 158
        svg.ortho_arrow([(cx, bus_y), (cx, 152)], arrow_end=False, stroke_w=1.6)
        svg.rect_box(x, 152, 316, 76, l1_title.split("\n"), bold_first=True, font_size=15.5, stroke_w=1.6)

        spine_x = x + 18
        last_cy = 276 + (len(leaves) - 1) * 124 + 44
        svg.ortho_arrow([(spine_x, 228), (spine_x, last_cy)], arrow_end=False, stroke_w=1.5)

        for idx, lf in enumerate(leaves):
            ly = 276 + idx * 124
            lx = x + 36
            lw = 280
            lh = 88
            svg.ortho_arrow([(spine_x, ly + lh / 2), (lx, ly + lh / 2)], arrow_end=False, stroke_w=1.5)
            svg.rect_box(lx, ly, lw, lh, lf.split("\n"), font_size=14.5, align_left=True)

    return svg


def build_hinh_3_2_usecase() -> SvgBuilder:
    svg = SvgBuilder(
        1320,
        900,
        "HÌNH 3.2. SƠ ĐỒ USE-CASE TỔNG QUÁT",
    )
    bx, by, bw, bh = 245, 28, 825, 844
    svg.rect_box(
        bx,
        by,
        bw,
        bh,
        [],
        header="Hệ thống nhận diện biển số xe ra vào cổng (ALPR - NTU)",
        stroke_w=1.6,
        header_font_size=16.5,
        register=False,
    )

    svg.uml_actor(112, 165, ["Bảo vệ trực cổng", "(Guard)"], font_size=15.5)
    svg.uml_actor(112, 575, ["An ninh PCCC", "(SecuritySupervisor)"], font_size=15)
    svg.uml_actor(1196, 412, ["Quản trị viên", "(Admin)"], font_size=15.5)

    ucs = [
        (495, 114, ["Giám sát cổng & nhận diện biển số"]),
        (495, 212, ["Sửa biển số thủ công tại cổng"]),
        (495, 310, ["Tra cứu nhật ký vào/ra"]),
        (495, 408, ["Xem Dashboard mật độ & PCCC"]),
        (495, 506, ["Xem hậu kiểm sửa tay & xuất CSV"]),
        (495, 604, ["Chạy thực nghiệm OCR hàng loạt"]),
        (495, 702, ["Quản lý xe nội bộ, DS đen & bãi"]),
        (495, 800, ["Quản lý nhân viên & phân quyền"]),
    ]
    for cx, cy, lines in ucs:
        svg.uml_usecase(cx, cy, 196, 33, lines, font_size=15)

    login_cx, login_cy = 964, 140
    svg.uml_usecase(login_cx, login_cy, 88, 34, ["Đăng nhập"], font_size=15.5)

    inc_bus_x = 748
    for cx, cy, _ in ucs:
        svg.ortho_arrow([(cx + 196, cy), (inc_bus_x, cy)], dashed=True, arrow_end=False, stroke_w=1.4)
    svg.ortho_arrow([(inc_bus_x, ucs[0][1]), (inc_bus_x, ucs[-1][1])], dashed=True, arrow_end=False, stroke_w=1.4)
    svg.ortho_arrow(
        [(inc_bus_x, login_cy), (login_cx - 88, login_cy)],
        label="<<include>>",
        label_pos=(812, login_cy - 20),
        dashed=True,
        open_arrow=True,
        font_size=13.5,
        pill_border=False,
    )

    for i in (0, 1, 2):
        svg.add_raw(f'<line x1="164" y1="212" x2="{ucs[i][0] - 196}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.45"/>')

    for i in range(0, 7):
        svg.add_raw(f'<line x1="164" y1="622" x2="{ucs[i][0] - 196}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.35"/>')

    for i in range(0, 8):
        svg.edge_elements.append(
            f'<line x1="1142" y1="459" x2="{ucs[i][0] + 196}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.35"/>'
        )

    return svg


def build_hinh_3_3_dfd0() -> SvgBuilder:
    svg = SvgBuilder(
        1320,
        790,
        "HÌNH 3.3. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC BỐI CẢNH (DFD MỨC 0)",
    )

    svg.gane_sarson_process(
        435,
        304,
        360,
        178,
        "0",
        [
            "HỆ THỐNG NHẬN DIỆN",
            "BIỂN SỐ XE RA VÀO CỔNG",
            "(ALPR - NTU)",
        ],
        font_size=17,
    )

    svg.gane_sarson_external(28, 72, 250, 96, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=16)
    svg.gane_sarson_external(28, 622, 250, 96, ["CÁN BỘ", "AN NINH PCCC"], font_size=16)
    svg.gane_sarson_external(1038, 344, 252, 98, ["QUẢN TRỊ VIÊN"], font_size=16)

    # Top flows F1..F6
    svg.ortho_arrow(
        [(278, 98), (705, 98), (705, 304)],
        label="F1: Thông tin đăng nhập ca trực\nF2: Ảnh/video xe, làn cổng & sửa tay",
        label_pos=(500, 62),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(278, 146), (575, 146), (575, 304)],
        label="F3: Điều kiện tra cứu nhật ký cổng",
        label_pos=(432, 130),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(435, 336), (195, 336), (195, 168)],
        label="F4: Phiên xác thực Cookie\nF5: KQ AI, đối sánh & cảnh báo",
        label_pos=(315, 294),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(435, 384), (92, 384), (92, 168)],
        label="F6: Danh sách nhật ký vào/ra",
        label_pos=(306, 366),
        font_size=13.5,
    )

    # Bottom flows F7..F10
    svg.ortho_arrow(
        [(435, 428), (92, 428), (92, 622)],
        label="F9: KQ lưu xe & cảnh báo DS đen",
        label_pos=(264, 448),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(435, 468), (195, 468), (195, 622)],
        label="F10: Dashboard PCCC, hậu kiểm, CSV & OCR",
        label_pos=(370, 502),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(278, 650), (575, 650), (575, 482)],
        label="F7: Hồ sơ xe nội bộ & danh sách đen",
        label_pos=(430, 632),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(278, 698), (705, 698), (705, 482)],
        label="F8: Tham số thống kê PCCC, hậu kiểm & OCR",
        label_pos=(498, 720),
        font_size=13.5,
    )

    # Right flows F11..F12
    svg.ortho_arrow(
        [(1038, 368), (795, 368)],
        label="F11: Cấu hình nhân viên,\nbãi xe, cổng & loại xe",
        label_pos=(916, 332),
        font_size=13.5,
    )
    svg.ortho_arrow(
        [(795, 422), (1038, 422)],
        label="F12: Trạng thái danh mục\n& phân quyền hệ thống",
        label_pos=(916, 458),
        font_size=13.5,
    )

    return svg


def build_hinh_3_4_dfd1() -> SvgBuilder:
    svg = SvgBuilder(
        1420,
        1020,
        "HÌNH 3.4. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC ĐỈNH (DFD MỨC 1)",
    )

    # External entities (left)
    svg.gane_sarson_external(24, 96, 198, 86, ["QUẢN TRỊ VIÊN"], font_size=15.5)
    svg.gane_sarson_external(24, 542, 198, 92, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=15.5)
    svg.gane_sarson_external(24, 816, 198, 92, ["CÁN BỘ", "AN NINH PCCC"], font_size=15.5)

    # 4 Processes (center)
    svg.gane_sarson_process(515, 76, 300, 126, "1", ["Quản lý truy cập &", "danh mục hệ thống"], font_size=16)
    svg.gane_sarson_process(515, 316, 300, 126, "2", ["Quản lý hồ sơ xe nội bộ", "& danh sách đen"], font_size=16)
    svg.gane_sarson_process(515, 546, 300, 126, "3", ["Nhận diện AI, đối sánh", "vào/ra & hậu kiểm cổng"], font_size=16)
    svg.gane_sarson_process(515, 796, 300, 126, "4", ["Tra cứu nhật ký, thống kê", "PCCC & thực nghiệm OCR"], font_size=16)

    # 8 Closed-border Data Stores D1..D8 (right)
    stores = [
        ("D1", "LoaiPhuongTien", 78),
        ("D2", "KhuVucBaiXe", 184),
        ("D3", "CongKiemSoat", 290),
        ("D4", "NhanVien", 396),
        ("D5", "PhuongTienDangKy", 514),
        ("D6", "DanhSachDen", 626),
        ("D7", "NhatKyVaoRa", 756),
        ("D8", "LichSuSuaBienSo", 884),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(1134, sy, 260, 46, sid, sname, font_size=15)

    # External flows F1..F12
    svg.ortho_arrow([(222, 118), (515, 118)], label="F11: Cấu hình danh mục & NV", label_pos=(368, 100), font_size=13)
    svg.ortho_arrow([(515, 160), (222, 160)], label="F12: Trạng thái phân quyền", label_pos=(368, 178), font_size=13)

    svg.ortho_arrow([(84, 542), (84, 236), (562, 236), (562, 202)], label="F1: Thông tin đăng nhập", label_pos=(354, 218), font_size=13)
    svg.ortho_arrow([(606, 202), (606, 272), (144, 272), (144, 542)], label="F4: Phiên xác thực Cookie", label_pos=(362, 290), font_size=13)

    svg.ortho_arrow([(222, 824), (242, 824), (242, 356), (515, 356)], label="F7: Hồ sơ xe & DS đen", label_pos=(378, 338), font_size=13)
    svg.ortho_arrow([(515, 404), (262, 404), (262, 840), (222, 840)], label="F9: KQ lưu xe & DS đen", label_pos=(386, 422), font_size=13)

    svg.ortho_arrow([(222, 572), (515, 572)], label="F2: Ảnh/video cổng & sửa tay", label_pos=(386, 554), font_size=13)
    svg.ortho_arrow([(515, 618), (222, 618)], label="F5: Biển số, đối sánh & CB", label_pos=(386, 636), font_size=13)

    svg.ortho_arrow([(168, 634), (168, 704), (562, 704), (562, 796)], label="F3: Điều kiện lọc nhật ký", label_pos=(386, 686), font_size=13)
    svg.ortho_arrow([(606, 796), (606, 746), (116, 746), (116, 634)], label="F6: Danh sách nhật ký vào/ra", label_pos=(386, 764), font_size=13)

    svg.ortho_arrow([(222, 864), (515, 864)], label="F8: Tham số PCCC, CSV & OCR", label_pos=(368, 846), font_size=13)
    svg.ortho_arrow([(515, 902), (222, 902)], label="F10: Dashboard, Audit, CSV", label_pos=(368, 920), font_size=13)

    # Data Store Flows (routing channels x=1016..1122; labels in x=825..1005)
    svg.ortho_arrow([(815, 101), (1134, 101)], label="Đọc/Ghi loại xe", label_pos=(965, 83), bidir=True, font_size=13)
    svg.ortho_arrow([(815, 142), (1036, 142), (1036, 199), (1134, 199)], label="CRUD bãi & cổng", label_pos=(915, 124), bidir=True, font_size=13)
    svg.ortho_arrow([(1036, 199), (1036, 313), (1134, 313)], arrow_end=True)
    svg.ortho_arrow([(815, 182), (1014, 182), (1014, 419), (1134, 419)], label="Xác thực & NV", label_pos=(910, 164), bidir=True, font_size=13)

    svg.ortho_arrow([(815, 356), (1076, 356), (1076, 529), (1134, 529)], label="Hồ sơ xe nội bộ", label_pos=(918, 338), bidir=True, font_size=13)
    svg.ortho_arrow([(815, 404), (1060, 404), (1060, 641), (1134, 641)], label="Biển cảnh báo", label_pos=(916, 386), bidir=True, font_size=13)

    svg.ortho_arrow([(1134, 546), (1042, 546), (1042, 570), (815, 570)], label="Tra xe ĐK & DS đen", label_pos=(926, 552), arrow_end=True, font_size=13)
    svg.ortho_arrow([(1134, 658), (1042, 658), (1042, 570)], arrow_end=False)
    svg.ortho_arrow([(815, 606), (1104, 606), (1104, 214), (1134, 214)], label="Cập nhật chỗ & EV", label_pos=(926, 588), font_size=13)
    svg.ortho_arrow([(815, 640), (1026, 640), (1026, 771), (1134, 771)], label="Đối sánh & ghi lượt", label_pos=(920, 622), bidir=True, font_size=13)
    svg.ortho_arrow([(815, 666), (1080, 666), (1080, 899), (1134, 899)], label="Ghi vết sửa tay", label_pos=(920, 684), font_size=13)

    svg.ortho_arrow([(1134, 790), (1044, 790), (1044, 824), (815, 824)], label="Đọc nhật ký & OCR", label_pos=(928, 806), font_size=13)
    svg.ortho_arrow([(1134, 224), (1120, 224), (1120, 864), (815, 864)], label="Đọc sức chứa & PCCC", label_pos=(930, 846), font_size=13)
    svg.ortho_arrow([(1134, 916), (815, 916)], label="Đọc vết hậu kiểm", label_pos=(974, 934), font_size=13)

    return svg


def build_hinh_3_5a() -> SvgBuilder:
    svg = SvgBuilder(
        1340,
        740,
        "HÌNH 3.5a. DFD MỨC 2 - NHÁNH 1",
    )
    svg.gane_sarson_external(24, 92, 206, 88, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=15)
    svg.gane_sarson_external(24, 444, 206, 88, ["QUẢN TRỊ VIÊN"], font_size=15)

    svg.gane_sarson_process(470, 64, 306, 114, "1.1", ["Xác thực SHA-256 &", "cấp phiên Cookie RBAC"], font_size=15)
    svg.gane_sarson_process(470, 228, 306, 114, "1.2", ["Quản lý tài khoản", "nhân viên & vai trò"], font_size=15)
    svg.gane_sarson_process(470, 392, 306, 114, "1.3", ["Quản lý khu vực bãi xe", "& định mức PCCC"], font_size=15)
    svg.gane_sarson_process(470, 556, 306, 114, "1.4", ["Quản lý cổng kiểm soát", "& loại phương tiện"], font_size=15)

    svg.gane_sarson_store(1046, 120, 264, 46, "D4", "NhanVien", font_size=15)
    svg.gane_sarson_store(1046, 424, 264, 46, "D2", "KhuVucBaiXe", font_size=15)
    svg.gane_sarson_store(1046, 536, 264, 46, "D3", "CongKiemSoat", font_size=15)
    svg.gane_sarson_store(1046, 622, 264, 46, "D1", "LoaiPhuongTien", font_size=15)

    svg.ortho_arrow([(230, 112), (470, 112)], label="F1: Tên ĐN & mật khẩu", label_pos=(350, 92), font_size=13)
    svg.ortho_arrow([(470, 154), (230, 154)], label="F4: Cookie & quyền vai trò", label_pos=(350, 174), font_size=13)

    svg.ortho_arrow([(128, 444), (128, 266), (470, 266)], label="F11a: Thông tin nhân sự", label_pos=(325, 248), font_size=13)
    svg.ortho_arrow([(470, 312), (178, 312), (178, 444)], label="F12a: KQ cập nhật NV", label_pos=(330, 330), font_size=13)

    svg.ortho_arrow([(230, 466), (470, 466)], label="F11b: Sức chứa & PCCC", label_pos=(350, 448), font_size=13)
    svg.ortho_arrow([(470, 498), (230, 498)], label="F12b: Trạng thái bãi xe", label_pos=(350, 516), font_size=13)

    svg.ortho_arrow([(128, 532), (128, 594), (470, 594)], label="F11c: Cấu hình cổng, loại xe", label_pos=(320, 576), font_size=13)
    svg.ortho_arrow([(470, 640), (78, 640), (78, 532)], label="F12c: KQ lưu cổng, loại xe", label_pos=(302, 658), font_size=13)

    svg.ortho_arrow([(1046, 134), (776, 134)], label="Đọc MatKhauBam, VaiTro", label_pos=(912, 114), font_size=13)
    svg.ortho_arrow([(776, 285), (960, 285), (960, 156), (1046, 156)], label="EXEC NhanVien_*", label_pos=(872, 267), bidir=True, font_size=13)
    svg.ortho_arrow([(776, 444), (1046, 444)], label="EXEC KhuVucBaiXe_*", label_pos=(912, 424), bidir=True, font_size=13)
    svg.ortho_arrow([(1046, 462), (960, 462), (960, 568), (776, 568)], label="Đọc MaKhuVuc", label_pos=(868, 550), font_size=13)
    svg.ortho_arrow([(776, 594), (994, 594), (994, 559), (1046, 559)], label="EXEC CongKiemSoat_*", label_pos=(886, 612), bidir=True, font_size=13)
    svg.ortho_arrow([(776, 646), (1046, 646)], label="EXEC LoaiPhuongTien_*", label_pos=(912, 666), bidir=True, font_size=13)
    return svg


def build_hinh_3_5b() -> SvgBuilder:
    svg = SvgBuilder(
        1340,
        660,
        "HÌNH 3.5b. DFD MỨC 2 - NHÁNH 2",
    )
    svg.gane_sarson_external(24, 266, 208, 96, ["CÁN BỘ", "AN NINH PCCC"], font_size=15)

    svg.gane_sarson_process(478, 72, 316, 118, "2.1", ["Kiểm tra hợp lệ & tra chéo", "biển số thuộc danh sách đen"], font_size=15)
    svg.gane_sarson_process(478, 256, 316, 118, "2.2", ["Cập nhật hồ sơ phương tiện", "đăng ký nội bộ"], font_size=15)
    svg.gane_sarson_process(478, 448, 316, 118, "2.3", ["Quản lý danh sách đen", "cảnh báo an ninh"], font_size=15)

    svg.gane_sarson_store(1048, 86, 260, 46, "D1", "LoaiPhuongTien", font_size=15)
    svg.gane_sarson_store(1048, 206, 260, 46, "D6", "DanhSachDen", font_size=15)
    svg.gane_sarson_store(1048, 326, 260, 46, "D5", "PhuongTienDangKy", font_size=15)
    svg.gane_sarson_store(1048, 486, 260, 46, "D4", "NhanVien", font_size=15)

    svg.ortho_arrow([(128, 266), (128, 108), (478, 108)], label="F7a: Yêu cầu ĐK / sửa xe nội bộ", label_pos=(322, 88), font_size=13, pill_fill="none")
    svg.ortho_arrow([(478, 158), (184, 158), (184, 266)], label="F9a: Cảnh báo chặn xe DS đen", label_pos=(334, 178), font_size=13, pill_fill="none")
    svg.ortho_arrow([(636, 190), (636, 256)], label="Hồ sơ xe hợp lệ", label_pos=(648, 223), font_size=13, label_anchor="start", pill_fill="none")
    svg.ortho_arrow([(478, 315), (232, 315)], label="F9b: KQ cập nhật\nhồ sơ xe nội bộ", label_pos=(355, 286), font_size=13, pill_fill="none")
    svg.ortho_arrow([(128, 362), (128, 488), (478, 488)], label="F7b: Biển cảnh báo & mức độ", label_pos=(320, 468), font_size=13, pill_fill="none")
    svg.ortho_arrow([(478, 536), (80, 536), (80, 362)], label="F9c: Danh sách đen đã cập nhật", label_pos=(302, 556), font_size=13, pill_fill="none")

    # Right side partitioned into Label Zone (x=794..975) and Dedicated Vertical Bus Zone (x=996, 1016)
    svg.ortho_arrow([(1048, 109), (794, 109)], label="Đọc MaLoaiPT", label_pos=(920, 90), font_size=13, pill_fill="none")
    svg.ortho_arrow([(1048, 222), (996, 222), (996, 154), (794, 154)], label="Quét MucDoCanhBao ≥ 2", label_pos=(892, 174), font_size=13, pill_fill="none")
    svg.ortho_arrow([(794, 349), (1048, 349)], label="EXEC PhuongTienDangKy_*", label_pos=(902, 329), bidir=True, font_size=13, pill_fill="none")
    svg.ortho_arrow([(794, 476), (1016, 476), (1016, 240), (1048, 240)], label="EXEC DanhSachDen_*", label_pos=(896, 456), bidir=True, font_size=13, pill_fill="none")
    svg.ortho_arrow([(1048, 509), (794, 509)], label="Đọc MaNVTao", label_pos=(920, 530), font_size=13, pill_fill="none")
    return svg


def build_hinh_3_5c() -> SvgBuilder:
    svg = SvgBuilder(
        1360,
        850,
        "HÌNH 3.5c. DFD MỨC 2 - NHÁNH 3",
    )
    svg.gane_sarson_external(24, 376, 198, 96, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=15)

    svg.gane_sarson_process(455, 64, 336, 114, "3.1", ["Phát hiện vùng biển YOLOv9-t,", "Greedy NMS & màu sơn HSV"], font_size=15)
    svg.gane_sarson_process(455, 244, 336, 114, "3.2", ["Tiền xử lý ảnh, OCR cct-xs-v2", "& hậu xử lý FSM TT58/TT24"], font_size=15)
    svg.gane_sarson_process(455, 434, 336, 122, "3.3", ["Đối sánh vào/ra 3 lớp,", "Anti-Passback & cập nhật bãi"], font_size=15)
    svg.gane_sarson_process(455, 634, 336, 116, "3.4", ["Sửa biển số thủ công nhanh &", "ghi vết hậu kiểm Audit Log"], font_size=15)

    stores = [
        ("D3", "CongKiemSoat", 66),
        ("D1", "LoaiPhuongTien", 162),
        ("D5", "PhuongTienDangKy", 262),
        ("D6", "DanhSachDen", 362),
        ("D2", "KhuVucBaiXe", 464),
        ("D7", "NhatKyVaoRa", 574),
        ("D8", "LichSuSuaBienSo", 684),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(1070, sy, 262, 46, sid, sname, font_size=15)

    svg.ortho_arrow([(124, 376), (124, 121), (455, 121)], label="F2a: Ảnh/video xe & mã làn cổng", label_pos=(298, 100), font_size=13, pill_fill="none")
    svg.ortho_arrow([(623, 178), (623, 244)], label="Ảnh cắt biển số, loại xe & màu HSV", label_pos=(635, 211), font_size=13, label_anchor="start", pill_fill="none")
    svg.ortho_arrow([(623, 358), (623, 434)], label="OCR gốc, biển FSM & gợi ý mờ", label_pos=(635, 396), font_size=13, label_anchor="start", pill_fill="none")

    svg.ortho_arrow([(455, 494), (300, 494), (300, 424), (222, 424)], label="F5a: KQ đối sánh,\nảnh đối ứng & CB", label_pos=(312, 456), font_size=13, label_anchor="start", pill_fill="none")
    svg.ortho_arrow([(124, 472), (124, 676), (455, 676)], label="F2b: Biển sửa tay & lý do sửa", label_pos=(298, 656), font_size=13, pill_fill="none")
    svg.ortho_arrow([(455, 724), (74, 724), (74, 472)], label="F5b: Xác nhận cập nhật & đối sánh", label_pos=(284, 746), font_size=13, pill_fill="none")

    # Right side partitioned into Label Zone (x=796..964) and Dedicated Vertical Bus Zone (x=976, 1002, 1022, 1042)
    svg.ortho_arrow([(1070, 586), (976, 586), (976, 301), (791, 301)], label="DS xe đang trong bãi", label_pos=(880, 283), font_size=13, pill_fill="none")
    svg.ortho_arrow([(1070, 89), (1042, 89), (1042, 456), (791, 456)], label="Đọc cổng, loại xe,\nxe ĐK & DS đen", label_pos=(878, 434), font_size=13, pill_fill="none")
    svg.ortho_arrow([(1070, 185), (1042, 185)], arrow_end=False)
    svg.ortho_arrow([(1070, 285), (1042, 285)], arrow_end=False)
    svg.ortho_arrow([(1070, 385), (1042, 385)], arrow_end=False)
    svg.junction_dot(1042, 185)
    svg.junction_dot(1042, 285)
    svg.junction_dot(1042, 385)
    svg.ortho_arrow([(791, 504), (1022, 504), (1022, 487), (1070, 487)], label="Trigger cập nhật chỗ & EV", label_pos=(880, 486), font_size=13, pill_fill="none")
    svg.ortho_arrow([(791, 542), (1002, 542), (1002, 599), (1070, 599)], label="sp_GhiNhanVaDoiSanhVaoRa", label_pos=(882, 560), bidir=True, font_size=12.5, pill_fill="none")

    svg.ortho_arrow([(791, 707), (1070, 707)], label="Ghi vết sp_SuaBienSoThuCong", label_pos=(926, 726), font_size=12.5, pill_fill="none")
    svg.ortho_arrow([(791, 662), (1024, 662), (1024, 612), (1070, 612)], label="Đồng bộ BienSoChinhThuc", label_pos=(882, 644), font_size=12.5, pill_fill="none")
    return svg


def build_hinh_3_5d() -> SvgBuilder:
    svg = SvgBuilder(
        1360,
        840,
        "HÌNH 3.5d. DFD MỨC 2 - NHÁNH 4",
    )
    svg.gane_sarson_external(24, 114, 198, 92, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=15)
    svg.gane_sarson_external(24, 512, 198, 92, ["CÁN BỘ", "AN NINH PCCC"], font_size=15)

    svg.gane_sarson_process(470, 72, 326, 114, "4.1", ["Tra cứu nhật ký đa năng,", "tìm mờ Levenshtein & CSV"], font_size=15)
    svg.gane_sarson_process(470, 246, 326, 114, "4.2", ["Thống kê quá tải 24 giờ", "& cảnh báo PCCC xe điện"], font_size=15)
    svg.gane_sarson_process(470, 424, 326, 114, "4.3", ["Phát hiện xe đỗ quá hạn", "& truy xuất vết sửa tay"], font_size=15)
    svg.gane_sarson_process(470, 604, 326, 114, "4.4", ["Kiểm thử 15 ảnh mẫu &", "thống kê sai số OCR"], font_size=15)

    stores = [
        ("D7", "NhatKyVaoRa", 100),
        ("D2", "KhuVucBaiXe", 258),
        ("D3", "CongKiemSoat", 360),
        ("D1", "LoaiPhuongTien", 454),
        ("D5", "PhuongTienDangKy", 548),
        ("D4", "NhanVien", 640),
        ("D8", "LichSuSuaBienSo", 732),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(1070, sy, 262, 46, sid, sname, font_size=15)

    # Guard F3 & F6
    svg.ortho_arrow([(222, 134), (470, 134)], label="F3: Từ khóa & bộ lọc", label_pos=(346, 114), font_size=13, pill_fill="none")
    svg.ortho_arrow([(470, 174), (222, 174)], label="F6: Bảng nhật ký & chi tiết", label_pos=(346, 194), font_size=13, pill_fill="none")

    # An ninh PCCC F8 & F10 (flat bottom entry into 4.1 at x=520 away from corner radius)
    svg.ortho_arrow([(112, 512), (112, 286), (470, 286)], label="F8a: Ngày & ngưỡng/giờ", label_pos=(318, 268), font_size=13, pill_fill="none")
    svg.ortho_arrow([(470, 330), (156, 330), (156, 512)], label="F10a: Biểu đồ 24h & PCCC", label_pos=(322, 348), font_size=13, pill_fill="none")
    svg.ortho_arrow([(196, 512), (196, 218), (520, 218), (520, 186)], label="Xuất tệp CSV", label_pos=(346, 236), bidir=True, font_size=13, pill_fill="none")

    svg.ortho_arrow([(222, 534), (470, 534)], label="F8b: Giờ quá hạn / lọc sửa", label_pos=(346, 514), font_size=13, pill_fill="none")
    svg.ortho_arrow([(470, 570), (222, 570)], label="F10b: DS quá hạn & Audit", label_pos=(346, 590), font_size=13, pill_fill="none")

    svg.ortho_arrow([(132, 604), (132, 650), (470, 650)], label="F8c: Bật/tắt Tiền xử lý, FSM", label_pos=(318, 632), font_size=13, pill_fill="none")
    svg.ortho_arrow([(470, 694), (78, 694), (78, 604)], label="F10c: KQ 15 ảnh mẫu & CER", label_pos=(310, 714), font_size=13, pill_fill="none")

    # Right side partitioned into Label Zone (x=800..962) and Dedicated Vertical Bus Zone (x=976, 1000, 1022, 1044)
    svg.ortho_arrow([(1070, 118), (796, 118)], label="sp_TraCuuNhatKyDaNang", label_pos=(932, 99), font_size=13, pill_fill="none")
    svg.ortho_arrow([(1070, 136), (976, 136), (976, 662), (796, 662)], arrow_end=True)
    svg.ortho_arrow([(976, 296), (796, 296)], arrow_end=True)
    svg.ortho_arrow([(976, 456), (796, 456)], arrow_end=True)
    svg.junction_dot(976, 296)
    svg.junction_dot(976, 456)
    svg.ortho_arrow([(1070, 281), (1000, 281), (1000, 334), (796, 334)], label="Đọc sức chứa & xe điện", label_pos=(886, 353), font_size=13, pill_fill="none")
    svg.ortho_arrow([(1070, 383), (1044, 383), (1044, 156), (796, 156)], arrow_end=True)
    svg.ortho_arrow([(1070, 477), (1044, 477), (1044, 383)], arrow_end=False)
    svg.ortho_arrow([(1070, 663), (1044, 663), (1044, 477)], arrow_end=False)
    svg.junction_dot(1044, 383)
    svg.junction_dot(1044, 477)
    svg.ortho_arrow([(1070, 571), (1022, 571), (1022, 488), (796, 488)], label="Chủ xe & SĐT", label_pos=(886, 475), font_size=12.5, pill_fill="none")
    svg.ortho_arrow([(1070, 755), (1000, 755), (1000, 520), (796, 520)], label="LichSuSuaBienSo_DS", label_pos=(886, 538), font_size=13, pill_fill="none")
    return svg


def build_hinh_3_6_cdm_merise() -> SvgBuilder:
    svg = SvgBuilder(
        1360,
        1060,
        "HÌNH 3.6. SƠ ĐỒ THỰC THỂ KẾT HỢP (ERD MỨC QUAN NIỆM)",
    )

    h_kv = svg.merise_entity(
        24,
        42,
        262,
        "KHU_VUC_BAI_XE",
        "MaKhuVuc",
        ["TenKhuVuc", "SucChuaQuyDoi", "GioiHanXeDienPCCC", "SoChoDangChiem", "SoXeDienDangDo", "TrangThaiKhuVuc"],
        font_size=13.5,
    )
    h_cong = svg.merise_entity(
        544,
        42,
        262,
        "CONG_KIEM_SOAT",
        "MaCong",
        ["TenCong", "HuongLan", "DiaChiLuonCamera", "TrangThaiHoatDong"],
        font_size=13.5,
    )
    h_lpt = svg.merise_entity(
        1068,
        42,
        264,
        "LOAI_PHUONG_TIEN",
        "MaLoaiPT",
        ["TenLoaiPT", "SoDongBienMacDinh", "HeSoChiemCho", "MoTa"],
        font_size=13.5,
    )

    h_nv = svg.merise_entity(
        24,
        422,
        262,
        "NHAN_VIEN",
        "MaNV",
        ["HoTen", "DienThoai", "Email", "TenDangNhap", "MatKhauBam", "VaiTro", "TrangThaiLamViec"],
        font_size=13.5,
    )
    h_nk = svg.merise_entity(
        526,
        368,
        304,
        "NHAT_KY_VAO_RA",
        "MaNhatKy",
        [
            "HuongVaoRa, ThoiGianQuaCong",
            "BienSoOCRGoc, BienSoHauXuLy",
            "BienSoChinhThuc, DoTinCayOCR",
            "DieuKienAnh, DoTreXuLyMs",
            "LoaiNhienLieu, MauXeNhanDien",
            "DuongDanAnhToanCanh, AnhBienSo",
            "TrangThaiLuot, CoCanhBao, DaSuaTay",
        ],
        font_size=13,
    )
    h_pt = svg.merise_entity(
        1068,
        396,
        264,
        "PHUONG_TIEN_DANG_KY",
        "MaPT",
        [
            "BienSoDangKy, DinhDangBien",
            "HoTenNguoiDangKy",
            "MaSoDinhDanh, DienThoai",
            "MauSacDangKy, NhanHieuXe",
            "LoaiNhienLieu, NgayHieuLuc",
            "NgayHetHan, TrangThaiDangKy",
        ],
        font_size=13,
    )

    h_dsd = svg.merise_entity(
        24,
        826,
        262,
        "DANH_SACH_DEN",
        "MaDSDen",
        ["BienSoCanhBao", "MucDoCanhBao", "LyDoDuaVao", "NgayCapNhat", "DangKichHoat"],
        font_size=13.5,
    )
    h_ls = svg.merise_entity(
        544,
        826,
        266,
        "LICH_SU_SUA_BIEN_SO",
        "MaLichSuSua",
        ["BienSoTruocSua", "BienSoSauSua", "LyDoSua", "ThoiGianSua", "ThoiGianThaoTacGiay"],
        font_size=13.5,
    )

    # 10 Associations + cardinalities
    svg.merise_assoc(416, 114, 68, 25, "Thuộc\nkhu vực")
    svg.ortho_arrow([(286, 114), (348, 114)], label="(0,n)", label_pos=(316, 92), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(484, 114), (544, 114)], label="(1,1)", label_pos=(514, 92), arrow_end=False, font_size=12.5)

    svg.merise_assoc(675, 272, 74, 25, "Ghi nhận\ntại cổng")
    svg.ortho_arrow([(675, 42 + h_cong), (675, 247)], label="(0,n)", label_pos=(708, 222), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(675, 297), (675, 368)], label="(1,1)", label_pos=(708, 336), arrow_end=False, font_size=12.5)

    svg.merise_assoc(1200, 286, 72, 25, "Phân loại\nđăng ký")
    svg.ortho_arrow([(1200, 42 + h_lpt), (1200, 261)], label="(0,n)", label_pos=(1234, 232), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(1200, 311), (1200, 396)], label="(1,1)", label_pos=(1234, 356), arrow_end=False, font_size=12.5)

    svg.merise_assoc(946, 250, 74, 25, "Nhận diện\nloại xe")
    svg.ortho_arrow([(1068, 134), (946, 134), (946, 225)], label="(0,n)", label_pos=(1014, 114), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(946, 275), (946, 412), (830, 412)], label="(1,1)", label_pos=(878, 392), arrow_end=False, font_size=12.5)

    svg.merise_assoc(949, 514, 68, 25, "Đối chiếu\nxe nội bộ")
    svg.ortho_arrow([(830, 514), (881, 514)], label="(0,1)", label_pos=(856, 492), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(1017, 514), (1068, 514)], label="(0,n)", label_pos=(1042, 492), arrow_end=False, font_size=12.5)

    svg.merise_assoc(966, 702, 74, 25, "Đối sánh\nvào - ra")
    svg.ortho_arrow([(830, 566), (966, 566), (966, 677)], label="Lượt vào (0,1)", label_pos=(908, 588), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(892, 702), (776, 702), (776, 368 + h_nk)], label="Lượt ra (0,1)", label_pos=(832, 724), arrow_end=False, font_size=12.5)

    svg.merise_assoc(406, 514, 68, 25, "Trực ca\nkiểm soát")
    svg.ortho_arrow([(286, 514), (338, 514)], label="(0,n)", label_pos=(312, 492), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(474, 514), (526, 514)], label="(1,1)", label_pos=(500, 492), arrow_end=False, font_size=12.5)

    svg.merise_assoc(155, 736, 70, 25, "Lập\ncảnh báo")
    svg.ortho_arrow([(155, 422 + h_nv), (155, 711)], label="(0,n)", label_pos=(188, 682), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(155, 761), (155, 826)], label="(1,1)", label_pos=(188, 796), arrow_end=False, font_size=12.5)

    svg.merise_assoc(660, 738, 74, 25, "Ghi vết\nchỉnh sửa")
    svg.ortho_arrow([(660, 368 + h_nk), (660, 713)], label="(0,n)", label_pos=(622, 680), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(660, 763), (660, 826)], label="(1,1)", label_pos=(622, 796), arrow_end=False, font_size=12.5)

    svg.merise_assoc(416, 902, 70, 25, "Thực hiện\nsửa tay")
    svg.ortho_arrow([(256, 422 + h_nv), (256, 680), (316, 680), (316, 902), (346, 902)], label="(0,n)", label_pos=(288, 660), arrow_end=False, font_size=12.5)
    svg.ortho_arrow([(486, 902), (544, 902)], label="(1,1)", label_pos=(515, 880), arrow_end=False, font_size=12.5)

    _ = (h_kv, h_dsd, h_ls, h_pt)
    return svg


def build_hinh_3_7_erd_vatly() -> SvgBuilder:
    svg = SvgBuilder(
        1340,
        1180,
        "HÌNH 3.7. LƯỢC ĐỒ QUAN HỆ VẬT LÝ (DB_NhanDienBienSo)",
    )

    _, y_kv = svg.ssms_table(
        36,
        32,
        344,
        "KhuVucBaiXe",
        [
            ("PK", "MaKhuVuc", "varchar(10)"),
            ("", "TenKhuVuc", "nvarchar(100)"),
            ("", "SucChuaQuyDoi", "smallint"),
            ("", "GioiHanXeDienPCCC", "smallint"),
            ("", "SoChoDangChiem", "smallint"),
            ("", "SoXeDienDangDo", "smallint"),
            ("", "TrangThaiKhuVuc", "tinyint"),
        ],
    )

    _, y_nv = svg.ssms_table(
        36,
        364,
        344,
        "NhanVien",
        [
            ("PK", "MaNV", "varchar(10)"),
            ("", "HoTen", "nvarchar(80)"),
            ("", "DienThoai", "varchar(15)"),
            ("", "Email", "varchar(100)"),
            ("", "TenDangNhap", "varchar(40)"),
            ("", "MatKhauBam", "varchar(128)"),
            ("", "VaiTro", "tinyint"),
            ("", "TrangThaiLamViec", "bit"),
        ],
    )

    _, y_dsd = svg.ssms_table(
        36,
        742,
        344,
        "DanhSachDen",
        [
            ("PK", "MaDSDen", "int"),
            ("", "BienSoCanhBao", "varchar(15)"),
            ("", "MucDoCanhBao", "tinyint"),
            ("", "LyDoDuaVao", "nvarchar(255)"),
            ("", "NgayCapNhat", "datetime2(0)"),
            ("", "DangKichHoat", "bit"),
            ("FK", "MaNVTao", "varchar(10)"),
        ],
    )

    _, y_cong = svg.ssms_table(
        482,
        32,
        372,
        "CongKiemSoat",
        [
            ("PK", "MaCong", "varchar(10)"),
            ("", "TenCong", "nvarchar(100)"),
            ("", "HuongLan", "tinyint"),
            ("", "DiaChiLuonCamera", "varchar(255)"),
            ("", "TrangThaiHoatDong", "tinyint"),
            ("FK", "MaKhuVuc", "varchar(10)"),
        ],
    )

    _, y_nk = svg.ssms_table(
        482,
        294,
        372,
        "NhatKyVaoRa",
        [
            ("PK", "MaNhatKy", "bigint"),
            ("", "HuongVaoRa", "tinyint"),
            ("", "ThoiGianQuaCong", "datetime2(0)"),
            ("", "BienSoOCRGoc", "varchar(15)"),
            ("", "BienSoHauXuLy", "varchar(15)"),
            ("", "BienSoChinhThuc", "varchar(15)"),
            ("", "DoTinCayOCR", "decimal(5,2)"),
            ("", "DieuKienAnh", "tinyint"),
            ("", "DoTreXuLyMs", "smallint"),
            ("", "LoaiNhienLieu", "tinyint"),
            ("", "MauXeNhanDien", "nvarchar(30)"),
            ("", "DuongDanAnhToanCanh", "varchar(255)"),
            ("", "DuongDanAnhBienSo", "varchar(255)"),
            ("", "TrangThaiLuot", "tinyint"),
            ("", "CoCanhBao", "tinyint"),
            ("", "DaSuaTay", "bit"),
            ("FK", "MaLuotVaoLienKet", "bigint"),
            ("FK", "MaCong", "varchar(10)"),
            ("FK", "MaLoaiPT", "varchar(10)"),
            ("FK", "MaNVTruc", "varchar(10)"),
            ("FK", "MaPTDangKy", "int"),
        ],
    )

    _, y_ls = svg.ssms_table(
        482,
        884,
        372,
        "LichSuSuaBienSo",
        [
            ("PK", "MaLichSuSua", "bigint"),
            ("FK", "MaNhatKy", "bigint"),
            ("", "BienSoTruocSua", "varchar(15)"),
            ("", "BienSoSauSua", "varchar(15)"),
            ("", "LyDoSua", "nvarchar(200)"),
            ("", "ThoiGianSua", "datetime2(0)"),
            ("", "ThoiGianThaoTacGiay", "tinyint"),
            ("FK", "MaNVSua", "varchar(10)"),
        ],
    )

    _, y_lpt = svg.ssms_table(
        958,
        32,
        346,
        "LoaiPhuongTien",
        [
            ("PK", "MaLoaiPT", "varchar(10)"),
            ("", "TenLoaiPT", "nvarchar(60)"),
            ("", "SoDongBienMacDinh", "tinyint"),
            ("", "HeSoChiemCho", "tinyint"),
            ("", "MoTa", "nvarchar(200)"),
        ],
    )

    _, y_pt = svg.ssms_table(
        958,
        408,
        346,
        "PhuongTienDangKy",
        [
            ("PK", "MaPT", "int"),
            ("", "BienSoDangKy", "varchar(15)"),
            ("", "DinhDangBien", "tinyint"),
            ("", "HoTenNguoiDangKy", "nvarchar(80)"),
            ("", "MaSoDinhDanh", "varchar(20)"),
            ("", "DienThoaiLienHe", "varchar(15)"),
            ("", "MauSacDangKy", "nvarchar(30)"),
            ("", "NhanHieuXe", "nvarchar(50)"),
            ("", "LoaiNhienLieu", "tinyint"),
            ("", "NgayHieuLuc", "date"),
            ("", "NgayHetHan", "date"),
            ("", "TrangThaiDangKy", "tinyint"),
            ("FK", "MaLoaiPT", "varchar(10)"),
        ],
    )

    # 10 Orthogonal Key - Infinity Foreign-Key Connectors (dedicated spaced lanes x=412, 428, 444, 458; shared NhanVien PK port)
    svg.fk_crows_foot([(380, y_kv["MaKhuVuc"]), (428, y_kv["MaKhuVuc"]), (428, y_cong["MaKhuVuc"]), (482, y_cong["MaKhuVuc"])], "R", "L")
    svg.fk_crows_foot([(482, y_cong["MaCong"]), (458, y_cong["MaCong"]), (458, y_nk["MaCong"]), (482, y_nk["MaCong"])], "L", "L")
    svg.fk_crows_foot([(380, y_nv["MaNV"]), (428, y_nv["MaNV"]), (428, y_nk["MaNVTruc"]), (482, y_nk["MaNVTruc"])], "R", "L")
    svg.fk_crows_foot([(36, y_nv["MaNV"]), (16, y_nv["MaNV"]), (16, y_dsd["MaNVTao"]), (36, y_dsd["MaNVTao"])], "L", "L")
    svg.fk_crows_foot([(412, y_nv["MaNV"]), (412, y_ls["MaNVSua"]), (482, y_ls["MaNVSua"])], "R", "L", draw_pk=False)
    svg.fk_crows_foot([(482, y_nk["MaNhatKy"]), (444, y_nk["MaNhatKy"]), (444, y_ls["MaNhatKy"]), (482, y_ls["MaNhatKy"])], "L", "L")
    svg.fk_crows_foot([(854, y_nk["MaNhatKy"]), (880, y_nk["MaNhatKy"]), (880, y_nk["MaLuotVaoLienKet"]), (854, y_nk["MaLuotVaoLienKet"])], "R", "R")
    svg.fk_crows_foot([(958, y_lpt["MaLoaiPT"]), (906, y_lpt["MaLoaiPT"]), (906, y_nk["MaLoaiPT"]), (854, y_nk["MaLoaiPT"])], "L", "R")
    svg.fk_crows_foot([(1304, y_lpt["MaLoaiPT"]), (1324, y_lpt["MaLoaiPT"]), (1324, y_pt["MaLoaiPT"]), (1304, y_pt["MaLoaiPT"])], "R", "R")
    svg.fk_crows_foot([(958, y_pt["MaPT"]), (928, y_pt["MaPT"]), (928, y_nk["MaPTDangKy"]), (854, y_nk["MaPTDangKy"])], "L", "R")

    return svg


# ==============================================================================
# RENDERING, DOM COLLISION CHECK & PILLOW 300-DPI TIGHT AUTO-CROP (64px MARGIN)
# ==============================================================================


DOM_OVERLAP_CHECK_JS = """
(() => {
  const boxes = Array.from(document.querySelectorAll('.node-box')).map((el, idx) => {
    const r = el.getBoundingClientRect();
    return { idx, x1: r.left, y1: r.top, x2: r.right, y2: r.bottom, w: r.width, h: r.height };
  }).filter(b => b.w > 2 && b.h > 2);

  const overlaps = [];
  for (let i = 0; i < boxes.length; i++) {
    for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      const ix = Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1));
      const iy = Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
      if (ix > 1.5 && iy > 1.5) {
        overlaps.push(`node[${i}] vs node[${j}] (${ix.toFixed(1)}x${iy.toFixed(1)})`);
      }
    }
  }

  const pills = Array.from(document.querySelectorAll('.edge-label-pill')).map((el, idx) => {
    const r = el.getBoundingClientRect();
    return { idx, x1: r.left, y1: r.top, x2: r.right, y2: r.bottom };
  });
  for (let i = 0; i < pills.length; i++) {
    for (let j = i + 1; j < pills.length; j++) {
      const a = pills[i], b = pills[j];
      const ix = Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1));
      const iy = Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
      if (ix > 1.5 && iy > 1.5) {
        overlaps.push(`pill[${i}] vs pill[${j}] (${ix.toFixed(1)}x${iy.toFixed(1)})`);
      }
    }
    for (let k = 0; k < boxes.length; k++) {
      const a = pills[i], b = boxes[k];
      const ix = Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1));
      const iy = Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
      if (ix > 2.5 && iy > 2.5) {
        overlaps.push(`pill[${i}] vs node[${k}] (${ix.toFixed(1)}x${iy.toFixed(1)})`);
      }
    }
  }
  return overlaps;
})()
"""


TARGET_PNG_SIZES: Dict[str, Tuple[int, int]] = {
    "Hinh_2_1_KienTrucHeThong.png": (2572, 1684),
    "Hinh_3_2_UseCase.png": (2532, 1820),
    "Hinh_3_5b_DFD_Muc2_Nhanh2.png": (2700, 1120),
    "Hinh_3_5c_DFD_Muc2_Nhanh3.png": (2748, 1508),
    "Hinh_3_5d_DFD_Muc2_Nhanh4.png": (2748, 1550),
    "Hinh_3_7_ERD_VatLy.png": (2748, 2260),
}


def tight_autocrop_bw(
    raw_png_bytes: bytes,
    out_path: Path,
    pad: int = 64,
    target_size: Optional[Tuple[int, int]] = None,
) -> Tuple[int, int, int]:
    from io import BytesIO

    img = Image.open(BytesIO(raw_png_bytes)).convert("L")
    bg = Image.new("L", img.size, 255)
    diff = ImageChops.difference(img, bg)
    bbox = diff.getbbox()
    cropped = img.crop(bbox) if bbox else img

    cw, ch = cropped.size
    if target_size is not None:
        tw, th = target_size
        if cw <= tw - 64 and ch <= th - 64:
            canvas = Image.new("RGB", (tw, th), (255, 255, 255))
            canvas.paste(cropped.convert("RGB"), ((tw - cw) // 2, (th - ch) // 2))
        else:
            canvas = Image.new("RGB", (cw + 2 * pad, ch + 2 * pad), (255, 255, 255))
            canvas.paste(cropped.convert("RGB"), (pad, pad))
    else:
        canvas = Image.new("RGB", (cw + 2 * pad, ch + 2 * pad), (255, 255, 255))
        canvas.paste(cropped.convert("RGB"), (pad, pad))
    canvas.save(str(out_path), format="PNG", dpi=(300, 300), compress_level=3)
    return canvas.size[0], canvas.size[1], out_path.stat().st_size


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    edge_exe = find_edge()
    specs: List[Tuple[str, SvgBuilder]] = [
        ("Hinh_2_1_KienTrucHeThong.png", build_hinh_2_1()),
        ("Hinh_3_1_BFD.png", build_hinh_3_1_bfd()),
        ("Hinh_3_2_UseCase.png", build_hinh_3_2_usecase()),
        ("Hinh_3_3_DFD_Muc0.png", build_hinh_3_3_dfd0()),
        ("Hinh_3_4_DFD_Muc1.png", build_hinh_3_4_dfd1()),
        ("Hinh_3_5a_DFD_Muc2_Nhanh1.png", build_hinh_3_5a()),
        ("Hinh_3_5b_DFD_Muc2_Nhanh2.png", build_hinh_3_5b()),
        ("Hinh_3_5c_DFD_Muc2_Nhanh3.png", build_hinh_3_5c()),
        ("Hinh_3_5d_DFD_Muc2_Nhanh4.png", build_hinh_3_5d()),
        ("Hinh_3_6_CDM_Merise.png", build_hinh_3_6_cdm_merise()),
        ("Hinh_3_7_ERD_VatLy.png", build_hinh_3_7_erd_vatly()),
    ]

    tmp_profile = Path(tempfile.mkdtemp(prefix="alpr_diag_edge_"))
    tmp_html_dir = Path(tempfile.mkdtemp(prefix="alpr_diag_svg_"))
    port = 9228
    proc: Optional[subprocess.Popen] = None
    cdp: Optional[MiniCdpClient] = None

    try:
        proc = subprocess.Popen(
            [
                str(edge_exe),
                "--headless=new",
                f"--remote-debugging-port={port}",
                "--remote-allow-origins=*",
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
        for _ in range(50):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                    page_targets = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                    if page_targets:
                        ws_url = page_targets[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.15)
        if not ws_url:
            raise RuntimeError("Failed to connect to headless Edge remote debugging port 9228.")

        cdp = MiniCdpClient(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")

        for fname, builder in specs:
            html_file = tmp_html_dir / (Path(fname).stem + ".html")
            html_file.write_text(builder.to_html(), encoding="utf-8")

            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {
                    "width": builder.width + 60,
                    "height": builder.height + 60,
                    "deviceScaleFactor": 2,
                    "mobile": False,
                },
            )
            cdp.call("Page.navigate", {"url": html_file.as_uri()})
            for _ in range(40):
                st = cdp.call(
                    "Runtime.evaluate",
                    {"expression": "document.readyState === 'complete' && !!document.getElementById('rootSvg')", "returnByValue": True},
                )
                if st.get("result", {}).get("value") is True:
                    break
                time.sleep(0.05)
            time.sleep(0.08)

            ov = cdp.call("Runtime.evaluate", {"expression": DOM_OVERLAP_CHECK_JS, "returnByValue": True})
            collisions = ov.get("result", {}).get("value") or []
            if collisions:
                raise RuntimeError(f"DOM collision detected in {fname}: {collisions}")

            shot = cdp.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            png_bytes = base64.b64decode(shot["data"])
            out_path = OUT_DIR / fname
            w, h, sz = tight_autocrop_bw(png_bytes, out_path, pad=64, target_size=TARGET_PNG_SIZES.get(fname))
            if not (1600 <= w <= 3400) or sz <= 25 * 1024:
                raise RuntimeError(f"Dimension/size check failed for {fname}: {w}x{h}, {sz} bytes")
            print(f"[DIAGRAM_OK] {fname:<34} | {w}x{h} px | {sz / 1024:6.1f} KB | collisions=0")

    finally:
        if cdp is not None:
            cdp.close()
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        time.sleep(0.3)
        shutil.rmtree(tmp_profile, ignore_errors=True)
        shutil.rmtree(tmp_html_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
