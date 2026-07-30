import { useAppStore } from '../store/useAppStore'
import type { TraceEntry } from '../types'
import { GlassPanel } from './ui/GlassPanel'

function TraceItem({ entry }: { entry: TraceEntry }) {
  const { node, data } = entry

  if (node === 'planner') {
    const plan = data.plan as { type: string; description: string }[] | undefined
    if (!plan || plan.length === 0) return null
    return (
      <div className="rounded-lg border-l-2 border-indigo-400/60 bg-indigo-400/5 p-3 text-xs">
        <div className="mb-1 font-semibold text-indigo-300">Planner created a plan</div>
        {plan.map((s, i) => (
          <div key={i} className="text-gray-300">
            <span className="text-indigo-300">[{s.type}]</span> {s.description}
          </div>
        ))}
      </div>
    )
  }

  if (node === 'research') {
    const notes = data.research_notes as string[] | undefined
    const note = notes?.[notes.length - 1]
    if (!note) return null
    return (
      <div className="rounded-lg border-l-2 border-sky-400/60 bg-sky-400/5 p-3 text-xs">
        <div className="mb-1 font-semibold text-sky-300">Research worker</div>
        <div className="whitespace-pre-wrap text-gray-300">{note}</div>
      </div>
    )
  }

  if (node === 'code') {
    const code = data.code as string | undefined
    if (!code) return null
    return (
      <div className="rounded-lg border-l-2 border-amber-400/60 bg-amber-400/5 p-3 text-xs">
        <div className="mb-1 font-semibold text-amber-300">Code worker</div>
        <pre className="overflow-x-auto font-mono whitespace-pre-wrap text-gray-300">{code}</pre>
      </div>
    )
  }

  if (node === 'review') {
    const verdict = data.review_verdict as string | undefined
    const feedback = data.review_feedback as string | undefined
    if (!verdict) return null
    const pass = verdict === 'pass'
    return (
      <div
        className={`rounded-lg border-l-2 p-3 text-xs ${pass ? 'border-emerald-400/60 bg-emerald-400/5' : 'border-red-400/60 bg-red-400/5'}`}
      >
        <div className={`mb-1 font-semibold ${pass ? 'text-emerald-300' : 'text-red-300'}`}>
          Review: {verdict}
        </div>
        <div className="whitespace-pre-wrap text-gray-300">{feedback}</div>
      </div>
    )
  }

  return null
}

export function TracePanel() {
  const trace = useAppStore((s) => s.trace)
  const status = useAppStore((s) => s.status)

  return (
    <GlassPanel className="flex-1 space-y-2 overflow-y-auto p-4">
      {trace.length === 0 && status === 'idle' && (
        <p className="text-sm text-gray-500">Describe a task above and hit Run to watch the agents work.</p>
      )}
      {trace.map((entry) => (
        <TraceItem key={entry.id} entry={entry} />
      ))}
      {status === 'running' && <p className="animate-pulse text-xs text-gray-500">Working…</p>}
    </GlassPanel>
  )
}
