# Agent harness

A minimal Python single-message agent backed by the Copilot CLI or Groq. Read
[AGENTS.md](AGENTS.md) for the planned commands and repository guidance.

The Python tooling requires Python 3.12.10 and uv 0.6.8. Install the locked
development environment with:

```powershell
pwsh -NoProfile -File scripts/run.ps1 setup
```

Run the scaffold checks with:

```powershell
pwsh -NoProfile -File scripts/run.ps1 check
```

The application, Groq setup, and provider comparison are not implemented yet.
