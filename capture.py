"""Captura de tela com mss, codificada em JPEG.

Todo uso do mss acontece numa única thread (o executor desta classe),
porque os objetos do mss não podem ser compartilhados entre threads.
"""
from __future__ import annotations

import io
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

import mss
from PIL import Image


class ScreenCapture:
    def __init__(self) -> None:
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="captura")
        self._local = threading.local()

    def _sct(self):
        sct = getattr(self._local, "sct", None)
        if sct is None:
            sct = self._local.sct = mss.mss()
        return sct

    def monitors(self) -> list[dict]:
        """Índice 0 = todos os monitores juntos; 1..N = cada monitor."""
        return [
            {"index": i, "left": m["left"], "top": m["top"],
             "width": m["width"], "height": m["height"]}
            for i, m in enumerate(self._sct().monitors)
        ]

    def grab(self, index: int, max_width: int, quality: int, prev_sig):
        """Retorna (assinatura, jpeg). jpeg é None se a tela não mudou."""
        sct = self._sct()
        mons = sct.monitors
        if not 0 <= index < len(mons):
            index = 1 if len(mons) > 1 else 0
        shot = sct.grab(mons[index])
        sig = (index, max_width, quality, shot.size, zlib.crc32(shot.raw))
        if sig == prev_sig:
            return sig, None

        img = Image.frombuffer("RGB", shot.size, bytes(shot.raw), "raw", "BGRX", 0, 1)
        if max_width and img.width > max_width:
            height = round(img.height * max_width / img.width)
            img = img.resize((max_width, height), Image.BILINEAR)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality)
        return sig, buf.getvalue()
