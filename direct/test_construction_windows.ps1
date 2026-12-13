# Requires PowerShell 5.1+, Rust and the already installed CAD engines.
[CmdletBinding()]
param(
 [string]$FreeCADCmd = 'D:\EcoBlend-Studio\Software\FreeCAD\FreeCAD_1.1.4-Windows-x86_64-py311\bin\freecadcmd.exe',
 [string]$Blender = 'D:\EcoBlend-Studio\Software\Blender\blender-4.5.17-windows-x64\blender.exe',
 [string]$Projects = 'D:\EcoBlend-Studio\ConstructionTests',
 [string]$HouseSpec = ''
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
& cargo test --offline --manifest-path $Manifest --target-dir $Target --bin eco_scale --bin eco_mep --bin ecoia_mission --bin eco_house_spec
if ($LASTEXITCODE -ne 0) { throw 'Rust unit tests failed' }
& cargo build --offline --release --manifest-path $Manifest --target-dir $Target --bin eco_factory --bin eco_scale --bin eco_house_spec
if ($LASTEXITCODE -ne 0) { throw 'Rust build failed' }
$Exe = Join-Path $Target 'release\eco_factory.exe'
if ($HouseSpec) {
 & $Exe $FreeCADCmd $Blender $Direct $Projects $HouseSpec
} else {
 & $Exe $FreeCADCmd $Blender $Direct $Projects
}
if ($LASTEXITCODE -ne 0) { throw "Factory failed. Inspect logs in $Projects" }
Write-Host "CAD-first bounds acceptance completed. Reports: $Projects"
# Does not install or replace EcoBlend, ECOdot, FreeCAD, or Blender.
