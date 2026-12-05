# Security

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

- Messages go to the selected external service. Do not send secrets, sensitive code, or other sensitive data.
- For Groq, use a nonempty `GROQ_API_KEY` environment override or the Windows DPAPI-encrypted per-user key saved by `.\setup.ps1`. Never print the key, store it in the repository, place it in a URL, or send it to any other host. Disable redirects and retries.
- The Groq request provides no tools, skills, MCPs or hosted search configuration. This is not a guarantee about the provider's internal infrastructure.
- CLI flags restrict model tools, not the CLI process itself. Managed hooks, policies, cached state and server-side behavior require separate verification.
- The Groq key is stored outside the repository at `%LOCALAPPDATA%\Groq\api-key.txt`, encrypted by Windows DPAPI for the current user on this machine. It is not plaintext on disk, but processes running under that Windows account can decrypt it. Never put credentials in configuration, logs, command-line arguments, transcripts, or chat.
- Launch with an argument list, not shell interpolation. Limit input length. Never allow the user message to supply CLI flags.
- Use only per-run owned temporary directories; remove only those directories after the subprocess exits.
- Do not claim OS-level filesystem or network isolation; use an externally enforced sandbox if that guarantee is required.
