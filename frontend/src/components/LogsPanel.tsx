'use client'

import React, { useRef, useEffect } from 'react'
import { Terminal, ChevronDown, ChevronUp } from 'lucide-react'
import { cn, formatTimestamp } from '@/lib/utils'
import type { AgentStep } from '@/services/api'

interface LogsPanelProps {
  steps: AgentStep[]
  isExpanded: boolean
  onToggle: () => void
}

export function LogsPanel({ steps, isExpanded, onToggle }: LogsPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom when new logs arrive
  useEffect(() => {
    if (scrollRef.current && isExpanded) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [steps, isExpanded])

  // Extract all logs from steps
  const allLogs = steps.flatMap((step) =>
    step.logs.map((log) => ({
      log,
      agent: step.agent_name,
      stepStatus: step.status,
    }))
  )

  // Parse log format: [timestamp] [agent] [level] message
  const parseLog = (log: string) => {
    const match = log.match(/^\[(\d{2}:\d{2}:\d{2})\]\s*\[([^\]]+)\]\s*(?:\[(\w+)\])?\s*(.*)$/)
    if (match) {
      return {
        timestamp: match[1],
        agent: match[2],
        level: match[3] || 'INFO',
        message: match[4],
      }
    }
    return { timestamp: '', agent: '', level: 'INFO', message: log }
  }

  const getLevelColor = (level: string) => {
    switch (level.toUpperCase()) {
      case 'ERROR':
        return 'text-red-600 bg-red-50'
      case 'WARNING':
        return 'text-amber-600 bg-amber-50'
      case 'INFO':
        return 'text-blue-600 bg-blue-50'
      default:
        return 'text-gray-600 bg-gray-50'
    }
  }

  return (
    <div className="border rounded-lg bg-gray-900">
      <button
        onClick={onToggle}
        className="w-full flex items-center justify-between p-3 text-left hover:bg-gray-800 transition-colors rounded-lg"
      >
        <div className="flex items-center gap-2">
          <Terminal className="w-4 h-4 text-gray-400" />
          <span className="font-medium text-gray-200">Agent Logs</span>
          <span className="text-xs text-gray-500">({allLogs.length} entries)</span>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-4 h-4 text-gray-400" />
        ) : (
          <ChevronDown className="w-4 h-4 text-gray-400" />
        )}
      </button>

      {isExpanded && (
        <div
          ref={scrollRef}
          className="max-h-80 overflow-y-auto p-3 font-mono text-sm border-t border-gray-800"
        >
          {allLogs.length === 0 ? (
            <p className="text-gray-500 italic">No logs yet...</p>
          ) : (
            <div className="space-y-1">
              {allLogs.map((entry, index) => {
                const parsed = parseLog(entry.log)
                return (
                  <div key={index} className="flex gap-2">
                    <span className="text-gray-500 flex-shrink-0">
                      {parsed.timestamp || formatTimestamp(new Date().toISOString())}
                    </span>
                    <span
                      className={cn(
                        'px-1.5 py-0.5 rounded text-xs flex-shrink-0',
                        getLevelColor(parsed.level)
                      )}
                    >
                      {parsed.level}
                    </span>
                    <span className="text-gray-400 flex-shrink-0">[{parsed.agent}]</span>
                    <span className="text-gray-300">{parsed.message}</span>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
