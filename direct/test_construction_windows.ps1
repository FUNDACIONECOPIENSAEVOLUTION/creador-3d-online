# Requires PowerShell 5.1+, Rust and the already installed CAD engines.
[CmdletBinding()]
param(
 [string]$FreeCADCmd = 'D:\EcoBlend-Studio\Software\FreeCAD\FreeCAD_1.1.4-Windows-x86_64-py311\bin\freecadcmd.exe',
 [string]$Blender = 'D:\EcoBlend-Studio\Software\Blender\blender-4.5.17-windows-x64\blender.exe',
 [string]$Projects = 'D:\EcoBlend-Studio\ConstructionTests',
 [string]$HouseSpec = '',
 [string]$MepSpec = '',
 [switch]$MepRegression
)
$ErrorActionPreference = 'Stop'
$Direct = $PSScriptRoot
$Manifest = Join-Path $Direct 'ecocore\Cargo.toml'
foreach ($p in @($FreeCADCmd,$Blender,$Manifest)) {
 if (!(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing required file: $p" }
}
Get-Command cargo -ErrorAction Stop | Out-Null
New-Item -ItemType Directory -Force -Path $Projects | Out-Null
$Target = Join-Path $Projects 'rust-target'
if ($MepRegression) {
 if ($HouseSpec -or $MepSpec) { throw 'MepRegression uses bundled synthetic fixtures only' }
 $HouseSpec = Join-Path $Direct 'construction_example_mm.tsv'
 $MepSpec = Join-Path $Direct 'construction_mep_example_m.tsv'
}
if ($MepSpec -and !$HouseSpec) { throw 'MEP requires HouseSpec' }
foreach ($p in @($HouseSpec,$MepSpec)) { if ($p -and !(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing input: $p" } }
& cargo test --offline --manifest-path $Manifest --target-dir $Target --bin eco_scale --bin eco_mep --bin ecoia_mission --bin eco_house_spec
if ($LASTEXITCODE -ne 0) { throw 'Rust unit tests failed' }
& cargo build --offline --release --manifest-path $Manifest --target-dir $Target --bin eco_factory --bin eco_scale --bin eco_house_spec --bin eco_mep
if ($LASTEXITCODE -ne 0) { throw 'Rust build failed' }
$Exe = Join-Path $Target 'release\eco_factory.exe'
$Before = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | ForEach-Object FullName)
if ($MepSpec) {
 & $Exe $FreeCADCmd $Blender $Direct $Projects $HouseSpec $MepSpec
} elseif ($HouseSpec) {
 & $Exe $FreeCADCmd $Blender $Direct $Projects $HouseSpec
} else {
 & $Exe $FreeCADCmd $Blender $Direct $Projects
}
if ($LASTEXITCODE -ne 0) { throw "Factory failed. Inspect logs in $Projects" }
if ($MepSpec) {
 $New = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | Where-Object { $_.FullName -notin $Before })
 if ($New.Count -ne 1) { throw 'Cannot uniquely identify new test output' }
 $Report = Get-Content -LiteralPath (Join-Path $New[0].FullName 'mep_host_clashes.json') -Raw | ConvertFrom-Json
 if ($Report.intersection_errors -ne 0 -or $Report.engineering_verified -ne $false) { throw 'Unexpected audit status' }
 if ($MepRegression) {
  $Hits = @($Report.issues | Where-Object { $_.route_id -eq 'E_Clash' -and $_.host_id -eq 'Partition' -and $_.overlap_mm3 -gt 0 })
  if ($Hits.Count -ne 1 -or $Report.issue_count -ne 1) { throw 'Synthetic clash regression failed' }
  $Components = @(Import-Csv -LiteralPath (Join-Path $New[0].FullName 'mep_components.csv'))
  if ($Components.Count -ne 4) { throw 'MEP component count mismatch' }
 }
 Write-Host "MEP geometry audit completed (not engineering approval): $($New[0].FullName)"
}
Write-Host "CAD-first bounds acceptance completed. Reports: $Projects"
# Does not install or replace EcoBlend, ECOdot, FreeCAD, or Blender.
