"""Modo de demonstração: área de trabalho simulada e entrada falsa.

Permite testar a página e o protocolo em qualquer sistema
(`python server.py --demo`), sem mexer em mouse e teclado de verdade.
A tela desenhada é genérica (não imita nenhum sistema operacional).
"""
from __future__ import annotations

import io
import logging
import textwrap
import time
import zlib
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

log = logging.getLogger("acesso")
W, H = 1600, 900

_FONT_FILES = (
    "segoeui.ttf", "arial.ttf",  # Windows
    "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "DejaVuSans.ttf",
)
_MONO_FILES = (
    "consola.ttf", "cour.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "DejaVuSansMono.ttf",
)


def _font(files, size):
    for f in files:
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


UI = _font(_FONT_FILES, 17)
UI_SMALL = _font(_FONT_FILES, 14)
UI_TITLE = _font(_FONT_FILES, 15)
MONO = _font(_MONO_FILES, 16)


def _wallpaper() -> Image.Image:
    top, bottom = (14, 58, 92), (32, 118, 140)
    grad = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        grad.putpixel((0, y), tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    img = grad.resize((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([W - 620, -260, W + 260, 560], fill=(255, 255, 255, 18))
    d.ellipse([-300, H - 420, 520, H + 360], fill=(255, 255, 255, 12))
    return img


_BG = _wallpaper()


class DemoState:
    def __init__(self) -> None:
        self.cursor = (W // 2 + 120, H // 2 + 40)
        self.events: list[str] = []
        self.typed = "Lista de hoje:\n- revisar o deploy\n- responder o cliente\n"

    def add(self, event: str) -> None:
        self.events = (self.events + [event])[-11:]
        log.info("[demo] %s", event)


def _window(d: ImageDraw.ImageDraw, box, title, dark):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 + 6, y0 + 10, x1 + 6, y1 + 14], 12, fill=(0, 0, 0, 70))
    body = (24, 27, 33) if dark else (250, 250, 247)
    bar = (38, 42, 50) if dark else (232, 234, 237)
    d.rounded_rectangle(box, 12, fill=body)
    d.rounded_rectangle([x0, y0, x1, y0 + 40], 12, fill=bar)
    d.rectangle([x0, y0 + 28, x1, y0 + 40], fill=bar)
    d.text((x0 + 18, y0 + 11), title, font=UI_TITLE,
           fill=(220, 224, 230) if dark else (40, 44, 52))
    for i, c in enumerate(((120, 126, 136), (120, 126, 136), (232, 80, 70))):
        cx = x1 - 24 - i * 26
        d.ellipse([cx - 6, y0 + 14, cx + 6, y0 + 26], fill=c)


class DemoCapture:
    def __init__(self, state: DemoState) -> None:
        self.state = state
        self.executor = ThreadPoolExecutor(max_workers=1)

    def monitors(self) -> list[dict]:
        m = {"left": 0, "top": 0, "width": W, "height": H}
        return [{"index": 0, **m}, {"index": 1, **m}]

    def render(self) -> Image.Image:
        img = _BG.copy()
        d = ImageDraw.Draw(img, "RGBA")

        # Ícones da área de trabalho
        for i, (name, color) in enumerate((("Projetos", (255, 196, 64)),
                                           ("Documentos", (96, 170, 255)),
                                           ("Lixeira", (190, 200, 210)))):
            y = 40 + i * 120
            d.rounded_rectangle([46, y, 110, y + 64], 14, fill=color)
            d.rounded_rectangle([46, y, 110, y + 22], 14, fill=tuple(min(255, c + 30) for c in color))
            d.text((78, y + 80), name, font=UI_SMALL, fill="white", anchor="mm")

        # Janela: terminal com o registro do servidor
        _window(d, (230, 70, 1010, 560), "Terminal: acesso-remoto", dark=True)
        lines = ["> python server.py",
                 "Servidor iniciado na porta 8765",
                 "Conectado: 100.101.102.103 (Tailscale)", ""]
        lines += self.state.events
        for i, line in enumerate(lines[-19:]):
            color = (120, 220, 150) if line.startswith(">") else (205, 212, 222)
            d.text((254, 128 + i * 22), line[:76], font=MONO, fill=color)

        # Janela: bloco de notas com o texto digitado
        _window(d, (1060, 300, 1530, 720), "Notas", dark=False)
        y = 360
        for para in self.state.typed.split("\n")[-12:]:
            for line in textwrap.wrap(para, 42) or [""]:
                d.text((1084, y), line, font=UI, fill=(40, 44, 52))
                y += 26
        if int(time.time() * 2) % 2:
            d.rectangle([1084, y + 2, 1086, y + 22], fill=(40, 44, 52))

        # Barra de tarefas
        d.rectangle([0, H - 60, W, H], fill=(12, 18, 26, 215))
        icons = ((255, 196, 64), (96, 170, 255), (232, 80, 70), (120, 220, 150), (200, 160, 255))
        for i, c in enumerate(icons):
            x = W // 2 - 140 + i * 60
            d.rounded_rectangle([x, H - 48, x + 36, H - 12], 9, fill=c)
        d.text((W - 30, H - 40), time.strftime("%H:%M"), font=UI, fill="white", anchor="ra")
        d.text((W - 30, H - 20), "modo demo", font=UI_SMALL, fill=(170, 185, 200), anchor="ra")

        # Cursor
        cx, cy = self.state.cursor
        arrow = [(cx, cy), (cx, cy + 26), (cx + 7, cy + 20), (cx + 12, cy + 31),
                 (cx + 17, cy + 29), (cx + 12, cy + 18), (cx + 21, cy + 18)]
        d.polygon(arrow, fill="white", outline="black")
        return img

    def grab(self, index, max_width, quality, prev_sig):
        img = self.render()
        if max_width and img.width > max_width:
            img = img.resize((max_width, round(H * max_width / W)), Image.BILINEAR)
        raw = img.tobytes()
        sig = (index, max_width, quality, zlib.crc32(raw))
        if sig == prev_sig:
            return sig, None
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality)
        return sig, buf.getvalue()


class DemoInput:
    def __init__(self, state: DemoState) -> None:
        self.state = state

    def move(self, geom, x, y):
        self.state.cursor = (int(x * W), int(y * H))

    def button(self, button, down):
        name = {0: "esquerdo", 1: "meio", 2: "direito"}.get(button, str(button))
        if down:
            self.state.add(f"clique {name} em {self.state.cursor}")

    def wheel(self, dx, dy):
        self.state.add(f"rolagem dy={dy}")

    def key(self, code, down):
        if down:
            self.state.add(f"tecla {code}")

    def text(self, s):
        self.state.typed += s
        self.state.add(f"texto recebido: {s[:40]!r}")
