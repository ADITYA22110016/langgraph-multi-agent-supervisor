import { create } from 'zustand'
import type { NodeName, Subtask, TraceEntry, Transition } from '../types'

type RunStatus = 'idle' | 'running' | 'done' | 'error'

interface AppState {
  connected: boolean
  status: RunStatus
  trace: TraceEntry[]
  plan: Subtask[]
  finalReport: string | null
  error: string | null
  activeNode: NodeName | null
  activeKey: number
  transition: Transition | null

  setConnected: (connected: boolean) => void
  startRun: () => void
  addTraceEntry: (node: NodeName, data: Record<string, unknown>) => void
  finish: () => void
  fail: (message: string) => void
}

function inferTransition(from: NodeName | null, to: NodeName, retry: boolean, key: number): Transition | null {
  if (!from || from === to) return null
  return { key, from, to, retry }
}

export const useAppStore = create<AppState>((set, get) => ({
  connected: false,
  status: 'idle',
  trace: [],
  plan: [],
  finalReport: null,
  error: null,
  activeNode: null,
  activeKey: 0,
  transition: null,

  setConnected: (connected) => set({ connected }),

  startRun: () =>
    set({
      status: 'running',
      trace: [],
      plan: [],
      finalReport: null,
      error: null,
      activeNode: null,
      transition: null,
    }),

  addTraceEntry: (node, data) => {
    const prevNode = get().activeNode
    const retry = node === 'code' && prevNode === 'review'
    const key = get().activeKey + 1

    set((state) => ({
      trace: [...state.trace, { id: `${key}`, node, data }],
      plan: (data.plan as Subtask[] | undefined) ?? state.plan,
      finalReport: (data.final_report as string | undefined) ?? state.finalReport,
      activeNode: node,
      activeKey: key,
      transition: inferTransition(prevNode, node, retry, key),
    }))
  },

  finish: () => set({ status: 'done' }),
  fail: (message) => set({ status: 'error', error: message }),
}))
