# Agent harness

A minimal Python single-message agent backed by the Copilot CLI or Groq. Read
[AGENTS.md](AGENTS.md) for the planned commands and repository guidance.

The Python tooling requires Python 3.12.10 and uv 0.6.8. Install the locked
development environment with:

```powershell
pwsh -NoProfile -File scripts/run.ps1 setup
```

Run the offline checks with:

```powershell
pwsh -NoProfile -File scripts/run.ps1 check
```

Run a message through the deterministic fake provider without network access:

```powershell
pwsh -NoProfile -File scripts/run.ps1 dev -Message 'Hello' -Provider Fake
```

To use Groq, configure a key once from an interactive PowerShell terminal at
the repository root:

```powershell
.\setup.ps1
```

Enter the key only at the masked prompt; do not put it in a command or share it
in chat. The key is encrypted with Windows DPAPI for the current Windows
account and stored under `%LOCALAPPDATA%\Groq\api-key.txt`. Replace an existing
key explicitly with `.\setup.ps1 -Replace`. The saved key can be decrypted only
on the same machine and under the same Windows account. After moving to another
machine or account, run `.\setup.ps1` there to configure a new key; the old
encrypted file is not recoverable in the new context.

Select Groq explicitly when running the agent:

```powershell
pwsh -NoProfile -File scripts/run.ps1 dev -Message 'Hello' -Provider Groq
```

Groq requests use the configured credential and may be subject to provider
quotas or charges. The Copilot provider remains unavailable until its required
isolation guarantees are verified.
