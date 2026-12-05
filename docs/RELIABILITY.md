# Reliability

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

The provider times out after 120 seconds, terminates its child or cancels its HTTP request, and reports a timeout. No retries or provider fallback occur; rate-limit errors remain explicit. A test substitutes a short timeout to exercise this behavior; this is a timeout requirement, not a service-latency target. Diagnostic events contain a request ID, stage, outcome and duration only, without prompts or responses.

The optional comparison measures per-call end-to-end wall time, including provider startup and cleanup; it is not a latency service-level objective. Successful samples report p50 and p95 using nearest-rank percentiles. Provider token counts and timing definitions differ; unavailable fields remain unavailable.
