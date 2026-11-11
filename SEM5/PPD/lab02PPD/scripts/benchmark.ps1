$ErrorActionPreference = "Stop"

# Resolve paths relative to this script's location
$scriptsDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectDir = Split-Path -Parent $scriptsDir
$resultsDir = "$projectDir\results"

New-Item -ItemType Directory -Force -Path $resultsDir              | Out-Null
New-Item -ItemType Directory -Force -Path "$projectDir\build\java" | Out-Null
New-Item -ItemType Directory -Force -Path "$projectDir\build\cpp"  | Out-Null

$cppCsv  = "$resultsDir\cpp_results.csv"
$javaCsv = "$resultsDir\java_results.csv"

# Write CSV headers
"Matrix size,Allocation Type,Method,No threads,Execution Time,Speedup" | Set-Content $cppCsv
"Matrix size,Method,No threads,Execution Time,Speedup"                  | Set-Content $javaCsv

# Compile C++
Write-Host "Compiling C++..."
g++ -std=c++11 -O2 -pthread "$projectDir\cpp\main.cpp" -o "$projectDir\build\main.exe"

# Compile Java
Write-Host "Compiling Java..."
javac -d "$projectDir\build\java" "$projectDir\java\Main.java"

# Test configurations (kernel is always 3x3)
$testCases = @(
    "10x10"
    "1000x1000"
    "10000x10000"
)

# Allow running a single test case via command-line argument
if ($args.Count -gt 0) {
    $testCases = @($args[0])
}

# Stage date.txt and produce expected.txt with one sequential run
function Initialize-Reference {
    param([string] $lang, [string] $test)

    $workDir = "$projectDir\build\$lang"
    Copy-Item "$projectDir\inputs\$test\date.txt" "$workDir\" -Force

    Push-Location $workDir
    try {
        if ($lang -eq "cpp") { & "$projectDir\build\main.exe" sequential 1 | Out-Null }
        else                 { & java -Xmx3g -cp "$projectDir\build\java" Main sequential 1 | Out-Null }
    }
    finally { Pop-Location }

    Move-Item "$workDir\output.txt" "$workDir\expected.txt" -Force
}

function Get-Speedup {
    param($seqTime, $parTime)
    $s = [double]$seqTime
    $p = [double]$parTime
    if ($p -gt 0) { return ("{0:F4}" -f ($s / $p)) }
    return "0.0000"
}

foreach ($testCase in $testCases) {

    Write-Host ""
    Write-Host "===================================="
    Write-Host "Testing $testCase (k = 3)"
    Write-Host "===================================="

    # Small matrix only needs p = 2
    $threadCounts = if ($testCase -eq "10x10") { @(2) } else { @(2, 4, 8, 16) }

    foreach ($lang in @("cpp", "java")) {

        Write-Host ""
        Write-Host "$lang"
        Write-Host "Producing sequential reference..."
        Initialize-Reference $lang $testCase

        Write-Host "Running sequential..."
        $baseTime = & "$scriptsDir\run_process.ps1" $lang "sequential" 1

        if ($lang -eq "cpp") { "$testCase,dynamic,sequential,1,$baseTime,1.0000" | Add-Content $cppCsv }
        else                 { "$testCase,sequential,1,$baseTime,1.0000"         | Add-Content $javaCsv }

        foreach ($thr in $threadCounts) {
            Write-Host "Running horizontal with $thr threads..."
            $parTime = & "$scriptsDir\run_process.ps1" $lang "horizontal" $thr
            $spd     = Get-Speedup $baseTime $parTime

            if ($lang -eq "cpp") { "$testCase,dynamic,horizontal,$thr,$parTime,$spd" | Add-Content $cppCsv }
            else                 { "$testCase,horizontal,$thr,$parTime,$spd"         | Add-Content $javaCsv }
        }
    }
}

Write-Host ""
Write-Host "===================================="
Write-Host "Benchmark completed!"
Write-Host "===================================="
Write-Host "C++ results: $cppCsv"
Write-Host "Java results: $javaCsv"
