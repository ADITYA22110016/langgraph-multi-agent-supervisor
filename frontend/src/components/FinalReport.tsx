import ReactMarkdown from 'react-markdown'
import { useAppStore } from '../store/useAppStore'
import { GlassPanel } from './ui/GlassPanel'

export function FinalReport() {
  const finalReport = useAppStore((s) => s.finalReport)
  const error = useAppStore((s) => s.error)

  if (error) {
    return <GlassPanel className="p-4 text-sm text-red-300">Error: {error}</GlassPanel>
  }

  if (!finalReport) return null

  return (
    <GlassPanel className="p-4">
      <div className="mb-2 text-xs font-semibold tracking-wide text-pink-300 uppercase">Final Report</div>
      <div className="space-y-2 text-sm leading-relaxed [&_code]:font-mono [&_pre]:overflow-x-auto [&_pre]:rounded-lg [&_pre]:bg-black/30 [&_pre]:p-3">
        <ReactMarkdown>{finalReport}</ReactMarkdown>
      </div>
    </GlassPanel>
  )
}
