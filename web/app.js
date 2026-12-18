"use strict";

const $ = (id) => document.getElementById(id);
const canvas = $("screen");
const ctx = canvas.getContext("2d");
const stage = $("stage");

let ws = null;
let wantConnected = false;
let reconnectTimer = 0;
let frames = 0;
let bytes = 0;

// ---------------------------------------------------------------- utilidades

async function api(path, body) {
  const opts = { credentials: "same-origin" };
  if (body !== undefined) {
    opts.method = "POST";
    opts.headers = { "Content-Type": "application/json" };
    opts.body = JSON.stringify(body);
  }
  const r = await fetch(path, opts);
  let data = {};
  try { data = await r.json(); } catch { /* resposta sem JSON */ }
  return { ok: r.ok, status: r.status, data };
}

function send(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj));
}

const clamp01 = (v) => Math.min(1, Math.max(0, v));

function setStatus(text, kind = "") {
  const s = $("status");
  s.textContent = text;
  s.dataset.kind = kind;
}

function isFormField(el) {
  return el && ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName);
}

// ---------------------------------------------------------------- login

function showLogin(message = "") {
  wantConnected = false;
  $("viewer").hidden = true;
  $("login").hidden = false;
  $("login-err").textContent = message;
  $("pw").value = "";
  $("pw").focus();
}

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = $("login-btn");
  btn.disabled = true;
  $("login-err").textContent = "";
  try {
    const r = await api("/api/login", { password: $("pw").value });
    if (r.ok) startViewer();
    else $("login-err").textContent = r.data.error || "Não foi possível entrar.";
  } catch {
    $("login-err").textContent = "Sem conexão com o PC. O Tailscale está ligado?";
  } finally {
    btn.disabled = false;
  }
});

$("btn-logout").addEventListener("click", async () => {
  wantConnected = false;
  if (ws) ws.close();
  await api("/api/logout", {}).catch(() => {});
  showLogin();
});

// ---------------------------------------------------------------- conexão

function startViewer() {
  $("login").hidden = true;
  $("viewer").hidden = false;
  $("quality").value = localStorage.getItem("quality") || "media";
  wantConnected = true;
  connect();
  fit();
  canvas.focus();
}

function connect() {
  clearTimeout(reconnectTimer);
  setStatus("Conectando…", "wait");
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  ws = new WebSocket(`${proto}//${location.host}/ws`);
  ws.binaryType = "blob";
  ws.onopen = () => setStatus("Conectado", "ok");
  ws.onmessage = onMessage;
  ws.onclose = async () => {
    ws = null;
    if (!wantConnected) return;
    setStatus("Sem conexão, tentando de novo…", "err");
    const me = await api("/api/me").catch(() => ({ data: {} }));
    if (me.data.authenticated === false) {
      showLogin("Sua sessão expirou. Entre de novo.");
      return;
    }
    reconnectTimer = setTimeout(connect, 2000);
  };
}

function onMessage(ev) {
  if (typeof ev.data === "string") {
    const m = JSON.parse(ev.data);
    if (m.t === "hello") {
      fillMonitors(m.monitors);
      send({
        t: "settings",
        monitor: Number(localStorage.getItem("monitor") ?? m.monitor),
        quality: $("quality").value,
      });
    } else if (m.t === "settings") {
      $("monitor").value = String(m.monitor);
      $("quality").value = m.quality;
    } else if (m.t === "error") {
      setStatus(m.message, "err");
    } else if (m.t === "ok") {
      setStatus("Conectado", "ok");
    }
    return;
  }
  // Quadro JPEG: desenha e avisa o servidor que pode mandar o próximo.
  bytes += ev.data.size;
  createImageBitmap(ev.data)
    .then((bmp) => {
      if (canvas.width !== bmp.width || canvas.height !== bmp.height) {
        canvas.width = bmp.width;
        canvas.height = bmp.height;
        fit();
      }
      ctx.drawImage(bmp, 0, 0);
      bmp.close();
      frames++;
    })
    .catch(() => {})
    .finally(() => send({ t: "ack" }));
}

function fillMonitors(list) {
  const sel = $("monitor");
  sel.innerHTML = "";
  for (const m of list) {
    const o = document.createElement("option");
    o.value = String(m.index);
    o.textContent = m.index === 0
      ? `Todos os monitores (${m.width}×${m.height})`
      : `Monitor ${m.index} (${m.width}×${m.height})`;
    sel.appendChild(o);
  }
  sel.hidden = list.length <= 2; // só um monitor de verdade
}

$("monitor").addEventListener("change", (e) => {
  localStorage.setItem("monitor", e.target.value);
  send({ t: "settings", monitor: Number(e.target.value) });
  canvas.focus();
});
$("quality").addEventListener("change", (e) => {
  localStorage.setItem("quality", e.target.value);
  send({ t: "settings", quality: e.target.value });
  canvas.focus();
});

setInterval(() => {
  $("stats").textContent = `${frames} qps · ${Math.round(bytes / 1024)} KB/s`;
  frames = 0;
  bytes = 0;
}, 1000);

// Ajusta a imagem ao espaço disponível sem distorcer.
function fit() {
  const s = Math.min(stage.clientWidth / canvas.width, stage.clientHeight / canvas.height);
  if (!isFinite(s) || s <= 0) return;
  canvas.style.width = `${Math.floor(canvas.width * s)}px`;
  canvas.style.height = `${Math.floor(canvas.height * s)}px`;
}
new ResizeObserver(fit).observe(stage);

// ---------------------------------------------------------------- mouse

function norm(clientX, clientY) {
  const r = canvas.getBoundingClientRect();
  return { x: clamp01((clientX - r.left) / r.width), y: clamp01((clientY - r.top) / r.height) };
}

let pendingMove = null;
let moveRaf = 0;
function queueMove(p) {
  pendingMove = p;
  if (!moveRaf) {
    moveRaf = requestAnimationFrame(() => {
      moveRaf = 0;
      if (pendingMove) send({ t: "move", ...pendingMove });
      pendingMove = null;
    });
  }
}
function moveNow(p) {
  pendingMove = null;
  send({ t: "move", ...p });
}

canvas.addEventListener("pointermove", (e) => {
  if (e.pointerType !== "touch") queueMove(norm(e.clientX, e.clientY));
});
canvas.addEventListener("pointerdown", (e) => {
  if (e.pointerType === "touch") return;
  e.preventDefault();
  canvas.focus();
  canvas.setPointerCapture(e.pointerId);
  moveNow(norm(e.clientX, e.clientY));
  send({ t: "btn", b: e.button, d: true });
});
canvas.addEventListener("pointerup", (e) => {
  if (e.pointerType === "touch") return;
  e.preventDefault();
  moveNow(norm(e.clientX, e.clientY));
  send({ t: "btn", b: e.button, d: false });
});
canvas.addEventListener("contextmenu", (e) => e.preventDefault());
canvas.addEventListener("wheel", (e) => {
  e.preventDefault();
  const k = e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 800 : 1.2;
  send({ t: "wheel", dx: Math.round(e.deltaX * k), dy: Math.round(-e.deltaY * k) });
}, { passive: false });

// ---------------------------------------------------------------- toque
// 1 dedo: toque = clique, arrastar = arrastar com botão esquerdo,
// segurar = clique direito. 2 dedos: rolar.

let touch = null;
const avg = (list, k) => Array.from(list).reduce((s, t) => s + t[k], 0) / list.length;

canvas.addEventListener("touchstart", (e) => {
  e.preventDefault();
  if (touch && touch.longTimer) clearTimeout(touch.longTimer);
  if (e.touches.length === 1) {
    const t = e.touches[0];
    const p = norm(t.clientX, t.clientY);
    moveNow(p);
    touch = { x0: t.clientX, y0: t.clientY, start: p, moved: false, dragging: false, long: false };
    touch.longTimer = setTimeout(() => {
      if (touch && !touch.moved) {
        touch.long = true;
        send({ t: "btn", b: 2, d: true });
        send({ t: "btn", b: 2, d: false });
        if (navigator.vibrate) navigator.vibrate(20);
      }
    }, 550);
  } else if (e.touches.length === 2) {
    if (touch && touch.dragging) send({ t: "btn", b: 0, d: false });
    touch = { two: true, y: avg(e.touches, "clientY"), x: avg(e.touches, "clientX"), acc: 0, accX: 0 };
  }
}, { passive: false });

canvas.addEventListener("touchmove", (e) => {
  e.preventDefault();
  if (!touch) return;
  if (touch.two && e.touches.length >= 2) {
    const y = avg(e.touches, "clientY");
    const x = avg(e.touches, "clientX");
    // Conteúdo acompanha o dedo; 120 = um "dente" da roda a cada ~30px.
    touch.acc += (y - touch.y) * 4;
    touch.accX += (touch.x - x) * 4;
    touch.y = y;
    touch.x = x;
    const dy = Math.trunc(touch.acc / 120) * 120;
    const dx = Math.trunc(touch.accX / 120) * 120;
    if (dy || dx) {
      send({ t: "wheel", dx, dy });
      touch.acc -= dy;
      touch.accX -= dx;
    }
    return;
  }
  if (touch.two || touch.long) return;
  const t = e.touches[0];
  if (!touch.moved && Math.hypot(t.clientX - touch.x0, t.clientY - touch.y0) > 10) {
    touch.moved = true;
    clearTimeout(touch.longTimer);
    touch.dragging = true;
    moveNow(touch.start);
    send({ t: "btn", b: 0, d: true });
  }
  if (touch.dragging) queueMove(norm(t.clientX, t.clientY));
}, { passive: false });

canvas.addEventListener("touchend", (e) => {
  e.preventDefault();
  if (!touch || e.touches.length > 0) return;
  clearTimeout(touch.longTimer);
  if (touch.dragging) {
    if (pendingMove) moveNow(pendingMove);
    send({ t: "btn", b: 0, d: false });
  } else if (!touch.two && !touch.long && !touch.moved) {
    send({ t: "btn", b: 0, d: true });
    send({ t: "btn", b: 0, d: false });
  }
  touch = null;
}, { passive: false });
canvas.addEventListener("touchcancel", () => {
  if (touch && touch.dragging) send({ t: "btn", b: 0, d: false });
  if (touch) clearTimeout(touch.longTimer);
  touch = null;
});

// ---------------------------------------------------------------- teclado

window.addEventListener("keydown", (e) => {
  if ($("viewer").hidden || isFormField(e.target) || $("text-dlg").open || !e.code) return;
  e.preventDefault();
  send({ t: "key", code: e.code, d: true });
});
window.addEventListener("keyup", (e) => {
  if ($("viewer").hidden || isFormField(e.target) || $("text-dlg").open || !e.code) return;
  e.preventDefault();
  send({ t: "key", code: e.code, d: false });
});
// Ao trocar de aba/janela, solta tudo para não ficar Ctrl/Alt "preso".
window.addEventListener("blur", () => send({ t: "release" }));

function pressCombo(codes) {
  for (const c of codes) send({ t: "key", code: c, d: true });
  for (const c of [...codes].reverse()) send({ t: "key", code: c, d: false });
}

const keysMenu = $("keys-menu");
$("btn-keys").addEventListener("click", () => {
  keysMenu.hidden = !keysMenu.hidden;
  $("btn-keys").setAttribute("aria-expanded", String(!keysMenu.hidden));
});
keysMenu.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-combo]");
  if (!b) return;
  pressCombo(b.dataset.combo.split(","));
  keysMenu.hidden = true;
  $("btn-keys").setAttribute("aria-expanded", "false");
  canvas.focus();
});
document.addEventListener("click", (e) => {
  if (!e.target.closest(".menu-wrap")) keysMenu.hidden = true;
});

// Teclado do celular: um campo invisível recebe o texto e repassa ao PC.
const kbd = $("kbd");
const SENTINEL = " "; // permite detectar Backspace com o campo "vazio"
let composing = false;

$("btn-kbd").addEventListener("click", () => {
  kbd.value = SENTINEL;
  kbd.focus();
});
function flushKbd() {
  const v = kbd.value;
  if (v.length < SENTINEL.length) pressCombo(["Backspace"]);
  else if (v.startsWith(SENTINEL)) { const t = v.slice(SENTINEL.length); if (t) send({ t: "text", s: t }); }
  else if (v) send({ t: "text", s: v });
  kbd.value = SENTINEL;
}
kbd.addEventListener("compositionstart", () => { composing = true; });
kbd.addEventListener("compositionend", () => { composing = false; flushKbd(); });
kbd.addEventListener("input", (e) => { if (!composing && !e.isComposing) flushKbd(); });
kbd.addEventListener("keydown", (e) => {
  const special = { Enter: "Enter", Tab: "Tab", Escape: "Escape", ArrowLeft: "ArrowLeft",
    ArrowRight: "ArrowRight", ArrowUp: "ArrowUp", ArrowDown: "ArrowDown" };
  if (special[e.key]) {
    e.preventDefault();
    pressCombo([special[e.key]]);
  }
});

// Enviar um texto inteiro (útil para colar senhas, endereços, etc.)
const dlg = $("text-dlg");
$("btn-text").addEventListener("click", () => {
  $("text-in").value = "";
  dlg.returnValue = "";
  dlg.showModal();
  $("text-in").focus();
});
dlg.addEventListener("close", () => {
  const text = $("text-in").value;
  if (dlg.returnValue === "send" && text) send({ t: "text", s: text });
  canvas.focus();
});

// ---------------------------------------------------------------- tela cheia

$("btn-full").addEventListener("click", async () => {
  if (!document.fullscreenElement) {
    try {
      await document.documentElement.requestFullscreen();
      // No Chrome/Edge em tela cheia, captura até Alt+Tab, Win, Esc...
      if (navigator.keyboard && navigator.keyboard.lock) await navigator.keyboard.lock();
    } catch { /* navegador sem suporte (ex.: iPhone) */ }
  } else {
    if (navigator.keyboard && navigator.keyboard.unlock) navigator.keyboard.unlock();
    await document.exitFullscreen().catch(() => {});
  }
  canvas.focus();
});

// ---------------------------------------------------------------- início

api("/api/me")
  .then((me) => (me.data.authenticated ? startViewer() : showLogin()))
  .catch(() => showLogin("Sem conexão com o PC. O Tailscale está ligado?"));
