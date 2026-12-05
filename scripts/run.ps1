[CmdletBinding()]
param(
    [Parameter(Position = 0, Mandatory = $true)]
    [string] $Target,

    [string] $Message,

    [ValidateSet('Fake', 'Copilot', 'Groq')]
    [string] $Provider,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $RemainingArguments = @()
)

$ErrorActionPreference = 'Stop'
$targetName = $Target.ToLowerInvariant()
$targets = @(
    'setup',
    'dev',
    'stop',
    'health',
    'build',
    'format',
    'lint',
    'typecheck',
    'test',
    'test:integration',
    'seed',
    'logs',
    'docs',
    'check'
)
if ($targetName -notin $targets) {
    [Console]::Error.WriteLine("Unknown target '$Target'.")
    exit 2
}
if (
    $targetName -ne 'dev' -and
    (
        $PSBoundParameters.ContainsKey('Message') -or
        $PSBoundParameters.ContainsKey('Provider')
    )
) {
    [Console]::Error.WriteLine('-Message and -Provider are only valid for the dev target.')
    exit 2
}

$uv = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (-not $uv) {
    [Console]::Error.WriteLine('uv 0.6.8 is required; install it before running targets.')
    exit 127
}
$uvVersion = & $uv.Source --version
if ($LASTEXITCODE -ne 0 -or $uvVersion -notmatch '^uv 0\.6\.8(?:\s|$)') {
    [Console]::Error.WriteLine("uv 0.6.8 is required; found '$uvVersion'.")
    exit 127
}

if ($targetName -eq 'setup') {
    if ($RemainingArguments.Count -gt 0) {
        [Console]::Error.WriteLine('The setup target does not accept additional arguments.')
        exit 2
    }
    $arguments = @('sync', '--locked', '--all-groups', '--no-python-downloads')
}
else {
    $arguments = @(
        'run',
        '--locked',
        '--no-sync',
        '--offline',
        'python',
        'scripts/run.py',
        $targetName
    )
    if ($targetName -eq 'dev') {
        if ($PSBoundParameters.ContainsKey('Message')) {
            $arguments += @('--message', $Message)
        }
        if ($PSBoundParameters.ContainsKey('Provider')) {
            $arguments += @('--provider', $Provider)
        }
    }
    $arguments += $RemainingArguments
}

& $uv.Source @arguments
exit $LASTEXITCODE
