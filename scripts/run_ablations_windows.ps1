$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = '.\.venv\Scripts\python.exe'
$cases = @(
    @{Name='graph'; Args=@()},
    @{Name='no_dual'; Args=@('--no-dual')},
    @{Name='no_atp'; Args=@('--no-atp-observation')},
    @{Name='mlp'; Args=@('--encoder','mlp')}
)
foreach ($run in $cases) {
    $out = "results/ablation_$($run.Name)"
    & $python -m leo_graph_rl.train --config configs/toy.yaml --out $out @($run.Args)
    & $python -m leo_graph_rl.evaluate --config configs/toy.yaml --checkpoint "$out/best_model.pt" --out "${out}_eval"
}
