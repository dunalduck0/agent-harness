[CmdletBinding()]
param(
    [switch] $Replace
)

$ErrorActionPreference = 'Stop'
$uv = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (-not $uv) {
    [Console]::Error.WriteLine('uv 0.6.8 is required; install it before setup.')
    exit 127
}
$uvVersion = & $uv.Source --version
if ($LASTEXITCODE -ne 0 -or $uvVersion -notmatch '^uv 0\.6\.8(?:\s|$)') {
    [Console]::Error.WriteLine("uv 0.6.8 is required; found '$uvVersion'.")
    exit 127
}

$arguments = @(
    'run',
    '--locked',
    '--no-sync',
    '--offline',
    'python',
    '-m',
    'providers.configure_groq'
)
if ($Replace) {
    $arguments += '--replace'
}

& $uv.Source @arguments
exit $LASTEXITCODE
