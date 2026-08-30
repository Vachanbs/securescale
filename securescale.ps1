# SecureScale PowerShell Helper Script
param(
    [Parameter(Position=0)]
    [string]$Command = "help",
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$RemainingArgs
)

$PythonCmd = Get-Command python -ErrorAction SilentlyContinue

if (-not $PythonCmd) {
    Write-Error "Python 3 is required to run SecureScale. Please install Python and ensure it is in your PATH."
    exit 1
}

python securescale.py $Command @RemainingArgs
