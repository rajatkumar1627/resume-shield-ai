# Hardening Audit

## Inspected Areas

- Backend architecture
- Frontend architecture
- AgentField registration
- Cross-agent calls
- Environment handling
- Tests
- Error handling
- Mock mode
- Documentation
- Startup scripts
- Security-sensitive logging
- Git status

## P0 Findings

1. Missing one-command startup.
   - Fixed with `scripts/start-all.ps1`.
2. Pre-demo check did not validate actual final demo scenarios.
   - Fixed with full pass/fail table and strong/malicious evaluation checks.
3. No reset script for duplicate demo processes.
   - Fixed with `scripts/reset-demo.ps1`.
4. Documentation was stale.
   - Fixed with README and docs refresh.
5. Local `.env` contained a real-looking token.
   - Fixed by blanking the token.
6. Public API could enter AgentField gateway mode and fail under demo timing.
   - Fixed by making gateway evaluation explicit opt-in.

## P1 Findings

1. AgentField status can show stale inactive registrations if old processes remain.
   - Mitigated by reset/start scripts and documented recovery.
2. Model-backed mode is not required for the demo.
   - Documented as a limitation; seeded mock mode is explicit.
3. Frontend lacks component test tooling.
   - Build and manual checklist used.

## P2 Findings

1. Screenshots are not captured in this workspace.
   - Placeholder paths documented.

## Final Assessment

No known P0 issue remains after the final pre-demo check passed.
