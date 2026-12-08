<#
FC-01 Rev C simulation reproduction runner (WP08 / FIX-009).

  pwsh -NoProfile -File rev-c/sim/run_repro.ps1 -Case power                      # 5 power-path scenarios (FC01_FAB=1)
  pwsh -NoProfile -File rev-c/sim/run_repro.ps1 -Case heli -R3 20k               # 7 heli scenarios + analysis, R3 as archived
  pwsh -NoProfile -File rev-c/sim/run_repro.ps1 -Case heli -R3 41.2k             # same with the pinned R3 = 41.2 kOhm
  pwsh -NoProfile -File rev-c/sim/run_repro.ps1 -Case all                        # power + heli(20k) + heli(41.2k)

Optional: -Copper <copper.json> replaces copper_fab.json (FC01_COPPER), -Tag <name> sets the output folder name,
-Scenarios <name,...> limits the run. Results go to rev-c/sim/out_repro/<tag>/ (git-ignored); each run writes
run.json there with command, exit code, runtime and SHA-256 of the key result files.
Requires KiCad 10.0.8 (kicad-cli.exe, python.exe with numpy, ngspice.dll) at $env:LOCALAPPDATA\Programs\KiCad\10.0\bin
or the folder given in FC01_KICAD_HOME.
#>
param(
    [ValidateSet('power', 'heli', 'all')] [string] $Case = 'all',
    [ValidateSet('20k', '41.2k')] [string] $R3 = '20k',
    [string] $Copper = '',
    [string] $Tag = '',
    [string[]] $Scenarios = @()
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$kicad = if ($env:FC01_KICAD_HOME) { $env:FC01_KICAD_HOME } else { Join-Path $env:LOCALAPPDATA 'Programs\KiCad\10.0' }
$py = Join-Path $kicad 'bin\python.exe'
if (-not (Test-Path -LiteralPath $py)) { throw "KiCad python not found: $py" }

function Invoke-Case([string] $kind, [string] $r3, [string] $tag) {
    $root = Join-Path $here (Join-Path 'out_repro' $tag)
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    $env:FC01_RUN_ROOT = $root
    $env:FC01_FAB = '1'
    $env:FC01_R3 = $r3
    if ($Copper) { $env:FC01_COPPER = (Resolve-Path -LiteralPath $Copper).Path } else { Remove-Item Env:FC01_COPPER -ErrorAction SilentlyContinue }
    $steps = @()
    if ($kind -eq 'power') {
        $steps += , (@('fc01c_power_sim.py') + $Scenarios)
        $outDir = Join-Path $root 'out_fab'
        $keys = @('results.md', 'results.json')
    } else {
        $steps += , (@('heli_system_sim.py') + $Scenarios)
        $steps += , (@('heli_analyse.py') + $Scenarios)
        $outDir = Join-Path $root 'out_heli'
        $keys = @('checks_all.json')
    }
    $log = Join-Path $root 'run.log'
    $record = [ordered]@{ case = $kind; r3 = $r3; copper = $(if ($Copper) { $env:FC01_COPPER } else { 'copper_fab.json' });
                          kicad = $kicad; started_utc = (Get-Date).ToUniversalTime().ToString('o'); steps = @() }
    $exit = 0
    foreach ($s in $steps) {
        $t0 = Get-Date
        & $py -I -B (Join-Path $here $s[0]) @($s | Select-Object -Skip 1) *>> $log
        $code = $LASTEXITCODE
        $record.steps += [ordered]@{ command = "python.exe -I -B $($s -join ' ')"; exit = $code;
                                     seconds = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1) }
        if ($code -ne 0) { $exit = $code; break }
    }
    $hashes = [ordered]@{}
    $files = @($keys | ForEach-Object { Join-Path $outDir $_ }) +
             @(Get-ChildItem -LiteralPath $outDir -Recurse -File -Include '*.cir', 'checks.csv', '*_extremes.json' -ErrorAction SilentlyContinue |
               Select-Object -ExpandProperty FullName)
    foreach ($f in $files) {
        if (Test-Path -LiteralPath $f) { $hashes[[IO.Path]::GetRelativePath($root, $f)] = (Get-FileHash -LiteralPath $f -Algorithm SHA256).Hash.ToLower() }
    }
    $record.exit = $exit
    $record.finished_utc = (Get-Date).ToUniversalTime().ToString('o')
    $record.sha256 = $hashes
    $record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $root 'run.json') -Encoding utf8
    Write-Host "$tag : exit $exit  -> $root"
    return $exit
}

$codes = @()
if ($Case -in 'power', 'all') { $codes += Invoke-Case 'power' '20k' $(if ($Tag) { $Tag } else { 'power_fab' }) }
if ($Case -eq 'heli') { $codes += Invoke-Case 'heli' $R3 $(if ($Tag) { $Tag } else { "heli_r3_$R3" }) }
if ($Case -eq 'all') { foreach ($r in '20k', '41.2k') { $codes += Invoke-Case 'heli' $r "heli_r3_$r" } }
if ($codes | Where-Object { $_ -ne 0 }) { exit 1 }
exit 0
