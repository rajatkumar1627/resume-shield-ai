# Security Policy

ResumeShield AI is a prototype with security-oriented resume evaluation logic. It is not currently a production-ready security product.

## Supported Versions

No stable release series exists yet. Until the first release is published, security fixes should target the default branch.

| Version | Supported |
| --- | --- |
| Unreleased / default branch | Yes |
| Packaged releases | Not available |

## Reporting A Vulnerability

Do not open a public GitHub issue for vulnerabilities, leaked secrets, or prompt-injection bypasses that include exploit details.

Private security contact: owner action required before publication. Add a security email or enable GitHub private vulnerability reporting.

Include:

- Affected component or file path.
- Steps to reproduce.
- Example input, with real personal data removed.
- Expected behavior.
- Actual behavior.
- Impact assessment.
- Suggested fix, if known.

## Expected Response

The repository owner should define public response targets before launch. A reasonable starting process is:

- Acknowledge within 3 business days.
- Triage severity and reproducibility.
- Prepare a fix or mitigation.
- Credit the reporter if they want attribution.
- Disclose publicly only after a fix is available or a mitigation is documented.

## Security Best Practices For Local Use

- Never commit `backend/.env`.
- Leave `HUGGINGFACE_API_TOKEN` and `MODEL_API_KEY` empty unless required for a configured provider.
- Treat all resume text as untrusted input.
- Do not expose the local AgentField control plane to the public internet.
- Do not use `AGENTFIELD_INSECURE_DISABLE_AUTH=true` outside local demo environments.
- Add authentication, authorization, rate limiting, durable audit logging, and HTTPS before any production deployment.

## Known Security Limitations

- No authentication or authorization.
- No rate limiting.
- No durable audit trail.
- No database encryption because there is no database.
- Local CORS configuration is hardcoded for development origins.
- AgentField control-plane startup is configured for local insecure demo use.
- Prompt-injection detection is rule-based and should be expanded and tested before broader use.
