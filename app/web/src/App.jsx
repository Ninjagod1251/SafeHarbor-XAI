// SafeHarbor-XAI dashboard.  Owner: app person.
// Three ways in (demo patients, C-CDA upload, a typed fictional record);
// one view out: each flagged field with its rule, fix, proof trace and explanation.
import { useMemo, useState } from 'react'

const SAMPLE_FORM = {
  name: 'John Smith', birth_date: '1932-04-15', record_date: '2026-11-01',
  zip: '92831', state: 'California', phone: '714-555-0123', email: '',
  street: '', city: '', diagnoses: 'Hypertension', encounter_dates: '',
}
const FORM_FIELDS = [
  ['name', 'Name'], ['birth_date', 'Birth date (YYYY-MM-DD)'], ['record_date', 'Record date'],
  ['street', 'Street'], ['city', 'City'], ['state', 'State'], ['zip', 'ZIP'],
  ['phone', 'Phone'], ['email', 'Email'], ['diagnoses', 'Diagnoses (comma-separated)'],
  ['encounter_dates', 'Visit dates (comma-separated)'],
]

export default function App() {
  const [patients, setPatients] = useState([])
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState(SAMPLE_FORM)
  const [query, setQuery] = useState('')
  const [resultVersion, setResultVersion] = useState(0)

  async function load(request) {
    setBusy(true)
    setError('')
    try {
      const res = await request
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || res.statusText)
      setPatients(data.patients)
      setResultVersion(v => v + 1)
      setQuery('')
      setSelected(data.patients[0]?.patient ?? null)
    } catch (e) {
      setError(String(e.message || e))
    } finally {
      setBusy(false)
    }
  }

  function upload(files) {
    const body = new FormData()
    for (const f of files) body.append('files', f)
    load(fetch('/api/check', { method: 'POST', body }))
  }

  function submitForm(e) {
    e.preventDefault()
    load(fetch('/api/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ record: form }),
    }))
  }

  const shown = patients.filter(p => p.patient.includes(query.trim().toLowerCase()))
  const current = patients.find(p => p.patient === selected)

  return (
    <div className="page">
      <header>
        <h1>SafeHarbor-XAI</h1>
        <p>HIPAA Safe Harbor checking with Prolog, explained step by step.</p>
      </header>

      <section className="inputs">
        <div className="card">
          <h2>Try it</h2>
          <button onClick={() => load(fetch('/api/demo'))} disabled={busy}>Load demo patients</button>
          <label className="upload">
            Upload C-CDA files
            <input type="file" accept=".xml" multiple disabled={busy}
                   onChange={e => e.target.files.length && upload(e.target.files)} />
          </label>
          {busy && <p className="muted">Checking…</p>}
          {error && <p className="error">{error}</p>}
        </div>
        <form className="card form" onSubmit={submitForm}>
          <h2>Or enter a fictional patient</h2>
          <div className="grid">
            {FORM_FIELDS.map(([key, label]) => (
              <label key={key}>{label}
                <input value={form[key]} onChange={e => setForm({ ...form, [key]: e.target.value })} />
              </label>
            ))}
          </div>
          <button type="submit" disabled={busy}>Check this patient</button>
        </form>
      </section>

      {patients.length > 0 && (
        <section className="results">
          <aside className="card patients">
            <h2>{patients.length} patients</h2>
            {patients.length > 8 && (
              <input placeholder="Filter by id" value={query} onChange={e => setQuery(e.target.value)} />
            )}
            <ul>
              {shown.map(p => (
                <li key={p.patient}>
                  <button className={p.patient === selected ? 'active' : ''}
                          onClick={() => setSelected(p.patient)}>
                    <span>{p.patient}</span>
                    <span className="badge">{p.findings.length}</span>
                  </button>
                </li>
              ))}
            </ul>
          </aside>
          {current && <PatientView key={`${current.patient}-${resultVersion}`} report={current} />}
        </section>
      )}
    </div>
  )
}

function PatientView({ report }) {
  const findings = useMemo(
    () => [...report.findings].sort((a, b) => a.field.localeCompare(b.field)),
    [report],
  )
  return (
    <div className="card patient">
      <h2>{report.patient}</h2>
      <p className="muted">
        {findings.length} findings · {report.review.length} for review · {report.passed.length} passed
      </p>
      <table>
        <thead>
          <tr><th>Field</th><th>Value</th><th>Rule</th><th>Fix</th><th></th></tr>
        </thead>
        <tbody>
          {findings.map((f, i) => <FindingRow key={i} finding={f} />)}
        </tbody>
      </table>

      {report.review.length > 0 && (
        <>
          <h3>Needs review: not in the knowledge base</h3>
          <ul className="chips review">
            {report.review.map((r, i) => <li key={i}>{r.field}: {String(r.value)}</li>)}
          </ul>
        </>
      )}
      <h3>Passed</h3>
      <ul className="chips">
        {report.passed.map((p, i) => <li key={i}>{p.field}: {String(p.value)}</li>)}
      </ul>
    </div>
  )
}

function FindingRow({ finding }) {
  const [open, setOpen] = useState(false)
  const [explanation, setExplanation] = useState(null)
  const [explaining, setExplaining] = useState(false)
  const [explanationError, setExplanationError] = useState('')

  async function explain() {
    setOpen(true)
    setExplaining(true)
    setExplanation(null)
    setExplanationError('')

    try {
      const res = await fetch('/api/explain', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(finding),
      })

      if (!res.ok) {
        throw new Error(`Explanation request failed (${res.status})`)
      }

      setExplanation(await res.json())

    } catch (e) {
      setExplanationError(String(e.message || e))
    } finally {
      setExplaining(false)
    }
  }

  const fix = finding.allowed === 'removed' ? 'remove' : `→ ${finding.allowed}`
  return (
    <>
      <tr>
        <td>{finding.field}</td>
        <td className="mono">{String(finding.value)}</td>
        <td title={finding.citation}>{finding.category}<div className="rule-id">{finding.rule}</div></td>
        <td className="fix">{fix}</td>
        <td className="actions">
          <button className="small" onClick={() => setOpen(!open)}>{open ? 'Hide' : 'Trace'}</button>
          <button className="small"
                  onClick={explain}
                  disabled={explaining}>
            {explaining ? 'Generating...' : 'Explain'}
          </button>
        </td>
      </tr>
      {open && (
        <tr className="detail">
          <td colSpan={5}>
            <p className="muted">{finding.citation}: {finding.rule_text}</p>
            <pre className="trace">
              {finding.trace.map((line, i) => {
                const depth = Number((line.match(/^Exit: \((\d+)\)/) || [0, 0])[1])
                return <div key={i} style={{ paddingLeft: depth * 16 }}>{line}</div>
              })}
            </pre>
            {explaining && (
              <p className="muted" role="status">
                Generating explanation...
              </p>
            )}

            {explanationError && (
              <p className="error" role="alert">
                {explanationError}
              </p>
            )}

            {explanation && (
              <div className="explanation">
                <p>{explanation.text}</p>
                {explanation.provider && (
                  <p className="muted">Source: {explanation.provider}</p>
                )}

                <VerificationPanel
                  verification={explanation.verification}
                />
                {explanation.unsupported?.length > 0 && (
                  <p className="error">
                    Not in the trace or rule text: {explanation.unsupported.join(', ')}
                  </p>
                )}
              </div>
            )}
          </td>
        </tr>
      )}
    </>
  )
}


function VerificationPanel({ verification }) {
  if (!verification) return null

  const labels = {
    field: 'Field consistency',
    value: 'Original value consistency',
    rule: 'HIPAA rule consistency',
    citation: 'Regulatory citation consistency',
    allowed: 'Recommended correction consistency',
    reason_present: 'Explanation presence',
    numerical: 'Numerical consistency',
  }

  const checks = Object.entries(verification.checks || {})
  const passed = checks.filter(([, value]) => value === true).length

  const statusLabels = {
    passed: 'Automated checks passed',
    failed: 'LLM response rejected - template used',
    error: 'LLM unavailable - template used',
    not_run: 'Template mode - LLM checks not run',
  }

  return (
    <section className="verification-panel">
      <h3>Faithfulness verification</h3>

      <div className={`verification-status ${verification.status}`}>
        {statusLabels[verification.status] || 'Unknown status'}
      </div>

      {checks.length > 0 && (
        <>
          <p className="muted">
            {passed} of {checks.length} checks passed
          </p>

          <div className="verification-grid">
            {checks.map(([key, valid]) => (
              <div className="verification-item" key={key}>
                <span>{labels[key] || key}</span>

                <strong className={valid ? 'check-pass' : 'check-fail'}>
                  {valid ? 'Passed' : 'Failed'}
                </strong>
              </div>
            ))}
          </div>
        </>
      )}

      {verification.issues?.length > 0 && (
        <ul className="verification-issues">
          {verification.issues.map((issue, i) => (
            <li key={i}>{issue}</li>
          ))}
        </ul>
      )}

      <p className="verification-note">
        Automated checks assess structural and numerical consistency.
        They do not guarantee complete semantic correctness.
      </p>
    </section>
  )
}
