# Descarga los programas y modelos gratuitos (unos 7,5 GB, una sola vez).
# Se puede volver a ejecutar: continua lo que haya quedado a medias.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force modelos, herramientas\sd, herramientas\llama, herramientas\_zip | Out-Null

$hf = "https://huggingface.co"
$gh = "https://github.com"
$files = @(
  @("modelos\z_image_turbo-Q3_K.gguf", "$hf/leejet/Z-Image-Turbo-GGUF/resolve/main/z_image_turbo-Q3_K.gguf", 3143559104),
  @("modelos\Qwen3-4B-Instruct-2507-Q4_K_M.gguf", "$hf/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf", 2497281120),
  @("modelos\ae.safetensors", "$hf/Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors", 335304388),
  @("modelos\depth.onnx", "$hf/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx", 99060839),
  @("modelos\kokoro-v1.0.onnx", "$gh/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx", 325505369),
  @("modelos\voices-v1.0.bin", "$gh/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin", 28214398),
  @("herramientas\_zip\sd.zip", "$gh/leejet/stable-diffusion.cpp/releases/download/master-1265-7138cbe/sd-master-7138cbe-bin-win-cuda12-x64.zip", 444002024),
  @("herramientas\_zip\sd-cudart.zip", "$gh/leejet/stable-diffusion.cpp/releases/download/master-1265-7138cbe/cudart-sd-bin-win-cu12-x64.zip", 563452046),
  @("herramientas\_zip\llama.zip", "$gh/ggml-org/llama.cpp/releases/download/b13517/llama-b13517-bin-win-vulkan-x64.zip", 31045093)
)

# Cada ronda continua lo pendiente en paralelo. Si una conexion va muy lenta se corta
# y se abre otra; tras 25 rondas se acepta cualquier velocidad.
for ($ronda = 1; $ronda -le 30; $ronda++) {
  $pend = @($files | Where-Object { -not (Test-Path $_[0]) })
  if ($pend.Count -eq 0) { break }
  $lim = if ($ronda -le 25) { "--speed-limit 1500000 --speed-time 6" } else { "" }
  $procs = @(foreach ($f in $pend) {
    $a = "-L --fail --silent --connect-timeout 20 $lim -C - -o `"$($f[0]).part`" `"$($f[1])`""
    $p = Start-Process curl.exe -ArgumentList $a -NoNewWindow -PassThru; $null = $p.Handle
    [pscustomobject]@{ P = $p; F = $f }
  })
  foreach ($x in $procs) {
    $x.P.WaitForExit()
    $dest = $x.F[0]; $size = 0
    if (Test-Path "$dest.part") { $size = (Get-Item "$dest.part").Length }
    if (($x.F[2] -gt 0 -and $size -eq $x.F[2]) -or ($x.F[2] -eq 0 -and $x.P.ExitCode -eq 0)) {
      Move-Item "$dest.part" $dest
      Write-Host "OK $dest ($([math]::Round($size/1MB)) MB)"
    }
  }
}
$faltan = @($files | Where-Object { -not (Test-Path $_[0]) } | ForEach-Object { $_[0] })
if ($faltan.Count) { throw "Faltan: $($faltan -join ', '). Vuelve a ejecutar este script." }

if (-not (Test-Path herramientas\sd\sd-cli.exe)) {
  Expand-Archive herramientas\_zip\sd.zip herramientas\sd -Force
  Expand-Archive herramientas\_zip\sd-cudart.zip herramientas\sd -Force
}
if (-not (Test-Path herramientas\llama\llama-server.exe)) {
  Expand-Archive herramientas\_zip\llama.zip herramientas\llama -Force
}
if (-not (Test-Path .venv)) {
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
}
Write-Host "Instalacion completa."
