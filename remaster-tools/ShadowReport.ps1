param([Parameter(Mandatory)][string]$Run)
. "$PSScriptRoot\ShadowMask.ps1"
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path $Run).Path
if (!(Test-Path "$dir\result.txt")) { throw 'Supply a passing Test-Shadows run directory.' }
function Get-PngUri($file) { 'data:image/png;base64,' + [Convert]::ToBase64String([IO.File]::ReadAllBytes($file)) }
$html = @'
<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Citadel Island | Contact shadows</title>
<style>
*{box-sizing:border-box}body{max-width:1120px;padding:24px;margin:auto;background:#111b23;color:#f3ecdb;font:16px/1.5 system-ui}
h1{font-size:clamp(28px,5vw,52px);line-height:1.1;margin:.2em 0}small,h2{color:#93ded3}h2{font-size:21px;margin-bottom:8px}
nav{position:sticky;top:0;padding:14px 0;background:#111b23f5;border-bottom:1px solid #44616c;z-index:1}
label{cursor:pointer;margin-right:15px}main{display:grid;grid-template-columns:1fr 1fr;gap:12px}
figure{margin:0}figcaption{font-size:14px;margin-bottom:5px}section{margin:28px 0 42px}
div{position:relative;overflow:hidden;aspect-ratio:2;background:#091119}
img{position:absolute;width:800%;left:var(--x);top:var(--y);image-rendering:pixelated}
.mark{opacity:0}body:has(#mask:checked) .mark{opacity:.55}
body:has(#diff:checked) .change{mix-blend-mode:difference;filter:none}
body:has(#full:checked) div{aspect-ratio:4/3}body:has(#full:checked) img{width:100%;left:0;top:0}
@media(max-width:640px){main{grid-template-columns:1fr}body{padding:14px}nav{font-size:13px}}
</style>
<small>LBA2 &nbsp; / &nbsp; CITADEL ISLAND &nbsp; / &nbsp; SOFTWARE RENDERER</small>
<h1>Contact shadows</h1>
<p>Compare the edge under the boots. Both views use the same camera and texture settings. The lighter rim stays inside the original footprint. No core pixels changed in these captures.</p>
<nav><label><input id="mask" type="checkbox"> Show footprint</label><label><input id="diff" type="checkbox"> Difference on right</label><label><input id="full" type="checkbox"> Full scene</label></nav>
<p><small>Cyan marks the hero, orange other shadows and magenta their overlap before occlusion. Black in difference mode means identical pixels.</small></p>
'@
foreach ($line in Get-Content "$dir\checks.txt") {
    if ($line -notmatch '^(\S+) changed=(\d+) covered=(\d+)') { continue }
    $name = $Matches[1]
    $changed = $Matches[2]
    $area = $Matches[3]
    $state = Get-Content "$dir\$name\state.json" -Raw | ConvertFrom-Json
    $mask = Read-ShadowMask (Get-Content "$dir\$name\stderr.txt") $state.timer_ref_hr
    $x = ($mask.Hero | ForEach-Object { $_ % 640 } | Measure-Object -Average).Average
    $y = ($mask.Hero | ForEach-Object { [Math]::Floor($_/640) } | Measure-Object -Average).Average
    $left = (40-[Math]::Round($x))*1.25
    $top = (25-[Math]::Round($y))*2.5
    $a = Get-PngUri "$dir\$name-original\frame.png"
    $b = Get-PngUri "$dir\$name\frame.png"
    $overlay = Get-PngUri "$dir\$name\mask.png"
    $title = $name -replace 'Walk(\d+)','Walking, tick $1' -replace 'Menu','After closing the menu' -replace '-Replay',' replay'
    $html += @"
<section style="--x:$left%;--y:$top%"><h2>$title &nbsp; / &nbsp; Cube $($state.scene.cube)</h2>
<main><figure><figcaption>Original shadow</figcaption><div><img src="$a" alt="Original"><img class="mark" src="$overlay" alt=""></div></figure>
<figure><figcaption>Soft edge</figcaption><div><img src="$a" alt=""><img class="change" src="$b" alt="Soft shadow"><img class="mark" src="$overlay" alt=""></div></figure></main>
<small>$changed pixels changed &nbsp; / &nbsp; $area in footprint &nbsp; / &nbsp; 0 outside &nbsp; / &nbsp; Game state matched</small></section>
"@
}
$html + '</html>' | Set-Content "$dir\shadow-comparison.html" -Encoding UTF8
