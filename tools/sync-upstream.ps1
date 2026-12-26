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

function Git { & git @args; if ($LASTEXITCODE) { throw "git $args failed" } }

if (git status --porcelain) { throw 'Uncommitted changes. Commit or stash them first.' }

if (-not (git remote | Select-String -Quiet '^upstream$')) {
    Git remote add upstream https://github.com/veilednet/DirtTownModLoader.git
}

$start = git rev-parse --abbrev-ref HEAD
Git fetch upstream

# 1. Mirror upstream main (fails instead of overwriting if main has local commits)
Git checkout main
Git merge --ff-only upstream/main

# 2. Merge into dev (created from main on first run)
if (git branch --list dev) { Git checkout dev } else { Git checkout -b dev }
Git merge upstream/main -m 'Merge upstream/main'
# On conflict git stops here; fix the files, `git commit`, then re-run.

if ($Push) { Git push origin main dev }
if ($Build) { & cmd /c build.bat; if ($LASTEXITCODE) { throw 'Build failed' } }

Write-Host "Done. On branch: $(git rev-parse --abbrev-ref HEAD) (started on $start)"
