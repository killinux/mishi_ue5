# Import exported wardrobe slices, then embed the updated outfit lists in their levels.
#   powershell -File Tools\wardrobe_import.ps1 [-Only "a02 g05" | -Only "b c k"] [-NoLevels] [-Force] [-DryRun]
param([string]$Only = '', [switch]$NoLevels, [switch]$Force, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $Root
$ids = @(Get-ChildItem Import -Directory -Filter wardrobe_* |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'female.fbx') -PathType Leaf } |
    Select-Object -ExpandProperty Name)
$scope = @()
if ($Only) {
    $want = $Only.Trim().ToLowerInvariant() -split '\s+'
    $ids = @($ids | Where-Object {
        $id = $_.Substring('wardrobe_'.Length)
        $want -contains $id -or ($id -match '^([a-z])[\d_]' -and $want -contains $Matches[1])
    })
    $missing = @($want | Where-Object {
        if ($_.Length -eq 1) { -not $DryRun -and -not ($ids -match "^wardrobe_$($_)[\d_]") }
        else { $ids -notcontains "wardrobe_$_" }
    })
    if ($missing) { throw "No exported wardrobe bodies for: $($missing -join ', ')" }
    $families = @($want | ForEach-Object { if ($_ -match '^([a-z])($|[\d_])') { $Matches[1] } } | Sort-Object -Unique)
    if ($families) { $scope = @('--families') + $families } else { $NoLevels = $true }
}
if ($DryRun) {
    Write-Output "Exported bodies selected: $($ids.Count)"
    $ids
    if (-not $NoLevels) {
        Write-Output "Current list preview, based on UE meshes already imported:"
        & python Tools\make_wardrobe.py lists --dry-run @scope
        if ($LASTEXITCODE -ne 0) { throw 'Could not preview the outfit lists' }
    }
    return
}
if (-not $ids) { throw 'No exported wardrobe bodies matched' }
$log = "$Root\Saved\wardrobe_import.log"
"start $(Get-Date -Format s)" | Out-File -Encoding utf8 $log
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "an Unreal process is running - not starting another" | Out-File -Append $log; exit 3 }

function Invoke-WardrobeImport([string]$Slice, [string[]]$Steps) {
    $t = Get-Date
    $out = @(& python Tools\ue_remote.py Tools\import_slice.py $Slice @Steps 2>&1 |
        Where-Object { $_ -match 'MISHI.*(female|materials:|level|done|warn|fail)|Warning|rror|FAILED' })
    $code = $LASTEXITCODE
    "$Slice $Steps $([int]((Get-Date) - $t).TotalSeconds)s | $($out -join ' | ')" | Add-Content $log
    # import_slice.py catches Python exceptions, so a successful remote call alone is insufficient.
    if ($code -ne 0 -or -not ($out -match 'MISHI.*done in')) { throw "$Slice failed. See $log" }
    if ($out -match 'MISHI.*done in .*, [1-9]\d* warnings') {
        Write-Warning "$Slice finished with warnings. See $log"
        if ($out -match 'no material for slots|bind .* cm apart' -or
            ($Slice -match '^wardrobe_[a-z][\d_]' -and $out -match 'no game material data')) {
            throw "$Slice has unresolved materials or a bind pose conflict. See $log"
        }
    }
}

function Start-WardrobeEditor {
    & powershell -NoProfile -File Tools\ue.ps1 editor | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Failed to start Unreal' }
    for ($n = 0; $n -lt 60; $n++) {
        Start-Sleep -Seconds 5
        $r = & python Tools\ue_remote.py -c "import unreal; print('up' if hasattr(unreal, 'CustomMaterialOutputType') else 'waiting')" 2>&1 | Select-Object -Last 1
        if ($r -match '^up') { return }
    }
    throw 'The Unreal editor did not become ready'
}

function Stop-WardrobeEditor {
    if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { return }
    & python Tools\ue_remote.py -c "import unreal; unreal.EditorAssetLibrary.save_directory('/Game/Mishi', only_if_is_dirty=True, recursive=True); unreal.SystemLibrary.quit_editor()" | Out-Null
    for ($n = 0; $n -lt 60; $n++) {
        if (-not (Get-Process UnrealEditor -ErrorAction SilentlyContinue)) { return }
        Start-Sleep -Seconds 2
    }
    throw 'Unreal is still running'
}

$steps = @('textures', 'bodies', 'materials')
if ($Force) { $steps += '--force' }
Start-WardrobeEditor
try {
    for ($i = 0; $i -lt $ids.Count; $i++) {
        # Many 4K texture imports in one editor process can exhaust VRAM.
        if ($i -gt 0 -and $i % 15 -eq 0) { Stop-WardrobeEditor; Start-WardrobeEditor }
        $s = $ids[$i]
        Invoke-WardrobeImport $s $steps
        if (-not (Test-Path -LiteralPath "Content\Mishi\$s\Female\female.uasset" -PathType Leaf)) {
            throw "$s has no imported mesh. See $log"
        }
    }
    if (-not $NoLevels) {
        $levels = @(& python Tools\make_wardrobe.py lists --levels @scope)
        if ($LASTEXITCODE -ne 0) { throw 'Could not update the outfit lists' }
        foreach ($s in $levels) { Invoke-WardrobeImport $s @('level') }
    }
} finally {
    Stop-WardrobeEditor
}
"end $(Get-Date -Format s)" | Add-Content $log
