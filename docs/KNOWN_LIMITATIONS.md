# Known Limitations

- This is a hackathon prototype, not a production hiring system.
- Evaluations are stored only in memory.
- No authentication or authorization is implemented.
- Human review actions in the UI are local prototype actions, not durable AgentField approvals.
- Seeded demo scenarios use deterministic mock extraction so the demo works offline.
- The public evaluation API defaults to local orchestration for demo reliability; AgentField gateway evaluation is opt-in.
- Model-backed structured extraction is guarded and not required for the jury demo.
- AgentField SDK `0.1.94` exposes best-effort workflow metadata; the app does not fabricate receipts or trace IDs.
- Frontend component tests are not configured; production build and manual smoke checks are used.
- The repository directory currently has no `.git` metadata available, so `git status` cannot be verified from this workspace.
- Screenshots are documented as placeholders and should be captured before final submission.
