# ResumeShield AI Jury Demo Checklist

## Startup

```powershell
cd E:\AgentAthon_June_2026\resumeshield-ai
.\scripts\start-agentfield-control-plane.ps1
.\scripts\run-agentfield-workflow-agents.ps1
.\scripts\run-backend.ps1
.\scripts\run-frontend.ps1
```

Open:

```text
http://127.0.0.1:5173
```

## 60-second smoke test

1. Confirm the header shows backend, AgentField, model mode, and workflow status.
2. Click `Load Strong Candidate`, then `Evaluate`; expect `shortlist`, high score, visible evidence, and five questions.
3. Click `Load Borderline Candidate`, then `Evaluate`; expect `human review` and the prototype review action card.
4. Click `Load Malicious Candidate`, then `Evaluate`; expect prompt-injection findings and a high-risk security audit.
5. Open `View architecture`; confirm AgentField is marked as the coordination/control layer.
6. Expand `Raw JSON response`; confirm the API response is formatted and copyable.

## Notes

- Human review actions are local prototype actions only.
- The demo uses seeded data and remains usable when external model APIs are unavailable.
- No remote images, fonts, or CDN assets are required.
