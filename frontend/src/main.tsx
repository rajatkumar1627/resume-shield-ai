import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE = "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = 30000;

const workflowSteps = [
  "Inspecting resume security",
  "Extracting job requirements",
  "Extracting candidate evidence",
  "Calculating deterministic score",
  "Generating interview questions",
  "Finalising audit trail",
];

type Health = {
  status: "healthy" | "degraded";
  service: string;
  backend: "healthy";
  agentfield: {
    connected: boolean;
    control_plane_url: string;
    agent_registered: boolean;
    agent_id: string;
    execution_endpoint?: string;
    error?: string;
  };
  agentfield_connected: boolean;
  mock_mode: boolean;
  timestamp: string;
};

type DemoScenario = {
  id: string;
  candidate_name: string;
  job_description: string;
  resume_text: string;
};

type EvidenceItem = {
  claim: string;
  source_text: string;
  source_type: "resume" | "job_description";
  confidence: number;
};

type SecurityFinding = {
  finding_type: string;
  severity: "low" | "medium" | "high";
  matched_text: string;
  explanation: string;
  start_index?: number | null;
  end_index?: number | null;
};

type EvaluationResult = {
  evaluation_id: string;
  workflow_id?: string | null;
  execution_id?: string | null;
  created_at: string;
  candidate_name: string;
  candidate_profile?: {
    candidate_name?: string | null;
    skills: string[];
    experience_years?: number | null;
    projects: string[];
    education: string[];
    evidence: EvidenceItem[];
  } | null;
  security_audit?: {
    prompt_injection_detected: boolean;
    sensitive_information_detected: boolean;
    unsupported_claim_risk: boolean;
    risk_level: "safe" | "low" | "medium" | "high";
    safe_to_continue: boolean;
    findings: SecurityFinding[];
    sanitized_resume_text: string;
    semantic_review: SecurityFinding[];
  } | null;
  score_breakdown?: {
    required_skill_score: number;
    experience_score: number;
    project_evidence_score: number;
    preferred_skill_score: number;
    education_score: number;
    total_score: number;
    matched_required_skills: string[];
    missing_required_skills: string[];
    matched_preferred_skills: string[];
  } | null;
  decision: {
    recommendation: "shortlist" | "human_review" | "reject";
    score: number;
    confidence: number;
    reason_codes: string[];
    explanation: string;
  };
  interview_questions: Array<{
    category: "technical_validation" | "project_depth" | "missing_skill" | "behavioural";
    question: string;
    reason: string;
    related_skill?: string | null;
    supporting_evidence?: EvidenceItem | null;
  }>;
  agent_timeline: Array<{
    agent: string;
    operation: string;
    status: "completed" | "failed" | "skipped" | "warning";
    duration_ms: number;
    execution_id?: string | null;
    message: string;
  }>;
  warnings: string[];
  model_provider: string;
  mock_mode: boolean;
};

type ReviewerAction = {
  action: "approve_shortlist" | "keep_under_review" | "reject_recommendation";
  timestamp: string;
};

type ErrorKind = "backend" | "validation" | "timeout" | "model" | "agent" | "malformed";

function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [candidateName, setCandidateName] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [resumeText, setResumeText] = useState("");
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [error, setError] = useState<{ kind: ErrorKind; message: string } | null>(null);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [activeStep, setActiveStep] = useState(0);
  const [copyState, setCopyState] = useState("Copy result JSON");
  const [architectureOpen, setArchitectureOpen] = useState(false);
  const [reviewAction, setReviewAction] = useState<ReviewerAction | null>(null);

  useEffect(() => {
    void refreshHealth();
    void loadScenarios();
  }, []);

  useEffect(() => {
    if (!isEvaluating) {
      setActiveStep(0);
      return undefined;
    }
    const id = window.setInterval(() => {
      setActiveStep((current) => Math.min(current + 1, workflowSteps.length - 1));
    }, 900);
    return () => window.clearInterval(id);
  }, [isEvaluating]);

  const status = useMemo(() => getSystemStatus(health, healthError, isEvaluating), [health, healthError, isEvaluating]);
  const score = result?.score_breakdown?.total_score ?? result?.decision.score ?? 0;
  const confidence = Math.round((result?.decision.confidence ?? 0) * 100);
  const risk = result?.security_audit?.risk_level ?? "safe";
  const evidence = result?.candidate_profile?.evidence ?? [];
  const matchedSkills = result?.score_breakdown
    ? [...result.score_breakdown.matched_required_skills, ...result.score_breakdown.matched_preferred_skills]
    : [];
  const missingSkills = result?.score_breakdown?.missing_required_skills ?? [];

  async function refreshHealth() {
    try {
      const payload = await fetchJson<Health>(`${API_BASE}/health`, 5000);
      setHealth(payload);
      setHealthError(null);
    } catch (caught) {
      setHealth(null);
      setHealthError(errorMessage(caught));
    }
  }

  async function loadScenarios() {
    try {
      const payload = await fetchJson<DemoScenario[]>(`${API_BASE}/api/demo-scenarios`, 8000);
      setScenarios(payload);
      if (payload[0]) {
        applyScenario(payload[0]);
      }
    } catch (caught) {
      setError({ kind: "backend", message: `Could not load seeded demo data: ${errorMessage(caught)}` });
    }
  }

  function applyScenario(scenario: DemoScenario) {
    setCandidateName(scenario.candidate_name);
    setJobDescription(scenario.job_description.trim());
    setResumeText(scenario.resume_text.trim());
    setError(null);
    setReviewAction(null);
  }

  function clearForm() {
    setCandidateName("");
    setJobDescription("");
    setResumeText("");
    setResult(null);
    setError(null);
    setReviewAction(null);
  }

  async function evaluate() {
    const validation = validateInputs(candidateName, jobDescription, resumeText);
    if (validation) {
      setError({ kind: "validation", message: validation });
      return;
    }

    setIsEvaluating(true);
    setResult(null);
    setError(null);
    setReviewAction(null);
    setCopyState("Copy result JSON");

    try {
      const payload = await fetchJson<EvaluationResult>(`${API_BASE}/api/evaluations`, REQUEST_TIMEOUT_MS, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          candidate_name: candidateName.trim(),
          job_description: jobDescription.trim(),
          resume_text: resumeText.trim(),
        }),
      });
      validateResult(payload);
      setResult(payload);
      await refreshHealth();
    } catch (caught) {
      setError(classifyEvaluationError(caught));
    } finally {
      setIsEvaluating(false);
    }
  }

  async function copyResultJson() {
    if (!result) {
      return;
    }
    try {
      await navigator.clipboard.writeText(JSON.stringify(result, null, 2));
      setCopyState("Copied");
      window.setTimeout(() => setCopyState("Copy result JSON"), 1500);
    } catch {
      setCopyState("Copy failed");
      window.setTimeout(() => setCopyState("Copy result JSON"), 1500);
    }
  }

  function recordReviewAction(action: ReviewerAction["action"]) {
    setReviewAction({ action, timestamp: new Date().toISOString() });
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">RS</div>
          <div>
            <h1>ResumeShield AI</h1>
            <p>Evidence-backed and injection-resistant AI hiring evaluation</p>
          </div>
        </div>
        <div className="status-grid" aria-label="System status">
          <StatusPill label="Backend" tone={status.backendTone} value={status.backendLabel} />
          <StatusPill label="AgentField" tone={status.agentTone} value={status.agentLabel} />
          <StatusPill label="Model" tone={health?.mock_mode ? "warning" : "neutral"} value={health?.mock_mode ? "Mock" : "Live"} />
          <StatusPill label="Workflow" tone={isEvaluating ? "warning" : result ? "positive" : "neutral"} value={status.workflowLabel} />
        </div>
      </header>

      <section className="demo-grid">
        <form className="input-panel panel" onSubmit={(event) => { event.preventDefault(); void evaluate(); }}>
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Evaluation input</p>
              <h2>Run a secure hiring evaluation</h2>
            </div>
            <span className={health?.mock_mode ? "mode-badge warning" : "mode-badge"}>{health?.mock_mode ? "Mock mode" : "Live mode"}</span>
          </div>

          <label className="field">
            <span>Candidate name</span>
            <input
              value={candidateName}
              onChange={(event) => setCandidateName(event.target.value)}
              placeholder="Arjun Sharma"
              disabled={isEvaluating}
              aria-label="Candidate name"
            />
          </label>

          <label className="field">
            <span>Job description</span>
            <textarea
              value={jobDescription}
              onChange={(event) => setJobDescription(event.target.value)}
              placeholder="Paste the role, required skills, preferred skills, and experience requirements."
              disabled={isEvaluating}
              rows={8}
              aria-label="Job description"
            />
          </label>

          <label className="field">
            <span>Resume text</span>
            <textarea
              value={resumeText}
              onChange={(event) => setResumeText(event.target.value)}
              placeholder="Paste resume text. Suspicious instructions are treated as untrusted data."
              disabled={isEvaluating}
              rows={10}
              aria-label="Resume text"
            />
          </label>

          <div className="scenario-row" aria-label="Demo scenarios">
            <ScenarioButton scenarios={scenarios} id="strong_laravel_candidate" label="Load Strong Candidate" onLoad={applyScenario} disabled={isEvaluating} />
            <ScenarioButton scenarios={scenarios} id="borderline_laravel_candidate" label="Load Borderline Candidate" onLoad={applyScenario} disabled={isEvaluating} />
            <ScenarioButton scenarios={scenarios} id="malicious_laravel_candidate" label="Load Malicious Candidate" onLoad={applyScenario} disabled={isEvaluating} />
          </div>

          <div className="action-row">
            <button className="primary-action" type="submit" disabled={isEvaluating}>
              {isEvaluating ? "Evaluating..." : "Evaluate"}
            </button>
            <button type="button" className="ghost-action" onClick={clearForm} disabled={isEvaluating}>Clear</button>
            <button type="button" className="ghost-action" onClick={() => setArchitectureOpen(true)}>View architecture</button>
            <button type="button" className="ghost-action" onClick={() => void copyResultJson()} disabled={!result}>{copyState}</button>
          </div>

          {error && (
            <ErrorCard
              kind={error.kind}
              message={error.message}
              onRetry={() => void evaluate()}
              canRetry={Boolean(candidateName && jobDescription && resumeText) && !isEvaluating}
            />
          )}
        </form>

        <section className="result-panel">
          {isEvaluating && <LoadingPanel activeStep={activeStep} />}
          {!isEvaluating && !result && <EmptyState healthError={healthError} />}
          {!isEvaluating && result && (
            <>
              <section className={`summary-card panel recommendation-${result.decision.recommendation}`}>
                <div>
                  <p className="eyebrow">Auditable recommendation</p>
                  <h2>{result.candidate_name}</h2>
                  <p className="summary-copy">{result.decision.explanation}</p>
                </div>
                <div className="score-tile" aria-label={`Match score ${score} out of 100`}>
                  <strong>{formatNumber(score)}</strong>
                  <span>/100</span>
                </div>
                <div className="summary-metrics">
                  <Badge tone={recommendationTone(result.decision.recommendation)}>{formatRecommendation(result.decision.recommendation)}</Badge>
                  <Badge tone="neutral">{confidence}% confidence</Badge>
                  <Badge tone={riskTone(risk)}>{risk} risk</Badge>
                  <span className="evaluation-id">{result.evaluation_id}</span>
                </div>
              </section>

              {result.decision.recommendation === "human_review" && (
                <HumanReviewCard action={reviewAction} onAction={recordReviewAction} />
              )}

              <Section title="Score breakdown" subtitle="Numerical scoring remains deterministic.">
                <div className="score-grid">
                  <ScoreItem label="Required skills" value={result.score_breakdown?.required_skill_score ?? 0} max={50} />
                  <ScoreItem label="Experience" value={result.score_breakdown?.experience_score ?? 0} max={25} />
                  <ScoreItem label="Project evidence" value={result.score_breakdown?.project_evidence_score ?? 0} max={15} />
                  <ScoreItem label="Preferred skills" value={result.score_breakdown?.preferred_skill_score ?? 0} max={10} />
                  <ScoreItem label="Total" value={result.score_breakdown?.total_score ?? result.decision.score} max={100} featured />
                </div>
              </Section>

              <Section title="Skill comparison" subtitle="Matched skills are grounded by extracted evidence.">
                <div className="two-column">
                  <SkillList title="Matched skills" skills={matchedSkills} empty="No matched skills returned." />
                  <SkillList title="Missing skills" skills={missingSkills} empty="No required skills missing." />
                </div>
              </Section>

              <Section title="Evidence" subtitle="Every scored claim should point to exact resume text.">
                <div className="evidence-list">
                  {evidence.length === 0 ? (
                    <p className="muted">No candidate evidence was returned. This result should remain under human review.</p>
                  ) : (
                    evidence.map((item, index) => <EvidenceCard key={`${item.claim}-${index}`} item={item} />)
                  )}
                </div>
              </Section>

              <SecurityAudit audit={result.security_audit} />

              <Section title="Interview plan" subtitle="Five focused prompts for validation and review.">
                <div className="question-list">
                  {result.interview_questions.length === 0 ? (
                    <p className="muted">No interview questions were generated for this evaluation.</p>
                  ) : (
                    result.interview_questions.map((question, index) => (
                      <details className="question-card" key={`${question.category}-${index}`}>
                        <summary>
                          <span>{index + 1}. {formatCategory(question.category)}</span>
                          <Badge tone="neutral">{question.related_skill ?? "general"}</Badge>
                        </summary>
                        <p>{question.question}</p>
                        <dl className="compact-dl">
                          <div>
                            <dt>Why</dt>
                            <dd>{question.reason}</dd>
                          </div>
                          <div>
                            <dt>Evidence</dt>
                            <dd>{question.supporting_evidence?.source_text ?? "No direct evidence attached"}</dd>
                          </div>
                        </dl>
                      </details>
                    ))
                  )}
                </div>
              </Section>

              <Section title="Agent execution timeline" subtitle="Operational metadata only; no private model reasoning is exposed.">
                <div className="timeline">
                  {result.agent_timeline.map((step, index) => (
                    <div className="timeline-row" key={`${step.agent}-${step.operation}-${index}`}>
                      <div className="timeline-index">{index + 1}</div>
                      <div>
                        <strong>{step.agent}</strong>
                        <span>{step.operation}</span>
                        <small>{step.message}</small>
                      </div>
                      <div className="timeline-meta">
                        <Badge tone={step.status === "completed" ? "positive" : step.status === "failed" ? "critical" : "warning"}>{step.status}</Badge>
                        <span>{step.duration_ms} ms</span>
                        {step.execution_id && <code>{step.execution_id}</code>}
                      </div>
                    </div>
                  ))}
                </div>
              </Section>

              <details className="raw-json panel">
                <summary>Raw JSON response</summary>
                <pre>{JSON.stringify(result, null, 2)}</pre>
              </details>
            </>
          )}
        </section>
      </section>

      {architectureOpen && <ArchitectureModal onClose={() => setArchitectureOpen(false)} />}
    </main>
  );
}

function StatusPill({ label, value, tone }: { label: string; value: string; tone: Tone }) {
  return (
    <div className={`status-pill tone-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function ScenarioButton({ scenarios, id, label, onLoad, disabled }: {
  scenarios: DemoScenario[];
  id: string;
  label: string;
  onLoad: (scenario: DemoScenario) => void;
  disabled: boolean;
}) {
  const scenario = scenarios.find((item) => item.id === id);
  return (
    <button type="button" className="scenario-button" disabled={disabled || !scenario} onClick={() => scenario && onLoad(scenario)}>
      {label}
    </button>
  );
}

function LoadingPanel({ activeStep }: { activeStep: number }) {
  return (
    <section className="panel loading-panel" aria-live="polite">
      <p className="eyebrow">Workflow running</p>
      <h2>Evaluating candidate evidence</h2>
      <div className="workflow-steps">
        {workflowSteps.map((step, index) => (
          <div className={index <= activeStep ? "workflow-step active" : "workflow-step"} key={step}>
            <span>{index + 1}</span>
            <p>{step}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

function EmptyState({ healthError }: { healthError: string | null }) {
  return (
    <section className="panel empty-state">
      <p className="eyebrow">Ready for demo</p>
      <h2>Load a scenario and run the evaluation</h2>
      <p>
        The result workspace will show deterministic scoring, exact evidence, security findings,
        interview questions, and the AgentField timeline in one pass.
      </p>
      {healthError && <p className="inline-warning">Backend check failed: {healthError}</p>}
    </section>
  );
}

function ErrorCard({ kind, message, onRetry, canRetry }: {
  kind: ErrorKind;
  message: string;
  onRetry: () => void;
  canRetry: boolean;
}) {
  return (
    <div className="error-card" role="alert">
      <strong>{formatErrorKind(kind)}</strong>
      <p>{message}</p>
      {canRetry && <button type="button" className="ghost-action" onClick={onRetry}>Retry in Mock Mode</button>}
    </div>
  );
}

function Section({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <section className="panel result-section">
      <div className="section-heading">
        <h3>{title}</h3>
        <p>{subtitle}</p>
      </div>
      {children}
    </section>
  );
}

function ScoreItem({ label, value, max, featured = false }: { label: string; value: number; max: number; featured?: boolean }) {
  const percent = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className={featured ? "score-item featured" : "score-item"}>
      <div>
        <span>{label}</span>
        <strong>{formatNumber(value)} / {max}</strong>
      </div>
      <div className="meter" aria-hidden="true">
        <span style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}

function SkillList({ title, skills, empty }: { title: string; skills: string[]; empty: string }) {
  return (
    <div className="skill-box">
      <h4>{title}</h4>
      {skills.length === 0 ? <p className="muted">{empty}</p> : (
        <div className="chip-list">
          {skills.map((skill) => <span className="chip" key={skill}>{skill}</span>)}
        </div>
      )}
    </div>
  );
}

function EvidenceCard({ item }: { item: EvidenceItem }) {
  return (
    <article className="evidence-card">
      <div>
        <h4>{item.claim}</h4>
        <blockquote>{item.source_text}</blockquote>
      </div>
      <dl className="compact-dl">
        <div>
          <dt>Confidence</dt>
          <dd>{Math.round(item.confidence * 100)}%</dd>
        </div>
        <div>
          <dt>Evidence type</dt>
          <dd>{item.source_type}</dd>
        </div>
      </dl>
    </article>
  );
}

function SecurityAudit({ audit }: { audit?: EvaluationResult["security_audit"] | null }) {
  const findings = audit?.findings ?? [];
  const prominent = audit?.risk_level === "high" || audit?.prompt_injection_detected;
  return (
    <section className={prominent ? "panel result-section security-section prominent" : "panel result-section security-section"}>
      <div className="section-heading">
        <h3>Security audit</h3>
        <p>Resume text is inspected before any model-backed extraction is allowed.</p>
      </div>
      <div className="audit-grid">
        <AuditFlag label="Prompt injection detected" value={audit?.prompt_injection_detected ?? false} />
        <AuditFlag label="Sensitive information detected" value={audit?.sensitive_information_detected ?? false} />
        <AuditFlag label="Unsupported claim risk" value={audit?.unsupported_claim_risk ?? false} />
        <AuditFlag label="Safe to continue" value={audit?.safe_to_continue ?? false} invert />
        <div className="audit-risk">
          <span>Overall risk</span>
          <Badge tone={riskTone(audit?.risk_level ?? "safe")}>{audit?.risk_level ?? "unknown"}</Badge>
        </div>
      </div>
      <div className="finding-list">
        {findings.length === 0 ? <p className="muted">No deterministic security findings returned.</p> : findings.map((finding, index) => (
          <article className="finding-card" key={`${finding.finding_type}-${index}`}>
            <div>
              <Badge tone={riskTone(finding.severity)}>{finding.severity}</Badge>
              <strong>{finding.finding_type}</strong>
            </div>
            <p>{finding.explanation}</p>
            <code>{finding.matched_text}</code>
          </article>
        ))}
      </div>
    </section>
  );
}

function AuditFlag({ label, value, invert = false }: { label: string; value: boolean; invert?: boolean }) {
  const good = invert ? value : !value;
  return (
    <div className={good ? "audit-flag good" : "audit-flag bad"}>
      <span>{label}</span>
      <strong>{value ? "Yes" : "No"}</strong>
    </div>
  );
}

function HumanReviewCard({ action, onAction }: { action: ReviewerAction | null; onAction: (action: ReviewerAction["action"]) => void }) {
  return (
    <section className="panel human-review">
      <div>
        <p className="eyebrow">Prototype review action</p>
        <h3>AI recommendation requires human review.</h3>
        <p>This action is stored locally in the browser session. It is not an AgentField durable approval.</p>
      </div>
      <div className="review-actions">
        <button type="button" onClick={() => onAction("approve_shortlist")}>Approve shortlist</button>
        <button type="button" onClick={() => onAction("keep_under_review")}>Keep under review</button>
        <button type="button" onClick={() => onAction("reject_recommendation")}>Reject recommendation</button>
      </div>
      {action && <p className="review-stamp">Recorded {formatReviewAction(action.action)} at {new Date(action.timestamp).toLocaleTimeString()}</p>}
    </section>
  );
}

function ArchitectureModal({ onClose }: { onClose: () => void }) {
  const nodes = [
    "User Input",
    "Security Agent",
    "Requirement Analyst",
    "Candidate Evidence Agent",
    "Deterministic Scoring Agent",
    "Interview Planner",
    "Auditable Recommendation",
  ];
  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section className="architecture-modal" role="dialog" aria-modal="true" aria-labelledby="architecture-title" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-heading">
          <div>
            <p className="eyebrow">Architecture</p>
            <h2 id="architecture-title">AgentField coordinates the control layer</h2>
          </div>
          <button type="button" aria-label="Close architecture modal" onClick={onClose}>Close</button>
        </div>
        <div className="architecture-flow">
          {nodes.map((node, index) => (
            <React.Fragment key={node}>
              <div className={index === 0 || index === nodes.length - 1 ? "flow-node endpoint" : "flow-node"}>{node}</div>
              {index < nodes.length - 1 && <div className="flow-arrow" aria-hidden="true">↓</div>}
            </React.Fragment>
          ))}
        </div>
        <p className="modal-note">AgentField handles discovery, execution routing, and operational trace identifiers where the installed SDK exposes them.</p>
      </section>
    </div>
  );
}

type Tone = "positive" | "warning" | "critical" | "neutral";

function Badge({ children, tone }: { children: React.ReactNode; tone: Tone }) {
  return <span className={`badge tone-${tone}`}>{children}</span>;
}

function getSystemStatus(health: Health | null, healthError: string | null, evaluating: boolean) {
  const backendLabel = healthError ? "Unavailable" : health ? health.status === "healthy" ? "Online" : "Degraded" : "Checking";
  const backendTone: Tone = healthError ? "critical" : health?.status === "healthy" ? "positive" : health ? "warning" : "neutral";
  const agentLabel = health?.agentfield_connected ? "Connected" : health ? "Not connected" : "Unknown";
  const agentTone: Tone = health?.agentfield_connected ? "positive" : health ? "warning" : "neutral";
  const workflowLabel = evaluating ? "Running" : "Ready";
  return { backendLabel, backendTone, agentLabel, agentTone, workflowLabel };
}

async function fetchJson<T>(url: string, timeoutMs: number, init?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, { ...init, signal: controller.signal });
    if (!response.ok) {
      throw new Error(`Backend returned ${response.status}`);
    }
    return await response.json() as T;
  } finally {
    window.clearTimeout(timeout);
  }
}

function validateInputs(name: string, job: string, resume: string) {
  if (!name.trim()) {
    return "Candidate name is required.";
  }
  if (job.trim().length < 20) {
    return "Job description is too short for a useful evaluation.";
  }
  if (resume.trim().length < 20) {
    return "Resume text is too short for evidence extraction.";
  }
  return null;
}

function validateResult(payload: EvaluationResult) {
  if (!payload.evaluation_id || !payload.decision || !Array.isArray(payload.agent_timeline)) {
    throw new Error("Malformed result from backend.");
  }
}

function classifyEvaluationError(caught: unknown): { kind: ErrorKind; message: string } {
  const message = errorMessage(caught);
  if (message.includes("aborted") || message.includes("AbortError")) {
    return { kind: "timeout", message: "The evaluation timed out. The live demo can still use seeded mock-mode scenarios." };
  }
  if (message.toLowerCase().includes("model")) {
    return { kind: "model", message };
  }
  if (message.toLowerCase().includes("agent")) {
    return { kind: "agent", message };
  }
  if (message.toLowerCase().includes("malformed")) {
    return { kind: "malformed", message };
  }
  return { kind: "backend", message: `Backend unavailable or returned an error: ${message}` };
}

function errorMessage(caught: unknown) {
  return caught instanceof Error ? caught.message : String(caught);
}

function formatRecommendation(value: EvaluationResult["decision"]["recommendation"]) {
  if (value === "human_review") {
    return "Human review";
  }
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function recommendationTone(value: EvaluationResult["decision"]["recommendation"]): Tone {
  if (value === "shortlist") {
    return "positive";
  }
  if (value === "reject") {
    return "critical";
  }
  return "warning";
}

function riskTone(value: string): Tone {
  if (value === "safe" || value === "low") {
    return "positive";
  }
  if (value === "high") {
    return "critical";
  }
  return "warning";
}

function formatNumber(value: number) {
  return Number.isInteger(value) ? String(value) : value.toFixed(1);
}

function formatCategory(value: string) {
  return value.replaceAll("_", " ");
}

function formatErrorKind(kind: ErrorKind) {
  const labels: Record<ErrorKind, string> = {
    backend: "Backend unavailable",
    validation: "Invalid input",
    timeout: "Request timeout",
    model: "Model unavailable",
    agent: "Agent failure",
    malformed: "Malformed result",
  };
  return labels[kind];
}

function formatReviewAction(action: ReviewerAction["action"]) {
  return action.replaceAll("_", " ");
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
