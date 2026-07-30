import { useState, type FormEvent } from 'react'
import { useAppStore } from '../store/useAppStore'
import { Button } from './ui/Button'
import { GlassPanel } from './ui/GlassPanel'

export function TaskInput({ onRun }: { onRun: (task: string) => void }) {
  const connected = useAppStore((s) => s.connected)
  const status = useAppStore((s) => s.status)
  const [task, setTask] = useState('')

  const running = status === 'running'

  function handleSubmit(e: FormEvent) {
    e.preventDefault()
    // Pressing Enter in the input submits the form natively regardless of
    // whether the (disabled) submit button would have blocked a click — so
    // `connected` must be re-checked here too, or a submit while the socket
    // is still connecting calls send() on a non-open WebSocket, which throws,
    // leaving the run stuck on "Working…" forever with nothing to recover it.
    const trimmed = task.trim()
    if (!trimmed || running || !connected) return
    onRun(trimmed)
  }

  return (
    <GlassPanel className="p-4">
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={task}
          onChange={(e) => setTask(e.target.value)}
          placeholder="Describe a task for the agent…"
          disabled={running}
          className="flex-1 rounded-lg border border-white/10 bg-white/5 px-4 py-2.5 text-sm text-gray-100 placeholder-gray-500 outline-none focus:border-emerald-400/50 disabled:opacity-50"
        />
        <Button type="submit" disabled={!connected || running || !task.trim()}>
          {running ? 'Running…' : 'Run'}
        </Button>
      </form>
    </GlassPanel>
  )
}
