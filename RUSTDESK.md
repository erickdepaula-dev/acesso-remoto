# Observação: alternativa com RustDesk auto-hospedado

Projeto separado para fazer depois. O [RustDesk](https://rustdesk.com) é um
"AnyDesk" de código aberto: já tem áudio, arquivos, área de transferência,
vídeo eficiente e roda como **serviço do Windows**, então funciona até na tela
de bloqueio e no UAC (limitações do nosso app feito do zero).

## Opção A: RustDesk + Tailscale (mais simples, sem servidor)

Como você já vai ter Tailscale, não precisa de servidor nenhum:

1. Instale o RustDesk no PC de casa e no aparelho de acesso.
2. No PC de casa: *Configurações > Segurança*:
   - ative **"Habilitar acesso por IP direto"** (porta padrão 21118);
   - defina uma **senha permanente**.
3. No outro aparelho (com Tailscale ligado), digite o IP Tailscale do PC
   (`100.x.y.z`) no lugar do ID e conecte.
4. Para não depender dos servidores públicos do RustDesk, deixe ID/relay em
   branco e use só o IP.

## Opção B: servidor próprio (hbbs + hbbr), igual ao AnyDesk

Útil se um dia quiser acessar **sem** Tailscale ou dar acesso a outra pessoa.
Precisa de um VPS Linux com Docker (ex.: um VPS da Hostinger).

`docker-compose.yml`:

```yaml
services:
  hbbs:
    image: rustdesk/rustdesk-server:latest
    command: hbbs
    volumes:
      - ./data:/root
    network_mode: host
    depends_on:
      - hbbr
    restart: unless-stopped

  hbbr:
    image: rustdesk/rustdesk-server:latest
    command: hbbr
    volumes:
      - ./data:/root
    network_mode: host
    restart: unless-stopped
```

Passos:

1. `docker compose up -d` no VPS.
2. Libere no firewall do VPS: TCP 21115–21117 e UDP 21116
   (21118–21119 TCP só se for usar o cliente web).
3. Pegue a chave pública em `data/id_ed25519.pub`.
4. Nos clientes: *Configurações > Rede > Servidor de ID/Relay*: coloque o IP ou
   domínio do VPS e a chave. Com a chave configurada, o servidor só aceita
   clientes que a conhecem.

Confira a documentação oficial antes de montar, porque portas e opções mudam:
<https://rustdesk.com/docs/pt/self-host/>
