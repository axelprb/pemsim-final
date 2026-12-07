# Menjalankan model JaamSim dalam mode batch tanpa GUI.
# Pemakaian: .\run_jaamsim.ps1 models\nama_model.cfg
param([Parameter(Mandatory = $true)][string]$Cfg)

$ErrorActionPreference = 'Stop'
$jaamsim = 'C:\Users\ACER\Downloads\setup_app\JaamSim2026-05.exe'
$cfgPath = (Resolve-Path $Cfg).Path
$dir = Split-Path $cfgPath
$base = [IO.Path]::GetFileNameWithoutExtension($cfgPath)

# JaamSim tidak menerima file berawalan BOM UTF-8; buang jika ada.
$bytes = [IO.File]::ReadAllBytes($cfgPath)
if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
    [IO.File]::WriteAllBytes($cfgPath, $bytes[3..($bytes.Length - 1)])
}

Remove-Item (Join-Path $dir "$base.dat"), (Join-Path $dir "$base.log") -ErrorAction SilentlyContinue
$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $jaamsim -ArgumentList "`"$cfgPath`"", '-b', '-h' -Wait -PassThru -WorkingDirectory $dir
"{0}: exit={1}, {2:N1} s" -f $base, $p.ExitCode, $sw.Elapsed.TotalSeconds
$log = Join-Path $dir "$base.log"
if (Test-Path $log) { Get-Content $log | Select-String -Pattern 'ERROR|Error|WARNING' -Context 1, 1 }
