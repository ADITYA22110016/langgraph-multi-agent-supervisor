import { FinalReport } from './components/FinalReport'
import { GraphView } from './components/GraphView'
import { TaskInput } from './components/TaskInput'
import { TracePanel } from './components/TracePanel'
import { useRunSocket } from './hooks/useRunSocket'
import { useAppStore } from './store/useAppStore'

function App() {
  const { run } = useRunSocket()
  const connected = useAppStore((s) => s.connected)

  return (
    <div className="mx-auto flex h-screen max-w-4xl flex-col gap-4 p-6">
      <header>
        <div className="mb-1 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-emerald-400/40 bg-emerald-400/10 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-emerald-300 uppercase">
              LangGraph
            </span>
            <span className="rounded-full border border-emerald-400/40 bg-emerald-400/10 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-emerald-300 uppercase">
              NVIDIA Nemotron
            </span>
          </div>
          <span className={`flex items-center gap-1.5 text-xs ${connected ? 'text-emerald-400' : 'text-gray-500'}`}>
            <span className={`h-1.5 w-1.5 rounded-full ${connected ? 'bg-emerald-400' : 'animate-pulse bg-red-400'}`} />
            {connected ? 'Connected' : 'Reconnecting…'}
          </span>
        </div>
        <h1 className="text-2xl font-bold text-gray-100">Multi-Agent Supervisor</h1>
        <p className="text-sm text-gray-500">
          A planner routes research and coding subtasks to specialist agents, retrying code that fails its
          own sandboxed tests.
        </p>
      </header>

      <GraphView />
      <TaskInput onRun={run} />

      <div className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto">
        <TracePanel />
        <FinalReport />
      </div>
    </div>
  )
}

export default App
