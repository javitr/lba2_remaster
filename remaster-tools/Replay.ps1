param([string]$Candidate)
. "$PSScriptRoot\Common.ps1"
if (!$Candidate) { $Candidate = $original }
if ($env:LBA2_TEXFILTER) { throw 'Clear LBA2_TEXFILTER before replaying.' }
$out = New-RunFolder replay
Write-Host $out
foreach ($route in 'Door','Street') {
    $cmd = 'teleport 12288 1664 10496'
    $expected = 49
    if ($route -eq 'Street') { $cmd = 'cube 42'; $expected = 42 }
    $rec = "$out\$route.rec"
    $source = "$out\$route-Record"
    $options = @('--record',$rec,'--exec','skipmodals 1','--exec-at','1',$cmd,
        '--exec-at','10','input up 100','--exec-at','45','screenshot early.png',
        '--exec-at','85','screenshot late.png')
    $record = Invoke-Capture $source $original $options 120
    if ($record.State.scene.cube -ne $expected) { throw "$route failed to reach $expected" }
    if ((Get-FileHash "$source\early.png").Hash -eq (Get-FileHash "$source\late.png").Hash) {
        throw "$route did not produce distinct frames"
    }
    foreach ($test in 'Control','Preview','Candidate','CandidateFiltered') {
        if ($test.StartsWith('Candidate') -and $Candidate -eq $original) { continue }
        $dir = "$out\$route-$test"
        $binary = if ($test.StartsWith('Candidate')) { $Candidate } else { $original }
        $filter = if ($test -in 'Preview','CandidateFiltered') { 2 } else { 0 }
        $run = Invoke-Capture $dir $binary @('--replay',$rec) 120 $filter
        $log = Get-Content "$dir\stderr.txt" -Raw
        if ($log -notmatch 'replay ended at poll \d+: (\d+) ticks checked, first hash mismatch -1,' -or
            [int]$Matches[1] -lt 120 -or
            $log -notmatch 'world/view: compared on (\d+) ticks, first world mismatch -1, first view mismatch -1' -or
            [int]$Matches[1] -lt 120) { throw "Digest failure in $dir" }
        $count = $Matches[1]
        if ($run.Key -cne $record.Key) { throw "Final state mismatch in $dir" }
        foreach ($sample in 'early','late','frame') {
            $same = (Get-FileHash "$source\$sample.png").Hash -eq (Get-FileHash "$dir\$sample.png").Hash
            if ($same -ne ($filter -eq 0)) { throw "Unexpected filter result at $dir\$sample" }
            if ($test -eq 'CandidateFiltered' -and (Get-FileHash "$out\$route-Preview\$sample.png").Hash -ne (Get-FileHash "$dir\$sample.png").Hash) {
                throw "Filtered build differs at $dir\$sample"
            }
        }
        "$route $test cube=$expected ticks=$count state and digests matched, 3 samples passed, filter=$filter" |
            Tee-Object "$out\checks.txt" -Append
    }
}
'PASS' | Tee-Object "$out\result.txt"
