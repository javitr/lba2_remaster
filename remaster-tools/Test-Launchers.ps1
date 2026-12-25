param([Parameter(Mandatory)][string]$Reference)
. "$PSScriptRoot\Common.ps1"
$Reference = (Resolve-Path $Reference).Path
if (!(Test-Path "$Reference\result.txt")) { throw 'Supply a passing Compare.ps1 run directory.' }
$dir = New-RunFolder launch
Write-Host $dir
# Keep the relative layout and launch exact copies without opening either live profile.
$stage = Join-Path $dir 'lba2-classic-community\build\win64'
New-Item -ItemType Directory -Path $stage -Force | Out-Null
Copy-Item "$(Split-Path $original)\*" $stage
Copy-Item "$root\Play-LBA2.cmd","$root\Play-LBA2-Enhanced.cmd" $dir
foreach ($pass in 'classic','preview','restart') {
    $cmd = 'Play-LBA2-Enhanced.cmd'
    $profile = 'player-enhanced'
    $filter = 2
    if ($pass -eq 'classic') {
        $cmd = 'Play-LBA2.cmd'
        $profile = 'player'
        $filter = 0
    }
    & "$dir\$cmd" --headless --no-autosave --boot title --exec "waitfor title; onscreen; gfx_texfilter; exit" --tick 50 --exit *> "$dir\$pass.log"
    $log = Get-Content "$dir\$pass.log" -Raw
    $cfg = Get-Content "$dir\$profile\lba2.cfg" -Raw
    if ($LASTEXITCODE -ne 0 -or $log -notmatch 'onscreen: title, cursor Nueva Partida' -or
        $log -notmatch "gfx_texfilter = $filter\b" -or $cfg -notmatch '(?m)^DitherShading: 0\b') { throw "Inspect $dir\$pass.log" }
    "$pass reached Spanish title with filter $filter"
}
foreach ($place in 'House','Street','Harbor') {
    $cmd = @{House='status';Street='cube 42';Harbor='cube 43'}[$place]
    & "$dir\Play-LBA2-Enhanced.cmd" --no-autosave --no-autoexec --headless --fixed-dt 16 --resolution 640x480 --exec $cmd --tick 60 --dump-state "$dir\$place.json" --screenshot "$dir\$place.png" --exit *> "$dir\$place.log"
    if ($LASTEXITCODE) { throw "Inspect $dir\$place.log" }
    $ref = "$Reference\$place-60-Filter"
    $expected = Get-StateKey (Get-Content "$ref\state.json" -Raw -Encoding utf8 | ConvertFrom-Json)
    $actual = Get-StateKey (Get-Content "$dir\$place.json" -Raw -Encoding utf8 | ConvertFrom-Json)
    if ($actual -cne $expected -or (Get-FileHash "$dir\$place.png").Hash -ne (Get-FileHash "$ref\frame.png").Hash) {
        throw "$place preview diverged from reference"
    }
    "$place matched"
}
'PASS' | Tee-Object "$dir\result.txt"
