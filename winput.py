"""Mouse e teclado no Windows via SendInput (ctypes, sem dependências).

O teclado é enviado por scan code (posição física da tecla), então o
layout configurado no Windows (ex.: ABNT2) decide o caractere, como se
você estivesse digitando no teclado do próprio PC.
"""
from __future__ import annotations

import ctypes
import logging
from ctypes import wintypes

log = logging.getLogger("acesso")

user32 = ctypes.WinDLL("user32", use_last_error=True)
ULONG_PTR = ctypes.c_size_t

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_XDOWN = 0x0080
MOUSEEVENTF_XUP = 0x0100
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_HWHEEL = 0x1000

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008


class MOUSEINPUT(ctypes.Structure):
    _fields_ = (("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ULONG_PTR))


class KEYBDINPUT(ctypes.Structure):
    _fields_ = (("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR))


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = (("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD),
                ("wParamH", wintypes.WORD))


class _INPUTUNION(ctypes.Union):
    _fields_ = (("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT))


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = (("type", wintypes.DWORD), ("u", _INPUTUNION))


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)
user32.SetCursorPos.restype = wintypes.BOOL


def enable_dpi_awareness() -> None:
    """Faz o Windows usar pixels reais, para o clique cair no lugar certo."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


# KeyboardEvent.code do navegador -> (scan code, tecla estendida)
SCAN: dict[str, tuple[int, bool]] = {}
for _i, _c in enumerate("1234567890"):
    SCAN[f"Digit{_c}"] = (0x02 + _i, False)
for _row, _start in (("QWERTYUIOP", 0x10), ("ASDFGHJKL", 0x1E), ("ZXCVBNM", 0x2C)):
    for _i, _c in enumerate(_row):
        SCAN[f"Key{_c}"] = (_start + _i, False)
for _i in range(10):
    SCAN[f"F{_i + 1}"] = (0x3B + _i, False)
SCAN.update({
    "F11": (0x57, False), "F12": (0x58, False),
    "F13": (0x64, False), "F14": (0x65, False), "F15": (0x66, False), "F16": (0x67, False),
    "F17": (0x68, False), "F18": (0x69, False), "F19": (0x6A, False), "F20": (0x6B, False),
    "F21": (0x6C, False), "F22": (0x6D, False), "F23": (0x6E, False), "F24": (0x76, False),
    "Escape": (0x01, False), "Minus": (0x0C, False), "Equal": (0x0D, False),
    "Backspace": (0x0E, False), "Tab": (0x0F, False),
    "BracketLeft": (0x1A, False), "BracketRight": (0x1B, False), "Enter": (0x1C, False),
    "ControlLeft": (0x1D, False), "Semicolon": (0x27, False), "Quote": (0x28, False),
    "Backquote": (0x29, False), "ShiftLeft": (0x2A, False), "Backslash": (0x2B, False),
    "Comma": (0x33, False), "Period": (0x34, False), "Slash": (0x35, False),
    "ShiftRight": (0x36, False), "NumpadMultiply": (0x37, False), "AltLeft": (0x38, False),
    "Space": (0x39, False), "CapsLock": (0x3A, False), "ScrollLock": (0x46, False),
    "Numpad7": (0x47, False), "Numpad8": (0x48, False), "Numpad9": (0x49, False),
    "NumpadSubtract": (0x4A, False), "Numpad4": (0x4B, False), "Numpad5": (0x4C, False),
    "Numpad6": (0x4D, False), "NumpadAdd": (0x4E, False), "Numpad1": (0x4F, False),
    "Numpad2": (0x50, False), "Numpad3": (0x51, False), "Numpad0": (0x52, False),
    "NumpadDecimal": (0x53, False), "IntlBackslash": (0x56, False),
    "IntlRo": (0x73, False),        # tecla "/?" do ABNT2
    "NumpadComma": (0x7E, False),   # tecla "." do teclado numérico ABNT2
    # Teclas estendidas (prefixo E0)
    "NumpadEnter": (0x1C, True), "ControlRight": (0x1D, True), "NumpadDivide": (0x35, True),
    "AltRight": (0x38, True), "Home": (0x47, True), "ArrowUp": (0x48, True),
    "PageUp": (0x49, True), "ArrowLeft": (0x4B, True), "ArrowRight": (0x4D, True),
    "End": (0x4F, True), "ArrowDown": (0x50, True), "PageDown": (0x51, True),
    "Insert": (0x52, True), "Delete": (0x53, True), "MetaLeft": (0x5B, True),
    "MetaRight": (0x5C, True), "OSLeft": (0x5B, True), "OSRight": (0x5C, True),
    "ContextMenu": (0x5D, True),
})

# Teclas que funcionam melhor por código virtual (VK) do que por scan code.
VK: dict[str, tuple[int, bool]] = {
    "PrintScreen": (0x2C, True), "NumLock": (0x90, True), "Pause": (0x13, False),
    "AudioVolumeMute": (0xAD, True), "AudioVolumeDown": (0xAE, True),
    "AudioVolumeUp": (0xAF, True), "MediaTrackNext": (0xB0, True),
    "MediaTrackPrevious": (0xB1, True), "MediaStop": (0xB2, True),
    "MediaPlayPause": (0xB3, True),
}

_BUTTONS = {
    0: (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, 0),
    1: (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP, 0),
    2: (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, 0),
    3: (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, 1),  # botão "voltar"
    4: (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, 2),  # botão "avançar"
}


def _send(*inputs: INPUT) -> None:
    arr = (INPUT * len(inputs))(*inputs)
    if user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT)) != len(inputs):
        log.debug("SendInput bloqueado (erro %s)", ctypes.get_last_error())


def _mouse(flags: int, data: int = 0) -> INPUT:
    return INPUT(type=INPUT_MOUSE,
                 mi=MOUSEINPUT(0, 0, data & 0xFFFFFFFF, flags, 0, 0))


def _key(vk: int, scan: int, flags: int) -> INPUT:
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, scan, flags, 0, 0))


class WinInput:
    def move(self, geom: dict, x: float, y: float) -> None:
        px = geom["left"] + min(geom["width"] - 1, int(x * geom["width"]))
        py = geom["top"] + min(geom["height"] - 1, int(y * geom["height"]))
        user32.SetCursorPos(px, py)

    def button(self, button: int, down: bool) -> None:
        if button not in _BUTTONS:
            return
        down_flag, up_flag, data = _BUTTONS[button]
        _send(_mouse(down_flag if down else up_flag, data))

    def wheel(self, dx: int, dy: int) -> None:
        if dy:
            _send(_mouse(MOUSEEVENTF_WHEEL, dy))
        if dx:
            _send(_mouse(MOUSEEVENTF_HWHEEL, dx))

    def key(self, code: str, down: bool) -> None:
        up = 0 if down else KEYEVENTF_KEYUP
        if code in SCAN:
            scan, ext = SCAN[code]
            flags = KEYEVENTF_SCANCODE | up | (KEYEVENTF_EXTENDEDKEY if ext else 0)
            _send(_key(0, scan, flags))
        elif code in VK:
            vk, ext = VK[code]
            _send(_key(vk, 0, up | (KEYEVENTF_EXTENDEDKEY if ext else 0)))
        else:
            log.debug("Tecla desconhecida: %s", code)

    def text(self, s: str) -> None:
        """Digita texto Unicode (acentos, emoji etc.), independente do layout."""
        events: list[INPUT] = []
        for ch in s.replace("\r\n", "\n"):
            if ch == "\n":
                events += [_key(0, 0x1C, KEYEVENTF_SCANCODE),
                           _key(0, 0x1C, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP)]
                continue
            data = ch.encode("utf-16-le")
            for i in range(0, len(data), 2):
                unit = int.from_bytes(data[i:i + 2], "little")
                events += [_key(0, unit, KEYEVENTF_UNICODE),
                           _key(0, unit, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP)]
        for i in range(0, len(events), 200):
            _send(*events[i:i + 200])
