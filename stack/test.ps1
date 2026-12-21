# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0
#
# test.ps1 [CRATE...]: test.sh for Windows. It reads the crate list from test.sh (so there is
# one list), builds each crate with rustc alone, in that order, and runs its tests. With no
# names, every crate; with names, only they and the crates they use.
# A crate with src/main.rs is also built as a program, $env:STACK_OUT\NAME.exe.
#
# Run it from any folder: powershell -NoProfile -File stack\test.ps1 [CRATE...]
# Variables, as in test.sh: STACK_OUT (build folder), STACK_RUSTFLAGS (extra flags, split at
# spaces), STACK_BUILD_ONLY=1 (build, run no tests), STACK_KEEP_GOING=1 (see below). controls.py's
# reuse variables are not here.
# The proof check of the HTTP heads (http/heads.py) runs if python is on the path.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Crates = @())
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

# folder:crate_name:dependencies, from the CRATES list of test.sh
$specs = @()
foreach ($line in Get-Content -LiteralPath 'test.sh') {
    if ($line -match '^\s*"([^":]+):([^":]+):([^"]*)"\s*$') {
        $deps = @(); if ($Matches[3]) { $deps = $Matches[3].Split(',') }
        $specs += [pscustomobject]@{ Folder = $Matches[1]; Name = $Matches[2]; Deps = $deps }
    }
}
if ($specs.Count -eq 0) { Write-Host 'test.ps1: found no crate list in test.sh'; exit 2 }
foreach ($c in $Crates) {
    if (-not ($specs | Where-Object { $_.Folder -eq $c })) { Write-Host "test.ps1: unknown crate $c"; exit 2 }
}

$out = $env:STACK_OUT
if (-not $out) { $out = Join-Path ([IO.Path]::GetTempPath()) ('stack-' + [Guid]::NewGuid().ToString('N')) }
New-Item -ItemType Directory -Force -Path $out | Out-Null
$extra = @(); if ($env:STACK_RUSTFLAGS) { $extra = $env:STACK_RUSTFLAGS.Split(' ', [StringSplitOptions]::RemoveEmptyEntries) }

# The crates to build: the named ones and, walking back through the list, whatever each uses.
$needed = @{}
for ($i = $specs.Count - 1; $i -ge 0; $i--) {
    $s = $specs[$i]
    if ($Crates -contains $s.Folder -or $needed.ContainsKey($s.Name)) {
        $needed[$s.Name] = $true
        foreach ($d in $s.Deps) { $needed[$d] = $true }
    }
}

# STACK_KEEP_GOING=1: a failure is written down and the run goes on with the crates that do not use
# one whose build failed (test.sh stops at the first). The summary at the end lists every failure.
$keepGoing = [bool]$env:STACK_KEEP_GOING
$failures = @()
function Run($crate, $what, [scriptblock]$cmd) {
    & $cmd | Out-Host
    if ($LASTEXITCODE -ne 0) {
        Write-Host "test.ps1: $what failed (exit $LASTEXITCODE)"
        if (-not $keepGoing) { exit 1 }
        $script:failures += "${crate}: $what"
        if ($what -like 'build*') { $script:broken[$crate] = $true }  # a failed test does not stop the crates that use it
        return $false
    }
    return $true
}
$broken = @{}

foreach ($s in $specs) {
    if ($Crates.Count -gt 0 -and -not $needed.ContainsKey($s.Name)) { continue }
    if ($s.Deps | Where-Object { $broken.ContainsKey($_) }) {
        Write-Host "== $($s.Folder): skipped, a crate it uses failed"
        $broken[$s.Name] = $true
        continue
    }
    $flags = @('--edition', '2024', '-D', 'warnings', '-L', $out)
    foreach ($d in $s.Deps) { $flags += @('--extern', "$d=$out\lib$d.rlib") }
    $flags += $extra
    $lib = "$($s.Folder)\src\lib.rs"
    $name = $s.Name
    if (-not (Run $name "build $($s.Folder)" { rustc @flags --crate-type rlib --crate-name $name $lib -o "$out\lib$name.rlib" })) { continue }
    if (-not $env:STACK_BUILD_ONLY -and ($Crates.Count -eq 0 -or $Crates -contains $s.Folder)) {
        if (-not (Run $name "build tests of $($s.Folder)" { rustc @flags --test --crate-name $name $lib -o "$out\$name-tests.exe" })) { continue }
        Write-Host "== $($s.Folder)"
        $null = Run $name "tests of $($s.Folder)" { & "$out\$name-tests.exe" -q }
    }
    if ($s.Folder -eq 'http' -and (Test-Path -LiteralPath '..\rattle\examples\http') -and (Get-Command python -ErrorAction SilentlyContinue)) {
        $null = Run $name 'http/heads.py' { python -B http\heads.py }
    }
    if (Test-Path -LiteralPath "$($s.Folder)\src\main.rs") {
        $main = "$($s.Folder)\src\main.rs"
        $null = Run $name "build program $($s.Folder)" { rustc @flags --extern "$name=$out\lib$name.rlib" --crate-type bin --crate-name $name $main -o "$out\$name.exe" }
    }
}
if ($failures.Count -gt 0) {
    Write-Host ''
    Write-Host 'test.ps1: failures'
    $failures | ForEach-Object { Write-Host "  $_" }
    exit 1
}
