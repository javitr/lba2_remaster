param([string]$Candidate, [switch]$Motion)
. "$PSScriptRoot\Common.ps1"
if (!$Candidate) { $Candidate = $original }
if ($env:LBA2_TEXFILTER) { throw 'Clear LBA2_TEXFILTER before comparing.' }
$label = if ($Motion) { 'motion' } else { 'compare' }
$out = New-RunFolder $label
Write-Host $out
$html = @'
<!doctype html><meta charset="utf-8"><title>Citadel Island | Frame comparison</title>
<style>
body{background:#101820;color:#eee9d9;font:16px/1.5 system-ui;margin:32px auto;width:1296px}
header{position:sticky;top:0;background:#101820f5;z-index:2;padding:12px 0;border-bottom:1px solid #536571}
h1{font-size:24px;margin:0}h2{font-size:18px;font-weight:500;color:#86d3cb;margin:30px 0 8px}
section{display:flex;gap:16px}figure{margin:0}div{position:relative;isolation:isolate;width:640px;height:480px}
img{position:absolute;inset:0;width:640px;height:480px}label{cursor:pointer;float:right;color:#ffd595}
body:has(#diff:checked) .top{mix-blend-mode:difference}a{color:inherit}small{color:#bfcad1}
</style><header><label><input id="diff" type="checkbox"> Show absolute difference on right</label>
<h1>Citadel Island &nbsp; / &nbsp; Frame comparison</h1>
<small>640 × 480 &nbsp; · &nbsp; fixed 16 ms &nbsp; · &nbsp; Black in difference mode means identical pixels. Select a label for run details.</small></header>
'@
$issues = @()
$scenes = [ordered]@{'House'=0;'Street'=42;'Harbor'=43}
foreach ($place in $scenes.Keys) {
    $cube = $scenes[$place]
    $cmd = if ($cube) { "cube $cube" } else { 'status' }
    $options = @('--exec',$cmd)
    $samples = @(60)
    $variants = [ordered]@{ Classic=@(0,0); Repeat=@(0,0); Filter=@(2,0) }
    if ($Motion) {
        if (!$cube) { continue }
        $options += @('--exec-at','10','input up 100')
        $samples = @(25,55,85)
        $variants = [ordered]@{ Classic=@(0,0); Filter=@(2,0); Dither=@(0,1); Both=@(2,1) }
    }
    foreach ($tick in $samples) {
        $base = "$place-$tick-Classic"
        foreach ($mode in $variants.Keys) {
            $name = "$place-$tick-$mode"
            $binary = if ($mode -eq 'Classic') { $original } else { $Candidate }
            $v = $variants[$mode]
            $test = Invoke-Capture "$out\$name" $binary $options $tick $v[0] $v[1]
            if ($test.State.scene.cube -ne $cube) { throw "Wrong cube in $name" }
            if ($mode -eq 'Classic') {
                $control = $test
                $copy = Get-Content "$out\$name\state.json" -Raw | ConvertFrom-Json
                $copy.hero.x++
                if ((Get-StateKey $copy) -ceq $control.Key) { throw 'Hero change undetected' }
                $copy.hero.x--
                $copy | Add-Member -NotePropertyName futureField -NotePropertyValue 1
                if ((Get-StateKey $copy) -ceq $control.Key) { throw 'New field undetected' }
                continue
            }
            $same = $control.Hash -eq $test.Hash
            $stateOK = $control.Key -ceq $test.Key
            $pixels = if ($same) { 'identical' } else { 'changed' }
            $summary = "$name state match=$stateOK pixels=$pixels hero=$($test.State.hero.x),$($test.State.hero.z)"
            Write-Host $summary
            Add-Content "$out\checks.txt" $summary
            if (!$stateOK -or ($mode -eq 'Repeat' -and !$same) -or ($mode -eq 'Filter' -and $cube -and $same)) { $issues += $name }
            $html += @"
<h2>$place &nbsp; / &nbsp; Cube $cube &nbsp; / &nbsp; Tick $tick &nbsp; &middot; &nbsp; State match $stateOK &nbsp; &middot; &nbsp; Pixels $pixels</h2>
<section><figure><a href="$base/run.json">Classic</a><div><img src="$base/frame.png" alt="Classic"></div></figure>
<figure><a href="$name/run.json">$mode</a><div><img src="$base/frame.png" alt=""><img class="top" src="$name/frame.png" alt="$mode"></div></figure></section>
"@
        }
    }
}
$html | Set-Content "$out\index.html" -Encoding UTF8
if ($issues.Count) { throw "Failed comparisons: $issues" }
'PASS including hero and new-field negative controls' | Tee-Object "$out\result.txt"
