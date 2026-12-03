$ErrorActionPreference = 'Stop'
$auditRepo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$auditDependencies = Get-ChildItem -LiteralPath (Join-Path $auditRepo 'engine/target/debug') -Recurse -File |
    Where-Object Extension -In '.rlib', '.dll', '.rmeta'
if (!$auditDependencies) { throw 'Run cargo build --locked in engine first.' }
$auditScratch = Join-Path ([IO.Path]::GetTempPath()) ('azuracast-resampler-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $auditScratch | Out-Null
$auditBinary = Join-Path $auditScratch 'resampler-probe.exe'
$auditArgs = @('--edition=2021', '-Awarnings', (Join-Path $PSScriptRoot 'resampler-probe.rs'), '-o', $auditBinary)
foreach ($auditDir in ($auditDependencies.DirectoryName | Sort-Object -Unique)) {
    $auditArgs += @('-L', "dependency=$auditDir")
}
foreach ($auditCrate in @('rubato', 'symphonia', 'tracing')) {
    $auditLibrary = $auditDependencies | Where-Object Name -Like "lib$auditCrate-*.rlib" | Select-Object -First 1
    if (!$auditLibrary) { throw "Missing built dependency $auditCrate" }
    $auditArgs += @('--extern', "$auditCrate=$($auditLibrary.FullName)")
}
$auditArgFile = Join-Path $auditScratch 'rustc-args.txt'
Set-Content -LiteralPath $auditArgFile -Value $auditArgs
& rustc "@$auditArgFile"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $auditBinary
exit $LASTEXITCODE
