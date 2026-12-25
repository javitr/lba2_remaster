$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$original = Join-Path $root 'lba2-classic-community\build\win64\lba2cc.exe'
$game = 'C:\Program Files (x86)\DotEmu\Little Big Adventure 2'
$work = Join-Path $root 'remaster-work'
function New-RunFolder($label) {
    $directory = Join-Path $work ("runs\{0}-{1}" -f (Get-Date -Format yyyyMMdd-HHmmss-fff),$label)
    (New-Item -ItemType Directory -Path $directory -Force).FullName
}
function Get-StateKey($state) {
    $state | Select-Object -Property * -ExcludeProperty wall_ms,clock_src_ms,fps,log |
        ConvertTo-Json -Depth 100 -Compress
}
function Invoke-Capture($dir,$binary,$options,[int]$ticks=60,[int]$filter=0,[int]$dither=0) {
    $binary = (Resolve-Path $binary).Path
    $profile = Join-Path $dir 'profile'
    New-Item -ItemType Directory -Path $profile -Force | Out-Null
    "TextureFilter: $filter","DitherShading: $dither" | Set-Content "$profile\lba2.cfg" -Encoding ascii
    $arguments = @('--game-dir',$game,'--user-dir',$profile,'--headless','--no-autoexec','--no-autosave',
        '--resolution','640x480','--fixed-dt','16') + $options + @('--tick',"$ticks",'--dump-state',
        "$dir\state.json",'--screenshot',"$dir\frame.png",'--exit')
    $line = ($arguments | ForEach-Object { '"{0}"' -f $_ }) -join ' '
    [ordered]@{
        command = ('"{0}" {1}' -f $binary,$line)
        version = (& $binary --version 2>&1 | Out-String).Trim()
        sha256 = (Get-FileHash $binary).Hash
        filter = $filter
        dither = $dither
    } | ConvertTo-Json | Set-Content "$dir\run.json" -Encoding utf8
    $p = Start-Process -FilePath $binary -ArgumentList $line -WorkingDirectory $dir -WindowStyle Hidden -PassThru -RedirectStandardOutput "$dir\stdout.txt" -RedirectStandardError "$dir\stderr.txt"
    if (!$p.WaitForExit(45000)) { $p.Kill(); throw "Timeout in $dir" }
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { throw "Engine failed in $dir. See stderr.txt" }
    $state = Get-Content "$dir\state.json" -Raw -Encoding utf8 | ConvertFrom-Json
    if ($state.tick -ne $ticks) { throw "Unexpected tick in $dir" }
    $settings = Get-Content "$profile\lba2.cfg" -Raw
    if ($settings -notmatch "(?m)^TextureFilter: $filter\b" -or $settings -notmatch "(?m)^DitherShading: $dither\b") { throw "Settings mismatch in $dir" }
    [pscustomobject]@{ State=$state; Key=(Get-StateKey $state); Hash=(Get-FileHash "$dir\frame.png").Hash }
}
