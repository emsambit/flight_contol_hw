$ErrorActionPreference = 'Stop'
$bin = Join-Path $env:LOCALAPPDATA 'Programs/KiCad/10.0/bin'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pcb = Join-Path $root 'kicad/FC01-RevC.kicad_pcb'
$sch = [IO.Path]::ChangeExtension($pcb, 'kicad_sch')
$inputs = @(Get-ChildItem (Join-Path $root 'kicad') -File -Recurse |
    Where-Object { $_.Name -notlike '*.lck' -and $_.Extension -ne '.kicad_prl' } |
    Select-Object -ExpandProperty FullName)
$inputs += Join-Path $root 'FC01-RevC-bom.csv'
$inputs += Join-Path $root 'design.json'
$before = Get-FileHash -LiteralPath $inputs
function Invoke-KiCadStep($program, $arguments) {
    & (Join-Path $bin $program) @arguments
    if ($LASTEXITCODE) { throw "$program failed with exit $LASTEXITCODE" }
}
try {
    Invoke-KiCadStep 'kicad-cli.exe' @('pcb','drc','--format','json','--schematic-parity','--refill-zones','-o',(Join-Path $PSScriptRoot 'drc.json'),$pcb)
    Invoke-KiCadStep 'kicad-cli.exe' @('sch','erc','--format','json','-o',(Join-Path $PSScriptRoot 'erc.json'),$sch)
    Invoke-KiCadStep 'python.exe' @('-B',(Join-Path $PSScriptRoot 'extract.py'))
    Invoke-KiCadStep 'python.exe' @((Join-Path $PSScriptRoot 'report.py'))
} finally {
    $after = Get-FileHash -LiteralPath $inputs
    if (Compare-Object $before $after -Property Path,Hash) { throw 'A protected source file changed.' }
}
