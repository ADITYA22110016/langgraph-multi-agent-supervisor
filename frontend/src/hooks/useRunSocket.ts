import { useCallback, useEffect, useRef } from 'react'
import { runSocketUrl } from '../lib/socket'
import { useAppStore } from '../store/useAppStore'
import type { ServerEvent } from '../types'

const RECONNECT_DELAY_MS = 1500
// Generous: a single LLM call rarely exceeds a minute, but a run can involve
// several (research, code, review, possibly retries, synthesis). This is a
// last-resort safety net for *any* silent hang, not a normal-path timeout.
const STALL_TIMEOUT_MS = 3 * 60 * 1000

export function useRunSocket() {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimer = useRef<number | null>(null)
  const stallTimer = useRef<number | null>(null)
  const unmounted = useRef(false)

  const setConnected = useAppStore((s) => s.setConnected)
  const startRun = useAppStore((s) => s.startRun)
  const addTraceEntry = useAppStore((s) => s.addTraceEntry)
  const finish = useAppStore((s) => s.finish)
  const fail = useAppStore((s) => s.fail)

  const clearStallTimer = useCallback(() => {
    if (stallTimer.current !== null) {
      window.clearTimeout(stallTimer.current)
      stallTimer.current = null
    }
  }, [])

  const armStallTimer = useCallback(() => {
    clearStallTimer()
    stallTimer.current = window.setTimeout(() => {
      if (useAppStore.getState().status === 'running') {
        fail('The agent went silent for too long. Click Run to retry.')
      }
    }, STALL_TIMEOUT_MS)
  }, [clearStallTimer, fail])

  useEffect(() => {
    unmounted.current = false

    function connect() {
      const ws = new WebSocket(runSocketUrl())
      wsRef.current = ws

      ws.onopen = () => setConnected(true)

      ws.onclose = () => {
        setConnected(false)
        // Without this, a dropped connection mid-run (StrictMode's dev-mode
        // double-connect, a page reload racing a run, a network blip) left
        // the UI stuck on "Working…" forever with no way to recover short of
        // a manual page refresh — this is the actual bug behind "review
        // never renders." Surface it and let the user retry once reconnected.
        if (useAppStore.getState().status === 'running') {
          clearStallTimer()
          fail('Connection to the agent was lost. Click Run to retry.')
        }
        if (!unmounted.current) {
          reconnectTimer.current = window.setTimeout(connect, RECONNECT_DELAY_MS)
        }
      }

      ws.onerror = () => ws.close()

      ws.onmessage = (event) => {
        armStallTimer() // any activity resets the stall clock
        const data: ServerEvent = JSON.parse(event.data)
        switch (data.type) {
          case 'node_update':
            addTraceEntry(data.node, data.data)
            break
          case 'done':
            clearStallTimer()
            finish()
            break
          case 'error':
            clearStallTimer()
            fail(data.message)
            break
        }
      }
    }

    connect()

    return () => {
      unmounted.current = true
      if (reconnectTimer.current !== null) window.clearTimeout(reconnectTimer.current)
      clearStallTimer()
      wsRef.current?.close()
    }
  }, [setConnected, addTraceEntry, finish, fail, armStallTimer, clearStallTimer])

  const run = useCallback(
    (task: string) => {
      const ws = wsRef.current
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        // Defense in depth: the UI is expected to gate on `connected` before
        // calling this, but WebSocket.send() throws if called on a socket
        // that isn't open yet, which would otherwise leave the run stuck
        // forever with no error surfaced. Fail loudly instead of hanging.
        fail('Not connected to the agent yet. Wait for "Connected" and try again.')
        return
      }
      startRun()
      armStallTimer()
      ws.send(JSON.stringify({ task }))
    },
    [startRun, fail, armStallTimer],
  )

  return { run }
}
