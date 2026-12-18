# Cria uma tarefa agendada que inicia o servidor (sem janela) sempre que voce entra no Windows.
# Precisa rodar como administrador (para controlar janelas que pedem administrador).
$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pyw = Join-Path $dir ".venv\Scripts\pythonw.exe"
$srv = Join-Path $dir "server.py"
if (-not (Test-Path $pyw)) { Write-Host "Rode instalar.bat primeiro."; exit 1 }
if (-not (Test-Path (Join-Path $dir "config.json"))) { Write-Host "Rode definir-senha.bat primeiro."; exit 1 }
$user = "$env:USERDOMAIN\$env:USERNAME"
$action = New-ScheduledTaskAction -Execute $pyw -Argument "`"$srv`"" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
try {
  Register-ScheduledTask -TaskName "AcessoRemoto" -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
  Start-ScheduledTask -TaskName "AcessoRemoto"
  Write-Host "Pronto: o Acesso Remoto vai iniciar sozinho quando voce entrar no Windows (e ja esta rodando)."
} catch {
  Write-Host "Falhou: $($_.Exception.Message)"
  Write-Host "Clique com o botao direito em instalar-autoinicio.bat e escolha Executar como administrador."
}
