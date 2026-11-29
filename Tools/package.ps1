# The game as an exe (user 11-29: "把这个游戏做成exe吧"): the menu (pick a character -> her battles / her rooms), every
# imported scene, packed for Windows.
#   powershell -File Tools\package.ps1 [-Config Development|Shipping] [-Out <dir>] [-SkipMenu] [-NoCook]
# Steps: Tools\make_menu.py (the list and its pictures; stills of scenes it has none of yet) -> the editor makes the menu's
# level (Tools\import_menu.py) -> Unreal's BuildCookRun (build the game, cook /Game/Mishi, pack, archive to <Out>) -> the
# scenes' baked effects (Import\<slice>\fx: read from disk at run time) copied beside the game.
# The result is <Out>\Windows\MishiUE.exe.  It holds the game's characters: for this computer only - never upload it.
param(
    [ValidateSet('Development', 'Shipping')][string]$Config = 'Development',
    [string]$Out = '',
    [switch]$SkipMenu,
    [switch]$NoCook
)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Project = Join-Path $Root 'MishiUE.uproject'
if (-not $Out) { $Out = Join-Path $Root 'out\package' }
$started = Get-Date

function Find-Engine {
    $roots = New-Object System.Collections.Generic.List[string]
    $dat = 'C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path $dat) {
        foreach ($i in (Get-Content $dat -Raw | ConvertFrom-Json).InstallationList) { if ($i.AppName -like 'UE_*') { $roots.Add($i.InstallLocation) } }
    }
    foreach ($base in 'D:\Program Files\Epic Games', 'C:\Program Files\Epic Games') {
        foreach ($d in Get-ChildItem $base -Directory -Filter 'UE_5*' -ErrorAction SilentlyContinue) { $roots.Add($d.FullName) }
    }
    $found = $roots | Where-Object { $_ -and (Test-Path (Join-Path $_ 'Engine\Build\BatchFiles\RunUAT.bat')) } | Sort-Object -Unique
    return $found | Sort-Object -Descending | Select-Object -First 1
}
$Engine = Find-Engine
if (-not $Engine) { Write-Host 'No Unreal Engine found'; exit 1 }
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { Write-Host 'An Unreal editor or game is running: close it first (the build and the cook need the files).'; exit 3 }

if (-not $SkipMenu) {
    Write-Host '== the menu: its list and pictures'
    & python (Join-Path $Root 'Tools\make_menu.py')
    if ($LASTEXITCODE -ne 0) { exit 1 }
    Write-Host '== the menu level (the editor, then closed again)'
    & powershell -NoProfile -File (Join-Path $Root 'Tools\ue.ps1') editor | Out-Null
    $n = 0
    do { Start-Sleep -Seconds 5; $n++; $r = & python (Join-Path $Root 'Tools\ue_remote.py') -c "print('up')" 2>&1 | Select-Object -Last 1 } while ($r -notmatch '^up' -and $n -lt 72)
    & python (Join-Path $Root 'Tools\ue_remote.py') (Join-Path $Root 'Tools\import_menu.py') 2>&1 | Where-Object { $_ -match 'MISHI|rror' }
    & python (Join-Path $Root 'Tools\ue_remote.py') -c "import unreal; unreal.EditorAssetLibrary.save_directory('/Game/Mishi', only_if_is_dirty=True, recursive=True); unreal.SystemLibrary.quit_editor()" | Out-Null
    $n = 0
    while ((Get-Process UnrealEditor -ErrorAction SilentlyContinue) -and $n -lt 90) { Start-Sleep -Seconds 2; $n++ }
}

if (-not $NoCook) {
    Write-Host "== BuildCookRun ($Config) -> $Out"
    $uat = Join-Path $Engine 'Engine\Build\BatchFiles\RunUAT.bat'
    $log = Join-Path $Root ("_work\package_{0}.log" -f (Get-Date -Format 'MMdd_HHmmss'))
    # every level by name: "always cook /Game/Mishi" brings the levels' assets but not the levels themselves (11-29: the menu
    # opened, a scene did not - "Failed to load package /Game/Mishi/Maps/a06_s01")
    $maps = (Get-ChildItem (Join-Path $Root 'Content\Mishi\Maps') -Filter '*.umap' | ForEach-Object { '/Game/Mishi/Maps/' + $_.BaseName }) -join '+'
    Write-Host "   levels: $maps"
    & $uat BuildCookRun "-project=$Project" -noP4 -platform=Win64 "-clientconfig=$Config" -build -cook "-map=$maps" -stage -pak -iostore -archive `
        "-archivedirectory=$Out" -prereqs -nocompileeditor -unattended -utf8output *> $log
    $code = $LASTEXITCODE
    Get-Content $log | Select-String -Pattern 'BUILD SUCCESSFUL|BUILD FAILED|Error:|error ' | Select-Object -Last 12 | ForEach-Object { $_.Line }
    if ($code -ne 0) { Write-Host "BuildCookRun failed ($code): $log"; exit $code }
}

Write-Host '== the scenes'' baked effects'
$game = Join-Path $Out 'Windows\MishiUE'
$copied = 0
foreach ($dir in Get-ChildItem (Join-Path $Root 'Import') -Directory) {
    $fx = Join-Path $dir.FullName 'fx'
    $index = Join-Path $fx 'fx_index.json'
    if (-not (Test-Path $index)) { continue }
    $dst = Join-Path $game ("Import\{0}\fx" -f $dir.Name)
    New-Item -ItemType Directory -Force -Path $dst | Out-Null
    Copy-Item $index $dst -Force
    foreach ($bin in Get-ChildItem $fx -Filter 'fx_*.bin') { Copy-Item $bin.FullName $dst -Force; $copied++ }
}
$exe = Join-Path $Out 'Windows\MishiUE.exe'
$size = (Get-ChildItem $Out -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1GB
Write-Host ("done in {0:N0} min: {1} ({2:N1} GB in all, {3} effect files)" -f ((Get-Date) - $started).TotalMinutes, $exe, $size, $copied)
