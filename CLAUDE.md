# Instruções para o Claude: instalar o Acesso Remoto neste PC

Você está no PC Windows de casa do usuário. Este projeto é um app de acesso
remoto para uso próprio: `server.py` captura a tela e controla mouse/teclado,
e a página em `web/` é aberta no navegador de outro aparelho pela rede do
Tailscale. Leia o `README.md` para entender o projeto.

Quando o usuário pedir para instalar (ou só "instale", "configure", "deixe
funcionando"), siga as etapas abaixo **em ordem**, conferindo cada uma antes de
passar à próxima. Fale com o usuário em português, de forma simples.

## Regras

- **Senha:** nunca peça a senha no chat, nunca a escreva em comandos, arquivos
  ou logs. É o próprio usuário quem a digita (etapa 4).
- **Rede:** nunca abra a porta 8765 para a internet, nunca sugira port
  forwarding no roteador e nunca remova as redes do Tailscale de
  `allowed_networks` em `config.json`.
- **Configurações do Windows** (bloqueio de tela, suspensão, login automático):
  só explique e ofereça; mude apenas se o usuário confirmar cada item.
- Comandos que pedem administrador: rode com `Start-Process ... -Verb RunAs`
  (o usuário aprova a janela do UAC) ou peça para o usuário rodar o `.bat` com
  "Executar como administrador". Avise antes.
- Os comandos abaixo são PowerShell. Se o seu shell for o Git Bash, chame-os
  com `powershell -NoProfile -Command "..."`.
- Não altere o código do app durante a instalação. Se algo falhar por causa
  do código, mostre o erro (e o `servidor.log`) ao usuário e proponha a correção
  antes de editar.

## Etapa 1: conferir a pasta

O projeto deve estar numa pasta fixa e sem sincronização (ex.: `C:\AcessoRemoto`),
não em Downloads, OneDrive ou área de trabalho. Se estiver num lugar ruim,
sugira mover e continue lá.

## Etapa 2: Python

```powershell
py -3 --version
```

Precisa ser 3.10 ou mais novo. Se não houver Python, ofereça instalar:

```powershell
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
```

Depois de instalar, o terminal pode não enxergar o Python até ser reaberto:
avise o usuário se for o caso.

## Etapa 3: dependências

Na pasta do projeto:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "import aiohttp, mss, PIL; print('ok')"
```

(Equivale ao `instalar.bat`.) Só siga se imprimir `ok`.

## Etapa 4: senha (feita pelo usuário)

`definir-senha.bat` pede a senha de forma interativa e o seu terminal não
consegue digitar nela. Abra numa janela própria:

```powershell
Start-Process -FilePath ".\definir-senha.bat" -WorkingDirectory (Get-Location)
```

Peça ao usuário para digitar uma senha forte (mínimo 10 caracteres) duas vezes
naquela janela. Depois confira **sem mostrar o conteúdo**:

```powershell
(Get-Content .\config.json | ConvertFrom-Json).password_hash.Length -gt 0
```

Deve dar `True`.

## Etapa 5: Tailscale

```powershell
tailscale status
tailscale ip -4
```

Se o comando não existir, ofereça instalar:

```powershell
winget install -e --id Tailscale.Tailscale --accept-source-agreements --accept-package-agreements
```

Depois o usuário precisa entrar na conta pelo ícone do Tailscale na bandeja
(ou `tailscale up`, que abre o navegador). Confirme que `tailscale ip -4` mostra
um IP `100.x.y.z`. Anote esse IP e o nome do PC (`hostname`).

Lembre o usuário: o celular ou outro PC também precisa do Tailscale, com a
**mesma conta**.

## Etapa 6: teste rápido

Inicie o servidor em segundo plano e confira:

```powershell
$p = Start-Process -FilePath ".\.venv\Scripts\python.exe" -ArgumentList "server.py" -WorkingDirectory (Get-Location) -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 3
Invoke-RestMethod http://127.0.0.1:8765/api/me
Get-Content .\servidor.log -Tail 20
```

Esperado: `authenticated : False` e no log "Servidor iniciado na porta 8765",
sem erros. Teste também que a captura funciona:

```powershell
.\.venv\Scripts\python.exe -c "import winput; winput.enable_dpi_awareness(); from capture import ScreenCapture; c=ScreenCapture(); print(c.monitors()); s,j=c.grab(1,1600,65,None); print('jpeg', len(j), 'bytes')"
```

Depois pare o servidor de teste: `Stop-Process -Id $p.Id`.

## Etapa 7: firewall (administrador)

Crie uma regra que libera a porta 8765 **só** para a rede do Tailscale:

```powershell
Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-Command','New-NetFirewallRule -DisplayName "Acesso Remoto (Tailscale)" -Direction Inbound -Protocol TCP -LocalPort 8765 -RemoteAddress 100.64.0.0/10 -Action Allow -Profile Any'
```

Confira: `Get-NetFirewallRule -DisplayName "Acesso Remoto (Tailscale)"`.
Se o Windows já tiver perguntado sobre o Python no firewall, tudo bem: o
servidor recusa sozinho quem não vem do Tailscale.

## Etapa 8: iniciar com o Windows (administrador)

```powershell
Start-Process powershell -Verb RunAs -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"$PWD\instalar-autoinicio.ps1"
```

Isso cria a tarefa agendada `AcessoRemoto` e já a inicia. Confira:

```powershell
Get-ScheduledTask -TaskName AcessoRemoto | Select-Object TaskName, State
Start-Sleep -Seconds 3; Invoke-RestMethod http://127.0.0.1:8765/api/me
```

## Etapa 9: configurações do Windows (perguntar antes)

Explique por que importam e pergunte, item por item, se o usuário quer que
você aplique:

1. **Não bloquear a tela sozinho** (com o Windows bloqueado o app não funciona):
   em *Configurações > Contas > Opções de entrada*, "Exigir entrada" = Nunca,
   e proteção de tela sem senha. Desligar só o monitor não tem problema:
   `powercfg /change monitor-timeout-ac 10` é seguro.
2. **Não suspender:** `powercfg /change standby-timeout-ac 0` (e
   `hibernate-timeout-ac 0`).
3. **Se for notebook:** na tomada, fechar a tampa deve "Não fazer nada":
   `powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0` e depois
   `powercfg /setactive SCHEME_CURRENT`. Verifique com
   `(Get-CimInstance Win32_SystemEnclosure).ChassisTypes` ou pergunte.
4. **Login automático após reiniciar** (opcional, reduz a segurança física do PC):
   o usuário faz pelo `netplwiz`. Só oriente; não faça por ele.

## Etapa 10: entregar ao usuário

Diga o endereço de acesso:

- `http://<nome-do-pc>:8765` (nome do PC no Tailscale), ou
- `http://<ip-100.x.y.z>:8765`

Opcional, para HTTPS: `tailscale serve --bg 8765` e use o endereço
`https://....ts.net` que o comando mostrar.

Peça para o usuário testar pelo celular com o Tailscale ligado e confirmar que
vê a tela, que o clique funciona e que digitar funciona. Resuma o que foi feito,
o que ficou pendente e lembre: **não bloquear o PC com Win+L**.
Indique o `COMO-USAR.md` como guia do dia a dia (gestos no celular, atalhos,
problemas comuns).

## Problemas comuns

| Sintoma | O que verificar |
| --- | --- |
| Página não abre do celular | Tailscale ligado nos dois aparelhos, mesma conta; regra do firewall (etapa 7); servidor rodando (`Invoke-RestMethod http://127.0.0.1:8765/api/me`) |
| "Acesso negado." | A conexão não veio do Tailscale (veja o IP recusado em `servidor.log`) |
| Tela preta ou erro de captura | Windows bloqueado, tela de UAC ou login. Destrave no PC |
| Clique no lugar errado | Escala de tela diferente por monitor; confira os monitores com o comando de captura da etapa 6 |
| Não clica em janelas de administrador | Servidor rodando sem privilégios: use a tarefa da etapa 8 |
| Porta 8765 ocupada | `Get-NetTCPConnection -LocalPort 8765` e pare o processo antigo; ou mude `port` em `config.json` (e na regra do firewall) |
| Esqueceu a senha | Usuário roda `definir-senha.bat` de novo e depois reinicia: `Stop-ScheduledTask AcessoRemoto; Start-ScheduledTask AcessoRemoto` |

## Atualizar ou desinstalar

- Atualizar o código: substitua os arquivos (mantenha `config.json` e `.venv`),
  rode a etapa 3 de novo e reinicie a tarefa.
- Desinstalar: `remover-autoinicio.bat`, remover a regra do firewall
  (`Remove-NetFirewallRule -DisplayName "Acesso Remoto (Tailscale)"`, como
  administrador) e apagar a pasta.
