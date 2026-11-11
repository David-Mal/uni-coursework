param(
    [string] $lang,
    [string] $strat,
    [int]    $thr
)

# Runs one configuration 10 times inside build\<lang>\ and prints the mean time.
# The caller must have staged date.txt and expected.txt (the sequential output)
# in that directory beforehand.

$ErrorActionPreference = "Stop"

$runs       = 10
$scriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = Split-Path -Parent $scriptsDir
$workDir    = "$projectDir\build\$lang"

if ($lang -eq "cpp") {
    $exe     = "$projectDir\build\main.exe"
    $runArgs = @($strat, $thr)
} elseif ($lang -eq "java") {
    $exe     = "java"
    $runArgs = @("-Xmx3g", "-cp", "$projectDir\build\java", "Main", $strat, $thr)
} else {
    Write-Error "Unsupported language: $lang"
    exit 1
}

$refHash = (Get-FileHash "$workDir\expected.txt" -Algorithm MD5).Hash
$total   = 0.0

for ($i = 1; $i -le $runs; $i++) {

    # Every run reads the same date.txt
    $output = $null
    Push-Location $workDir
    try   { $output = & $exe @runArgs }
    finally { Pop-Location }

    # Parse "Execution time: X ms" from program output
    $timeLine = $output | Where-Object { $_ -match "Execution time:" }
    if ($timeLine -match "Execution time:\s+([\d.]+)") {
        $elapsed = [double]$Matches[1]
    } else {
        Write-Error "Could not parse execution time for $lang $strat $thr"
        exit 1
    }

    # Verify result matches the sequential reference via hash comparison
    $outHash = (Get-FileHash "$workDir\output.txt" -Algorithm MD5).Hash
    if ($refHash -ne $outHash) {
        Write-Error "Result mismatch: $lang $strat $thr"
        exit 1
    }

    $total += $elapsed
    Write-Host "  Run $i`: $elapsed ms (verified)"
}

$avg = [math]::Round($total / $runs, 6)
Write-Output $avg
