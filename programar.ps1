# Activa el robot diario.  -Hora 09:00 cambia la hora.  -Quitar lo desactiva.
param([string]$Hora = "09:00", [switch]$Quitar)
$ErrorActionPreference = "Stop"
$nombre = "Shorts - video diario"
if ($Quitar) {
  Unregister-ScheduledTask -TaskName $nombre -Confirm:$false
  Write-Host "Robot diario desactivado."; return
}
$accion = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\cmd.exe" -WorkingDirectory $PSScriptRoot `
  -Argument '/c set PYTHONUTF8=1&& .venv\Scripts\python.exe -u diario.py >> trabajo\diario.log 2>&1'
$cuando = New-ScheduledTaskTrigger -Daily -At $Hora
# Si el PC estaba apagado a esa hora, se ejecuta al encenderlo.
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -MultipleInstances IgnoreNew -Priority 5 -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName $nombre -Action $accion -Trigger $cuando -Settings $ajustes -Force | Out-Null
Write-Host "Robot diario activado a las $Hora."
