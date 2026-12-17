"""
Deterministic 300-DPI Monochrome (B&W) System & Database Diagram Generator for ALPR-NTU.
Renders 11 publication-grade SVG/HTML diagrams (#000000 on #FFFFFF, zero overlaps, orthogonal routing)
via headless Microsoft Edge CDP at deviceScaleFactor=2 + Pillow tight auto-crop (24px white padding).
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
            if opcode == 0x9:  # Ping -> Pong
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
# SVG PRIMITIVES (PURE MONOCHROME #000000 ON #FFFFFF)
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
        rx: float = 2,
        stroke_w: float = 1.25,
        dashed: bool = False,
        font_size: int = 13,
        bold_first: bool = False,
        align_left: bool = False,
        register: bool = True,
        double_border: bool = False,
    ) -> None:
        if register:
            self._register_box(header or (lines[0] if lines else "box"), x, y, w, h)
        node_cls = ' class="node-box"' if register else ' class="container-box"'
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        self.elements.append(
            f'<rect{node_cls} x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="{stroke_w}"{dash_attr}/>'
        )
        if double_border:
            self.elements.append(
                f'<rect x="{x + 3}" y="{y + 3}" width="{w - 6}" height="{h - 6}" rx="{max(0, rx - 1)}" '
                f'fill="none" stroke="#111111" stroke-width="0.8"/>'
            )

        body_y = y
        body_h = h
        if header is not None:
            hh = 26
            if not dashed and not double_border:
                self.elements.append(
                    f'<rect x="{x + 0.6}" y="{y + 0.6}" width="{w - 1.2}" height="{hh - 0.6}" rx="{max(0, rx - 0.5)}" '
                    f'fill="#F4F5F7" stroke="none"/>'
                )
            self.elements.append(
                f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.0"/>'
            )
            self.elements.append(
                f'<text x="{x + w / 2}" y="{y + 17.5}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(header)}</text>'
            )
            body_y = y + hh
            body_h = h - hh

        if lines:
            lh = font_size + 5
            total_th = len(lines) * lh
            start_y = body_y + (body_h - total_th) / 2 + font_size - 1
            for i, ln in enumerate(lines):
                fw = "600" if (bold_first and i == 0) else "400"
                if align_left:
                    tx = x + 11
                    anchor = "start"
                else:
                    tx = x + w / 2
                    anchor = "middle"
                self.elements.append(
                    f'<text x="{tx}" y="{start_y + i * lh}" text-anchor="{anchor}" '
                    f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                    f'font-weight="{fw}" fill="#000000">{escape(ln)}</text>'
                )

    def gane_sarson_process(
        self, x: float, y: float, w: float, h: float, proc_id: str, lines: Sequence[str], font_size: int = 13
    ) -> None:
        self._register_box(f"P{proc_id}", x, y, w, h)
        hh = 24
        r = 9
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>'
        )
        self.elements.append(
            f'<path d="M {x + 0.7},{y + hh} L {x + 0.7},{y + r} A {r - 0.7},{r - 0.7} 0 0 1 {x + r},{y + 0.7} '
            f'L {x + w - r},{y + 0.7} A {r - 0.7},{r - 0.7} 0 0 1 {x + w - 0.7},{y + r} L {x + w - 0.7},{y + hh} Z" '
            f'fill="#F4F5F7" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.0"/>'
        )
        self.elements.append(
            f'<text x="{x + w / 2}" y="{y + 16.5}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="12.5" font-weight="600" fill="#000000">{escape(proc_id)}</text>'
        )
        lh = font_size + 5
        body_h = h - hh
        start_y = y + hh + (body_h - len(lines) * lh) / 2 + font_size - 1
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{x + w / 2}" y="{start_y + i * lh}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="500" fill="#000000">{escape(ln)}</text>'
            )

    def gane_sarson_external(self, x: float, y: float, w: float, h: float, lines: Sequence[str], font_size: int = 13) -> None:
        self._register_box(f"EXT:{lines[0]}", x, y, w, h)
        self.elements.append(
            f'<rect x="{x + 3}" y="{y + 3}" width="{w}" height="{h}" fill="#F2F3F5" stroke="#333333" stroke-width="0.9"/>'
        )
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>'
        )
        lh = font_size + 5
        start_y = y + (h - len(lines) * lh) / 2 + font_size - 1
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{x + w / 2}" y="{start_y + i * lh}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(ln)}</text>'
            )

    def gane_sarson_store(self, x: float, y: float, w: float, h: float, store_id: str, name: str, font_size: int = 12) -> None:
        self._register_box(f"DS:{store_id}", x, y, w, h)
        id_w = 36
        self.elements.append(f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="none"/>')
        self.elements.append(f'<rect x="{x + 0.6}" y="{y + 0.6}" width="{id_w - 0.6}" height="{h - 1.2}" fill="#F4F5F7" stroke="none"/>')
        self.elements.append(
            f'<polyline points="{x + w},{y} {x},{y} {x},{y + h} {x + w},{y + h}" '
            f'fill="none" stroke="#111111" stroke-width="1.25"/>'
        )
        self.elements.append(
            f'<line x1="{x + id_w}" y1="{y}" x2="{x + id_w}" y2="{y + h}" stroke="#111111" stroke-width="1.0"/>'
        )
        self.elements.append(
            f'<text x="{x + id_w / 2}" y="{y + h / 2 + 4}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" font-weight="600" fill="#000000">{escape(store_id)}</text>'
        )
        self.elements.append(
            f'<text x="{x + id_w + 8}" y="{y + h / 2 + 4}" text-anchor="start" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" font-weight="500" fill="#000000">{escape(name)}</text>'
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
        font_size: int = 11,
        stroke_w: float = 1.2,
        pill_border: bool = False,
    ) -> None:
        pts_str = " ".join(f"{px},{py}" for px, py in pts)
        dash_attr = ' stroke-dasharray="5,3.5"' if dashed else ""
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
            self.label_pill(lx, ly, label, font_size=font_size, border=pill_border)

    def label_pill(self, cx: float, cy: float, text: str, font_size: int = 11, border: bool = False) -> None:
        lines = text.split("\n")
        max_chars = max(len(s) for s in lines)
        pad_x = 8 if border else 5
        pw = max(20, max_chars * (font_size * 0.54) + pad_x)
        lh = font_size + 3
        ph = len(lines) * lh + (4 if border else 2)
        px = cx - pw / 2
        py = cy - ph / 2
        stroke_attr = ' stroke="#444444" stroke-width="0.7"' if border else ' stroke="none"'
        self.pill_elements.append(
            f'<rect class="edge-label-pill" x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="2" '
            f'fill="#FFFFFF"{stroke_attr}/>'
        )
        sy = py + font_size + (0.5 if border else 0)
        for i, ln in enumerate(lines):
            self.pill_elements.append(
                f'<text x="{cx:.1f}" y="{sy + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'fill="#000000">{escape(ln)}</text>'
            )

    def uml_actor(self, cx: float, top_y: float, name_lines: Sequence[str], font_size: int = 12.5) -> None:
        self._register_box(f"ACTOR:{name_lines[0]}", cx - 45, top_y, 90, 96)
        r = 11
        hy = top_y + r
        self.elements.append(f'<circle cx="{cx}" cy="{hy}" r="{r}" fill="#FFFFFF" stroke="#111111" stroke-width="1.35"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r}" x2="{cx}" y2="{hy + r + 28}" stroke="#111111" stroke-width="1.35"/>')
        self.elements.append(f'<line x1="{cx - 19}" y1="{hy + r + 10}" x2="{cx + 19}" y2="{hy + r + 10}" stroke="#111111" stroke-width="1.35"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r + 28}" x2="{cx - 15}" y2="{hy + r + 49}" stroke="#111111" stroke-width="1.35"/>')
        self.elements.append(f'<line x1="{cx}" y1="{hy + r + 28}" x2="{cx + 15}" y2="{hy + r + 49}" stroke="#111111" stroke-width="1.35"/>')
        ty = hy + r + 66
        for i, ln in enumerate(name_lines):
            self.elements.append(
                f'<text x="{cx}" y="{ty + i * 16}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="600" fill="#000000">{escape(ln)}</text>'
            )

    def uml_usecase(self, cx: float, cy: float, rx: float, ry: float, lines: Sequence[str], font_size: int = 12.5) -> None:
        self._register_box(f"UC:{lines[0]}", cx - rx, cy - ry, 2 * rx, 2 * ry)
        self.elements.append(
            f'<ellipse class="node-box" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.25"/>'
        )
        lh = font_size + 4
        sy = cy - (len(lines) * lh) / 2 + font_size - 2
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{cx}" y="{sy + i * lh}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="{font_size}" '
                f'font-weight="500" fill="#000000">{escape(ln)}</text>'
            )

    def merise_entity(
        self, x: float, y: float, w: float, title: str, pk: str, attrs: Sequence[str], font_size: int = 11
    ) -> float:
        lh = font_size + 5
        hh = 25
        r = 5
        h = hh + (1 + len(attrs)) * lh + 11
        self._register_box(f"ENT:{title}", x, y, w, h)
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="#FFFFFF" stroke="#111111" stroke-width="1.2"/>'
        )
        self.elements.append(
            f'<path d="M {x + 0.6},{y + hh} L {x + 0.6},{y + r} A {r - 0.6},{r - 0.6} 0 0 1 {x + r},{y + 0.6} '
            f'L {x + w - r},{y + 0.6} A {r - 0.6},{r - 0.6} 0 0 1 {x + w - 0.6},{y + r} L {x + w - 0.6},{y + hh} Z" '
            f'fill="#F2F3F5" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#111111" stroke-width="1.0"/>'
        )
        self.elements.append(
            f'<text x="{x + w / 2}" y="{y + 17}" text-anchor="middle" '
            f'font-family="\'Segoe UI\', Tahoma, Arial, sans-serif" font-size="12" font-weight="600" fill="#000000">{escape(title)}</text>'
        )
        sy = y + hh + font_size + 4
        self.elements.append(
            f'<text x="{x + 10}" y="{sy}" text-anchor="start" text-decoration="underline" '
            f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" font-weight="600" fill="#000000">{escape(pk)}</text>'
        )
        for i, attr in enumerate(attrs, 1):
            self.elements.append(
                f'<text x="{x + 10}" y="{sy + i * lh}" text-anchor="start" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" fill="#111111">{escape(attr)}</text>'
            )
        return h

    def merise_assoc(self, cx: float, cy: float, rx: float, ry: float, name: str, font_size: int = 10.5) -> None:
        self._register_box(f"ASSOC:{name}", cx - rx, cy - ry, 2 * rx, 2 * ry)
        self.elements.append(
            f'<rect class="node-box" x="{cx - rx}" y="{cy - ry}" width="{2 * rx}" height="{2 * ry}" rx="{ry}" '
            f'fill="#FAFAFA" stroke="#111111" stroke-width="1.15"/>'
        )
        div_y = cy + ry - 6
        dx_chord = max(6.0, (max(0.0, 1.0 - ((ry - 6) / ry) ** 2) ** 0.5) * rx)
        self.elements.append(
            f'<line x1="{cx - dx_chord + 1:.1f}" y1="{div_y:.1f}" x2="{cx + dx_chord - 1:.1f}" y2="{div_y:.1f}" '
            f'stroke="#444444" stroke-width="0.75"/>'
        )
        lines = name.split("\n")
        lh = font_size + 2.5
        top_cy = cy - 3
        sy = top_cy - (len(lines) * lh) / 2 + font_size - 1.5
        for i, ln in enumerate(lines):
            self.elements.append(
                f'<text x="{cx}" y="{sy + i * lh:.1f}" text-anchor="middle" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" '
                f'font-weight="500" fill="#000000">{escape(ln)}</text>'
            )

    def _draw_key_glyph(self, cx: float, cy: float, scale: float = 1.0) -> None:
        """Crisp SSMS/PowerDesigner horizontal key glyph centered around (cx, cy)."""
        r = 2.6 * scale
        bx = cx - 3.6 * scale
        sx1 = bx + r
        sx2 = cx + 4.8 * scale
        self.elements.append(
            f'<circle cx="{bx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#FFFFFF" stroke="#111111" stroke-width="{1.15 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<circle cx="{bx:.1f}" cy="{cy:.1f}" r="{0.8 * scale:.1f}" fill="#111111"/>'
        )
        self.elements.append(
            f'<line x1="{sx1:.1f}" y1="{cy:.1f}" x2="{sx2:.1f}" y2="{cy:.1f}" stroke="#111111" stroke-width="{1.2 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<line x1="{sx2 - 2.2 * scale:.1f}" y1="{cy:.1f}" x2="{sx2 - 2.2 * scale:.1f}" y2="{cy + 2.5 * scale:.1f}" stroke="#111111" stroke-width="{1.1 * scale:.2f}"/>'
        )
        self.elements.append(
            f'<line x1="{sx2 - 0.3 * scale:.1f}" y1="{cy:.1f}" x2="{sx2 - 0.3 * scale:.1f}" y2="{cy + 2.5 * scale:.1f}" stroke="#111111" stroke-width="{1.1 * scale:.2f}"/>'
        )

    def ssms_table(
        self,
        x: float,
        y: float,
        w: float,
        table_name: str,
        cols: Sequence[Tuple[str, str, str]],
        font_size: int = 11,
    ) -> Tuple[float, Dict[str, float]]:
        """Authentic SSMS Database Diagram / PowerDesigner PDM physical table (Column Names and Data Types view)."""
        hh = 25
        lh = font_size + 7
        h = hh + len(cols) * lh + 2
        self._register_box(f"TBL:{table_name}", x, y, w, h)

        # Subtle drop shadow & crisp 1px outer border like SSMS Database Diagram
        self.elements.append(
            f'<rect x="{x + 1.5}" y="{y + 1.5}" width="{w}" height="{h}" fill="#EAEAEA" stroke="none"/>'
        )
        self.elements.append(
            f'<rect class="node-box" x="{x}" y="{y}" width="{w}" height="{h}" '
            f'fill="#FFFFFF" stroke="#1E1E1E" stroke-width="1.0"/>'
        )
        # Classic SSMS subtle header band + 1px divider
        self.elements.append(
            f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1.0}" height="{hh - 0.5}" fill="#EFEFEF" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{x}" y1="{y + hh}" x2="{x + w}" y2="{y + hh}" stroke="#333333" stroke-width="1.0"/>'
        )
        # Tiny SSMS table grid icon in header left + clean table name
        ix, iy = x + 8, y + 6.5
        self.elements.append(
            f'<rect x="{ix}" y="{iy}" width="11" height="11" fill="#FFFFFF" stroke="#222222" stroke-width="0.9"/>'
        )
        self.elements.append(
            f'<line x1="{ix}" y1="{iy + 3.5}" x2="{ix + 11}" y2="{iy + 3.5}" stroke="#222222" stroke-width="0.8"/>'
        )
        self.elements.append(
            f'<line x1="{ix + 4}" y1="{iy + 3.5}" x2="{ix + 4}" y2="{iy + 11}" stroke="#222222" stroke-width="0.7"/>'
        )
        self.elements.append(
            f'<text x="{x + 25}" y="{y + 16.5}" text-anchor="start" '
            f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="12" font-weight="600" fill="#000000">{escape(table_name)}</text>'
        )

        # Narrow left key-icon gutter + 2-column (Column Name | Data Type) grid
        gutter_x = x + 24
        dtype_div_x = x + w - 96
        self.elements.append(
            f'<rect x="{x + 0.5}" y="{y + hh + 0.5}" width="23.5" height="{h - hh - 1.0}" fill="#F7F7F7" stroke="none"/>'
        )
        self.elements.append(
            f'<line x1="{gutter_x}" y1="{y + hh}" x2="{gutter_x}" y2="{y + h}" stroke="#D0D0D0" stroke-width="0.75"/>'
        )
        self.elements.append(
            f'<line x1="{dtype_div_x}" y1="{y + hh}" x2="{dtype_div_x}" y2="{y + h}" stroke="#D8D8D8" stroke-width="0.75"/>'
        )

        row_y: Dict[str, float] = {}
        for i, (role, cname, ctype) in enumerate(cols):
            row_top = y + hh + 1 + i * lh
            mid_y = row_top + lh / 2
            cy = row_top + font_size + 2.5
            row_y[cname] = mid_y
            if i > 0:
                self.elements.append(
                    f'<line x1="{gutter_x}" y1="{row_top}" x2="{x + w - 0.5}" y2="{row_top}" stroke="#ECECEC" stroke-width="0.65"/>'
                )
            if "PK" in role:
                self._draw_key_glyph(x + 12, mid_y - 0.5, scale=0.95)
            elif "FK" in role:
                self.elements.append(
                    f'<text x="{x + 12}" y="{cy - 0.5}" text-anchor="middle" '
                    f'font-family="Tahoma, \'Segoe UI\', sans-serif" font-size="8.5" font-weight="600" fill="#333333">FK</text>'
                )
            fw = "600" if "PK" in role else "400"
            self.elements.append(
                f'<text x="{gutter_x + 6}" y="{cy}" text-anchor="start" '
                f'font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="{font_size}" font-weight="{fw}" fill="#000000">{escape(cname)}</text>'
            )
            self.elements.append(
                f'<text x="{dtype_div_x + 6}" y="{cy}" text-anchor="start" '
                f'font-family="Tahoma, \'Segoe UI\', sans-serif" font-size="10.5" fill="#1A1A1A">{escape(ctype)}</text>'
            )
        return h, row_y

    def fk_crows_foot(
        self,
        pts: Sequence[Tuple[float, float]],
        pk_dir: str,
        fk_dir: str,
    ) -> None:
        """Draw authentic SSMS orthogonal FK relationship: miniature key icon on PK end and infinity '∞' on FK end."""
        pts_str = " ".join(f"{px},{py}" for px, py in pts)
        self.edge_elements.append(
            f'<polyline points="{pts_str}" fill="none" stroke="#1E1E1E" stroke-width="1.1"/>'
        )
        px, py = pts[0]
        # Small SSMS anchor bar + key glyph on PK (1) side
        if pk_dir in ("L", "R"):
            dx = -9 if pk_dir == "L" else 9
            self.elements.append(
                f'<line x1="{px}" y1="{py - 3.5}" x2="{px}" y2="{py + 3.5}" stroke="#1E1E1E" stroke-width="1.4"/>'
            )
            self._draw_key_glyph(px + dx, py - 6.5, scale=0.82)
        else:
            dy = -9 if pk_dir == "U" else 9
            self.elements.append(
                f'<line x1="{px - 3.5}" y1="{py}" x2="{px + 3.5}" y2="{py}" stroke="#1E1E1E" stroke-width="1.4"/>'
            )
            self._draw_key_glyph(px + 10, py + dy, scale=0.82)

        fx, fy = pts[-1]
        # Small SSMS endpoint dot + crisp infinity '∞' symbol on FK (many) side
        self.elements.append(
            f'<circle cx="{fx}" cy="{fy}" r="2.1" fill="#1E1E1E"/>'
        )
        if fk_dir in ("L", "R"):
            tx = fx + (-10 if fk_dir == "L" else 10)
            self.elements.append(
                f'<text x="{tx}" y="{fy - 4}" text-anchor="middle" font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="12" font-weight="700" fill="#000000">∞</text>'
            )
        else:
            ty = fy + (-7 if fk_dir == "U" else 14)
            self.elements.append(
                f'<text x="{fx + 9}" y="{ty}" text-anchor="middle" font-family="\'Segoe UI\', Tahoma, sans-serif" font-size="12" font-weight="700" fill="#000000">∞</text>'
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
    <marker id="arrow-solid" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#111111"/>
    </marker>
    <marker id="arrow-solid-rev" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="6.2" markerHeight="6.2" orient="auto">
      <path d="M 10 1.5 L 0 5 L 10 8.5 z" fill="#111111"/>
    </marker>
    <marker id="arrow-open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <polyline points="1.5,1.5 9,5 1.5,8.5" fill="none" stroke="#111111" stroke-width="1.4"/>
    </marker>
  </defs>
  {body}
</svg>
</body>
</html>"""


# ==============================================================================
# 11 DIAGRAM SPECIFICATIONS
# ==============================================================================


def build_hinh_2_1() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        740,
        "HÌNH 2.1. KIẾN TRÚC TỔNG THỂ HỆ THỐNG ALPR 3 TẦNG (WEB .NET 10 - PYTHON AI - SQL SERVER 2025)",
        "Mô hình tích hợp ASP.NET Core MVC (:5000), FastAPI ONNX Runtime CPU (:8000) và MS SQL Server 2025 (:1433)",
    )

    # Tier 1: Browser Client + Cloudflare Tunnel
    svg.rect_box(
        40,
        92,
        980,
        118,
        [],
        header="TẦNG 1: TRÌNH DUYỆT NGƯỜI DÙNG & KÊNH TRUY CẬP (PRESENTATION TIER)",
        rx=4,
        dashed=True,
        register=False,
    )
    svg.rect_box(
        70,
        130,
        520,
        66,
        [
            "Giao diện HTML5 + Bootstrap 5 + Chart.js nội bộ (Razor SSR)",
            "Cookie phiên xác thực (.AspNetCore.Cookies) theo 3 vai trò RBAC",
        ],
        header="Trình duyệt Web (Máy trạm Bảo vệ / An ninh PCCC / Quản trị viên)",
        rx=4,
        font_size=12,
    )
    svg.rect_box(
        645,
        130,
        345,
        66,
        [
            "Đường hầm HTTPS (cloudflared) trỏ về 127.0.0.1:5000",
            "Không mở cổng tường lửa :8000 (AI) và :1433 (SQL)",
        ],
        header="Kênh mở rộng từ xa (Tùy chọn Cloudflare Tunnel)",
        rx=4,
        dashed=True,
        font_size=11,
    )
    svg.ortho_arrow([(590, 163), (645, 163)], label="HTTPS", label_pos=(617.5, 149), bidir=True, dashed=True, font_size=10)

    # Tier 2A: ASP.NET Core MVC .NET 10 (:5000)
    svg.rect_box(
        40,
        262,
        980,
        186,
        [],
        header="TẦNG 2A: ỨNG DỤNG WEB QUẢN TRỊ ASP.NET CORE MVC (.NET 10 - http://127.0.0.1:5000)",
        rx=4,
        double_border=True,
        register=False,
    )
    svg.rect_box(
        64,
        304,
        298,
        126,
        [
            "- AccountController (SHA-256 + Cookie 8h)",
            "- GateMonitor, NhatKyVaoRas, Dashboard",
            "- OcrBenchmark, ThongKe + 06 CRUD",
            "- Bộ lọc [Authorize(Roles)] & AntiForgery",
        ],
        header="Khối Điều phối MVC (12 Controllers & Views)",
        rx=3,
        font_size=11,
        align_left=True,
    )
    svg.rect_box(
        382,
        304,
        306,
        126,
        [
            "- AppDbContext (EF Core 10: FromSqlRaw)",
            "- AlprSqlRepository (ADO.NET SqlDataReader)",
            "- Gọi 41 SP danh mục & 06 SP nghiệp vụ (47 SP)",
            "- Đọc đa bảng kết quả thống kê PCCC/OCR",
        ],
        header="Khối Truy cập CSDL (EF Core 10 + SqlDataReader)",
        rx=3,
        font_size=11,
        align_left=True,
    )
    svg.rect_box(
        708,
        304,
        288,
        126,
        [
            "- AlprAiClient (HttpClient Timeout 120s)",
            "- Gửi ảnh/video Multipart + active_plates",
            "- Giải mã ảnh Base64 lưu tệp JPEG vào",
            "  wwwroot/uploads/plates/ (không lưu BLOB)",
        ],
        header="Khối Tích hợp AI & Tệp ảnh tĩnh",
        rx=3,
        font_size=11,
        align_left=True,
    )
    svg.ortho_arrow([(362, 367), (382, 367)], bidir=True)
    svg.ortho_arrow([(688, 367), (708, 367)], bidir=True)

    # Vertical Browser <-> Web MVC
    svg.ortho_arrow(
        [(330, 196), (330, 262)],
        label="HTTP GET / POST (Form, Cookie, HTML / CSV)",
        label_pos=(330, 229),
        bidir=True,
        font_size=11,
    )

    # Tier 3 (Left): MS SQL Server 2025 (:1433)
    svg.rect_box(
        40,
        512,
        475,
        200,
        [],
        header="TẦNG 3: HỆ QUẢN TRỊ CSDL MS SQL SERVER 2025 (:1433)",
        rx=4,
        double_border=True,
        register=False,
    )
    svg.rect_box(
        62,
        552,
        210,
        142,
        [
            "1. LoaiPhuongTien   5. PhuongTienDangKy",
            "2. KhuVucBaiXe      6. DanhSachDen",
            "3. CongKiemSoat     7. NhatKyVaoRa",
            "4. NhanVien         8. LichSuSuaBienSo",
            "03 B+Tree Covering + 01 Filtered Index",
        ],
        header="DB_NhanDienBienSo (08 Bảng 3NF/BCNF)",
        rx=3,
        font_size=10,
        align_left=True,
    )
    svg.rect_box(
        286,
        552,
        208,
        142,
        [
            "- sp_GhiNhanVaDoiSanhVaoRa",
            "- sp_SuaBienSoThuCong & Audit",
            "- sp_ThongKeKhungGioQuaTaiVaPCCC",
            "- 03 Triggers + 03 UDF Levenshtein",
            "- RBAC: ROLE / GRANT / DENY",
        ],
        header="Thủ tục, Trigger & Bảo mật RBAC",
        rx=3,
        font_size=10,
        align_left=True,
    )

    # Tier 2B (Right): Python 3.11 FastAPI AI Service (:8000)
    svg.rect_box(
        545,
        512,
        475,
        200,
        [],
        header="TẦNG 2B: DỊCH VỤ AI PYTHON 3.11 FASTAPI (:8000 - ONNX CPU)",
        rx=4,
        double_border=True,
        register=False,
    )
    svg.rect_box(
        563,
        550,
        210,
        146,
        [
            "- GET /health",
            "- POST /api/v1/recognize",
            "- POST /api/v1/recognize-video",
            "- POST /api/v1/benchmark",
            "- AlprGatePipeline (06 ABC)",
            "- FrameRingBuffer + Cooldown",
        ],
        header="FastAPI & Điều phối OOP (ABC)",
        rx=3,
        font_size=10,
        align_left=True,
    )
    svg.rect_box(
        785,
        550,
        215,
        146,
        [
            "1. YOLOv9-t ONNX + IoU/Greedy NMS",
            "2. Màu thân xe không gian HSV",
            "3. Laplacian, Canny Deskew, Gamma LUT",
            "4. OCR cct-xs-v2-global-model CPU",
            "5. Positional FSM TT58/TT24 + DP",
        ],
        header="Pipeline Thị giác máy tính & FSM",
        rx=3,
        font_size=10,
        align_left=True,
    )

    # Arrows Tier 2A <-> Tier 3 and Tier 2A <-> Tier 2B
    svg.ortho_arrow(
        [(275, 448), (275, 512)],
        label="TDS / SqlClient: EXEC SP & Đọc kết quả",
        label_pos=(275, 480),
        bidir=True,
        font_size=11,
    )
    svg.ortho_arrow(
        [(810, 448), (810, 512)],
        label="HTTP REST / JSON (Ảnh + Chuỗi biển FSM + Base64)",
        label_pos=(810, 480),
        bidir=True,
        font_size=11,
    )
    return svg


def build_hinh_3_1_bfd() -> SvgBuilder:
    svg = SvgBuilder(
        1080,
        720,
        "HÌNH 3.1. SƠ ĐỒ PHÂN RÃ CHỨC NĂNG NGHIỆP VỤ (BUSINESS FUNCTION DIAGRAM - BFD)",
        "Phân rã 04 nhóm chức năng mức 1 và 15 chức năng lá thực tế đã cài đặt trong hệ thống ALPR",
    )

    # Root node
    svg.rect_box(
        300,
        88,
        480,
        54,
        ["0. HỆ THỐNG NHẬN DIỆN BIỂN SỐ XE RA VÀO CỔNG (ALPR)"],
        rx=3,
        bold_first=True,
        double_border=True,
        font_size=13,
    )

    cols = [
        (
            30,
            "1. Quản lý truy cập &\ndanh mục hệ thống",
            [
                "1.1. Đăng nhập SHA-256 &\nphiên xác thực Cookie",
                "1.2. Quản lý nhân viên &\nphân quyền (NhanVien)",
                "1.3. Quản lý khu vực bãi &\nđịnh mức PCCC (KhuVucBaiXe)",
                "1.4. Quản lý cổng kiểm soát &\nloại xe (Cong, LoaiPT)",
            ],
        ),
        (
            292,
            "2. Quản lý hồ sơ xe\nnội bộ & danh sách đen",
            [
                "2.1. Quản lý phương tiện\nđăng ký (PhuongTienDangKy)",
                "2.2. Kiểm tra chặn đăng ký\nxe thuộc danh sách đen",
                "2.3. Quản lý danh sách đen\ncảnh báo (DanhSachDen)",
            ],
        ),
        (
            554,
            "3. Nhận diện AI, đối sánh\nvào/ra & hậu kiểm cổng",
            [
                "3.1. Tiếp nhận ảnh & phát hiện\nbiển số (YOLOv9-t ONNX)",
                "3.2. Tiền xử lý, đọc OCR &\nhậu xử lý FSM TT58/TT24",
                "3.3. Đối sánh vào/ra 3 lớp,\nAnti-Passback & quét DS đen",
                "3.4. Sửa biển số thủ công &\nghi vết (LichSuSuaBienSo)",
            ],
        ),
        (
            816,
            "4. Tra cứu nhật ký, thống kê\nPCCC & thực nghiệm OCR",
            [
                "4.1. Tra cứu nhật ký đa năng,\ntìm mờ Levenshtein & xuất CSV",
                "4.2. Giám sát Dashboard 24h,\nsức chứa & trần PCCC xe điện",
                "4.3. Phát hiện xe lưu trú quá hạn\n& tổng hợp lượt bất thường",
                "4.4. Kiểm thử lô 15 ảnh mẫu &\nthống kê sai số OCR theo ảnh",
            ],
        ),
    ]

    # Bus line from Root (540, 142) to 4 columns
    bus_y = 172
    svg.ortho_arrow([(540, 142), (540, bus_y)], arrow_end=False, stroke_w=1.3)
    centers = [x + 117 for x, _, _ in cols]
    svg.ortho_arrow([(centers[0], bus_y), (centers[-1], bus_y)], arrow_end=False, stroke_w=1.3)

    for x, l1_title, leaves in cols:
        cx = x + 117
        svg.ortho_arrow([(cx, bus_y), (cx, 200)], arrow_end=False, stroke_w=1.3)
        svg.rect_box(x, 200, 234, 62, l1_title.split("\n"), bold_first=True, font_size=12, stroke_w=1.35)

        spine_x = x + 14
        last_cy = 340 + (len(leaves) - 1) * 92 + 33
        svg.ortho_arrow([(spine_x, 262), (spine_x, last_cy)], arrow_end=False, stroke_w=1.2)

        for idx, lf in enumerate(leaves):
            ly = 340 + idx * 92
            lx = x + 28
            lw = 206
            lh = 66
            svg.ortho_arrow([(spine_x, ly + lh / 2), (lx, ly + lh / 2)], arrow_end=False, stroke_w=1.2)
            svg.rect_box(lx, ly, lw, lh, lf.split("\n"), font_size=11, align_left=True)

    return svg


def build_hinh_3_2_usecase() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        790,
        "HÌNH 3.2. BIỂU ĐỒ CA SỬ DỤNG TỔNG QUÁT (UML USE-CASE DIAGRAM)",
        "Phân quyền 03 tác nhân thực tế và quan hệ <<include>> tới ca sử dụng Đăng nhập",
    )

    # System Boundary Rectangle
    bx, by, bw, bh = 210, 88, 640, 676
    svg.rect_box(
        bx,
        by,
        bw,
        bh,
        [],
        header="Hệ thống nhận diện biển số xe ra vào cổng (ALPR - NTU)",
        stroke_w=2.0,
        font_size=14,
        register=False,
    )

    # 3 Stick-Figure Actors
    svg.uml_actor(95, 195, ["Bảo vệ trực cổng", "(Guard)"])
    svg.uml_actor(95, 515, ["An ninh PCCC", "(SecuritySupervisor)"])
    svg.uml_actor(965, 420, ["Quản trị viên", "(Admin)"])

    # Central Functional Use-Cases (x=420, rx=148, ry=27)
    ucs = [
        (415, 156, ["Giám sát cổng & nhận diện biển số"]),
        (415, 232, ["Sửa biển số thủ công tại cổng"]),
        (415, 308, ["Tra cứu nhật ký vào/ra"]),
        (415, 388, ["Xem Dashboard mật độ & cảnh báo PCCC"]),
        (415, 464, ["Xem lịch sử hậu kiểm & xuất CSV"]),
        (415, 540, ["Chạy thực nghiệm OCR hàng loạt"]),
        (415, 618, ["Quản lý xe nội bộ, DS đen & bãi cổng"]),
        (415, 698, ["Quản lý tài khoản nhân viên & phân quyền"]),
    ]
    for cx, cy, lines in ucs:
        svg.uml_usecase(cx, cy, 152, 26, lines, font_size=12)

    # Login Use-Case on right side inside boundary
    login_cx, login_cy = 748, 426
    svg.uml_usecase(login_cx, login_cy, 76, 28, ["Đăng nhập"], font_size=13)

    # Dashed <<include>> arrows from functional UCs to Đăng nhập via clean vertical collector
    inc_bus_x = 618
    for idx, (cx, cy, _) in enumerate(ucs):
        svg.ortho_arrow([(cx + 152, cy), (inc_bus_x, cy)], dashed=True, arrow_end=False, stroke_w=1.2)
    svg.ortho_arrow([(inc_bus_x, ucs[0][1]), (inc_bus_x, ucs[-1][1])], dashed=True, arrow_end=False, stroke_w=1.2)
    svg.ortho_arrow(
        [(inc_bus_x, login_cy), (login_cx - 76, login_cy)],
        label="<<include>>",
        label_pos=(645, login_cy - 18),
        dashed=True,
        open_arrow=True,
        font_size=11,
        pill_border=False,
    )

    # Actor associations (solid lines, routed smoothly to oval edges)
    # Guard -> UC 0, 1, 2
    guard_hand = (135, 235)
    for i in (0, 1, 2):
        svg.add_raw(
            f'<line x1="{guard_hand[0]}" y1="{guard_hand[1]}" x2="{ucs[i][0] - 152}" y2="{ucs[i][1]}" stroke="#000000" stroke-width="1.4"/>'
        )

    # An ninh PCCC -> UC 0..6
    pccc_hand = (135, 555)
    for i in range(0, 7):
        svg.add_raw(
            f'<line x1="{pccc_hand[0]}" y1="{pccc_hand[1]}" x2="{ucs[i][0] - 152}" y2="{ucs[i][1]}" stroke="#000000" stroke-width="1.35"/>'
        )

    # Admin -> All UCs 0..7 (routed cleanly via right outer margin inside boundary without crossing Login!)
    admin_hand = (925, 460)
    # Connect Admin via bottom/top channels or clean fan around Login oval:
    # Top 4 UCs go above Login (y=120..388 via x=830 -> y -> x=567? Wait: inc_bus_x is at 618! Better: place Admin on LEFT or connect Admin cleanly!)
    # Wait: let's check if Admin lines would cross inc_bus_x if Admin is on right!
    # Look: if Login is at TOP-RIGHT (750, 156) or BOTTOM-RIGHT, or if Admin uses UML Actor Generalization (Admin inherits An ninh PCCC + UC 7), wait: in TA Kim Chi's template, does Admin connect directly or generalize?
    # Connecting directly WITHOUT crossing Login is super easy if Login is at `(755, 160)` and Admin is at `(965, 520)`, OR Login is at `(755, 698)`!
    # Even cleaner: if `Đăng nhập` is at `(752, 165)` (top-right inside boundary) and `Quản trị viên` is at `(965, 490)`, let's check!
    # Wait: if `Quản trị viên` inherits from `An ninh PCCC` OR connects via orthogonal bus? No, in standard UML Use-Case, inheritance arrow (hollow triangle) between Actors (`Quản trị viên` --|> `An ninh PCCC` -> plus direct link to `Quản lý tài khoản nhân viên & phân quyền`) OR direct lines! Wait: let's check if direct lines without crossing `Đăng nhập` are possible:
    # If `Đăng nhập` is placed at `(758, 156)` and `inc_bus_x = 618` goes up to `y=156 -> (682, 156)`, then below `y=210` the entire right side `x=575..850, y=220..730` has NO Login oval!
    # Note: inc_bus_x runs vertically at x=618 from y=156 to y=698.
    return _rebuild_hinh_3_2_clean()


def _rebuild_hinh_3_2_clean() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        790,
        "HÌNH 3.2. BIỂU ĐỒ CA SỬ DỤNG TỔNG QUÁT (UML USE-CASE DIAGRAM)",
        "Phân quyền 03 tác nhân thực tế và quan hệ <<include>> tới ca sử dụng Đăng nhập",
    )
    bx, by, bw, bh = 205, 88, 650, 676
    svg.rect_box(
        bx,
        by,
        bw,
        bh,
        [],
        header="Hệ thống nhận diện biển số xe ra vào cổng (ALPR - NTU)",
        stroke_w=1.35,
        font_size=13,
        register=False,
    )

    svg.uml_actor(95, 190, ["Bảo vệ trực cổng", "(Guard)"])
    svg.uml_actor(95, 520, ["An ninh PCCC", "(SecuritySupervisor)"])
    svg.uml_actor(965, 495, ["Quản trị viên", "(Admin)"])

    ucs = [
        (410, 156, ["Giám sát cổng & nhận diện biển số"]),
        (410, 232, ["Sửa biển số thủ công tại cổng"]),
        (410, 308, ["Tra cứu nhật ký vào/ra"]),
        (410, 388, ["Xem Dashboard mật độ & cảnh báo PCCC"]),
        (410, 464, ["Xem lịch sử hậu kiểm & xuất CSV"]),
        (410, 540, ["Chạy thực nghiệm OCR hàng loạt"]),
        (410, 618, ["Quản lý xe nội bộ, DS đen & bãi cổng"]),
        (410, 698, ["Quản lý tài khoản nhân viên & phân quyền"]),
    ]
    for cx, cy, lines in ucs:
        svg.uml_usecase(cx, cy, 150, 26, lines, font_size=12)

    # Place Đăng nhập cleanly at top-right inside boundary so Admin lines below never touch it
    login_cx, login_cy = 760, 176
    svg.uml_usecase(login_cx, login_cy, 76, 28, ["Đăng nhập"], font_size=13)

    inc_bus_x = 602
    for cx, cy, _ in ucs:
        svg.ortho_arrow([(cx + 150, cy), (inc_bus_x, cy)], dashed=True, arrow_end=False, stroke_w=1.2)
    svg.ortho_arrow([(inc_bus_x, ucs[0][1]), (inc_bus_x, ucs[-1][1])], dashed=True, arrow_end=False, stroke_w=1.2)
    svg.ortho_arrow(
        [(inc_bus_x, login_cy), (login_cx - 76, login_cy)],
        label="<<include>>",
        label_pos=(644, login_cy - 16),
        dashed=True,
        open_arrow=True,
        font_size=11,
        pill_border=False,
    )

    # Guard -> UC 0..2
    for i in (0, 1, 2):
        svg.add_raw(f'<line x1="135" y1="232" x2="{ucs[i][0] - 150}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.2"/>')

    # An ninh PCCC -> UC 0..6
    for i in range(0, 7):
        svg.add_raw(f'<line x1="135" y1="560" x2="{ucs[i][0] - 150}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.15"/>')

    # Admin -> UC 0..7 (8 straight UML association lines, all passing >=125px below Login oval at (760,176))
    for i in range(0, 8):
        svg.edge_elements.append(
            f'<line x1="925" y1="535" x2="{ucs[i][0] + 150}" y2="{ucs[i][1]}" stroke="#111111" stroke-width="1.15"/>'
        )

    return svg


def build_hinh_3_3_dfd0() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        660,
        "HÌNH 3.3. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC BỐI CẢNH - MỨC 0 (GANE & SARSON CONTEXT DFD)",
        "Biểu diễn luồng thông tin vào/ra giữa 03 tác nhân ngoài và Tiến trình 0 (Không chứa kho dữ liệu)",
    )

    # Central Process 0 (x=350..640, y=248..394)
    svg.gane_sarson_process(
        350,
        248,
        290,
        146,
        "0",
        [
            "HỆ THỐNG NHẬN DIỆN",
            "BIỂN SỐ XE RA VÀO CỔNG",
            "(ALPR - NTU)",
        ],
        font_size=14,
    )

    # 3 External Entities in UPPERCASE rectangles
    svg.gane_sarson_external(36, 86, 215, 80, ["NHÂN VIÊN", "TRỰC CỔNG"])
    svg.gane_sarson_external(36, 496, 215, 80, ["CÁN BỘ", "AN NINH PCCC"])
    svg.gane_sarson_external(820, 279, 206, 84, ["QUẢN TRỊ VIÊN"])

    # Nested non-crossing flows F1..F6 with NHÂN VIÊN TRỰC CỔNG (all labels strictly off-line)
    svg.ortho_arrow(
        [(251, 108), (565, 108), (565, 248)],
        label="F1: Thông tin đăng nhập ca trực\nF2: Ảnh xe, làn cổng & lệnh sửa tay",
        label_pos=(412, 84),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(251, 148), (465, 148), (465, 248)],
        label="F3: Điều kiện tra cứu nhật ký cổng",
        label_pos=(358, 134),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(350, 276), (154, 276), (154, 166)],
        label="F4: Phiên xác thực Cookie\nF5: KQ AI, đối sánh & cảnh báo",
        label_pos=(252, 254),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(350, 314), (76, 314), (76, 166)],
        label="F6: Danh sách nhật ký vào/ra",
        label_pos=(250, 300),
        font_size=10.5,
    )

    # Nested non-crossing flows F7..F10 with CÁN BỘ AN NINH PCCC (0 floating/broken line segments)
    svg.ortho_arrow(
        [(350, 350), (76, 350), (76, 496)],
        label="F9: KQ lưu xe & cảnh báo DS đen",
        label_pos=(214, 366),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(350, 384), (154, 384), (154, 496)],
        label="F10: Dashboard PCCC, vết sửa tay, CSV & sai số OCR",
        label_pos=(306, 412),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(251, 518), (465, 518), (465, 394)],
        label="F7: Hồ sơ xe nội bộ & danh sách đen",
        label_pos=(358, 504),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(251, 556), (565, 556), (565, 394)],
        label="F8: Tham số thống kê PCCC, hậu kiểm & kiểm thử OCR",
        label_pos=(412, 573),
        font_size=10.5,
    )

    # Balanced flows F11..F12 with QUẢN TRỊ VIÊN
    svg.ortho_arrow(
        [(820, 300), (640, 300)],
        label="F11: Cấu hình nhân viên,\nbãi xe, cổng & loại xe",
        label_pos=(730, 274),
        font_size=10.5,
    )
    svg.ortho_arrow(
        [(640, 344), (820, 344)],
        label="F12: Trạng thái danh mục\n& phân quyền hệ thống",
        label_pos=(730, 370),
        font_size=10.5,
    )

    return svg


def build_hinh_3_4_dfd1() -> SvgBuilder:
    svg = SvgBuilder(
        1095,
        815,
        "HÌNH 3.4. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC ĐỈNH - MỨC 1 (GANE & SARSON LEVEL-1 DFD)",
        "Phân rã thành 04 tiến trình chính, 03 tác nhân ngoài và 08 kho dữ liệu D1..D8 bảo toàn luồng F1..F12",
    )

    # Left Column: 3 External Entities (x=24, w=162 -> right edge x=186)
    svg.gane_sarson_external(24, 100, 162, 72, ["QUẢN TRỊ VIÊN"], font_size=12)
    svg.gane_sarson_external(24, 456, 162, 76, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=12)
    svg.gane_sarson_external(24, 660, 162, 76, ["CÁN BỘ", "AN NINH PCCC"], font_size=12)

    # Center Column: 4 Gane & Sarson Processes (x=418, w=242, h=104 -> right edge x=660)
    svg.gane_sarson_process(418, 86, 242, 104, "1", ["Quản lý truy cập &", "danh mục hệ thống"], font_size=13)
    svg.gane_sarson_process(418, 272, 242, 104, "2", ["Quản lý hồ sơ xe nội bộ", "& danh sách đen"], font_size=13)
    svg.gane_sarson_process(418, 452, 242, 104, "3", ["Nhận diện AI, đối sánh", "vào/ra & hậu kiểm cổng"], font_size=13)
    svg.gane_sarson_process(418, 644, 242, 104, "4", ["Tra cứu nhật ký, thống kê", "PCCC & thực nghiệm OCR"], font_size=13)

    # Right Column: 8 Open-Right Data Stores D1..D8 (x=876, w=198, h=38)
    stores = [
        ("D1", "LoaiPhuongTien", 88),
        ("D2", "KhuVucBaiXe", 168),
        ("D3", "CongKiemSoat", 248),
        ("D4", "NhanVien", 328),
        ("D5", "PhuongTienDangKy", 420),
        ("D6", "DanhSachDen", 504),
        ("D7", "NhatKyVaoRa", 604),
        ("D8", "LichSuSuaBienSo", 704),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(876, sy, 198, 38, sid, sname)

    # 12 Separate Unidirectional External Flows F1..F12 (0 merged bidir arrows, 0 broken lines)
    svg.ortho_arrow([(186, 118), (418, 118)], label="F11: Cấu hình danh mục & NV", label_pos=(302, 104), font_size=10)
    svg.ortho_arrow([(418, 152), (186, 152)], label="F12: Trạng thái phân quyền", label_pos=(302, 166), font_size=10)

    # Guard -> P1 (F1) and P1 -> Guard (F4) separated cleanly
    svg.ortho_arrow([(74, 456), (74, 212), (452, 212), (452, 190)], label="F1: Thông tin đăng nhập", label_pos=(295, 199), font_size=10)
    svg.ortho_arrow([(486, 190), (486, 238), (118, 238), (118, 456)], label="F4: Phiên xác thực Cookie", label_pos=(305, 251), font_size=10)

    # An ninh PCCC -> P2 (F7) and P2 -> An ninh PCCC (F9)
    svg.ortho_arrow([(186, 666), (202, 666), (202, 304), (418, 304)], label="F7: Hồ sơ xe & DS đen", label_pos=(318, 291), font_size=10)
    svg.ortho_arrow([(418, 344), (218, 344), (218, 678), (186, 678)], label="F9: KQ lưu xe & kiểm tra DS đen", label_pos=(322, 357), font_size=10)

    # Guard -> P3 (F2) and P3 -> Guard (F5)
    svg.ortho_arrow([(186, 480), (418, 480)], label="F2: Ảnh/video cổng & sửa tay", label_pos=(322, 467), font_size=10)
    svg.ortho_arrow([(418, 516), (186, 516)], label="F5: Biển số, đối sánh & cảnh báo", label_pos=(322, 529), font_size=10)

    # Guard -> P4 (F3) and P4 -> Guard (F6) separated cleanly
    svg.ortho_arrow([(138, 532), (138, 578), (452, 578), (452, 644)], label="F3: Điều kiện lọc nhật ký", label_pos=(324, 565), font_size=10)
    svg.ortho_arrow([(486, 644), (486, 608), (102, 608), (102, 532)], label="F6: Danh sách nhật ký vào/ra", label_pos=(324, 621), font_size=10)

    # An ninh PCCC -> P4 (F8) and P4 -> An ninh PCCC (F10)
    svg.ortho_arrow([(186, 696), (418, 696)], label="F8: Tham số PCCC, CSV & OCR", label_pos=(304, 683), font_size=10)
    svg.ortho_arrow([(418, 726), (186, 726)], label="F10: Dashboard, Audit, CSV, CER", label_pos=(304, 739), font_size=10)

    # Data Store Flows (vertical routing channels at x=780..866; labels sit cleanly off-line in x=665..775)
    # Process 1 <-> D1, D2, D3, D4
    svg.ortho_arrow([(660, 107), (876, 107)], label="Đọc/Ghi loại xe", label_pos=(768, 94), bidir=True, font_size=10)
    svg.ortho_arrow([(660, 138), (796, 138), (796, 180), (876, 180)], label="CRUD bãi & cổng", label_pos=(726, 125), bidir=True, font_size=10)
    svg.ortho_arrow([(796, 180), (796, 267), (876, 267)], arrow_end=True)
    svg.ortho_arrow([(660, 168), (780, 168), (780, 347), (876, 347)], label="Xác thực & NV", label_pos=(718, 155), bidir=True, font_size=10)

    # Process 2 <-> D5, D6
    svg.ortho_arrow([(660, 304), (830, 304), (830, 433), (876, 433)], label="Hồ sơ xe nội bộ", label_pos=(724, 291), bidir=True, font_size=10)
    svg.ortho_arrow([(660, 344), (818, 344), (818, 517), (876, 517)], label="Biển cảnh báo", label_pos=(722, 331), bidir=True, font_size=10)

    # Process 3 <-> D2, D5, D6, D7, D8
    svg.ortho_arrow([(876, 447), (804, 447), (804, 474), (660, 474)], label="Tra xe ĐK & DS đen", label_pos=(730, 461), arrow_end=True, font_size=10)
    svg.ortho_arrow([(876, 531), (804, 531), (804, 474)], arrow_end=False)
    svg.ortho_arrow([(660, 502), (854, 502), (854, 194), (876, 194)], label="Cập nhật chỗ & EV", label_pos=(730, 489), font_size=10)
    svg.ortho_arrow([(660, 528), (790, 528), (790, 616), (876, 616)], label="Đối sánh & ghi lượt", label_pos=(725, 515), bidir=True, font_size=10)
    svg.ortho_arrow([(660, 550), (832, 550), (832, 716), (876, 716)], label="Ghi vết sửa tay", label_pos=(722, 563), font_size=10)

    # Process 4 <- D2, D7, D8
    svg.ortho_arrow([(876, 632), (804, 632), (804, 666), (660, 666)], label="Đọc nhật ký & OCR", label_pos=(730, 653), font_size=10)
    svg.ortho_arrow([(876, 202), (866, 202), (866, 696), (660, 696)], label="Đọc sức chứa & PCCC", label_pos=(732, 683), font_size=10)
    svg.ortho_arrow([(876, 732), (660, 732)], label="Đọc vết hậu kiểm", label_pos=(768, 745), font_size=10)

    return svg


def build_hinh_3_5a() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        620,
        "HÌNH 3.5a. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC 2 - NHÁNH 1: QUẢN LÝ TRUY CẬP & DANH MỤC",
        "Phân rã Tiến trình 1 (Bảo toàn luồng cha F1, F4, F11, F12 và các kho dữ liệu D1, D2, D3, D4)",
    )
    svg.gane_sarson_external(26, 115, 174, 72, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=12)
    svg.gane_sarson_external(26, 385, 174, 72, ["QUẢN TRỊ VIÊN"], font_size=12)

    svg.gane_sarson_process(385, 95, 245, 96, "1.1", ["Xác thực SHA-256 &", "cấp phiên Cookie RBAC"], font_size=12)
    svg.gane_sarson_process(385, 225, 245, 96, "1.2", ["Quản lý tài khoản", "nhân viên & vai trò"], font_size=12)
    svg.gane_sarson_process(385, 355, 245, 96, "1.3", ["Quản lý khu vực bãi xe", "& định mức PCCC"], font_size=12)
    svg.gane_sarson_process(385, 485, 245, 96, "1.4", ["Quản lý cổng kiểm soát", "& loại phương tiện"], font_size=12)

    svg.gane_sarson_store(825, 145, 205, 40, "D4", "NhanVien")
    svg.gane_sarson_store(825, 382, 205, 40, "D2", "KhuVucBaiXe")
    svg.gane_sarson_store(825, 472, 205, 40, "D3", "CongKiemSoat")
    svg.gane_sarson_store(825, 542, 205, 40, "D1", "LoaiPhuongTien")

    # Flows F1, F4
    svg.ortho_arrow([(200, 132), (385, 132)], label="F1: Tên ĐN & mật khẩu", label_pos=(292, 114), font_size=10)
    svg.ortho_arrow([(385, 168), (200, 168)], label="F4: Cookie phiên &\nquyền vai trò", label_pos=(292, 194), font_size=10)

    # Flows F11, F12 distributed across 1.2, 1.3, 1.4
    svg.ortho_arrow([(115, 385), (115, 258), (385, 258)], label="F11a: Thông tin nhân sự", label_pos=(268, 244), font_size=10)
    svg.ortho_arrow([(385, 292), (150, 292), (150, 385)], label="F12a: KQ cập nhật NV", label_pos=(268, 306), font_size=10)

    svg.ortho_arrow([(200, 405), (385, 405)], label="F11b: Sức chứa & PCCC", label_pos=(292, 388), font_size=10)
    svg.ortho_arrow([(385, 435), (200, 435)], label="F12b: Trạng thái bãi xe", label_pos=(292, 452), font_size=10)

    svg.ortho_arrow([(115, 457), (115, 520), (385, 520)], label="F11c: Cấu hình cổng, loại xe", label_pos=(268, 506), font_size=10)
    svg.ortho_arrow([(385, 554), (82, 554), (82, 457)], label="F12c: KQ lưu cổng, loại xe", label_pos=(258, 568), font_size=10)

    # Store connections
    svg.ortho_arrow([(825, 155), (630, 155)], label="Đọc MatKhauBam, VaiTro", label_pos=(728, 136), font_size=10)
    svg.ortho_arrow([(630, 273), (755, 273), (755, 175), (825, 175)], label="EXEC NhanVien_*", label_pos=(692, 259), bidir=True, font_size=10)
    svg.ortho_arrow([(630, 402), (825, 402)], label="EXEC KhuVucBaiXe_*", label_pos=(728, 384), bidir=True, font_size=10)
    svg.ortho_arrow([(825, 415), (755, 415), (755, 495), (630, 495)], label="Đọc MaKhuVuc", label_pos=(692, 481), font_size=10)
    svg.ortho_arrow([(630, 514), (778, 514), (778, 492), (825, 492)], label="EXEC CongKiemSoat_*", label_pos=(704, 528), bidir=True, font_size=10)
    svg.ortho_arrow([(630, 558), (825, 558)], label="EXEC LoaiPhuongTien_*", label_pos=(728, 574), bidir=True, font_size=10)
    return svg


def build_hinh_3_5b() -> SvgBuilder:
    svg = SvgBuilder(
        1060,
        560,
        "HÌNH 3.5b. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC 2 - NHÁNH 2: HỒ SƠ XE NỘI BỘ & DANH SÁCH ĐEN",
        "Phân rã Tiến trình 2 (Bảo toàn luồng cha F7, F9 và các kho dữ liệu D1, D4, D5, D6)",
    )
    svg.gane_sarson_external(28, 235, 176, 82, ["CÁN BỘ", "AN NINH PCCC"], font_size=12)

    svg.gane_sarson_process(390, 100, 245, 98, "2.1", ["Kiểm tra hợp lệ & tra chéo", "biển số thuộc danh sách đen"], font_size=12)
    svg.gane_sarson_process(390, 245, 245, 98, "2.2", ["Cập nhật hồ sơ phương tiện", "đăng ký nội bộ"], font_size=12)
    svg.gane_sarson_process(390, 395, 245, 98, "2.3", ["Quản lý danh sách đen", "cảnh báo an ninh"], font_size=12)

    svg.gane_sarson_store(825, 105, 200, 40, "D1", "LoaiPhuongTien")
    svg.gane_sarson_store(825, 205, 200, 40, "D6", "DanhSachDen")
    svg.gane_sarson_store(825, 305, 200, 40, "D5", "PhuongTienDangKy")
    svg.gane_sarson_store(825, 425, 200, 40, "D4", "NhanVien")

    # External flows F7 & F9
    svg.ortho_arrow(
        [(116, 235), (116, 132), (390, 132)],
        label="F7a: Yêu cầu ĐK / sửa xe nội bộ",
        label_pos=(268, 114),
        font_size=10,
    )
    svg.ortho_arrow(
        [(390, 172), (162, 172), (162, 235)],
        label="F9a: Cảnh báo chặn xe thuộc DS đen",
        label_pos=(276, 192),
        font_size=10,
    )
    svg.ortho_arrow(
        [(512, 198), (512, 245)],
        label="Hồ sơ xe hợp lệ",
        label_pos=(512, 221),
        font_size=10,
    )
    svg.ortho_arrow(
        [(390, 278), (204, 278)],
        label="F9b: KQ cập nhật\nhồ sơ xe nội bộ",
        label_pos=(297, 255),
        font_size=10,
    )
    svg.ortho_arrow(
        [(116, 317), (116, 425), (390, 425)],
        label="F7b: Biển số cảnh báo & mức độ",
        label_pos=(268, 406),
        font_size=10,
    )
    svg.ortho_arrow(
        [(390, 465), (80, 465), (80, 317)],
        label="F9c: Danh sách đen đã cập nhật",
        label_pos=(255, 483),
        font_size=10,
    )

    # Store connections
    svg.ortho_arrow([(825, 125), (635, 125)], label="Đọc MaLoaiPT", label_pos=(730, 108), font_size=10)
    svg.ortho_arrow([(825, 218), (730, 218), (730, 165), (635, 165)], label="Quét MucDoCanhBao >= 2", label_pos=(730, 185), font_size=10)
    svg.ortho_arrow([(635, 325), (825, 325)], label="EXEC PhuongTienDangKy_*", label_pos=(730, 308), bidir=True, font_size=10)
    svg.ortho_arrow([(635, 415), (765, 415), (765, 235), (825, 235)], label="EXEC DanhSachDen_*", label_pos=(735, 368), bidir=True, font_size=10)
    svg.ortho_arrow([(825, 445), (635, 445)], label="Đọc MaNVTao", label_pos=(730, 463), font_size=10)
    return svg


def build_hinh_3_5c() -> SvgBuilder:
    svg = SvgBuilder(
        1080,
        720,
        "HÌNH 3.5c. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC 2 - NHÁNH 3: NHẬN DIỆN AI, ĐỐI SÁNH & HẬU KIỂM",
        "Phân rã Tiến trình 3 (Bảo toàn luồng cha F2, F5 và các kho dữ liệu D1, D2, D3, D5, D6, D7, D8)",
    )
    svg.gane_sarson_external(25, 320, 170, 82, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=12)

    svg.gane_sarson_process(375, 95, 260, 96, "3.1", ["Phát hiện vùng biển YOLOv9-t,", "Greedy NMS & trích màu HSV"], font_size=12)
    svg.gane_sarson_process(375, 240, 260, 96, "3.2", ["Tiền xử lý ảnh, đọc OCR cct-xs-v2", "& hậu xử lý FSM TT58/TT24"], font_size=12)
    svg.gane_sarson_process(375, 395, 260, 102, "3.3", ["Đối sánh vào/ra 3 lớp,", "Anti-Passback & cập nhật bãi"], font_size=12)
    svg.gane_sarson_process(375, 555, 260, 96, "3.4", ["Sửa biển số thủ công nhanh &", "ghi vết hậu kiểm Audit Log"], font_size=12)

    stores = [
        ("D3", "CongKiemSoat", 95),
        ("D1", "LoaiPhuongTien", 172),
        ("D5", "PhuongTienDangKy", 252),
        ("D6", "DanhSachDen", 332),
        ("D2", "KhuVucBaiXe", 415),
        ("D7", "NhatKyVaoRa", 505),
        ("D8", "LichSuSuaBienSo", 595),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(845, sy, 205, 38, sid, sname)

    # External flows F2 & F5
    svg.ortho_arrow([(110, 320), (110, 143), (375, 143)], label="F2a: Ảnh xe tải lên & mã làn cổng", label_pos=(250, 125), font_size=10)
    svg.ortho_arrow([(505, 191), (505, 240)], label="Ảnh cắt biển số, loại xe & màu HSV", label_pos=(505, 215), font_size=10)
    svg.ortho_arrow([(505, 336), (505, 395)], label="OCR gốc, biển FSM, ứng viên Levenshtein", label_pos=(505, 365), font_size=10)

    svg.ortho_arrow([(375, 445), (285, 445), (285, 355), (195, 355)], label="F5a: KQ đối sánh,\nảnh đối ứng & cảnh báo", label_pos=(285, 396), font_size=10)
    svg.ortho_arrow([(110, 402), (110, 590), (375, 590)], label="F2b: Biển số sửa tay & lý do sửa", label_pos=(250, 572), font_size=10)
    svg.ortho_arrow([(375, 628), (72, 628), (72, 402)], label="F5b: Xác nhận cập nhật & tái đối sánh", label_pos=(242, 646), font_size=10)

    # Store flows
    svg.ortho_arrow([(845, 515), (710, 515), (710, 288), (635, 288)], label="DS xe đang trong bãi", label_pos=(735, 268), font_size=10)
    svg.ortho_arrow([(845, 114), (778, 114), (778, 412), (635, 412)], arrow_end=True)
    svg.ortho_arrow([(845, 191), (792, 191), (792, 424), (635, 424)], arrow_end=True)
    svg.ortho_arrow([(845, 271), (758, 271), (758, 436), (635, 436)], arrow_end=True)
    svg.ortho_arrow([(845, 351), (742, 351), (742, 448), (635, 448)], label="Đọc cổng, loại xe,\nxe ĐK & DS đen", label_pos=(738, 326), font_size=10)
    svg.ortho_arrow([(635, 464), (812, 464), (812, 434), (845, 434)], label="Trigger cập nhật chỗ & EV", label_pos=(740, 464), font_size=10)
    svg.ortho_arrow([(635, 486), (742, 486), (742, 526), (845, 526)], label="sp_GhiNhanVaDoiSanhVaoRa", label_pos=(745, 502), bidir=True, font_size=10)

    svg.ortho_arrow([(635, 614), (845, 614)], label="Ghi vết sp_SuaBienSoThuCong", label_pos=(740, 632), font_size=10)
    svg.ortho_arrow([(635, 576), (778, 576), (778, 538), (845, 538)], label="Đồng bộ BienSoChinhThuc", label_pos=(742, 566), font_size=10)
    return svg


def build_hinh_3_5d() -> SvgBuilder:
    svg = SvgBuilder(
        1080,
        700,
        "HÌNH 3.5d. SƠ ĐỒ LUỒNG DỮ LIỆU MỨC 2 - NHÁNH 4: TRA CỨU, THỐNG KÊ PCCC & THỰC NGHIỆM OCR",
        "Phân rã Tiến trình 4 (Bảo toàn luồng cha F3, F6, F8, F10 và các kho dữ liệu D1..D5, D7, D8)",
    )
    svg.gane_sarson_external(25, 125, 170, 76, ["NHÂN VIÊN", "TRỰC CỔNG"], font_size=12)
    svg.gane_sarson_external(25, 435, 170, 76, ["CÁN BỘ", "AN NINH PCCC"], font_size=12)

    svg.gane_sarson_process(385, 95, 255, 96, "4.1", ["Tra cứu nhật ký đa năng,", "tìm mờ Levenshtein & xuất CSV"], font_size=12)
    svg.gane_sarson_process(385, 238, 255, 96, "4.2", ["Thống kê khung giờ quá tải 24h", "& cảnh báo mật độ PCCC"], font_size=12)
    svg.gane_sarson_process(385, 382, 255, 96, "4.3", ["Phát hiện xe lưu trú quá hạn", "& truy xuất hậu kiểm sửa tay"], font_size=12)
    svg.gane_sarson_process(385, 526, 255, 96, "4.4", ["Kiểm thử lô 15 ảnh mẫu &", "thống kê sai số OCR theo ảnh"], font_size=12)

    stores = [
        ("D7", "NhatKyVaoRa", 118),
        ("D2", "KhuVucBaiXe", 248),
        ("D3", "CongKiemSoat", 332),
        ("D1", "LoaiPhuongTien", 408),
        ("D5", "PhuongTienDangKy", 484),
        ("D4", "NhanVien", 558),
        ("D8", "LichSuSuaBienSo", 632),
    ]
    for sid, sname, sy in stores:
        svg.gane_sarson_store(845, sy, 205, 38, sid, sname)

    # Guard F3 & F6
    svg.ortho_arrow([(195, 140), (385, 140)], label="F3: Từ khóa & bộ lọc", label_pos=(290, 120), font_size=10)
    svg.ortho_arrow([(385, 174), (195, 174)], label="F6: Bảng nhật ký & chi tiết", label_pos=(290, 193), font_size=10)

    # An ninh PCCC F8 & F10
    svg.ortho_arrow([(95, 435), (95, 268), (385, 268)], label="F8a: Ngày & ngưỡng/giờ", label_pos=(268, 255), font_size=10)
    svg.ortho_arrow([(385, 304), (132, 304), (132, 435)], label="F10a: Biểu đồ 24h & PCCC", label_pos=(268, 318), font_size=10)
    svg.ortho_arrow([(165, 435), (165, 220), (385, 220), (385, 185)], label="Xuất tệp CSV", label_pos=(275, 233), bidir=True, font_size=10)

    svg.ortho_arrow([(195, 452), (385, 452)], label="F8b: Giờ quá hạn /\nlọc vết sửa tay", label_pos=(290, 426), font_size=10)
    svg.ortho_arrow([(385, 482), (195, 482)], label="F10b: DS quá hạn,\nbất thường & Audit", label_pos=(290, 506), font_size=10)

    svg.ortho_arrow([(115, 511), (115, 560), (385, 560)], label="F8c: Bật/tắt Tiền xử lý, FSM", label_pos=(268, 546), font_size=10)
    svg.ortho_arrow([(385, 598), (72, 598), (72, 511)], label="F10c: KQ 15 ảnh mẫu & CER", label_pos=(265, 616), font_size=10)

    # Data Store Reads
    svg.ortho_arrow([(845, 137), (640, 137)], label="sp_TraCuuNhatKyDaNang", label_pos=(742, 118), font_size=10)
    svg.ortho_arrow([(845, 150), (705, 150), (705, 574), (640, 574)], arrow_end=True)
    svg.ortho_arrow([(705, 286), (640, 286)], arrow_end=True)
    svg.ortho_arrow([(705, 415), (640, 415)], arrow_end=True)
    svg.ortho_arrow([(845, 267), (745, 267), (745, 308), (640, 308)], label="Đọc sức chứa & số xe điện", label_pos=(742, 322), font_size=10)
    svg.ortho_arrow([(845, 351), (770, 351), (770, 162), (640, 162)], arrow_end=True)
    svg.ortho_arrow([(845, 427), (770, 427), (770, 351)], arrow_end=False)
    svg.ortho_arrow([(845, 503), (788, 503), (788, 438), (640, 438)], label="Chủ xe & SĐT liên hệ", label_pos=(716, 449), font_size=9.5)
    svg.ortho_arrow([(845, 577), (770, 577), (770, 427)], arrow_end=False)
    svg.ortho_arrow([(845, 651), (730, 651), (730, 468), (640, 468)], label="LichSuSuaBienSo_DS", label_pos=(788, 665), font_size=10)
    return svg


def build_hinh_3_6_cdm_merise() -> SvgBuilder:
    svg = SvgBuilder(
        1080,
        890,
        "HÌNH 3.6. MÔ HÌNH DỮ LIỆU QUAN NIỆM (CONCEPTUAL DATA MODEL - CHUẨN MERISE NTU)",
        "08 thực thể chữ nhật in hoa gạch chân khóa chính, 10 mối kết hợp hình bầu dục và bản số (min, max)",
    )

    # Top Row Entities (x=28, 440, 844; width=204..208)
    h_kv = svg.merise_entity(
        28,
        96,
        204,
        "KHU_VUC_BAI_XE",
        "MaKhuVuc",
        ["TenKhuVuc", "SucChuaQuyDoi", "GioiHanXeDienPCCC", "SoChoDangChiem", "SoXeDienDangDo", "TrangThaiKhuVuc"],
        font_size=11,
    )
    h_cong = svg.merise_entity(
        438,
        96,
        204,
        "CONG_KIEM_SOAT",
        "MaCong",
        ["TenCong", "HuongLan", "DiaChiLuonCamera", "TrangThaiHoatDong"],
        font_size=11,
    )
    h_lpt = svg.merise_entity(
        848,
        96,
        204,
        "LOAI_PHUONG_TIEN",
        "MaLoaiPT",
        ["TenLoaiPT", "SoDongBienMacDinh", "HeSoChiemCho", "MoTa"],
        font_size=11,
    )

    # Middle Row Entities
    h_nv = svg.merise_entity(
        28,
        395,
        204,
        "NHAN_VIEN",
        "MaNV",
        ["HoTen", "DienThoai", "Email", "TenDangNhap", "MatKhauBam", "VaiTro", "TrangThaiLamViec"],
        font_size=11,
    )
    h_nk = svg.merise_entity(
        422,
        355,
        236,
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
        font_size=11,
    )
    h_pt = svg.merise_entity(
        848,
        375,
        204,
        "PHUONG_TIEN_DANG_KY",
        "MaPT",
        [
            "BienSoDangKy, DinhDangBien",
            "HoTenNguoiDangKy",
            "MaSoDinhDanh, DienThoaiLienHe",
            "MauSacDangKy, NhanHieuXe",
            "LoaiNhienLieu, NgayHieuLuc",
            "NgayHetHan, TrangThaiDangKy",
        ],
        font_size=11,
    )

    # Bottom Row Entities
    h_dsd = svg.merise_entity(
        28,
        710,
        204,
        "DANH_SACH_DEN",
        "MaDSDen",
        ["BienSoCanhBao", "MucDoCanhBao", "LyDoDuaVao", "NgayCapNhat", "DangKichHoat"],
        font_size=11,
    )
    h_ls = svg.merise_entity(
        438,
        710,
        204,
        "LICH_SU_SUA_BIEN_SO",
        "MaLichSuSua",
        ["BienSoTruocSua", "BienSoSauSua", "LyDoSua", "ThoiGianSua", "ThoiGianThaoTacGiay"],
        font_size=11,
    )

    # 10 Merise Oval Associations + Connectors + Cardinalities (spaced cleanly from borders)
    # A1: KHU_VUC_BAI_XE (0,n) --- Thuộc khu vực --- (1,1) CONG_KIEM_SOAT
    svg.merise_assoc(335, 152, 54, 21, "Thuộc\nkhu vực")
    svg.ortho_arrow([(232, 152), (281, 152)], label="(0,n)", label_pos=(256, 132), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(389, 152), (438, 152)], label="(1,1)", label_pos=(414, 132), arrow_end=False, pill_border=False, font_size=10)

    # A2: CONG_KIEM_SOAT (0,n) --- Ghi nhận tại cổng --- (1,1) NHAT_KY_VAO_RA
    svg.merise_assoc(540, 274, 62, 21, "Ghi nhận\ntại cổng")
    svg.ortho_arrow([(540, 96 + h_cong), (540, 253)], label="(0,n)", label_pos=(566, 232), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(540, 295), (540, 355)], label="(1,1)", label_pos=(566, 330), arrow_end=False, pill_border=False, font_size=10)

    # A3: LOAI_PHUONG_TIEN (0,n) --- Phân loại ĐK --- (1,1) PHUONG_TIEN_DANG_KY
    svg.merise_assoc(950, 286, 58, 21, "Phân loại\nđăng ký")
    svg.ortho_arrow([(950, 96 + h_lpt), (950, 265)], label="(0,n)", label_pos=(976, 240), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(950, 307), (950, 375)], label="(1,1)", label_pos=(976, 348), arrow_end=False, pill_border=False, font_size=10)

    # A4: LOAI_PHUONG_TIEN (0,n) --- Nhận diện loại xe --- (1,1) NHAT_KY_VAO_RA
    svg.merise_assoc(752, 258, 62, 21, "Nhận diện\nloại xe")
    svg.ortho_arrow([(848, 175), (752, 175), (752, 237)], label="(0,n)", label_pos=(816, 156), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(752, 279), (752, 392), (658, 392)], label="(1,1)", label_pos=(692, 374), arrow_end=False, pill_border=False, font_size=10)

    # A5: NHAT_KY_VAO_RA (0,1) --- Đối chiếu xe nội bộ --- (0,n) PHUONG_TIEN_DANG_KY
    svg.merise_assoc(753, 475, 54, 21, "Đối chiếu\nxe nội bộ")
    svg.ortho_arrow([(658, 475), (699, 475)], label="(0,1)", label_pos=(678, 455), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(807, 475), (848, 475)], label="(0,n)", label_pos=(828, 455), arrow_end=False, pill_border=False, font_size=10)

    # A6: Reflexive on NHAT_KY_VAO_RA: Đối sánh vào - ra (0,1) / (0,1)
    svg.merise_assoc(762, 616, 60, 21, "Đối sánh\nvào - ra")
    svg.ortho_arrow(
        [(658, 512), (762, 512), (762, 595)],
        label="Lượt vào (0,1)",
        label_pos=(716, 530),
        arrow_end=False,
        pill_border=False,
        font_size=10,
    )
    svg.ortho_arrow(
        [(702, 616), (618, 616), (618, 355 + h_nk)],
        label="Lượt ra (0,1)",
        label_pos=(658, 636),
        arrow_end=False,
        pill_border=False,
        font_size=10,
    )

    # A7: NHAN_VIEN (0,n) --- Trực ca kiểm soát --- (1,1) NHAT_KY_VAO_RA
    svg.merise_assoc(327, 468, 54, 21, "Trực ca\nkiểm soát")
    svg.ortho_arrow([(232, 468), (273, 468)], label="(0,n)", label_pos=(252, 448), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(381, 468), (422, 468)], label="(1,1)", label_pos=(402, 448), arrow_end=False, pill_border=False, font_size=10)

    # A8: NHAN_VIEN (0,n) --- Lập cảnh báo --- (1,1) DANH_SACH_DEN
    svg.merise_assoc(130, 642, 58, 21, "Lập\ncảnh báo")
    svg.ortho_arrow([(130, 395 + h_nv), (130, 621)], label="(0,n)", label_pos=(156, 598), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(130, 663), (130, 710)], label="(1,1)", label_pos=(156, 688), arrow_end=False, pill_border=False, font_size=10)

    # A9: NHAT_KY_VAO_RA (0,n) --- Ghi vết chỉnh sửa --- (1,1) LICH_SU_SUA_BIEN_SO
    svg.merise_assoc(525, 645, 60, 21, "Ghi vết\nchỉnh sửa")
    svg.ortho_arrow([(525, 355 + h_nk), (525, 624)], label="(0,n)", label_pos=(498, 600), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(525, 666), (525, 710)], label="(1,1)", label_pos=(498, 690), arrow_end=False, pill_border=False, font_size=10)

    # A10: NHAN_VIEN (0,n) --- Thực hiện sửa tay --- (1,1) LICH_SU_SUA_BIEN_SO
    svg.merise_assoc(335, 772, 56, 21, "Thực hiện\nsửa tay")
    svg.ortho_arrow([(208, 395 + h_nv), (208, 600), (258, 600), (258, 772), (279, 772)], label="(0,n)", label_pos=(236, 584), arrow_end=False, pill_border=False, font_size=10)
    svg.ortho_arrow([(391, 772), (438, 772)], label="(1,1)", label_pos=(414, 752), arrow_end=False, pill_border=False, font_size=10)

    _ = (h_kv, h_dsd, h_ls, h_pt)
    return svg


def build_hinh_3_7_erd_vatly() -> SvgBuilder:
    svg = SvgBuilder(
        1076,
        965,
        "HÌNH 3.7. LƯỢC ĐỒ QUAN HỆ VẬT LÝ (PHYSICAL ERD - MS SQL SERVER 2025: DB_NhanDienBienSo)",
        "08 bảng chuẩn 3NF/BCNF, kiểu dữ liệu T-SQL chính xác, khóa chính [PK], khóa ngoại [FK] và 10 liên kết key - ∞",
    )

    # Left Column Tables (x=30, w=282)
    _, y_kv = svg.ssms_table(
        30,
        56,
        282,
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
        30,
        320,
        282,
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
        30,
        625,
        282,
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

    # Center Column Tables (x=388, w=298)
    _, y_cong = svg.ssms_table(
        388,
        56,
        298,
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
        388,
        262,
        298,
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
        388,
        724,
        298,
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

    # Right Column Tables (x=762, w=282)
    _, y_lpt = svg.ssms_table(
        762,
        56,
        282,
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
        762,
        355,
        282,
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

    # 10 Authentic SSMS Key - Infinity Foreign-Key Connectors (zero legend box, clean orthogonal channels)
    svg.fk_crows_foot([(312, y_kv["MaKhuVuc"]), (350, y_kv["MaKhuVuc"]), (350, y_cong["MaKhuVuc"]), (388, y_cong["MaKhuVuc"])], "R", "L")
    svg.fk_crows_foot([(388, y_cong["MaCong"]), (368, y_cong["MaCong"]), (368, y_nk["MaCong"]), (388, y_nk["MaCong"])], "L", "L")
    svg.fk_crows_foot([(312, y_nv["MaNV"]), (346, y_nv["MaNV"]), (346, y_nk["MaNVTruc"]), (388, y_nk["MaNVTruc"])], "R", "L")
    svg.fk_crows_foot([(30, y_nv["MaNV"]), (14, y_nv["MaNV"]), (14, y_dsd["MaNVTao"]), (30, y_dsd["MaNVTao"])], "L", "L")
    svg.fk_crows_foot([(312, y_nv["MaNV"] + 7), (334, y_nv["MaNV"] + 7), (334, y_ls["MaNVSua"]), (388, y_ls["MaNVSua"])], "R", "L")
    svg.fk_crows_foot([(388, y_nk["MaNhatKy"]), (372, y_nk["MaNhatKy"]), (372, y_ls["MaNhatKy"]), (388, y_ls["MaNhatKy"])], "L", "L")
    svg.fk_crows_foot([(686, y_nk["MaNhatKy"]), (706, y_nk["MaNhatKy"]), (706, y_nk["MaLuotVaoLienKet"]), (686, y_nk["MaLuotVaoLienKet"])], "R", "R")
    svg.fk_crows_foot([(762, y_lpt["MaLoaiPT"]), (726, y_lpt["MaLoaiPT"]), (726, y_nk["MaLoaiPT"]), (686, y_nk["MaLoaiPT"])], "L", "R")
    svg.fk_crows_foot([(1044, y_lpt["MaLoaiPT"]), (1060, y_lpt["MaLoaiPT"]), (1060, y_pt["MaLoaiPT"]), (1044, y_pt["MaLoaiPT"])], "R", "R")
    svg.fk_crows_foot([(762, y_pt["MaPT"]), (742, y_pt["MaPT"]), (742, y_nk["MaPTDangKy"]), (686, y_nk["MaPTDangKy"])], "L", "R")

    return svg


# ==============================================================================
# RENDERING, DOM COLLISION CHECK & PILLOW 300-DPI TIGHT AUTO-CROP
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


def tight_autocrop_bw(raw_png_bytes: bytes, out_path: Path, pad: int = 24) -> Tuple[int, int, int]:
    from io import BytesIO

    img = Image.open(BytesIO(raw_png_bytes)).convert("L")
    bg = Image.new("L", img.size, 255)
    diff = ImageChops.difference(img, bg)
    bbox = diff.getbbox()
    if bbox:
        cropped = img.crop(bbox)
    else:
        cropped = img

    cw, ch = cropped.size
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
                    "width": builder.width + 40,
                    "height": builder.height + 40,
                    "deviceScaleFactor": 2,
                    "mobile": False,
                },
            )
            cdp.call("Page.navigate", {"url": html_file.as_uri()})
            # Wait until document readyState === 'complete' and fonts are ready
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
            w, h, sz = tight_autocrop_bw(png_bytes, out_path, pad=24)
            if not (1600 <= w <= 2200) or sz <= 25 * 1024:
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
