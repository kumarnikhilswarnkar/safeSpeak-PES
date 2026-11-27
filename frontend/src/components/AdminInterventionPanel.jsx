import { ArrowLeft, ArrowRight, Building2, Clock, RefreshCw, UserCog } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'

import { adminReassign, getInterventionOptions } from '../api/concerns.js'
import { useAuth } from '../auth/AuthContext.jsx'
import { ROLE_SHORT, formatDateTime, personLabel } from '../utils/format.js'
import { useToast } from './Toast.jsx'
import { Alert, Modal, Spinner } from './ui.jsx'

const NO_DEPARTMENT = 'none'

function designation(u) {
  return `${ROLE_SHORT[u.role] ?? u.role}${u.authority_level ? ` · L${u.authority_level}` : ''}`
}

/**
 * Administrator intervention for a complaint whose escalation chain is exhausted, opened from the
 * "Reassign complaint" button: choose a department/office and an authority, give a mandatory
 * reason, review the new rule-based deadline, then confirm. The server re-checks everything
 * (permission, exhausted state, stale view, valid target) and records one append-only audit event.
 */
export default function AdminReassignDialog({ complaint: c, open, onClose, onUpdated }) {
  const { authRequest } = useAuth()
  const toast = useToast()
  const [options, setOptions] = useState(null)
  const [loadError, setLoadError] = useState(null)
  const [department, setDepartment] = useState('')
  const [targetId, setTargetId] = useState('')
  const [reason, setReason] = useState('')
  const [step, setStep] = useState('form')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  const load = useCallback(() => {
    setLoadError(null)
    setOptions(null)
    getInterventionOptions(authRequest, c.complaint_id).then(setOptions).catch(setLoadError)
  }, [authRequest, c.complaint_id])
  useEffect(() => {
    if (open) {
      setStep('form')
      setError(null)
      load()
    }
  }, [open, load])

  const candidates = useMemo(() => {
    if (!options || !department) return []
    return options.candidates.filter((u) =>
      department === NO_DEPARTMENT ? u.department_id == null : String(u.department_id) === department,
    )
  }, [options, department])
  const target = options?.candidates.find((u) => String(u.id) === targetId)
  const minReason = options?.reason_min_length ?? 10
  const valid = Boolean(target) && reason.trim().length >= minReason
  const hasInstitutionWide = options?.candidates.some((u) => u.department_id == null)
  const departmentName = (id) => options?.departments.find((d) => d.id === id)?.name ?? 'Institution-wide'
  const close = useCallback(() => !saving && onClose(), [saving, onClose])

  async function confirm() {
    setSaving(true)
    setError(null)
    try {
      const updated = await adminReassign(authRequest, c.complaint_id, {
        target_user_id: target.id,
        reason: reason.trim(),
        expected_assignee_id: c.assigned_to?.id ?? null,
      })
      toast(`${c.complaint_id} is now with ${updated.assigned_to?.name}. They have been notified.`, { title: 'Complaint reassigned' })
      setDepartment('')
      setTargetId('')
      setReason('')
      onUpdated(updated)
      onClose()
    } catch (err) {
      setError(err.status === 409 ? `${err.message} Close this dialog and reload the page to see the latest state.` : err.message)
    } finally {
      setSaving(false)
    }
  }

  const footer =
    step === 'form' ? (
      <>
        <button type="button" className="btn-secondary" onClick={close}>
          Cancel
        </button>
        <button type="button" className="btn-primary" disabled={!options || !valid} onClick={() => setStep('confirm')}>
          Review reassignment <ArrowRight className="size-4" />
        </button>
      </>
    ) : (
      <>
        <button type="button" className="btn-secondary" onClick={() => setStep('form')} disabled={saving}>
          <ArrowLeft className="size-4" /> Back
        </button>
        <button type="button" className="btn-primary" onClick={confirm} disabled={saving}>
          {saving ? <Spinner /> : <RefreshCw className="size-4" />} Confirm reassignment
        </button>
      </>
    )

  return (
    <Modal
      open={open}
      size="lg"
      title={step === 'form' ? `Reassign complaint ${c.complaint_id}` : 'Confirm reassignment'}
      description={
        step === 'form'
          ? 'The escalation chain is exhausted. Choose who handles this complaint next.'
          : 'This is recorded permanently in the audit trail. The complaint is not resolved by this action.'
      }
      onClose={close}
      footer={footer}
    >
      {loadError ? (
        <Alert tone="red" title="Could not load reassignment options">
          {loadError.message}{' '}
          <button type="button" className="underline" onClick={load}>
            Retry
          </button>
        </Alert>
      ) : !options ? (
        <div className="flex items-center gap-2 py-4 text-sm text-slate-500">
          <Spinner /> Loading eligible authorities…
        </div>
      ) : step === 'form' ? (
        <div className="space-y-5">
          <dl className="grid gap-3 rounded-lg bg-slate-50 p-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs text-slate-500">Currently with (last step of the chain)</dt>
              <dd className="font-medium text-slate-900">{personLabel(c.assigned_to)}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Category · priority</dt>
              <dd className="font-medium text-slate-900">
                {c.category} · {c.priority}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Missed deadline</dt>
              <dd className="text-slate-900">{formatDateTime(c.tat.deadline_at)}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Escalations so far</dt>
              <dd className="text-slate-900">{c.escalation.history.filter((h) => h.result === 'escalated').length}</dd>
            </div>
          </dl>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="int-dept" className="label flex items-center gap-1.5">
                <Building2 className="size-4 text-slate-400" aria-hidden="true" /> Department / office
              </label>
              <select
                id="int-dept"
                className="input"
                value={department}
                onChange={(e) => {
                  setDepartment(e.target.value)
                  setTargetId('')
                }}
              >
                <option value="">Choose…</option>
                {options.departments.map((d) => (
                  <option key={d.id} value={String(d.id)}>
                    {d.name}
                  </option>
                ))}
                {hasInstitutionWide && <option value={NO_DEPARTMENT}>Institution-wide (higher authorities)</option>}
              </select>
            </div>
            <div>
              <label htmlFor="int-target" className="label flex items-center gap-1.5">
                <UserCog className="size-4 text-slate-400" aria-hidden="true" /> New authority
              </label>
              <select id="int-target" className="input" value={targetId} onChange={(e) => setTargetId(e.target.value)} disabled={!department}>
                <option value="">{department ? 'Choose…' : 'Choose a department first'}</option>
                {candidates.map((u) => (
                  <option key={u.id} value={String(u.id)}>
                    {u.name} — {designation(u)}
                  </option>
                ))}
              </select>
              {department && candidates.length === 0 && (
                <p className="mt-1 text-xs text-amber-700">No other active authority in this department/office.</p>
              )}
            </div>
          </div>

          <div>
            <label htmlFor="int-reason" className="label">
              Reason for reassignment <span className="font-normal text-red-600">(required)</span>
            </label>
            <textarea
              id="int-reason"
              className="input min-h-24"
              maxLength={2000}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Why this authority, and anything they need to know (recorded in the audit trail and shown to the complainant)."
            />
            <p className={`mt-1 text-xs ${reason.trim().length >= minReason ? 'text-slate-500' : 'text-amber-700'}`}>
              {reason.trim().length}/{minReason} characters minimum
            </p>
          </div>

          <div className="flex items-start gap-2.5 rounded-lg border border-slate-200 px-3 py-2.5 text-sm">
            <Clock className="mt-0.5 size-4 shrink-0 text-slate-400" aria-hidden="true" />
            <p className="text-slate-700">
              New deadline (set by the configured TAT rules, not typed in): {options.new_stage === 'REVIEW' ? 'review' : 'resolution'}{' '}
              time <strong>{options.tat.hours} h</strong> (rule #{options.tat.rule_id}), about{' '}
              <strong>{formatDateTime(options.tat.deadline_at)}</strong>. The complaint stays open (
              {options.new_status === 'PENDING_REVIEW' ? 'awaiting the new authority’s review' : 'assigned'}) and is monitored again.
            </p>
          </div>
        </div>
      ) : (
        target && (
          <div className="space-y-3 text-sm">
            <div className="flex flex-col gap-2 rounded-lg bg-slate-50 p-3 sm:flex-row sm:items-center">
              <span className="min-w-0 flex-1">
                <span className="block text-xs text-slate-500">From</span>
                <span className="font-medium">{personLabel(c.assigned_to)}</span>
              </span>
              <ArrowRight className="hidden size-4 shrink-0 text-slate-400 sm:block" aria-hidden="true" />
              <span className="min-w-0 flex-1">
                <span className="block text-xs text-slate-500">To</span>
                <span className="font-medium">{target.name}</span>
                <span className="block text-xs text-slate-500">
                  {designation(target)} · {departmentName(target.department_id)}
                </span>
              </span>
            </div>
            <p>
              <span className="text-slate-500">Reason:</span> “{reason.trim()}”
            </p>
            <p>
              <span className="text-slate-500">New deadline:</span> {options.tat.hours} h, about {formatDateTime(options.tat.deadline_at)}
            </p>
            {error && <Alert tone="red">{error}</Alert>}
          </div>
        )
      )}
    </Modal>
  )
}
