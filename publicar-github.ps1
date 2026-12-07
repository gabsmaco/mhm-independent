$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$repo = 'gabsmaco/mhm-independent'
function Run-Native([string]$cmd, [string[]]$argv) {
    & $cmd @argv
    if ($LASTEXITCODE -ne 0) { throw "$cmd falhou (codigo $LASTEXITCODE)." }
}
if (Test-Path -LiteralPath '.git') { throw 'Pasta ja possui .git. Nao vou sobrescrever.' }
Get-Command git, gh -ErrorAction Stop | Out-Null
& gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Execute gh auth login e repita.' }
$login = (& gh api user --jq '.login')
if ($LASTEXITCODE -ne 0 -or $login -ne 'gabsmaco') { throw 'Conta GitHub incorreta; esperado gabsmaco.' }
$repos = & gh repo list gabsmaco --limit 1000 --json nameWithOwner
if ($LASTEXITCODE -ne 0) { throw 'Falha na consulta.' }; if (@($repos | ConvertFrom-Json | Where-Object { $_.nameWithOwner -eq $repo }).Count -gt 0) { throw 'Repositorio ja existe. Nao sobrescrever.' }
$manifest = Get-Content -Raw -Encoding UTF8 BASELINE_SHA256.json | ConvertFrom-Json
if ($manifest.file_count -ne 323) { throw 'Manifesto invalido.' }
$entries = @($manifest.files.PSObject.Properties)
if ($entries.Count -ne 323) { throw 'Quantidade de arquivos invalida.' }
$extra = @('BASELINE_SHA256.json','CLAUDE.md','HANDOFF.md','.gitignore','TESTE_HANDOFF.log','publicar-github.ps1','COORDENACAO_IAS.md')
$allowed = @($entries | ForEach-Object { $_.Name }) + $extra
$root = (Get-Location).Path.TrimEnd('\')
foreach ($e in $entries) {
    $file = Join-Path $root $e.Name
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Arquivo ausente: $($e.Name)" }
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant() -ne $e.Value) { throw "Hash divergente: $($e.Name)" }
}
foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File -Force) {
    $relative = $f.FullName.Substring($root.Length + 1).Replace('\','/')
    if ($allowed -cnotcontains $relative) { throw "Arquivo nao autorizado neste snapshot: $relative" }
}
Write-Host '323 hashes conferidos. Revise o conteudo antes de publicar.'
if ((Read-Host 'Digite PUBLICAR para criar o repositorio privado') -cne 'PUBLICAR') { throw 'Publicacao cancelada.' }
Run-Native git @('init','-b','main')
Run-Native git @('config','--local','core.autocrlf','false')
# Explicit allowlist: no wildcard git add; preserve all original bytes, including the synthetic ZIP.
foreach ($name in $allowed) { Run-Native git @('add','-f','--',$name) }
Run-Native git @('commit','-m','chore: import verified partial C80 baseline and Claude handoff')
Run-Native gh @('repo','create',$repo,'--private','--source','.','--remote','origin','--push')
$visibility = (& gh repo view $repo --json visibility --jq '.visibility')
if ($LASTEXITCODE -ne 0 -or $visibility -ne 'PRIVATE') { throw 'Nao foi possivel confirmar visibilidade privada.' }
Run-Native git @('status','--short')
Write-Host "Repositorio privado: https://github.com/$repo"

# Create the coordination issue only if there is no existing issue with the exact title.
$chatTitle = 'MHM | CHATGPT - CLAUDE - Sala de coordenacao'
$issues = (& gh issue list --repo $repo --state all --limit 100 --json title,url)
if ($LASTEXITCODE -ne 0) { throw 'Repositorio publicado, mas a consulta de issues falhou. Crie a issue depois.' }
$existing = @($issues | ConvertFrom-Json | Where-Object { $_.title -eq $chatTitle })
if ($existing.Count -eq 0) {
    Run-Native gh @('issue','create','--repo',$repo,'--title',$chatTitle,'--body-file','COORDENACAO_IAS.md')
} else { Write-Host $existing[0].url }
Write-Host "Canal de coordenacao: https://github.com/$repo/issues"

