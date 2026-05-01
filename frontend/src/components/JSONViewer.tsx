'use client'

import React from 'react'
import { Download, Copy, Check } from 'lucide-react'
import { cn, downloadJSON } from '@/lib/utils'

interface JSONViewerProps {
  data: any
  filename?: string
  className?: string
}

export function JSONViewer({ data, filename = 'ivr-config.json', className }: JSONViewerProps) {
  const [copied, setCopied] = React.useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(data, null, 2))
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleDownload = () => {
    downloadJSON(data, filename)
  }

  const renderValue = (value: any, key: string, depth: number = 0): React.ReactNode => {
    const indent = depth * 20

    if (value === null) {
      return <span className="text-gray-500">null</span>
    }

    if (typeof value === 'boolean') {
      return <span className="text-purple-400">{value.toString()}</span>
    }

    if (typeof value === 'number') {
      return <span className="text-amber-400">{value}</span>
    }

    if (typeof value === 'string') {
      const isLong = value.length > 100
      const displayValue = isLong ? value.substring(0, 100) + '...' : value
      return (
        <span className="text-green-400">
          "{displayValue}"
          {isLong && (
            <span className="text-gray-500 ml-1">({value.length} chars)</span>
          )}
        </span>
      )
    }

    if (Array.isArray(value)) {
      if (value.length === 0) {
        return <span className="text-gray-500">[]</span>
      }

      // Check if array of primitives
      const isPrimitiveArray = value.every(
        (v) => typeof v !== 'object' || v === null
      )

      if (isPrimitiveArray && value.length <= 5) {
        return (
          <span>
            [{value.map((v, i) => (
              <React.Fragment key={i}>
                {renderValue(v, '', depth)}
                {i < value.length - 1 && ', '}
              </React.Fragment>
            ))}]
          </span>
        )
      }

      return (
        <div style={{ marginLeft: indent }}>
          <span className="text-gray-400">[</span>
          <span className="text-gray-500 ml-2">// {value.length} items</span>
          <div style={{ marginLeft: 20 }}>
            {value.slice(0, 10).map((item, index) => (
              <div key={index}>
                {renderValue(item, `[${index}]`, depth + 1)}
                {index < Math.min(value.length, 10) - 1 && (
                  <span className="text-gray-400">,</span>
                )}
              </div>
            ))}
            {value.length > 10 && (
              <div className="text-gray-500">
                // ... {value.length - 10} more items
              </div>
            )}
          </div>
          <span className="text-gray-400">]</span>
        </div>
      )
    }

    if (typeof value === 'object') {
      const keys = Object.keys(value)
      if (keys.length === 0) {
        return <span className="text-gray-400">{'{}'}</span>
      }

      return (
        <div style={{ marginLeft: indent }}>
          <span className="text-gray-400">{'{'}</span>
          <div style={{ marginLeft: 20 }}>
            {keys.map((k, index) => (
              <div key={k}>
                <span className="text-blue-400">"{k}"</span>
                <span className="text-gray-400">: </span>
                {renderValue(value[k], k, depth + 1)}
                {index < keys.length - 1 && (
                  <span className="text-gray-400">,</span>
                )}
              </div>
            ))}
          </div>
          <span className="text-gray-400">{'}'}</span>
        </div>
      )
    }

    return null
  }

  return (
    <div className={cn('border border-gray-700 rounded-lg bg-gray-900 overflow-hidden', className)}>
      {/* Toolbar */}
      <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
        <span className="text-sm font-medium text-gray-300">{filename}</span>
        <div className="flex items-center gap-2">
          <button
            onClick={handleCopy}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-gray-400 hover:text-gray-100 hover:bg-gray-700 rounded transition-colors"
          >
            {copied ? (
              <>
                <Check className="w-4 h-4 text-green-400" />
                <span>Copied!</span>
              </>
            ) : (
              <>
                <Copy className="w-4 h-4" />
                <span>Copy</span>
              </>
            )}
          </button>
          <button
            onClick={handleDownload}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-white bg-blue-600 hover:bg-blue-500 rounded transition-colors"
          >
            <Download className="w-4 h-4" />
            <span>Download</span>
          </button>
        </div>
      </div>

      {/* JSON Content */}
      <div className="p-4 overflow-auto max-h-[600px] text-gray-300">
        <pre className="font-mono text-sm leading-relaxed">
          {renderValue(data, 'root', 0)}
        </pre>
      </div>
    </div>
  )
}
