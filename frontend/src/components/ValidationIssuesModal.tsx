'use client'

import React from 'react'
import { X, AlertTriangle, AlertCircle, Info, CheckCircle2 } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { ValidationIssue } from '@/services/api'

interface ValidationIssuesModalProps {
  isOpen: boolean
  onClose: () => void
  issues: ValidationIssue[]
  issuesCount: number
}

const severityConfig = {
  error: {
    icon: AlertTriangle,
    color: 'text-red-600 dark:text-red-400',
    bgColor: 'bg-red-50 dark:bg-red-900/30',
    borderColor: 'border-red-200 dark:border-red-800',
    label: 'Error',
    labelColor: 'bg-red-100 dark:bg-red-800 text-red-800 dark:text-red-200',
  },
  warning: {
    icon: AlertCircle,
    color: 'text-amber-600 dark:text-amber-400',
    bgColor: 'bg-amber-50 dark:bg-amber-900/30',
    borderColor: 'border-amber-200 dark:border-amber-800',
    label: 'Warning',
    labelColor: 'bg-amber-100 dark:bg-amber-800 text-amber-800 dark:text-amber-200',
  },
  info: {
    icon: Info,
    color: 'text-blue-600 dark:text-blue-400',
    bgColor: 'bg-blue-50 dark:bg-blue-900/30',
    borderColor: 'border-blue-200 dark:border-blue-800',
    label: 'Info',
    labelColor: 'bg-blue-100 dark:bg-blue-800 text-blue-800 dark:text-blue-200',
  },
}

function IssueCard({ issue }: { issue: ValidationIssue }) {
  const config = severityConfig[issue.severity]
  const Icon = config.icon

  return (
    <div
      className={cn(
        'rounded-lg border p-4',
        config.bgColor,
        config.borderColor
      )}
    >
      <div className="flex items-start gap-3">
        <div className={cn('flex-shrink-0 mt-0.5', config.color)}>
          <Icon className="w-5 h-5" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span
              className={cn(
                'text-xs font-medium px-2 py-0.5 rounded',
                config.labelColor
              )}
            >
              {config.label}
            </span>
            {issue.node_id && (
              <span className="text-xs text-gray-500 dark:text-gray-400">
                Node: {issue.node_id}
              </span>
            )}
          </div>
          <p className="text-sm font-medium text-gray-900 dark:text-white mb-1">
            {issue.message}
          </p>
          {issue.suggestion && (
            <p className="text-sm text-gray-600 dark:text-gray-400">
              <span className="font-medium">Suggestion:</span> {issue.suggestion}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}

export function ValidationIssuesModal({
  isOpen,
  onClose,
  issues,
  issuesCount,
}: ValidationIssuesModalProps) {
  if (!isOpen) return null

  const errorCount = issues.filter((i) => i.severity === 'error').length
  const warningCount = issues.filter((i) => i.severity === 'warning').length
  const infoCount = issues.filter((i) => i.severity === 'info').length

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-xl w-full max-w-2xl max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b dark:border-gray-700">
          <div>
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
              Validation Issues
            </h2>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {issuesCount} issue{issuesCount !== 1 ? 's' : ''} found during validation
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            <X className="w-5 h-5 text-gray-500 dark:text-gray-400" />
          </button>
        </div>

        {/* Summary */}
        <div className="p-4 bg-gray-50 dark:bg-gray-900/50 border-b dark:border-gray-700">
          <div className="flex gap-4">
            {errorCount > 0 && (
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-red-500" />
                <span className="text-sm font-medium text-red-700 dark:text-red-400">
                  {errorCount} Error{errorCount !== 1 ? 's' : ''}
                </span>
              </div>
            )}
            {warningCount > 0 && (
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 text-amber-500" />
                <span className="text-sm font-medium text-amber-700 dark:text-amber-400">
                  {warningCount} Warning{warningCount !== 1 ? 's' : ''}
                </span>
              </div>
            )}
            {infoCount > 0 && (
              <div className="flex items-center gap-2">
                <Info className="w-4 h-4 text-blue-500" />
                <span className="text-sm font-medium text-blue-700 dark:text-blue-400">
                  {infoCount} Info
                </span>
              </div>
            )}
          </div>
        </div>

        {/* Issues List */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="space-y-3">
            {issues.length === 0 ? (
              <div className="text-center py-8">
                <CheckCircle2 className="w-12 h-12 text-green-500 mx-auto mb-3" />
                <p className="text-gray-600 dark:text-gray-400">
                  No issues found. Validation passed!
                </p>
              </div>
            ) : (
              issues.map((issue, index) => (
                <IssueCard key={index} issue={issue} />
              ))
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="p-6 border-t dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50">
          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-500 dark:text-gray-400">
              {errorCount > 0
                ? 'Errors were automatically corrected where possible.'
                : 'All checks passed successfully.'}
            </p>
            <button
              onClick={onClose}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
