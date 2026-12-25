# Reconstruct the inclusive pre-occlusion spans from one fixed-clock frame.
function Read-ShadowMask($lines, $clock) {
    $hero = [Collections.Generic.HashSet[int]]::new()
    $others = [Collections.Generic.HashSet[int]]::new()
    $active = $false
    $clipped = 0
    $split = 0
    foreach ($line in $lines) {
        if ($line -match '^\[shadow\] begin (\d+) (\d+) (-?\d+) (\d+) (\d+) (\d+)') {
            $active = [int]$Matches[2] -eq $clock
            $player = $Matches[5] -eq '1'
            $last = -1
        } elseif ($active -and $line -match '^\[shadow\] row (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+)') {
            $y = [int]$Matches[1]
            $lo = [Math]::Max([int]$Matches[2],[int]$Matches[4])
            $hi = [Math]::Min([int]$Matches[3],[int]$Matches[5])
            if ($lo -ne [int]$Matches[2] -or $hi -ne [int]$Matches[3]) { $clipped++ }
            if ($y -eq $last) { $split++ }
            $last = $y
            for ($x=$lo; $x -le $hi; $x++) {
                if ($x -lt 0 -or $x -ge 640 -or $y -lt 0 -or $y -ge 480) { throw 'Outside 640x480' }
                if ($player) { [void]$hero.Add($y*640+$x) } else { [void]$others.Add($y*640+$x) }
            }
        }
    }
    $overlap = [Collections.Generic.HashSet[int]]::new($hero)
    $overlap.IntersectWith($others)
    [pscustomobject]@{ Hero=$hero; Other=$others; Overlap=$overlap; Clipped=$clipped; Split=$split }
}

function Save-ShadowMask($dir) {
    Add-Type -AssemblyName System.Drawing
    $state = Get-Content "$dir\state.json" -Raw | ConvertFrom-Json
    $mask = Read-ShadowMask (Get-Content "$dir\stderr.txt") $state.timer_ref_hr
    if (!$mask.Hero.Count -and !$mask.Other.Count) { throw "No trace in $dir" }
    $image = [Drawing.Bitmap]::new(640,480)
    try {
        foreach ($group in 'Other','Hero','Overlap') {
            $color = @{Other='Orange'; Hero='Cyan'; Overlap='Magenta'}[$group]
            foreach ($i in $mask.$group) {
                $image.SetPixel(($i%640),[Math]::Floor($i/640),[Drawing.Color]::FromName($color))
            }
        }
        $image.Save("$dir\mask.png",[Drawing.Imaging.ImageFormat]::Png)
    } finally { $image.Dispose() }
    $mask
}

# One four-intersection scanline with a gap, clipping at both ends and another actor.
$fixture = Read-ShadowMask @('[shadow] begin 42 960 0 1 1 12',
    '[shadow] row 2 -3 3 0 12','[shadow] row 2 7 15 0 12',
    '[shadow] begin 42 960 4 1 0 12','[shadow] row 2 8 9 0 12') 960
if ($fixture.Hero.Count -ne 10 -or $fixture.Hero.Contains(1285) -or $fixture.Overlap.Count -ne 2 -or
    $fixture.Clipped -ne 2 -or $fixture.Split -ne 1) { throw 'Span mask self-test failed' }
