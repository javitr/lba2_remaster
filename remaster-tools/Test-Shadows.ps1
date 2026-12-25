param([string]$Candidate, [string]$Recordings)
. "$PSScriptRoot\Common.ps1"
. "$PSScriptRoot\ShadowMask.ps1"
if (!$Candidate) { $Candidate = "$work\shadow-win64\lba2cc.exe" }
if (!$Recordings) { $Recordings = "$work\runs\20261225-120917-531-replay" }
$Recordings = (Resolve-Path $Recordings).Path
$out = New-RunFolder shadows
Write-Host $out
function Get-Pixels($path) {
    $bmp = [Drawing.Bitmap]::new($path)
    try {
        $bounds = [Drawing.Rectangle]::new(0,0,640,480)
        $data = $bmp.LockBits($bounds,[Drawing.Imaging.ImageLockMode]::ReadOnly,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
        try {
            if ($data.Stride -ne 2560) {throw 'Expected 640px rows'}
            $buf = [int[]]::new(640*480)
            [Runtime.InteropServices.Marshal]::Copy($data.Scan0,$buf,0,$buf.Length)
            return ,$buf
        } finally { $bmp.UnlockBits($data) }
    } finally { $bmp.Dispose() }
}
function Test-Frame($name,$options,$ticks,$filter=0,$effect=$true) {
    $base = "$out\$name-original"
    $soft = "$out\$name"
    $env:LBA2_SOFT_SHADOW = $null
    $env:LBA2_SHADOW_TRACE = $null
    $a = Invoke-Capture $base $original $options $ticks $filter
    $env:LBA2_SOFT_SHADOW = '1'
    $env:LBA2_SHADOW_TRACE = '1'
    $b = Invoke-Capture $soft $Candidate $options $ticks $filter
    if ($a.Key -cne $b.Key) { throw "State mismatch in $name" }
    $log = Get-Content "$soft\stderr.txt" -Raw
    if ($options -contains '--replay') {
        foreach ($path in $base,$soft) {
            $s = Get-Content "$path\stderr.txt" -Raw
            if ($s -notmatch '121 ticks checked, first hash mismatch -1,' -or
                $s -notmatch '121 ticks, first world mismatch -1, first view mismatch -1') {
                throw "Replay diverged in $path"
            }
        }
    }
    if ($name -eq 'Menu') {
        foreach ($path in $base,$soft) {
            $screen = Get-Content "$path\stdout.txt" -Raw
            if ($screen -notmatch '(?s)onscreen: gamemenu.*onscreen: play') { throw 'Menu did not return to play' }
        }
    }
    if (!$effect) {
        if ($a.Hash -ne $b.Hash) { throw "Fallback changed $name" }
        "$name unchanged" | Tee-Object "$out\checks.txt" -Append
        return
    }
    $mask = Save-ShadowMask $soft
    $left = Get-Pixels "$base\frame.png"
    $right = Get-Pixels "$soft\frame.png"
    $changed = 0
    for ($i=0; $i -lt $left.Length; $i++) {
        if ($left[$i] -eq $right[$i]) {continue}
        if (!$mask.Hero.Contains($i)) {throw "$name changed pixel $i outside footprint"}
        if ($mask.Hero.Contains($i-1) -and $mask.Hero.Contains($i+1) -and
            $mask.Hero.Contains($i-640) -and $mask.Hero.Contains($i+640)) {
            throw "$name changed core pixel $i"
        }
        $changed++
    }
    if (!$changed) { throw "No visible effect in $name" }
    "$name changed=$changed covered=$($mask.Hero.Count) outside=0 core=0 state=matched" | Tee-Object "$out\checks.txt" -Append
}
$oldShadow = $env:LBA2_SOFT_SHADOW
$oldTrace = $env:LBA2_SHADOW_TRACE
try {
    Test-Frame House @('--exec','status') 60 0 $false
    Test-Frame Street @('--exec','cube 42') 60
    Test-Frame Harbor @('--exec','cube 43') 60 2
    $walk = @('--exec','cube 42','--exec-at','10','input up 100')
    foreach ($t in 25,55,85) { Test-Frame "Walk$t" $walk $t }
    Test-Frame Menu @('--exec','cube 42','--exec-at','5','cinema 0','--exec-at','65',
        'key 61 3; waitfor gamemenu; onscreen; wait 4 polls; key esc 3; waitfor play; onscreen') 120
    foreach ($route in 'Door','Street') {
        Test-Frame "$route-Replay" @('--replay',"$Recordings\$route.rec") 120
    }
    'PASS' | Tee-Object "$out\result.txt"
} finally {
    $env:LBA2_SOFT_SHADOW = $oldShadow
    $env:LBA2_SHADOW_TRACE = $oldTrace
}
