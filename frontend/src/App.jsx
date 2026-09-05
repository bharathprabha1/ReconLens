import { useState } from "react";
import axios from "axios";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Clock3,
  FileCheck2,
  FileUp,
  Loader2,
  ShieldCheck,
  Sparkles,
  XCircle,
} from "lucide-react";
import "./index.css";

const API_BASE = "http://127.0.0.1:8000";

function formatAmount(value, currency = "INR") {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(amount);
}

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function statusLabel(status) {
  if (!status) return "UNKNOWN";

  return status
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function App() {
  const [internalFile, setInternalFile] = useState(null);
  const [externalFile, setExternalFile] = useState(null);

  const [result, setResult] = useState(null);
  const [selectedException, setSelectedException] = useState(null);

  const [auditEvents, setAuditEvents] = useState([]);

  const [loading, setLoading] = useState(false);
  const [auditLoading, setAuditLoading] = useState(false);
  const [decisionLoading, setDecisionLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);

  const [error, setError] = useState("");
  const [decisionMessage, setDecisionMessage] = useState("");

  async function generateAIExplanation(exception) {
    if (!exception) return;

    setAiLoading(true);
    setError("");

    try {
      const response = await axios.post(
        `${API_BASE}/ai/explain`,
        {
          exception: {
            exception_id: exception.exception_id,
            exception_type: exception.exception_type,
            financial_impact: exception.financial_impact,
          },

          investigation: exception.ai_investigation || {},

          evidence: exception.evidence || {},
        },
        {
          timeout: 130000,
        }
      );

      const explanation = response.data?.ai_explanation;

      if (!explanation) {
        return;
      }

      const aiModel =
        response.data?.model || "Mistral-7B-Instruct";

      const aiMode =
        response.data?.mode || "local";

      setResult((previous) => {
        if (!previous) return previous;

        return {
          ...previous,

          exceptions: (previous.exceptions || []).map(
            (item) =>
              item.exception_id === exception.exception_id
                ? {
                    ...item,

                    ai_investigation: {
                      ...(item.ai_investigation || {}),

                      ai_explanation: explanation,

                      ai_model: aiModel,

                      ai_mode: aiMode,
                    },
                  }
                : item
          ),
        };
      });

      setSelectedException((previous) => {
        if (!previous) return previous;

        return {
          ...previous,

          ai_investigation: {
            ...(previous.ai_investigation || {}),

            ai_explanation: explanation,

            ai_model: aiModel,

            ai_mode: aiMode,
          },
        };
      });
    } catch (err) {
      console.error(
        "Local AI explanation failed:",
        err
      );

      /*
       * AI failure does not break reconciliation.
       * The deterministic investigation remains visible.
       */
    } finally {
      setAiLoading(false);
    }
  }

  async function runReconciliation() {
    if (!internalFile || !externalFile) {
      setError(
        "Please upload both internal and external CSV files."
      );

      return;
    }

    setLoading(true);
    setError("");
    setDecisionMessage("");
    setResult(null);
    setSelectedException(null);
    setAuditEvents([]);

    const formData = new FormData();

    formData.append(
      "internal_file",
      internalFile
    );

    formData.append(
      "external_file",
      externalFile
    );

    try {
      const response = await axios.post(
        `${API_BASE}/reconcile`,
        formData,
        {
          headers: {
            "Content-Type":
              "multipart/form-data",
          },
        }
      );

      setResult(response.data);

      if (
        response.data.exceptions?.length > 0
      ) {
        const firstException =
          response.data.exceptions[0];

        setSelectedException(
          firstException
        );

        loadAudit(
          firstException.exception_id
        );

        /*
         * Send the evidence from the deterministic
         * investigation to the local Mistral model.
         */
        generateAIExplanation(
          firstException
        );
      }
    } catch (err) {
      const detail =
        err.response?.data?.detail ||
        "Unable to complete reconciliation. Make sure the ReconLens API is running.";

      setError(detail);
    } finally {
      setLoading(false);
    }
  }

  async function loadAudit(exceptionId) {
    if (!exceptionId) return;

    setAuditLoading(true);

    try {
      const response = await axios.get(
        `${API_BASE}/exceptions/${exceptionId}/audit`
      );

      setAuditEvents(
        response.data.events || []
      );
    } catch {
      setAuditEvents([]);
    } finally {
      setAuditLoading(false);
    }
  }

  function selectException(exception) {
    setSelectedException(exception);
    setDecisionMessage("");
    setError("");

    loadAudit(
      exception.exception_id
    );

    /*
     * Generate a fresh explanation when
     * another exception is selected.
     */
    if (
      !exception.ai_investigation?.ai_explanation
    ) {
      generateAIExplanation(exception);
    }
  }

  async function handleDecision(action) {
    if (!selectedException) return;

    const defaultReason =
      action === "approve"
        ? "Resolution reviewed and approved by finance operator."
        : "Resolution reviewed and rejected by finance operator.";

    setDecisionLoading(true);
    setDecisionMessage("");
    setError("");

    try {
      const response = await axios.post(
        `${API_BASE}/exceptions/${selectedException.exception_id}/${action}`,
        null,
        {
          params: {
            reason: defaultReason,
          },
        }
      );

      setDecisionMessage(
        response.data.message
      );

      await loadAudit(
        selectedException.exception_id
      );
    } catch (err) {
      const detail =
        err.response?.data?.detail ||
        `Unable to ${action} the exception.`;

      setError(detail);
    } finally {
      setDecisionLoading(false);
    }
  }

  const summary = result?.summary;

  /*
   * Match rate is calculated from the actual
   * reconciliation counts.
   *
   * 4 matched / 5 internal records = 80%.
   */
  const matchRate =
    summary &&
    Number(summary.total_internal) > 0
      ? (Number(summary.matched) /
          Number(summary.total_internal)) *
        100
      : 0;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <ShieldCheck size={23} />
          </div>

          <div>
            <div className="brand-name">
              ReconLens
            </div>

            <div className="brand-subtitle">
              Explainable AI Finance Controller
            </div>
          </div>
        </div>

        <div className="topbar-status">
          <span className="status-dot" />

          System Ready

          <span className="version">
            v0.1.0
          </span>
        </div>
      </header>

      <main className="dashboard">
        <section className="hero">
          <div>
            <div className="eyebrow">
              <Sparkles size={15} />
              PAYMENT & SETTLEMENT INTELLIGENCE
            </div>

            <h1>
              Reconcile transactions.
              <br />

              <span>
                Explain every exception.
              </span>
            </h1>

            <p>
              Detect financial discrepancies,
              investigate their likely cause,
              and keep every resolution
              human-approved and auditable.
            </p>
          </div>

          <div className="hero-badge">
            <ShieldCheck size={18} />
            Human-controlled decisions
          </div>
        </section>

        <section className="upload-card">
          <div className="section-heading">
            <div>
              <div className="section-kicker">
                01 · DATA INGESTION
              </div>

              <h2>
                Start a reconciliation run
              </h2>
            </div>

            <div className="pipeline">
              <span>Ingest</span>

              <ArrowRight size={14} />

              <span>Match</span>

              <ArrowRight size={14} />

              <span>Investigate</span>

              <ArrowRight size={14} />

              <span>Approve</span>
            </div>
          </div>

          <div className="upload-grid">
            <FileDrop
              label="Internal transactions"
              description="Upload your payment / ledger CSV"
              file={internalFile}
              onChange={setInternalFile}
            />

            <FileDrop
              label="External settlements"
              description="Upload your settlement / bank CSV"
              file={externalFile}
              onChange={setExternalFile}
            />

            <button
              className="primary-button"
              onClick={runReconciliation}
              disabled={loading}
            >
              {loading ? (
                <>
                  <Loader2
                    size={18}
                    className="spin"
                  />

                  Reconciling...
                </>
              ) : (
                <>
                  <Activity size={18} />

                  Run Reconciliation
                </>
              )}
            </button>
          </div>

          {error && (
            <div className="error-banner">
              <AlertCircle size={18} />

              <span>
                {error}
              </span>
            </div>
          )}
        </section>

        {result && (
          <>
            <section className="metrics-grid">
              <MetricCard
                label="Internal records"
                value={
                  summary?.total_internal ?? 0
                }
                icon={
                  <FileCheck2 size={19} />
                }
              />

              <MetricCard
                label="Matched"
                value={
                  summary?.matched ?? 0
                }
                icon={
                  <CheckCircle2 size={19} />
                }
                positive
              />

              <MetricCard
                label="Discrepancies"
                value={
                  summary?.discrepancies ?? 0
                }
                icon={
                  <AlertCircle size={19} />
                }
                warning
              />

              <MetricCard
                label="Match rate"
                value={`${matchRate.toFixed(
                  1
                )}%`}
                icon={
                  <Activity size={19} />
                }
              />
            </section>

            <section className="content-grid">
              <div className="panel results-panel">
                <div className="panel-header">
                  <div>
                    <div className="section-kicker">
                      02 · RECONCILIATION
                    </div>

                    <h2>
                      Match results
                    </h2>
                  </div>

                  <div className="result-count">
                    {result.results?.length ||
                      0}{" "}
                    records
                  </div>
                </div>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>
                          Internal ID
                        </th>

                        <th>
                          External ID
                        </th>

                        <th>
                          Status
                        </th>

                        <th>
                          Score
                        </th>

                        <th>
                          Reason
                        </th>
                      </tr>
                    </thead>

                    <tbody>
                      {(result.results ||
                        []).map(
                        (
                          item,
                          index
                        ) => (
                          <tr
                            key={`${item.internal_record_id}-${index}`}
                          >
                            <td className="mono">
                              {item.internal_record_id ||
                                "—"}
                            </td>

                            <td className="mono">
                              {item.external_record_id ||
                                "—"}
                            </td>

                            <td>
                              {item.matched ? (
                                <span className="pill success">
                                  <CheckCircle2
                                    size={13}
                                  />

                                  MATCHED
                                </span>
                              ) : (
                                <span className="pill danger">
                                  <AlertCircle
                                    size={13}
                                  />

                                  UNMATCHED
                                </span>
                              )}
                            </td>

                            <td>
                              {Number(
                                item.score ||
                                  0
                              ).toFixed(2)}
                            </td>

                            <td className="reason-cell">
                              {statusLabel(
                                item.reason
                              )}
                            </td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="panel exceptions-panel">
                <div className="panel-header">
                  <div>
                    <div className="section-kicker">
                      03 · EXCEPTIONS
                    </div>

                    <h2>
                      Needs investigation
                    </h2>
                  </div>

                  <AlertCircle size={20} />
                </div>

                {result.exceptions
                  ?.length ? (
                  <div className="exception-list">
                    {result.exceptions.map(
                      (
                        exception
                      ) => (
                        <button
                          className={`exception-item ${
                            selectedException?.exception_id ===
                            exception.exception_id
                              ? "selected"
                              : ""
                          }`}
                          key={
                            exception.exception_id
                          }
                          onClick={() =>
                            selectException(
                              exception
                            )
                          }
                        >
                          <div className="exception-item-top">
                            <span className="exception-id">
                              {
                                exception.exception_id
                              }
                            </span>

                            <ChevronDown
                              size={16}
                            />
                          </div>

                          <div className="exception-title">
                            {statusLabel(
                              exception.exception_type
                            )}
                          </div>

                          <div className="exception-bottom">
                            <span>
                              {formatAmount(
                                exception.financial_impact,
                                "INR"
                              )}
                            </span>

                            <span className="pill danger small">
                              OPEN
                            </span>
                          </div>
                        </button>
                      )
                    )}
                  </div>
                ) : (
                  <div className="empty-state">
                    <CheckCircle2
                      size={34}
                    />

                    <strong>
                      No exceptions
                    </strong>

                    <span>
                      All records reconciled
                      successfully.
                    </span>
                  </div>
                )}
              </div>
            </section>

            {selectedException && (
              <ExceptionInvestigation
                exception={
                  selectedException
                }
                onDecision={
                  handleDecision
                }
                decisionLoading={
                  decisionLoading
                }
                decisionMessage={
                  decisionMessage
                }
                aiLoading={
                  aiLoading
                }
              />
            )}

            {selectedException && (
              <section className="panel audit-panel">
                <div className="panel-header">
                  <div>
                    <div className="section-kicker">
                      05 · GOVERNANCE
                    </div>

                    <h2>
                      Audit trail
                    </h2>
                  </div>

                  <div className="audit-status">
                    <ShieldCheck
                      size={15}
                    />

                    Decision history
                  </div>
                </div>

                {auditLoading ? (
                  <div className="audit-loading">
                    <Loader2
                      size={18}
                      className="spin"
                    />

                    Loading audit history...
                  </div>
                ) : auditEvents.length ? (
                  <div className="audit-list">
                    {auditEvents.map(
                      (event) => (
                        <div
                          className="audit-event"
                          key={
                            event.event_id
                          }
                        >
                          <div className="audit-icon">
                            {event.status ===
                            "approved" ? (
                              <CheckCircle2
                                size={18}
                              />
                            ) : (
                              <XCircle
                                size={18}
                              />
                            )}
                          </div>

                          <div className="audit-main">
                            <div className="audit-event-title">
                              <strong>
                                {
                                  event.event_id
                                }
                              </strong>

                              <span>
                                {statusLabel(
                                  event.action
                                )}
                              </span>
                            </div>

                            <div className="audit-reason">
                              {event.reason ||
                                "No reason supplied."}
                            </div>
                          </div>

                          <div className="audit-meta">
                            <strong>
                              {
                                event.actor
                              }
                            </strong>

                            <span>
                              <Clock3
                                size={13}
                              />

                              {new Date(
                                event.timestamp
                              ).toLocaleString(
                                "en-IN"
                              )}
                            </span>
                          </div>
                        </div>
                      )
                    )}
                  </div>
                ) : (
                  <div className="audit-empty">
                    No decisions recorded
                    for this exception yet.
                  </div>
                )}
              </section>
            )}
          </>
        )}
      </main>

      <footer>
        <span>
          ReconLens
        </span>

        <span>
          Explainable AI · Deterministic
          reconciliation · Human approval ·
          Auditability
        </span>
      </footer>
    </div>
  );
}


function FileDrop({
  label,
  description,
  file,
  onChange,
}) {
  return (
    <label
      className={`file-drop ${
        file ? "has-file" : ""
      }`}
    >
      <input
        type="file"
        accept=".csv,text/csv"
        onChange={(event) =>
          onChange(
            event.target.files?.[0] ||
              null
          )
        }
      />

      <div className="file-icon">
        {file ? (
          <CheckCircle2 size={22} />
        ) : (
          <FileUp size={22} />
        )}
      </div>

      <div className="file-info">
        <strong>
          {label}
        </strong>

        <span>
          {file
            ? file.name
            : description}
        </span>
      </div>

      <span className="browse-label">
        {file ? "Selected" : "Browse"}
      </span>
    </label>
  );
}


function MetricCard({
  label,
  value,
  icon,
  positive,
  warning,
}) {
  return (
    <div className="metric-card">
      <div
        className={`metric-icon ${
          positive
            ? "positive"
            : warning
              ? "warning"
              : ""
        }`}
      >
        {icon}
      </div>

      <div>
        <span className="metric-label">
          {label}
        </span>

        <strong className="metric-value">
          {value}
        </strong>
      </div>
    </div>
  );
}


function ExceptionInvestigation({
  exception,
  onDecision,
  decisionLoading,
  decisionMessage,
  aiLoading,
}) {
  const investigation =
    exception.ai_investigation;

  const evidence =
    exception.evidence;

  return (
    <section className="panel investigation-panel">
      <div className="panel-header investigation-header">
        <div>
          <div className="section-kicker">
            04 · AI INVESTIGATION
          </div>

          <h2>
            Exception{" "}
            <span className="mono">
              {exception.exception_id}
            </span>
          </h2>
        </div>

        <div className="investigation-status">
          <span className="status-dot warning-dot" />

          Requires human review
        </div>
      </div>

      <div className="investigation-grid">
        <div className="investigation-main">
          <div className="exception-summary">
            <div>
              <span>
                Exception type
              </span>

              <strong>
                {statusLabel(
                  exception.exception_type
                )}
              </strong>
            </div>

            <div>
              <span>
                Financial impact
              </span>

              <strong>
                {formatAmount(
                  exception.financial_impact,
                  "INR"
                )}
              </strong>
            </div>

            <div>
              <span>
                Confidence
              </span>

              <strong className="capitalize">
                {investigation?.confidence ||
                  "—"}
              </strong>
            </div>
          </div>

          <div className="ai-box">
            <div className="ai-box-title">
              <Sparkles size={17} />

              AI Investigation

              {investigation?.ai_mode ===
                "local" && (
                <span
                  style={{
                    marginLeft: "auto",
                    fontSize: "11px",
                    fontWeight: 700,
                  }}
                >
                  LOCAL MISTRAL
                </span>
              )}
            </div>

            <h3>
              {investigation?.title ||
                "Unmatched transaction investigation"}
            </h3>

            <div className="investigation-section">
              <span>
                Root cause assessment
              </span>

              <p>
                {investigation?.root_cause ||
                  "No deterministic root cause was generated."}
              </p>
            </div>

            <div className="investigation-section">
              <span>
                Recommended action
              </span>

              <p>
                {investigation?.recommended_action ||
                  "Review the available evidence before resolving this exception."}
              </p>
            </div>

            {aiLoading &&
              !investigation?.ai_explanation && (
                <div className="investigation-section">
                  <span>
                    AI explanation
                  </span>

                  <p>
                    <Loader2
                      size={15}
                      className="spin"
                      style={{
                        verticalAlign:
                          "middle",
                        marginRight:
                          "6px",
                      }}
                    />

                    Local Mistral is
                    analyzing the evidence...
                  </p>
                </div>
              )}

            {investigation?.ai_explanation && (
              <div className="investigation-section">
                <span>
                  AI explanation
                </span>

                <p>
                  {
                    investigation.ai_explanation
                  }
                </p>
              </div>
            )}
          </div>
        </div>

        <div className="evidence-column">
          <div className="evidence-title">
            Evidence & candidates
          </div>

          {evidence?.records?.map(
            (record) => (
              <div
                className="evidence-card"
                key={record.record_id}
              >
                <div className="evidence-card-header">
                  <span>
                    {record.record_type}
                  </span>

                  <strong>
                    {record.record_id}
                  </strong>
                </div>

                <div className="evidence-row">
                  <span>
                    Amount
                  </span>

                  <strong>
                    {formatAmount(
                      record.amount,
                      record.currency
                    )}
                  </strong>
                </div>

                <div className="evidence-row">
                  <span>
                    Date
                  </span>

                  <strong>
                    {formatDate(
                      record.date
                    )}
                  </strong>
                </div>

                {record.reference_id && (
                  <div className="evidence-row">
                    <span>
                      Reference
                    </span>

                    <strong className="mono">
                      {
                        record.reference_id
                      }
                    </strong>
                  </div>
                )}
              </div>
            )
          )}

          {evidence?.candidates?.map(
            (candidate) => (
              <div
                className="candidate-card"
                key={
                  candidate.external_record_id
                }
              >
                <div className="candidate-header">
                  <div>
                    <span>
                      Strong candidate
                    </span>

                    <strong className="mono">
                      {
                        candidate.external_record_id
                      }
                    </strong>
                  </div>

                  <span className="score">
                    {Number(
                      candidate.score ||
                        0
                    ).toFixed(2)}
                  </span>
                </div>

                <div className="candidate-grid">
                  <div>
                    <span>
                      Amount difference
                    </span>

                    <strong>
                      ₹
                      {Number(
                        candidate.amount_difference ||
                          0
                      ).toFixed(2)}
                    </strong>
                  </div>

                  <div>
                    <span>
                      Date difference
                    </span>

                    <strong>
                      {candidate.date_difference_days ??
                        0}{" "}
                      day(s)
                    </strong>
                  </div>

                  <div>
                    <span>
                      Reference
                    </span>

                    <strong>
                      {candidate.reference_match
                        ? "MATCH"
                        : "NO MATCH"}
                    </strong>
                  </div>
                </div>
              </div>
            )
          )}
        </div>
      </div>

      <div className="decision-bar">
        <div>
          <strong>
            Human approval required
          </strong>

          <span>
            AI recommends; the finance
            operator makes the final decision.
          </span>
        </div>

        <div className="decision-actions">
          <button
            className="reject-button"
            onClick={() =>
              onDecision("reject")
            }
            disabled={decisionLoading}
          >
            <XCircle size={17} />

            Reject
          </button>

          <button
            className="approve-button"
            onClick={() =>
              onDecision("approve")
            }
            disabled={decisionLoading}
          >
            {decisionLoading ? (
              <Loader2
                size={17}
                className="spin"
              />
            ) : (
              <CheckCircle2 size={17} />
            )}

            Approve Resolution
          </button>
        </div>
      </div>

      {decisionMessage && (
        <div className="decision-success">
          <CheckCircle2 size={17} />

          {decisionMessage}
        </div>
      )}
    </section>
  );
}


export default App;