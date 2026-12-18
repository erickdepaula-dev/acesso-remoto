# Como usar o Acesso Remoto

Guia rápido para controlar o seu computador de casa a partir de outro lugar
(PC do trabalho, notebook ou celular), pelo navegador.

São dois lados:

| | Máquina de casa (a que vai ser acessada) | Máquina de onde você acessa |
| --- | --- | --- |
| Sistema | **Windows 10 ou 11** | Qualquer um (Windows, Mac, celular) |
| Instala | Python, este app e Tailscale | Só o Tailscale |
| Usa | Fica ligada, sem fazer nada | Navegador (Chrome ou Edge de preferência) |

> Projeto caseiro, sem suporte oficial. Use por sua conta. Se precisar de algo
> mais completo (áudio, arquivos, acesso na tela de bloqueio), veja o `RUSTDESK.md`.

---

## Parte 1: preparar a máquina de casa (uma vez só)

### 1. Crie sua conta no Tailscale

O Tailscale cria uma rede privada e criptografada entre os seus aparelhos. É
gratuito para uso pessoal.

1. Baixe e instale: <https://tailscale.com/download>
2. Entre com a **sua** conta (Google, Microsoft etc.).
   Cada pessoa usa a própria conta, nunca a de outra pessoa.

### 2. Instale o app

1. Descompacte o zip numa pasta fixa, por exemplo `C:\AcessoRemoto`
   (evite Downloads, Área de Trabalho e OneDrive).
2. Escolha **um** dos caminhos:

**Caminho A: com o Claude Code (mais fácil)**
Abra o Claude Code dentro da pasta e diga: **"instale"**. Ele segue o roteiro do
`CLAUDE.md` e só pede a sua ajuda para criar a senha e aprovar as janelas de
administrador.

**Caminho B: manual**
1. Instale o Python em <https://www.python.org/downloads/>.
   Na primeira tela, **marque "Add python.exe to PATH"**.
2. Dê dois cliques em `instalar.bat` e espere terminar.
3. Dê dois cliques em `definir-senha.bat` e crie uma senha forte
   (mínimo 10 caracteres). As letras não aparecem enquanto você digita; é normal.
4. Clique com o botão direito em `instalar-autoinicio.bat` e escolha
   **Executar como administrador**. A partir de agora o app inicia sozinho
   sempre que você entrar no Windows, sem abrir janela.
5. Se o Firewall do Windows perguntar algo, clique em **Permitir**.

### 3. Ajuste o Windows para ficar acessível

Sem isso, o acesso vai falhar quando você mais precisar:

- **Não bloquear a tela sozinho:** *Configurações > Contas > Opções de entrada >
  "Exigir entrada"* = **Nunca**. Desative também a proteção de tela com senha.
  (Com o Windows bloqueado, o app não vê a tela e não consegue destravar.)
- **Não suspender:** *Configurações > Sistema > Energia* > suspender = **Nunca**.
  Pode deixar o **monitor** desligar; isso não atrapalha.
- **Se for notebook:**
  - deixe na tomada;
  - *Painel de Controle > Opções de Energia > "Escolher a função ao fechar a tampa"*
    = **Não fazer nada** (na tomada).
- **Depois de reiniciar,** o app só volta quando alguém entra no Windows. Se
  quiser que volte sozinho após queda de energia, configure o login automático
  (`netplwiz`). Isso deixa o PC menos protegido fisicamente; decida você.

### 4. Descubra o endereço

Abra o app do Tailscale (ícone perto do relógio) e veja o **nome** da máquina
(ex.: `notebook-joao`) e o **IP** que começa com `100.`.

Seu endereço é: **`http://NOME-DA-MAQUINA:8765`**
(ou `http://100.x.y.z:8765` se o nome não funcionar).

Anote. Teste já na própria máquina: abra `http://127.0.0.1:8765` e veja se a tela
de senha aparece.

---

## Parte 2: acessar de outro lugar

### No PC do trabalho ou em outro computador

> **Antes, pergunte à TI da empresa.** Muitas empresas não permitem instalar VPN
> ou programas de acesso remoto. Instalar sem permissão pode trazer problemas
> para você. Se não puder, use o celular (abaixo).

1. Instale o Tailscale e entre com **a mesma conta** da máquina de casa.
2. Abra o navegador e entre no seu endereço (`http://NOME-DA-MAQUINA:8765`).
3. Digite a senha.

### No celular

1. Instale o app **Tailscale** (Play Store / App Store), mesma conta.
2. Ligue o Tailscale no celular.
3. Abra o navegador no seu endereço e entre com a senha.
4. Dica: vire o celular **na horizontal**.

---

## Parte 3: usando no dia a dia

### Barra de cima

| Botão | O que faz |
| --- | --- |
| ● Conectado | Verde = tudo certo. Amarelo = conectando. Vermelho = problema |
| Qualidade | **Baixa** se estiver travando; **Alta** em boa internet |
| Atalhos | Tecla Windows, Alt+Tab, Gerenciador de Tarefas, Alt+F4 etc. |
| Enviar texto | Cola um texto inteiro no PC de casa (onde o cursor estiver) |
| Teclado | Abre o teclado do celular |
| Tela cheia | Ocupa a tela toda. No Chrome/Edge, também manda Alt+Tab, Win e Esc para casa |
| Sair | Encerra a sessão |

### No computador

Use mouse e teclado normalmente. Para atalhos que o seu computador "rouba"
(Alt+Tab, tecla Windows), entre em **Tela cheia** ou use o menu **Atalhos**.

### No celular

| Gesto | Ação |
| --- | --- |
| Tocar | Clique |
| Tocar duas vezes | Clique duplo |
| Segurar | Clique com o botão direito |
| Arrastar um dedo | Arrastar (selecionar, mover janela) |
| Arrastar dois dedos | Rolar a página |

### Boas práticas de segurança

- **Nunca use Win+L** (bloquear) pelo acesso remoto: você perde o acesso até
  alguém destravar o PC de casa.
- Não deixe o navegador do trabalho **salvar a senha**.
- Clique em **Sair** ao terminar. (A sessão também expira sozinha em 12 horas.)
- Não compartilhe sua senha nem o arquivo `config.json`.
- Não abra a porta 8765 no roteador. O Tailscale já resolve o acesso de fora,
  e o app recusa qualquer conexão que não venha dele.

---

## Deu problema?

| O que acontece | O que fazer |
| --- | --- |
| A página não abre | Tailscale ligado **nos dois** aparelhos, na **mesma conta**? A máquina de casa está ligada e com alguém logado no Windows? |
| "Acesso negado." | Você está acessando sem o Tailscale. Ligue o Tailscale e use o endereço `100.x` ou o nome da máquina |
| "Senha incorreta" várias vezes | Após 5 erros, o acesso fica bloqueado por alguns minutos. Espere e tente de novo |
| Esqueci a senha | Na máquina de casa, rode `definir-senha.bat` de novo e reinicie o Windows |
| Tela preta ou "não consegui capturar a tela" | O PC de casa está bloqueado ou mostrando um aviso de administrador (UAC). Só dá para resolver estando lá |
| Lento ou travando | Qualidade **Baixa**. Feche vídeos e jogos abertos no PC de casa |
| Ctrl ou Alt parece "preso" | Aperte e solte a tecla de novo, ou saia e entre na página |
| Funcionava e parou | O PC de casa pode ter reiniciado (atualização do Windows) e voltado para a tela de login |

Se nada resolver, abra o arquivo `servidor.log` na pasta do app, na máquina de
casa: ele mostra o que aconteceu. Mande o conteúdo para quem te passou o app
(ou peça ajuda ao Claude Code nessa pasta).
