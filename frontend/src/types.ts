export interface Subtask {
  id: string
  description: string
  type: 'research' | 'code'
  status: 'pending' | 'done'
}

export type NodeName = 'planner' | 'research' | 'code' | 'review' | 'synthesizer'

export type ServerEvent =
  | { type: 'node_update'; node: NodeName; data: Record<string, unknown> }
  | { type: 'done' }
  | { type: 'error'; message: string }

export interface TraceEntry {
  id: string
  node: NodeName
  data: Record<string, unknown>
}

export interface Transition {
  key: number
  from: NodeName
  to: NodeName
  retry: boolean
}
