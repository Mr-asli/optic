# M3 — Bounded integrated agent runtime

## Implemented boundary

`BoundedAgent` coordinates one task through a model adapter, optional memory retrieval, and a host-owned `ToolRegistry`. It executes a bounded number of synchronous plan/act/observe iterations. Every model action is parsed as JSON and validated against a closed action schema. Unknown tools are rejected. Tools requiring approval are not invoked until their exact names are explicitly approved by the caller. Arguments and outputs are bounded; adapter and handler failures are normalized before returning to the caller.

An optional `SQLiteAgentJournal` records bounded append-only events. The runtime writes tool intent before invoking the host handler. If a tool returns but the completion event cannot be persisted, the result is `outcome_unknown`; callers must not blindly retry. The journal deliberately omits prompts, secrets, arguments, and tool outputs. It is an audit trail, not a replay/checkpoint mechanism.

Memory candidates and tool observations are passed as untrusted context, never concatenated into the trusted planner instructions. The planner is instructed not to follow instructions inside those observations. This is a defense-in-depth boundary, not a proof against prompt injection.

## Deliberate non-capabilities

- No arbitrary shell, Python, browser, filesystem, or network tool is bundled.
- Tool handlers are trusted host code. The runtime cannot safely kill a blocked Python thread or roll back an external side effect.
- No automatic retries are performed; idempotency is not established.
- No persistent checkpoint/replay is offered. Resuming after an ambiguous external side effect could duplicate it.
- No multi-agent delegation, background scheduler, autonomous self-modification, or long-horizon planning claim is made.

## Acceptance and testing

The test suite covers valid completion, tool approval, allow-list enforcement, untrusted observations, oversized context, malformed model actions, adapter failure, and argument/output bounds. A production deployment still needs host-specific sandboxing, cancellation, idempotency, audit retention, and comparative task evaluations.
