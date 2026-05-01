'use client'

import React from 'react'
import {
  CheckCircle2,
  Circle,
  AlertCircle,
  Loader2,
  Brain,
  Workflow,
  ShieldCheck,
  Sparkles,
  Download,
  Clock,
  RefreshCw,
  Eye,
  FileWarning
} from 'lucide-react'
import { cn, getAgentColor, formatTimestamp } from '@/lib/utils'
import type { AgentStep, ValidationIssue } from '@/services/api'

interface AgentStepsProps {
  steps: AgentStep[]
  currentStep: number
  isProcessing?: boolean
  onRetry?: () => void
  retryAvailable?: boolean
  onViewIssues?: () => void
  validationIssues?: ValidationIssue[]
  sessionId?: string
}

// Define all 5 agents in order
const ALL_AGENTS = [
  { id: 'requirement_analyzer', name: '1. Requirement Analyzer', icon: Brain },
  { id: 'flow_designer', name: '2. Flow Designer', icon: Workflow },
  { id: 'validator', name: '3. Validation Agent', icon: ShieldCheck },
  { id: 'optimizer', name: '4. Optimization Agent', icon: Sparkles },
  { id: 'exporter', name: '5. Exporter Agent', icon: Download },
] as const

const agentIcons: Record<string, React.ReactNode> = {
  'requirement_analyzer': <Brain className="w-5 h-5" />,
  'flow_designer': <Workflow className="w-5 h-5" />,
  'validator': <ShieldCheck className="w-5 h-5" />,
  'optimizer': <Sparkles className="w-5 h-5" />,
  'exporter': <Download className="w-5 h-5" />,
  'Pipeline': <Brain className="w-5 h-5" />,
  'InputValidator': <FileWarning className="w-5 h-5" />,
  // Keep PascalCase variants for backward compatibility
  'RequirementAnalyzer': <Brain className="w-5 h-5" />,
  'FlowDesigner': <Workflow className="w-5 h-5" />,
  'ValidationAgent': <ShieldCheck className="w-5 h-5" />,
  'OptimizationAgent': <Sparkles className="w-5 h-5" />,
  'ExporterAgent': <Download className="w-5 h-5" />,
}

const agentNames: Record<string, string> = {
  'requirement_analyzer': '1. Requirement Analyzer',
  'flow_designer': '2. Flow Designer',
  'validator': '3. Validation Agent',
  'optimizer': '4. Optimization Agent',
  'exporter': '5. Exporter Agent',
  'Pipeline': 'Pipeline',
  'InputValidator': 'Input Validation',
  // Keep PascalCase variants for backward compatibility
  'RequirementAnalyzer': '1. Requirement Analyzer',
  'FlowDesigner': '2. Flow Designer',
  'ValidationAgent': '3. Validation Agent',
  'OptimizationAgent': '4. Optimization Agent',
  'ExporterAgent': '5. Exporter Agent',
}

// Agent descriptions for what each agent is doing
const agentDescriptions: Record<string, string> = {
  'requirement_analyzer': 'Extracting business type, intents, tone, and language from input',
  'flow_designer': 'Creating IVR nodes, menus, and navigation flow structure',
  'validator': 'Checking against business rules and auto-correcting issues',
  'optimizer': 'Improving voice clarity, UX, and menu structure',
  'exporter': 'Generating final JSON configuration with Twilio format',
  'InputValidator': 'Validating that input is business/IVR-related',
  'RequirementAnalyzer': 'Extracting business type, intents, tone, and language from input',
  'FlowDesigner': 'Creating IVR nodes, menus, and navigation flow structure',
  'ValidationAgent': 'Checking against business rules and auto-correcting issues',
  'OptimizationAgent': 'Improving voice clarity, UX, and menu structure',
  'ExporterAgent': 'Generating final JSON configuration with Twilio format',
}

type AgentStatus = 'pending' | 'running' | 'completed' | 'error'

interface AgentDisplayInfo {
  agentName: string
  status: AgentStatus
  output?: any
  timestamp?: string
  description: string
  icon: React.ReactNode
  hasStarted?: boolean
}

interface StepCardProps {
  agent: AgentDisplayInfo
  isLast: boolean
  onRetry?: () => void
  retryAvailable?: boolean
  onViewIssues?: () => void
  hasIssues?: boolean
}

function StepCard({
  agent,
  isLast,
  onRetry,
  retryAvailable,
  onViewIssues,
  hasIssues
}: StepCardProps) {
  const isCompleted = agent.status === 'completed'
  const isError = agent.status === 'error'
  const isRunning = agent.status === 'running'
  const isPending = agent.status === 'pending'

  return (
    <div className="relative">
      {/* Connector line */}
      {!isLast && (
        <div className={cn(
          'absolute left-5 top-10 w-0.5 h-8 -mb-4 z-0',
          isCompleted ? 'bg-green-400' : 'bg-gray-200'
        )} />
      )}

      <div
        className={cn(
          'relative rounded-lg border p-4 transition-all z-10',
          isRunning ? 'ring-2 ring-blue-500 border-blue-500 bg-blue-50/50 dark:bg-blue-900/20' :
          isCompleted ? 'bg-green-50 border-green-200 dark:bg-green-900/20 dark:border-green-800' :
          isError ? 'bg-red-50 border-red-200 dark:bg-red-900/20 dark:border-red-800' :
          'bg-gray-50 border-gray-200 opacity-75 dark:bg-gray-800 dark:border-gray-700'
        )}
      >
        <div className="flex items-start gap-3">
          <div
            className={cn(
              'flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center transition-colors',
              isCompleted && 'bg-green-500 text-white',
              isError && 'bg-red-500 text-white',
              isRunning && 'bg-blue-500 text-white',
              isPending && 'bg-gray-200 dark:bg-gray-700 text-gray-400 dark:text-gray-500'
            )}
          >
            {isCompleted && <CheckCircle2 className="w-5 h-5" />}
            {isError && <AlertCircle className="w-5 h-5" />}
            {isRunning && <Loader2 className="w-5 h-5 animate-spin" />}
            {isPending && <Clock className="w-5 h-5" />}
          </div>

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className={cn('p-1.5 rounded', getAgentColor(agent.agentName))}>
                {agent.icon}
              </span>
              <h4 className={cn(
                'font-semibold',
                isPending ? 'text-gray-500 dark:text-gray-500' : 'text-gray-900 dark:text-white'
              )}>
                {agentNames[agent.agentName] || agent.agentName}
              </h4>
              {agent.timestamp && !isPending && (
                <span className="text-xs text-gray-400 dark:text-gray-500 ml-auto">
                  {formatTimestamp(agent.timestamp)}
                </span>
              )}
              {isPending && (
                <span className="text-xs text-gray-400 dark:text-gray-500 ml-auto">
                  Waiting...
                </span>
              )}
            </div>

            {/* Description of what agent is doing */}
            <p className={cn(
              'mt-1 text-sm',
              isRunning ? 'text-blue-600 dark:text-blue-400 font-medium' :
              isCompleted ? 'text-gray-600 dark:text-gray-400' :
              'text-gray-400 dark:text-gray-500'
            )}>
              {isRunning && '⏳ '}{agent.description}
            </p>

            {/* Output summary */}
            {agent.output && isCompleted && (
              <div className="mt-2 text-sm">
                {(agent.agentName === 'requirement_analyzer' || agent.agentName === 'RequirementAnalyzer') && (
                  <p className="text-green-700 dark:text-green-400">
                    ✓ Extracted {agent.output.intents?.length || 0} intents • {agent.output.business_type} • {agent.output.tone} tone
                  </p>
                )}
                {(agent.agentName === 'flow_designer' || agent.agentName === 'FlowDesigner') && (
                  <p className="text-green-700 dark:text-green-400">
                    ✓ Created {agent.output.nodes?.length || 0} nodes • {agent.output.nodes?.filter((n: any) => n.type === 'menu').length || 0} menus
                  </p>
                )}
                {(agent.agentName === 'validator' || agent.agentName === 'ValidationAgent') && (
                  <p className={agent.output.validation_status === 'passed' ? 'text-green-700 dark:text-green-400' : 'text-amber-700 dark:text-amber-400'}>
                    ✓ Status: {agent.output.validation_status} • {agent.output.issues_found?.length || 0} issues found
                  </p>
                )}
                {(agent.agentName === 'optimizer' || agent.agentName === 'OptimizationAgent') && (
                  <p className="text-green-700 dark:text-green-400">
                    ✓ Made {agent.output.changes_made?.length || 0} optimizations
                  </p>
                )}
                {(agent.agentName === 'exporter' || agent.agentName === 'ExporterAgent') && (
                  <p className="text-green-700 dark:text-green-400">
                    ✓ Configuration ready for export
                  </p>
                )}
              </div>
            )}

            {/* Error message */}
            {isError && agent.output?.error && (
              <p className="mt-2 text-sm text-red-600 dark:text-red-400">
                Error: {agent.output.error}
              </p>
            )}

            {/* Retry button for optimizer errors */}
            {isError && (agent.agentName === 'optimizer' || agent.agentName === 'OptimizationAgent') && retryAvailable && onRetry && (
              <button
                onClick={onRetry}
                className="mt-3 flex items-center gap-2 px-3 py-1.5 text-sm font-medium text-blue-700 dark:text-blue-300 bg-blue-100 dark:bg-blue-900/50 hover:bg-blue-200 dark:hover:bg-blue-900 rounded-lg transition-colors"
              >
                <RefreshCw className="w-4 h-4" />
                Retry Optimization
              </button>
            )}

            {/* View issues button for validator */}
            {(agent.agentName === 'validator' || agent.agentName === 'ValidationAgent') && hasIssues && onViewIssues && (
              <button
                onClick={onViewIssues}
                className="mt-3 flex items-center gap-2 px-3 py-1.5 text-sm font-medium text-amber-700 dark:text-amber-300 bg-amber-100 dark:bg-amber-900/50 hover:bg-amber-200 dark:hover:bg-amber-900 rounded-lg transition-colors"
              >
                <Eye className="w-4 h-4" />
                View Issues
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export function AgentSteps({
  steps,
  currentStep,
  isProcessing,
  onRetry,
  retryAvailable,
  onViewIssues,
  validationIssues
}: AgentStepsProps) {
  // Build display info only for agents that have started (running or completed)
  const agentDisplayList: AgentDisplayInfo[] = ALL_AGENTS.map((agentDef, index) => {
    // Find if there's a step for this agent (running or completed)
    const step = steps.find(s =>
      s.agent_name === agentDef.id || s.agent_name === agentDef.id.replace(/_([a-z])/g, (g) => g[1].toUpperCase())
    )

    // Check if this agent is currently running
    const isCurrentlyRunning = steps.some(s =>
      s.agent_name === agentDef.id && s.status === 'running'
    )

    // Determine status - only show if agent has started
    let status: AgentStatus = 'pending'
    if (step) {
      status = step.status as AgentStatus
    } else if (isCurrentlyRunning || (isProcessing && index === steps.length)) {
      status = 'running'
    }

    return {
      agentName: agentDef.id,
      status,
      output: step?.output,
      timestamp: step?.timestamp,
      description: agentDescriptions[agentDef.id],
      icon: agentIcons[agentDef.id],
      hasStarted: !!step || (isProcessing && index === steps.length) || isCurrentlyRunning
    }
  }).filter(agent => agent.hasStarted) // Only show agents that have started

  // Check if validator has issues
  const validatorStep = steps.find(s =>
    s.agent_name === 'validator' && s.status === 'completed'
  )
  const hasValidationIssues = validatorStep?.output?.issues_found?.length > 0 ||
    (validationIssues && validationIssues.length > 0)

  if (agentDisplayList.length === 0) {
    return (
      <div className="text-center py-8 text-gray-400 dark:text-gray-500">
        <p>Click &quot;Generate IVR Flow&quot; to start the pipeline</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {agentDisplayList.map((agent, index) => (
        <StepCard
          key={agent.agentName}
          agent={agent}
          isLast={index === agentDisplayList.length - 1}
          onRetry={onRetry}
          retryAvailable={retryAvailable && agent.agentName === 'optimizer'}
          onViewIssues={onViewIssues}
          hasIssues={agent.agentName === 'validator' && hasValidationIssues}
        />
      ))}
    </div>
  )
}
