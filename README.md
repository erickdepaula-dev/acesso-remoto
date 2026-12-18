# Acesso Remoto

Um "AnyDesk caseiro" para acessar o seu PC Windows de casa pelo navegador
(celular ou outro computador), só para uso próprio.

![Navegador controlando o PC remoto](docs/img/02-controle.jpg)

> **Só quer usar?** Leia o **[COMO-USAR.md](COMO-USAR.md)**: o passo a passo
> simples, da instalação ao uso no dia a dia. Este README é a parte técnica.

- **PC de casa:** um servidor em Python captura a tela e controla mouse e teclado.
- **De onde você estiver:** abre uma página no navegador, sem instalar nada além do Tailscale.
- **Rede:** tudo passa pelo [Tailscale](https://tailscale.com), uma VPN gratuita e
  criptografada. Você não abre nenhuma porta no roteador, e o servidor recusa
  qualquer conexão que não venha da sua rede Tailscale.

## O que já faz

- Tela em tempo real (JPEG, só envia quando a tela muda), com 3 níveis de qualidade
- Mouse completo: clique esquerdo/direito/meio, arrastar, roda, botões voltar/avançar
- Teclado físico, incluindo atalhos (Ctrl+C, Alt+Tab em tela cheia no Chrome/Edge)
- Celular: toque = clique, segurar = clique direito, arrastar = arrastar,
  dois dedos = rolar, botão **Teclado** abre o teclado do celular
- **Enviar texto:** cola um texto inteiro no PC (com acentos)
- Menu de atalhos: tecla Windows, Alt+Tab, Gerenciador de Tarefas etc.
- Vários monitores
- Login com senha (hash scrypt), sessão de 12 h, bloqueio após 5 senhas erradas

## Instalação no PC de casa (uma vez)

> **Atalho com Claude Code:** abra o Claude Code nesta pasta, no PC de casa, e
> diga **"instale"**. Ele segue o roteiro do `CLAUDE.md` (Python, dependências,
> Tailscale, firewall, autoinício) e só pede a sua ajuda para a senha e para
> aprovar as janelas de administrador.

1. **Python 3.10 ou mais novo:** baixe em <https://www.python.org/downloads/>.
   Na instalação, marque **"Add python.exe to PATH"**.
2. **Tailscale:** instale em <https://tailscale.com/download> e entre com sua conta.
3. Copie esta pasta para o PC (ex.: `C:\AcessoRemoto`).
4. Dê dois cliques em **`instalar.bat`**.
5. Dê dois cliques em **`definir-senha.bat`** e escolha uma senha forte
   (mínimo 10 caracteres).
6. Dê dois cliques em **`iniciar.bat`** para testar. Se o Firewall do Windows
   perguntar, clique em **Permitir**. O servidor só aceita conexões do Tailscale,
   mesmo que o firewall libere a porta.

### Iniciar sozinho com o Windows

Clique com o botão direito em **`instalar-autoinicio.bat`** e escolha
**Executar como administrador**. O servidor passa a iniciar sem janela toda
vez que você entra no Windows. O registro fica em `servidor.log`.
Para desfazer: `remover-autoinicio.bat`.

> Por que administrador? Um programa comum não consegue clicar em janelas que
> estão rodando como administrador (regra do Windows). Com a tarefa em
> "privilégios mais altos", o controle funciona nelas também.

## Como acessar de fora

1. Instale o Tailscale no celular ou no outro PC, **com a mesma conta**.
2. No app do Tailscale, veja o nome do PC de casa (ex.: `pc-casa`) ou o IP `100.x.y.z`.
3. Abra no navegador: **`http://pc-casa:8765`** (ou `http://100.x.y.z:8765`).
4. Entre com a senha.

### Opcional: HTTPS com endereço bonito

No PC de casa, num terminal:

```bash
tailscale serve --bg 8765
```

Depois acesse `https://pc-casa.SEU-TAILNET.ts.net` (o endereço exato aparece no
comando). O tráfego já é criptografado pelo Tailscale de qualquer forma; isso só
deixa o navegador mais feliz (cadeado, sem avisos).

## Configurações do Windows importantes

- **Não bloqueie a tela.** Com o Windows bloqueado (Win+L, ou bloqueio
  automático por inatividade), o servidor não consegue ver nem destravar a
  tela. Ajuste em *Configurações > Contas > Opções de entrada > "Exigir entrada"
  = Nunca*, e desative a proteção de tela com senha. Desligar o **monitor** por
  inatividade não tem problema.
- **Suspensão:** em *Energia*, deixe "Suspender" em **Nunca** (ou configure
  Wake-on-LAN).
- **Depois de reiniciar:** o servidor só sobe quando você entra no Windows. Para
  acesso após queda de energia, configure o login automático (`netplwiz`) e
  ligue "Restaurar energia após queda" na BIOS.

## Limitações desta versão

- Não funciona na tela de bloqueio, na tela de login nem no aviso do UAC
  (o Windows isola essas telas). Ctrl+Alt+Del também não.
- Sem áudio, sem transferência de arquivos, sem sincronizar a área de transferência
  (use **Enviar texto** para mandar texto ao PC).
- No celular em pé a tela fica pequena: vire na horizontal. Zoom ainda não existe.

Essas limitações são exatamente o que o RustDesk resolve, rodando como serviço
do Windows. Veja **[RUSTDESK.md](RUSTDESK.md)** para a alternativa pronta.

## Segurança, em resumo

- Só aceita conexões do Tailscale (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`) e da
  própria máquina. Lista editável em `config.json` (`allowed_networks`).
- Senha guardada só como hash scrypt em `config.json`; nunca compartilhe esse arquivo.
- Cookie de sessão `HttpOnly` e `SameSite=Strict`; expira em 12 h (`session_hours`).
- 5 senhas erradas em 5 minutos bloqueiam aquele IP por um tempo.
- Ao desconectar, todas as teclas e botões são soltos (nada de Ctrl "preso").
- Não exponha a porta 8765 na internet (sem port forwarding no roteador).

## Arquivos

| Arquivo | Para quê |
| --- | --- |
| `server.py` | Servidor web, login, WebSocket, envio da tela |
| `capture.py` | Captura de tela (mss) e compressão JPEG |
| `winput.py` | Mouse e teclado no Windows (SendInput) |
| `demo.py` | Tela falsa para testar em qualquer sistema: `python server.py --demo` |
| `web/` | A página que roda no navegador |
| `*.bat`, `*.ps1` | Instalação, senha, iniciar, autoinício |
| `config.json` | Criado ao definir a senha: porta, redes permitidas, hash da senha |

## Telas

Prints feitos no modo demonstração (`python server.py --demo`), com uma área de trabalho simulada.

| Login | Atalhos |
| --- | --- |
| ![Login](docs/img/01-login.jpg) | ![Atalhos](docs/img/03-atalhos.jpg) |
| **Enviar texto** | **Celular** |
| ![Enviar texto](docs/img/04-enviar-texto.jpg) | ![Celular](docs/img/05-celular.jpg) |

## Próximas ideias

- Zoom e arrastar a imagem no celular
- Sincronizar área de transferência nos dois sentidos
- Enviar/baixar arquivos
- Wake-on-LAN a partir de outro aparelho da casa
- Trocar JPEG por vídeo H.264 via WebRTC (menos banda, mais fluido)

## Licença

MIT. Projeto pessoal, sem garantia: use por sua conta.
