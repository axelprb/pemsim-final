# Compile laporan akhir. Cache paket Typst disimpan di dalam folder proyek.
$root = Split-Path (Split-Path $PSScriptRoot)
$env:TYPST_PACKAGE_CACHE_PATH = Join-Path $root '.cache\typst'
$typst = Join-Path $root 'tools\typst\typst-x86_64-pc-windows-msvc\typst.exe'
& $typst compile --root $root (Join-Path $PSScriptRoot 'main.typ') (Join-Path $PSScriptRoot 'main.pdf')
