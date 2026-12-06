# The wardrobe into Unreal in one editor session: every Import\wardrobe_<id> (textures bodies materials), then the outfit
# lists (Tools\make_wardrobe.py lists) and the levels of the slices that carry them.
#   powershell -File Tools\wardrobe_import.ps1 [-Only "a02 g05"] [-NoLevels]
param([string]$Only = '', [switch]$NoLevels, [switch]$Force)
$Root = 'E:\code\othercode\mishi_ue5'
Set-Location $Root
$log = "$Root\Saved\wardrobe_import.log"
"start $(Get-Date -Format s)" | Out-File -Encoding utf8 $log
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "an Unreal process is running - not starting another" | Out-File -Append $log; exit 3 }
& powershell -NoProfile -File Tools\ue.ps1 editor | Out-Null
$n = 0
do { Start-Sleep -Seconds 5; $n++; $r = & python Tools\ue_remote.py -c "print('up')" 2>&1 | Select-Object -Last 1 } while ($r -notmatch '^up' -and $n -lt 60)
"editor answered after $($n * 5) s" | Out-File -Append $log
$ids = Get-ChildItem Import -Directory -Filter wardrobe_* | ? { Test-Path (Join-Path $_.FullName 'female.fbx') } | % Name
if ($Only) { $want = $Only.Split(' ') | % { "wardrobe_$_" }; $ids = $ids | ? { $want -contains $_ } }
foreach ($s in $ids) {
  $t = Get-Date
  $extra = @(); if ($Force) { $extra = @('--force') }
  $out = & python Tools\ue_remote.py Tools\import_slice.py $s textures bodies materials @extra 2>&1 | Where-Object { $_ -match 'MISHI.*(female|materials:|done|warn|fail)|rror' }
  "$s $([int]((Get-Date) - $t).TotalSeconds)s | $(($out | % { ([string]$_).Substring(0, [math]::Min(160, ([string]$_).Length)) }) -join ' | ')" | Out-File -Append $log
}
if (-not $NoLevels) {
  $env:PYTHONIOENCODING = 'utf-8'
  & py -3 Tools\make_wardrobe.py lists *>> $log
  foreach ($s in 'a06_s01','a08_s01','eros04_10','eros06_10','eros15_07','g05_s01','g08_s01','j08_s01','m02_s01','fiona_s01') {
    $out = & python Tools\ue_remote.py Tools\import_slice.py $s level 2>&1 | Where-Object { $_ -match 'MISHI.*(level|done)|rror' }
    "$s level | $(($out | % { ([string]$_).Substring(0, [math]::Min(160, ([string]$_).Length)) }) -join ' | ')" | Out-File -Append $log
  }
}
& python Tools\ue_remote.py -c "import unreal; unreal.EditorAssetLibrary.save_directory('/Game/Mishi', only_if_is_dirty=True, recursive=True); unreal.SystemLibrary.quit_editor()" | Out-Null
$n = 0
while ((Get-Process UnrealEditor -ErrorAction SilentlyContinue) -and $n -lt 60) { Start-Sleep -Seconds 2; $n++ }
"end $(Get-Date -Format s)" | Out-File -Append $log
