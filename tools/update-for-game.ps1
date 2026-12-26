<#
One command after a Dirt Town update:
  1. pull upstream (main mirror, merge into dev)
  2. if the installed game build is not in the loader yet, port the newest known build to it with DT_Scanner
Writes build\port\<id>\{kLight.txt,Build.txt,report.txt}. Read report.txt: anything not HIGH needs a look.
Env: DT_SCANNER (default C:\Users\syyyn\IdeaProjects\DT_Scanner), DT_GAME_DIR (default: found from Steam).
#>
param([string]$Old, [string]$From, [switch]$SkipSync)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not $SkipSync) { & "$PSScriptRoot\sync-upstream.ps1" }
$extra = @()
if ($Old)  { $extra += '--old', $Old }
if ($From) { $extra += '--from', $From }
python "$PSScriptRoot\port_build.py" @extra
