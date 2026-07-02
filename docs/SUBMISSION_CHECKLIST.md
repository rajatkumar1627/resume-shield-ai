# Submission Checklist

| Item | Status | Notes |
| --- | --- | --- |
| Repository has no secrets | Pass | Secret scan found no token after blanking `backend/.env`. |
| `.env.example` exists | Pass | `backend/.env.example` is present. |
| README commands are accurate | Pass | Updated for `start-all.ps1`. |
| App starts from clean terminal | Pass | `scripts/start-all.ps1` verified against running stack. |
| Demo scenarios work | Pass | `scripts/test-evaluation.ps1` passed. |
| AgentField integration visible | Pass | Dashboard and discovery documented. |
| Architecture understandable | Pass | `docs/ARCHITECTURE.md` and modal describe flow. |
| Screenshots added | Pending | Placeholder paths documented. |
| Repository name and description professional | Pass | ResumeShield AI is used consistently. |
| Final commit clean | Blocked | No `.git` metadata exists in this workspace. |
| Backup screen recording instructions documented | Pass | See below. |
| Demo URLs written down | Pass | README and checklist include URLs. |
| Pitch fits within two minutes | Pass | `docs/DEMO_SCRIPT.md`. |

## Backup Recording Instructions

1. Start the app with `.\scripts\start-all.ps1`.
2. Open `http://127.0.0.1:5173`.
3. Record Strong Candidate, Malicious Candidate, architecture modal, and AgentField dashboard.
4. Keep the recording under two minutes.
