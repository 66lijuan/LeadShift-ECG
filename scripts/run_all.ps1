# End-to-end reproduction for LeadShift-ECG (PowerShell; run from repository root).
# Requirements: Windows/Linux with Python 3.12 and an NVIDIA GPU with a torch cu126 wheel.
$ErrorActionPreference = 'Stop'
$py = '.\.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { $py = 'python' }

if (-not (Test-Path 'data\processed\signals.npy')) {
    & $py scripts\download_ptbxl.py --workers 128
    if ($LASTEXITCODE -ne 0) { throw 'download failed' }
    & $py scripts\preprocess_ptbxl.py
    if ($LASTEXITCODE -ne 0) { throw 'preprocess failed' }
}

$train = @(
    @('erm','erm',42), @('erm','erm',2024), @('erm','erm',2025),
    @('leaddrop_iid','leaddrop',42), @('leaddrop_iid','leaddrop',2024), @('leaddrop_iid','leaddrop',2025),
    @('leaddrop_struct','leaddrop',42), @('leaddrop_struct','leaddrop',2024), @('leaddrop_struct','leaddrop',2025),
    @('leadshift','leadshift',42), @('leadshift','leadshift',2024), @('leadshift','leadshift',2025)
)
foreach ($r in $train) {
    $prefix = $r[0]; $kind = $r[1]; $seed = [int]$r[2]
    $tag = "${prefix}_s${seed}"
    if (Test-Path "results\runs\$tag\model_best.pt") { Write-Host "skip existing $tag"; continue }
    if ($kind -eq 'erm') {
        & $py -m src.train --method erm --seed $seed --epochs 22 --batch-size 128 --tag $tag
    } elseif ($kind -eq 'leaddrop') {
        $mask = if ($prefix -eq 'leaddrop_iid') { 'iid' } else { 'structured' }
        & $py -m src.train --method leaddrop --mask-mode $mask --seed $seed --epochs 22 --batch-size 128 --tag $tag
    } else {
        & $py -m src.train --method leadshift --mask-mode structured --consistency-weight 0.2 --seed $seed --epochs 22 --batch-size 128 --tag $tag
    }
    if ($LASTEXITCODE -ne 0) { throw "train failed: $tag" }
}
foreach ($r in $train) {
    $tag = "$($r[0])_s$($r[2])"
    if (-not (Test-Path "results\runs\$tag\test_eval.json")) {
        & $py -m src.evaluate --run-dir "results\runs\$tag" --split test
        if ($LASTEXITCODE -ne 0) { throw "evaluate failed: $tag" }
    }
}
$env:BOOTSTRAP_B = '600'
& $py src\aggregate.py
& $py src\subgroups.py
& $py scripts\make_figures.py
& $py scripts\make_case_figure.py
Write-Host 'All experiments, tables and figures regenerated. Test evaluation follows the frozen validation selection.'
