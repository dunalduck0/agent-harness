[CmdletBinding()]
param(
    [Parameter(Position = 0, Mandatory = $true)]
    [string] $Target,

    [string] $Message,

    [ValidateSet('Fake', 'Copilot', 'Groq')]
    [string] $Provider,

    [string] $Since,

    [string] $Level,

    [string] $RequestId,

    [string] $Text,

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
    $targetName -ne 'dev' -and $PSBoundParameters.ContainsKey('Message')
) {
    [Console]::Error.WriteLine('-Message is only valid for the dev target.')
    exit 2
}
if (
    $targetName -notin @('dev', 'health') -and
    $PSBoundParameters.ContainsKey('Provider')
) {
    [Console]::Error.WriteLine('-Provider is only valid for dev and health targets.')
    exit 2
}
if (
    $targetName -ne 'logs' -and
    (
        $PSBoundParameters.ContainsKey('Since') -or
        $PSBoundParameters.ContainsKey('Level') -or
        $PSBoundParameters.ContainsKey('RequestId') -or
        $PSBoundParameters.ContainsKey('Text')
    )
) {
    [Console]::Error.WriteLine('Log filters are only valid for the logs target.')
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
    $arguments = @(
        'sync',
        '--locked',
        '--all-groups',
        '--no-python-downloads',
        '--default-index',
        'https://packagefeedproxy.microsoft.io/pypi/simple'
    )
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
    elseif ($targetName -eq 'health') {
        if ($PSBoundParameters.ContainsKey('Provider')) {
            $arguments += @('--provider', $Provider)
        }
    }
    elseif ($targetName -eq 'logs') {
        if ($PSBoundParameters.ContainsKey('Since')) {
            $arguments += @('--since', $Since)
        }
        if ($PSBoundParameters.ContainsKey('Level')) {
            $arguments += @('--level', $Level)
        }
        if ($PSBoundParameters.ContainsKey('RequestId')) {
            $arguments += @('--request-id', $RequestId)
        }
        if ($PSBoundParameters.ContainsKey('Text')) {
            $arguments += @('--text', $Text)
        }
    }
    $arguments += $RemainingArguments
}

& $uv.Source @arguments
exit $LASTEXITCODE
