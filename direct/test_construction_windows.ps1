# Requires PowerShell 5.1+, Rust and the already installed CAD engines.
[CmdletBinding()]
param(
 [string]$FreeCADCmd = 'D:\EcoBlend-Studio\Software\FreeCAD\FreeCAD_1.1.4-Windows-x86_64-py311\bin\freecadcmd.exe',
 [string]$Blender = 'D:\EcoBlend-Studio\Software\Blender\blender-4.5.17-windows-x64\blender.exe',
 [string]$Projects = 'D:\EcoBlend-Studio\ConstructionTests',
 [string]$HouseSpec = '',
 [string]$MepSpec = '',
 [string]$ClearanceSpec = '',
 [switch]$MepRegression,
 [switch]$StructureRegression,
 [switch]$LevelRegression,
 [switch]$StairRegression,
 [switch]$BendRegression,
 [switch]$BimProbeOnly
)
$ErrorActionPreference = 'Stop'
if ($BendRegression -and ($StairRegression -or $LevelRegression -or $StructureRegression -or $MepRegression -or $BimProbeOnly -or $HouseSpec -or $MepSpec -or $ClearanceSpec)) { throw 'BendRegression uses its own fixture only' }
$Direct = $PSScriptRoot
$Manifest = Join-Path $Direct 'ecocore\Cargo.toml'
$Required = if ($BimProbeOnly) { @($FreeCADCmd) } else { @($FreeCADCmd,$Blender,$Manifest) }
foreach ($p in $Required) {
 if (!(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing required file: $p" }
}
if ($BimProbeOnly) {
 New-Item -ItemType Directory -Force -Path $Projects | Out-Null
 $ProbeDir = Join-Path $Projects ("bim-probe-" + [Guid]::NewGuid().ToString("N"))
 New-Item -ItemType Directory -Path $ProbeDir | Out-Null
 $Probe = Join-Path $ProbeDir 'probe.py'
 $env:ECO_BIM_PROBE_OUT = Join-Path $ProbeDir 'capabilities.json'
 @'
import FreeCAD as App
import importlib, inspect, json, os
from pathlib import Path
report={"version":list(App.Version()),"gui":bool(App.GuiUp),"scope":"import_and_callable_discovery_only","geometry_verified":False,"modules":{}}
for name in ("Part","Arch","ArchPipe","Bim","nativeifc","ifcopenshell","TechDraw"):
    item={}
    try:
        mod=importlib.import_module(name)
        item["imported"]=True
        item["callables"]={}
        for attr in ("makePipe","makePipeConnector","makeWall","makeStructure","makeWindow","makeOpening"):
            func=getattr(mod,attr,None)
            if callable(func):
                try: item["callables"][attr]=str(inspect.signature(func))
                except (TypeError,ValueError): item["callables"][attr]="signature unavailable"
    except Exception as exc:
        item={"imported":False,"error":str(exc)[:500]}
    report["modules"][name]=item
Path(os.environ["ECO_BIM_PROBE_OUT"]).write_text(json.dumps(report,indent=2),encoding="utf8")
'@ | Set-Content -LiteralPath $Probe -Encoding UTF8
 try {
  $Process = Start-Process -FilePath $FreeCADCmd -ArgumentList ('"' + $Probe + '"') -PassThru -NoNewWindow -RedirectStandardOutput (Join-Path $ProbeDir 'stdout.log') -RedirectStandardError (Join-Path $ProbeDir 'stderr.log')
  if (!$Process.WaitForExit(120000)) { $Process.Kill(); $Process.WaitForExit(); throw 'BIM capability probe timed out' }
  if ($Process.ExitCode -ne 0 -or !(Test-Path -LiteralPath $env:ECO_BIM_PROBE_OUT)) { throw "BIM capability probe failed: $ProbeDir" }
  Get-Content -LiteralPath $env:ECO_BIM_PROBE_OUT -Raw
 } finally { Remove-Item Env:ECO_BIM_PROBE_OUT -ErrorAction SilentlyContinue }
 return
}
Get-Command cargo -ErrorAction Stop | Out-Null
New-Item -ItemType Directory -Force -Path $Projects | Out-Null
$Target = Join-Path $Projects 'rust-target'
if ($BendRegression) { $HouseSpec = Join-Path $Direct 'construction_bend_example_mm.tsv' }
if ($StairRegression) {
 if ($LevelRegression -or $StructureRegression -or $MepRegression -or $HouseSpec -or $MepSpec -or $ClearanceSpec -or $BimProbeOnly) { throw 'StairRegression uses bundled fixtures only' }
 $HouseSpec = Join-Path $Direct 'construction_stair_example_mm.tsv'
}
if ($LevelRegression) {
 if ($StructureRegression -or $MepRegression -or $HouseSpec -or $MepSpec -or $ClearanceSpec) { throw 'LevelRegression uses bundled fixtures only' }
 $HouseSpec = Join-Path $Direct 'construction_levels_example_mm.tsv'
}
if ($StructureRegression) {
 if ($MepRegression -or $HouseSpec -or $MepSpec -or $ClearanceSpec) { throw "StructureRegression uses its own fixtures" }
 $HouseSpec = Join-Path $Direct "construction_structure_example_mm.tsv"
 $MepSpec = Join-Path $Direct "construction_structure_mep_example_m.tsv"
}
if ($MepRegression) {
 if ($HouseSpec -or $MepSpec -or $ClearanceSpec) { throw 'MepRegression uses bundled synthetic fixtures only' }
 $HouseSpec = Join-Path $Direct 'construction_example_mm.tsv'
 $MepSpec = Join-Path $Direct 'construction_mep_example_m.tsv'
 $ClearanceSpec = Join-Path $Direct 'construction_clearance_example_mm.tsv'
}
if ($MepSpec -and !$HouseSpec) { throw 'MEP requires HouseSpec' }
if ($ClearanceSpec -and !$MepSpec) { throw "Clearance requires MepSpec" }
foreach ($p in @($HouseSpec,$MepSpec,$ClearanceSpec)) { if ($p -and !(Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing input: $p" } }
& cargo test --offline --manifest-path $Manifest --target-dir $Target --bin eco_scale --bin eco_mep --bin ecoia_mission --bin eco_house_spec --bin eco_cut_plan
if ($LASTEXITCODE -ne 0) { throw 'Rust unit tests failed' }
& cargo build --offline --release --manifest-path $Manifest --target-dir $Target --bin eco_factory --bin eco_scale --bin eco_house_spec --bin eco_mep --bin eco_cut_plan
if ($LASTEXITCODE -ne 0) { throw 'Rust build failed' }
$Exe = Join-Path $Target 'release\eco_factory.exe'
$Before = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | ForEach-Object FullName)
if ($ClearanceSpec) {
 & $Exe $FreeCADCmd $Blender $Direct $Projects $HouseSpec $MepSpec $ClearanceSpec
} elseif ($MepSpec) {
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
 if ($ClearanceSpec) {
  $Clear = Get-Content -LiteralPath (Join-Path $New[0].FullName 'mep_clearance.json') -Raw | ConvertFrom-Json
  if ($Clear.engineering_verified -ne $false -or @($Clear.checks | Where-Object status -eq 'measurement_failed').Count -gt 0) { throw 'Clearance measurement audit failed' }
  if ($MepRegression) {
   $Fail = @($Clear.checks | Where-Object { $_.route_a -eq 'E_Clash' -and $_.route_b -eq 'E_Opening' -and $_.status -eq 'below_requirement' -and [Math]::Abs($_.distance_mm - 1060) -lt 1 })
   $Pass = @($Clear.checks | Where-Object { $_.route_a -eq 'W_Clear' -and $_.route_b -eq 'H_Clear' -and $_.status -eq 'meets_input_requirement' })
   if ($Fail.Count -ne 1 -or $Pass.Count -ne 1 -or @($Clear.checks).Count -ne 2) { throw 'Synthetic clearance regression failed' }
  }
 }
 if ($MepRegression) {
  $Hits = @($Report.issues | Where-Object { $_.route_id -eq 'E_Clash' -and $_.host_id -eq 'Partition' -and $_.overlap_mm3 -gt 0 })
  if ($Hits.Count -ne 1 -or $Report.issue_count -ne 1) { throw 'Synthetic clash regression failed' }
  $Components = @(Import-Csv -LiteralPath (Join-Path $New[0].FullName 'mep_components.csv'))
  if ($Components.Count -ne 4) { throw 'MEP component count mismatch' }
 }
 if ($StructureRegression) {
  $Hits = @($Report.issues | Where-Object { $_.route_id -eq 'CrossColumn' -and $_.host_id -eq 'C1' -and $_.host_role -eq 'column' -and $_.overlap_mm3 -gt 0 })
  if ($Hits.Count -ne 1 -or $Report.issue_count -ne 1) { throw 'Structural coordination regression failed' }
  $Mesh = Get-Content -LiteralPath (Join-Path $New[0].FullName 'cad_meshes.json') -Raw | ConvertFrom-Json
  $Expected = @{ F1='foundation'; C1='column'; B1='beam'; S1='slab' }
  foreach ($Id in $Expected.Keys) {
   $Items = @($Mesh.meshes | Where-Object { $_.id -eq $Id -and $_.system -eq 'structure' -and $_.component_role -eq $Expected[$Id] })
   if ($Items.Count -ne 1) { throw "Missing structural metadata: $Id" }
  }
  $Qty = @(Import-Csv -LiteralPath (Join-Path $New[0].FullName 'quantities.csv'))
  foreach ($Id in $Expected.Keys) {
   $Items = @($Qty | Where-Object { $_.component_id -eq $Id -and $_.geometry_role -eq $Expected[$Id] })
   if ($Items.Count -ne 1) { throw "Missing structural quantities: $Id" }
  }
 }
 Write-Host "MEP geometry audit completed (not engineering approval): $($New[0].FullName)"
}
if ($LevelRegression) {
 $New = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | Where-Object { $_.FullName -notin $Before })
 if ($New.Count -ne 1) { throw 'Cannot uniquely identify level regression output' }
 $Root = $New[0].FullName
 $Index = Get-Content -LiteralPath (Join-Path $Root 'section_previews.json') -Raw | ConvertFrom-Json
 $Snapshot = Get-Content -LiteralPath (Join-Path $Root 'coordination_snapshot.json') -Raw | ConvertFrom-Json
 $CadHash = (Get-FileHash -LiteralPath (Join-Path $Root 'cad_meshes.json') -Algorithm SHA256).Hash.ToLowerInvariant()
 if ($Index.cad_revision -ne $CadHash -or $Index.engineering_verified -ne $false -or @($Index.sheets).Count -ne 4) { throw 'Invalid section revision' }
 $Expected = @{Base=-250; Ground=1200; Upper=4200; Roof=6075}
 foreach ($Level in $Expected.Keys) {
  $Sheets = @($Index.sheets | Where-Object { $_.level -eq $Level -and $_.cut_z_mm -eq $Expected[$Level] -and $_.cut_source -eq 'explicit' -and $_.section_edges -gt 0 })
  if ($Sheets.Count -ne 1) { throw "Invalid section: $Level" }
  $Sheet = $Sheets[0]
  if ($Sheet.file -notmatch '^section_preview_[0-9]{2}\.svg$') { throw 'Invalid section filename' }
  $Hash = (Get-FileHash -LiteralPath (Join-Path $Root $Sheet.file) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Hash -ne $Sheet.sha256 -or $Hash -ne $Snapshot.sha256.($Sheet.file)) { throw "Section hash mismatch: $Level" }
 }
 $Vertical = Get-Content -LiteralPath (Join-Path $Root 'vertical_sections.json') -Raw | ConvertFrom-Json
 if ($Vertical.cad_revision -ne $CadHash -or $Vertical.engineering_verified -ne $false -or @($Vertical.sheets).Count -ne 2) { throw 'Invalid vertical section index' }
 $Axes = @{SectionAA='X'; SectionBB='Y'}
 foreach ($Id in $Axes.Keys) {
  $Found = @($Vertical.sheets | Where-Object { $_.id -eq $Id -and $_.axis -eq $Axes[$Id] -and $_.coordinate_mm -eq 500 -and $_.section_edges -gt 0 })
  if ($Found.Count -ne 1) { throw "Invalid vertical section: $Id" }
  $Sheet = $Found[0]
  if ($Sheet.file -notmatch '^vertical_section_[0-9]{2}\.svg$') { throw 'Invalid vertical filename' }
  $Hash = (Get-FileHash -LiteralPath (Join-Path $Root $Sheet.file) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Hash -ne $Sheet.sha256 -or $Hash -ne $Snapshot.sha256.($Sheet.file)) { throw "Vertical hash mismatch: $Id" }
 }
 $Elev = Get-Content -LiteralPath (Join-Path $Root 'elevation_previews.json') -Raw | ConvertFrom-Json
 if ($Elev.cad_revision -ne $CadHash -or $Elev.engineering_verified -ne $false) { throw 'Invalid elevation revision' }
 if ($Elev.status -ne 'generated_unverified' -or @($Elev.sheets).Count -ne 4 -or @($Elev.errors).Count -ne 0) {
  throw "TechDraw elevation regression incomplete: $Root"
 }
 foreach ($Name in @('Xminus','Xplus','Yminus','Yplus')) {
  $Filename = "elevation_$Name.svg"
  $Found = @($Elev.sheets | Where-Object { $_.file -eq $Filename -and $_.visible_edges -gt 0 })
  if ($Found.Count -ne 1) { throw "Invalid elevation: $Name" }
  $Hash = (Get-FileHash -LiteralPath (Join-Path $Root $Filename) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Hash -ne $Found[0].sha256 -or $Hash -ne $Snapshot.sha256.($Filename)) { throw "Elevation hash mismatch: $Name" }
 }
 Write-Host "Multilevel section regression completed: $Root"
}
if ($StairRegression) {
 $New = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | Where-Object { $_.FullName -notin $Before })
 if ($New.Count -ne 1) { throw 'Cannot uniquely identify stair regression output' }
 $Root = $New[0].FullName
 $Snapshot = Get-Content -LiteralPath (Join-Path $Root 'coordination_snapshot.json') -Raw | ConvertFrom-Json
 foreach ($Name in @('cad_meshes.json','demo.FCStd','demo.glb','stair_geometry.json','stair_coordination.json','stair_headroom.json')) {
  $Hash = (Get-FileHash -LiteralPath (Join-Path $Root $Name) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Hash -ne $Snapshot.sha256.($Name)) { throw "Stair snapshot mismatch: $Name" }
 }
 $Geometry = Get-Content -LiteralPath (Join-Path $Root 'stair_geometry.json') -Raw | ConvertFrom-Json
 $Clashes = Get-Content -LiteralPath (Join-Path $Root 'stair_coordination.json') -Raw | ConvertFrom-Json
 $Headroom = Get-Content -LiteralPath (Join-Path $Root 'stair_headroom.json') -Raw | ConvertFrom-Json
 if ($Geometry.engineering_verified -ne $false -or $Clashes.engineering_verified -ne $false -or $Headroom.engineering_verified -ne $false -or $Headroom.reference_verified -ne $false) { throw 'Unexpected certification flag' }
 if (@($Geometry.stairs).Count -ne 2 -or $Headroom.steps_checked -ne 40 -or $Clashes.intersection_errors -ne 0 -or $Headroom.intersection_errors -ne 0) { throw 'Unexpected stair counts or geometry errors' }
 foreach ($Id in @('Flight1','FlightClear')) {
  $Found = @($Geometry.stairs | Where-Object { $_.id -eq $Id -and $_.step_count -eq 20 -and $_.height_mm -eq 3000 -and $_.run_mm -eq 5600 -and $_.lower_level -eq 'Lower' -and $_.upper_level -eq 'Upper' })
  if ($Found.Count -ne 1 -or $Headroom.requirements_mm.($Id) -ne 2000) { throw "Stair metadata mismatch: $Id" }
 }
 $Hits = @($Clashes.issues | Where-Object { $_.stair_id -eq 'Flight1' -and $_.host_id -eq 'Obstruction' -and $_.status -eq 'review_required' -and $_.overlap_mm3 -gt 0 })
 if ($Hits.Count -ne 1 -or $Clashes.issue_count -ne 1) { throw 'Unexpected solid stair intersections' }
 # Analytic fixture: positive overlap with the slab occurs on treads 15..17.
 $Expected = @(15,16,17)
 $Hits = @($Headroom.issues | Where-Object { $_.stair_id -eq 'Flight1' -and $_.host_id -eq 'Obstruction' -and $_.status -eq 'required_envelope_obstructed' -and $_.overlap_mm3 -gt 0 })
 if ($Hits.Count -ne 3 -or $Headroom.issue_count -ne 3 -or @($Headroom.issues).Count -ne 3) { throw 'Unexpected headroom intersections' }
 foreach ($Step in $Expected) {
  if (@($Hits | Where-Object step -eq $Step).Count -ne 1) { throw "Missing obstructed tread: $Step" }
 }
 Write-Host "Synthetic stair regression completed (not engineering approval): $Root"
}
if ($BendRegression) {
 $New = @(Get-ChildItem -LiteralPath $Projects -Directory -Filter 'job-construction-*' | Where-Object { $_.FullName -notin $Before })
 if ($New.Count -ne 1) { throw 'Cannot uniquely identify bend regression output' }
 $Root = $New[0].FullName
 $Snapshot = Get-Content -LiteralPath (Join-Path $Root 'coordination_snapshot.json') -Raw | ConvertFrom-Json
 foreach ($Name in @('cad_meshes.json','demo.FCStd','demo.glb','tube_bends.json')) {
  $Hash = (Get-FileHash -LiteralPath (Join-Path $Root $Name) -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($Hash -ne $Snapshot.sha256.($Name)) { throw "Bend snapshot mismatch: $Name" }
 }
 $Report = Get-Content -LiteralPath (Join-Path $Root 'tube_bends.json') -Raw | ConvertFrom-Json
 if ($Report.scope -ne 'ideal_planar_round_tube_bends' -or $Report.engineering_verified -ne $false -or @($Report.profiles).Count -ne 3) { throw 'Invalid bend report' }
 $Angles = @{Quarter=90; Reverse=-180; Ring=360}
 $Mesh = Get-Content -LiteralPath (Join-Path $Root 'cad_meshes.json') -Raw | ConvertFrom-Json
 foreach ($Id in $Angles.Keys) {
  $Found = @($Report.profiles | Where-Object id -eq $Id)
  if ($Found.Count -ne 1) { throw "Missing bend: $Id" }
  $B = $Found[0]
  $Length = 500 * [Math]::Abs($Angles[$Id]) * [Math]::PI / 180
  $Area = [Math]::PI * ( [Math]::Pow(48.3/2,2) - [Math]::Pow(48.3/2-2.6,2) )
  $Volume = $Area * $Length
  if ($B.sweep_deg -ne $Angles[$Id] -or $B.forming_verified -ne $false -or [Math]::Abs($B.centerline_length_mm-$Length) -gt 0.001 -or [Math]::Abs($B.volume_mm3-$Volume) -gt ($Volume*0.000001)) { throw "Bend geometry mismatch: $Id" }
  if (@($Mesh.meshes | Where-Object { $_.id -eq $Id -and $_.component_role -eq 'tube_bend' }).Count -ne 1) { throw "Missing bend mesh metadata: $Id" }
 }
 Write-Host "Synthetic bend regression completed (not manufacturing approval): $Root"
}
Write-Host "CAD-first bounds acceptance completed. Reports: $Projects"
# Does not install or replace EcoBlend, ECOdot, FreeCAD, or Blender.
