param(
    [Parameter(Mandatory=$true)][string]$Db,
    [string]$ArchiveDir,
    [switch]$Write,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'hoya_workbench.py'
$cli = @($script, '--db', $Db)
if ($ArchiveDir) { $cli += @('--archive-dir', $ArchiveDir) }
if ($Write) { $cli += '--write' }
if ($NoBrowser) { $cli += '--no-browser' }
if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 @cli }
elseif (Get-Command python -ErrorAction SilentlyContinue) { & python @cli }
else { throw 'Python 3.10+ required.' }
exit $LASTEXITCODE
