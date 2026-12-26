<#
Sync our fork with veilednet/DirtTownModLoader.

  main  = clean mirror of upstream (fast-forward only, never commit here)
  dev   = our changes; upstream is merged into it

Usage (from anywhere in the repo):
  .\tools\sync-upstream.ps1          # update main + merge into dev
  .\tools\sync-upstream.ps1 -Build   # ...and run build.bat afterwards
  .\tools\sync-upstream.ps1 -Push    # ...and push main + dev to our fork
#>
param([switch]$Build, [switch]$Push)

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)

function Invoke-Git { & git.exe @args; if ($LASTEXITCODE) { throw "git $args failed" } }

if (git status --porcelain) { throw 'Uncommitted changes. Commit or stash them first.' }

if (-not (git remote | Select-String -Quiet '^upstream$')) {
    Invoke-Git remote add upstream https://github.com/veilednet/DirtTownModLoader.git
}

$start = git rev-parse --abbrev-ref HEAD
Invoke-Git fetch upstream

# 1. Mirror upstream main (fails instead of overwriting if main has local commits)
Invoke-Git checkout main
Invoke-Git merge --ff-only upstream/main

# 2. Merge into dev (created from main on first run)
if (git branch --list dev) { Invoke-Git checkout dev } else { Invoke-Git checkout -b dev }
Invoke-Git merge upstream/main -m 'Merge upstream/main'
# On conflict git stops here; fix the files, `git commit`, then re-run.

if ($Push) { Invoke-Git push origin main dev }
if ($Build) { & cmd /c build.bat; if ($LASTEXITCODE) { throw 'Build failed' } }

Write-Host "Done. On branch: $(git rev-parse --abbrev-ref HEAD) (started on $start)"
