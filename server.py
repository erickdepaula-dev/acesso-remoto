#!/usr/bin/env python3
"""Acesso Remoto: servidor que roda no PC de casa (Windows).

Serve a página web, transmite a tela em JPEG por WebSocket e recebe
mouse e teclado do navegador. Feito para ser acessado só pela rede do
Tailscale: conexões de fora das redes permitidas são recusadas.

Uso:
    python server.py --set-password   # define a senha (uma vez)
    python server.py                  # inicia o servidor
    python server.py --demo           # modo de teste, sem Windows
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import hashlib
import hmac
import ipaddress
import json
import logging
import secrets
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from aiohttp import WSMsgType, web

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
CONFIG_PATH = BASE_DIR / "config.json"
LOG_PATH = BASE_DIR / "servidor.log"
COOKIE = "sid"

DEFAULT_CONFIG = {
    "port": 8765,
    # None = todas as interfaces. O filtro de IP abaixo é quem limita o acesso.
    "host": None,
    # Tailscale (IPv4 e IPv6) e a própria máquina (usado pelo "tailscale serve").
    "allowed_networks": [
        "100.64.0.0/10",
        "fd7a:115c:a1e0::/48",
        "127.0.0.0/8",
        "::1/128",
    ],
    "session_hours": 12,
}

# Predefinições de qualidade: largura máxima (0 = original), qualidade JPEG, fps.
QUALITY = {
    "baixa": {"max_width": 1280, "jpeg": 45, "fps": 10},
    "media": {"max_width": 1600, "jpeg": 65, "fps": 15},
    "alta": {"max_width": 0, "jpeg": 80, "fps": 20},
}

MAX_TEXT = 10_000
log = logging.getLogger("acesso")


# --------------------------------------------------------------------------
# Configuração e senha
# --------------------------------------------------------------------------

def setup_logging() -> None:
    handlers: list[logging.Handler] = [
        RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    ]
    if sys.stderr:  # pythonw.exe não tem console
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        cfg.update(json.loads(CONFIG_PATH.read_text("utf-8")))
    return cfg


def save_config(cfg: dict) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), "utf-8")


SCRYPT = {"n": 2**14, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024}


def hash_password(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT).hex()


def verify_password(cfg: dict, password: str) -> bool:
    if not cfg.get("password_hash") or not cfg.get("password_salt"):
        return False
    digest = hash_password(password, bytes.fromhex(cfg["password_salt"]))
    return hmac.compare_digest(digest, cfg["password_hash"])


def set_password_interactive() -> None:
    cfg = load_config()
    while True:
        pw = getpass.getpass("Nova senha (mínimo 10 caracteres): ")
        if len(pw) < 10:
            print("Senha muito curta, tente de novo.")
            continue
        if pw != getpass.getpass("Repita a senha: "):
            print("As senhas não conferem, tente de novo.")
            continue
        break
    salt = secrets.token_bytes(16)
    cfg["password_salt"] = salt.hex()
    cfg["password_hash"] = hash_password(pw, salt)
    save_config(cfg)
    print(f"Senha salva em {CONFIG_PATH}")


# --------------------------------------------------------------------------
# Sessões, limite de tentativas e filtro de rede
# --------------------------------------------------------------------------

class Sessions:
    def __init__(self, hours: float):
        self.ttl = hours * 3600
        self._tokens: dict[str, float] = {}

    def create(self) -> str:
        token = secrets.token_urlsafe(32)
        self._tokens[token] = time.monotonic() + self.ttl
        return token

    def valid(self, token: str | None) -> bool:
        expires = self._tokens.get(token or "")
        if expires is None:
            return False
        if expires < time.monotonic():
            del self._tokens[token]
            return False
        return True

    def revoke(self, token: str | None) -> None:
        self._tokens.pop(token or "", None)


class LoginLimiter:
    """Bloqueia um IP após 5 senhas erradas em 5 minutos."""

    WINDOW = 300
    MAX_FAILS = 5

    def __init__(self) -> None:
        self._fails: dict[str, list[float]] = {}

    def blocked(self, ip: str) -> bool:
        now = time.monotonic()
        recent = [t for t in self._fails.get(ip, []) if now - t < self.WINDOW]
        self._fails[ip] = recent
        return len(recent) >= self.MAX_FAILS

    def fail(self, ip: str) -> None:
        self._fails.setdefault(ip, []).append(time.monotonic())

    def reset(self, ip: str) -> None:
        self._fails.pop(ip, None)


def ip_allowed(remote: str | None, networks) -> bool:
    try:
        ip = ipaddress.ip_address((remote or "").split("%")[0])
    except ValueError:
        return False
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return any(ip in net for net in networks)


def make_ip_filter(networks):
    @web.middleware
    async def ip_filter(request: web.Request, handler):
        if not ip_allowed(request.remote, networks):
            log.warning("Conexão recusada de %s (fora das redes permitidas)", request.remote)
            raise web.HTTPForbidden(text="Acesso negado.")
        return await handler(request)

    return ip_filter


@web.middleware
async def security_headers(request: web.Request, handler):
    resp = await handler(request)
    host = request.host
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob: data:; "
        f"connect-src 'self' ws://{host} wss://{host}; frame-ancestors 'none'"
    )
    return resp


def is_authed(request: web.Request) -> bool:
    return request.app["sessions"].valid(request.cookies.get(COOKIE))


# --------------------------------------------------------------------------
# Rotas HTTP
# --------------------------------------------------------------------------

async def index(request: web.Request) -> web.StreamResponse:
    return web.FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-store"})


async def api_me(request: web.Request) -> web.Response:
    return web.json_response({"authenticated": is_authed(request)})


async def api_login(request: web.Request) -> web.Response:
    ip = request.remote or "?"
    limiter: LoginLimiter = request.app["limiter"]
    if limiter.blocked(ip):
        return web.json_response(
            {"error": "Muitas tentativas erradas. Aguarde alguns minutos."}, status=429
        )
    try:
        body = await request.json()
        password = str(body.get("password", ""))
    except Exception:
        return web.json_response({"error": "Requisição inválida."}, status=400)

    ok = await asyncio.to_thread(verify_password, request.app["config"], password)
    if not ok:
        limiter.fail(ip)
        log.warning("Senha incorreta vinda de %s", ip)
        await asyncio.sleep(1)
        return web.json_response({"error": "Senha incorreta."}, status=401)

    limiter.reset(ip)
    sessions: Sessions = request.app["sessions"]
    token = sessions.create()
    log.info("Login de %s", ip)
    resp = web.json_response({"ok": True})
    resp.set_cookie(
        COOKIE, token, max_age=int(sessions.ttl), httponly=True, samesite="Strict", path="/"
    )
    return resp


async def api_logout(request: web.Request) -> web.Response:
    request.app["sessions"].revoke(request.cookies.get(COOKIE))
    resp = web.json_response({"ok": True})
    resp.del_cookie(COOKIE, path="/")
    return resp


# --------------------------------------------------------------------------
# WebSocket: tela para o navegador, mouse e teclado para o PC
# --------------------------------------------------------------------------

class HeldInput:
    """Lembra teclas e botões pressionados para soltá-los se a conexão cair."""

    def __init__(self, inp):
        self.inp = inp
        self.keys: set[str] = set()
        self.buttons: set[int] = set()

    def key(self, code: str, down: bool) -> None:
        (self.keys.add if down else self.keys.discard)(code)
        self.inp.key(code, down)

    def button(self, button: int, down: bool) -> None:
        (self.buttons.add if down else self.buttons.discard)(button)
        self.inp.button(button, down)

    def release_all(self) -> None:
        for code in list(self.keys):
            self.inp.key(code, False)
        for button in list(self.buttons):
            self.inp.button(button, False)
        self.keys.clear()
        self.buttons.clear()


async def stream_frames(ws, cap, state: dict, ack: asyncio.Event) -> None:
    loop = asyncio.get_running_loop()
    prev = None
    capture_failing = False
    while not ws.closed:
        started = loop.time()
        # Só manda o próximo quadro depois que o navegador desenhou o anterior:
        # evita acumular atraso em conexões lentas.
        try:
            await asyncio.wait_for(ack.wait(), timeout=3)
        except asyncio.TimeoutError:
            pass
        q = QUALITY[state["quality"]]
        if state.pop("force", False):
            prev = None
        try:
            sig, jpeg = await loop.run_in_executor(
                cap.executor, cap.grab, state["monitor"], q["max_width"], q["jpeg"], prev
            )
        except Exception as exc:
            if not capture_failing:
                capture_failing = True
                log.warning("Falha ao capturar a tela: %s", exc)
                await ws.send_json({
                    "t": "error",
                    "message": "Não consegui capturar a tela (PC bloqueado ou na tela de UAC?)",
                })
            await asyncio.sleep(1)
            continue
        if capture_failing:
            capture_failing = False
            await ws.send_json({"t": "ok"})
        prev = sig
        if jpeg is not None:
            ack.clear()
            try:
                await ws.send_bytes(jpeg)
            except ConnectionError:
                return
        await asyncio.sleep(max(0.0, 1 / q["fps"] - (loop.time() - started)))


def _num(value, lo: float, hi: float) -> float:
    return min(hi, max(lo, float(value)))


async def ws_handler(request: web.Request) -> web.StreamResponse:
    if not is_authed(request):
        raise web.HTTPUnauthorized(text="Faça login.")

    ws = web.WebSocketResponse(heartbeat=20, max_msg_size=256 * 1024)
    await ws.prepare(request)
    cap, inp = request.app["capture"], request.app["input"]
    loop = asyncio.get_running_loop()
    monitors = await loop.run_in_executor(cap.executor, cap.monitors)
    default_monitor = 1 if len(monitors) > 1 else 0
    state = {"monitor": default_monitor, "quality": "media", "force": True}
    ack = asyncio.Event()
    ack.set()
    held = HeldInput(inp)
    log.info("Conectado: %s", request.remote)

    await ws.send_json({
        "t": "hello",
        "monitors": [
            {"index": m["index"], "width": m["width"], "height": m["height"]} for m in monitors
        ],
        "monitor": state["monitor"],
        "quality": state["quality"],
    })
    sender = asyncio.create_task(stream_frames(ws, cap, state, ack))

    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                m = json.loads(msg.data)
                t = m.get("t")
                if t == "ack":
                    ack.set()
                elif t == "move":
                    geom = monitors[state["monitor"]]
                    inp.move(geom, _num(m["x"], 0, 1), _num(m["y"], 0, 1))
                elif t == "btn":
                    held.button(int(_num(m["b"], 0, 4)), bool(m["d"]))
                elif t == "wheel":
                    inp.wheel(int(_num(m.get("dx", 0), -2400, 2400)),
                              int(_num(m.get("dy", 0), -2400, 2400)))
                elif t == "key":
                    held.key(str(m["code"])[:32], bool(m["d"]))
                elif t == "text":
                    inp.text(str(m["s"])[:MAX_TEXT])
                elif t == "release":
                    held.release_all()
                elif t == "settings":
                    mon = int(m.get("monitor", state["monitor"]))
                    if 0 <= mon < len(monitors):
                        state["monitor"] = mon
                    if m.get("quality") in QUALITY:
                        state["quality"] = m["quality"]
                    state["force"] = True
                    await ws.send_json({"t": "settings", "monitor": state["monitor"],
                                        "quality": state["quality"]})
                elif t == "refresh":
                    state["force"] = True
            except Exception:
                log.exception("Mensagem inválida: %.200s", msg.data)
    finally:
        sender.cancel()
        held.release_all()
        log.info("Desconectado: %s", request.remote)
    return ws


# --------------------------------------------------------------------------
# Inicialização
# --------------------------------------------------------------------------

def build_app(cfg: dict, capture, inp) -> web.Application:
    networks = [ipaddress.ip_network(n) for n in cfg["allowed_networks"]]
    app = web.Application(middlewares=[make_ip_filter(networks), security_headers])
    app["config"] = cfg
    app["sessions"] = Sessions(cfg["session_hours"])
    app["limiter"] = LoginLimiter()
    app["capture"] = capture
    app["input"] = inp
    app.router.add_get("/", index)
    app.router.add_get("/api/me", api_me)
    app.router.add_post("/api/login", api_login)
    app.router.add_post("/api/logout", api_logout)
    app.router.add_get("/ws", ws_handler)
    app.router.add_static("/static", WEB_DIR)
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Acesso Remoto (servidor)")
    parser.add_argument("--set-password", action="store_true", help="define a senha de acesso")
    parser.add_argument("--demo", action="store_true",
                        help="tela falsa e entrada simulada, para testar fora do Windows")
    parser.add_argument("--port", type=int, help="porta (padrão: a do config.json, 8765)")
    args = parser.parse_args()

    if args.set_password:
        set_password_interactive()
        return

    setup_logging()
    cfg = load_config()
    if not cfg.get("password_hash"):
        log.error("Nenhuma senha definida. Rode definir-senha.bat (ou server.py --set-password).")
        sys.exit(1)

    if args.demo:
        from demo import DemoCapture, DemoInput, DemoState

        shared = DemoState()
        capture, inp = DemoCapture(shared), DemoInput(shared)
    else:
        if sys.platform != "win32":
            sys.exit("Este servidor controla apenas Windows. Para testar, use --demo.")
        import winput  # antes do mss, para ligar o modo DPI-aware

        winput.enable_dpi_awareness()
        from capture import ScreenCapture

        capture, inp = ScreenCapture(), winput.WinInput()

    port = args.port or cfg["port"]
    log.info("Servidor iniciado na porta %s. Abra http://<nome-do-pc-no-tailscale>:%s", port, port)
    web.run_app(build_app(cfg, capture, inp), host=cfg.get("host"), port=port,
                print=lambda *a, **k: None, access_log=None)


if __name__ == "__main__":
    main()
