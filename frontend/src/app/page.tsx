'use client'

import React, { useState, useEffect, useCallback, useRef } from 'react'
import {
  Bot,
  FileText,
  Play,
  Loader2,
  Download,
  Sparkles,
  Layout,
  Code,
  GitBranch,
  CheckCircle2,
  LogOut,
  AlertCircle,
  RefreshCw
} from 'lucide-react'
import { FileUpload } from '@/components/FileUpload'
import { AgentSteps } from '@/components/AgentSteps'
import { LogsPanel } from '@/components/LogsPanel'
import { IVRTreeVisualization } from '@/components/IVRTreeVisualization'
import { JSONViewer } from '@/components/JSONViewer'
import { LoginPage } from '@/components/LoginPage'
import { Footer } from '@/components/Footer'
import { ThemeToggle } from '@/components/ThemeToggle'
import { ValidationIssuesModal } from '@/components/ValidationIssuesModal'
import { ivrApi, type AgentStep, type ValidationIssue } from '@/services/api'
import { cn, downloadJSON } from '@/lib/utils'

type TabType = 'agents' | 'visualization' | 'json'

export default function Home() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [inputText, setInputText] = useState('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [steps, setSteps] = useState<AgentStep[]>([])
  const [currentStep, setCurrentStep] = useState(0)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<TabType>('agents')
  const [logsExpanded, setLogsExpanded] = useState(false)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [status, setStatus] = useState<string>('idle')
  const [retryAvailable, setRetryAvailable] = useState(false)
  const [validationIssues, setValidationIssues] = useState<ValidationIssue[]>([])
  const [isIssuesModalOpen, setIsIssuesModalOpen] = useState(false)

  const pollingRef = useRef<NodeJS.Timeout | null>(null)

  // Poll for session status updates
  const pollStatus = useCallback(async (sid: string) => {
    try {
      const statusData = await ivrApi.getStatus(sid)

      setStatus(statusData.status)

      // Update current step based on progress
      if (statusData.total_steps) {
        setCurrentStep(statusData.total_steps)
      }

      // Always fetch session data to get real-time steps (even while running)
      const sessionData = await ivrApi.getSession(sid)

      if (sessionData.steps) {
        setSteps(sessionData.steps)
      }

      // Check for retry availability
      if (statusData.retry_available !== undefined) {
        setRetryAvailable(statusData.retry_available)
      }

      // If completed, also get final result
      if (statusData.status === 'completed') {
        if (sessionData.final_output) {
          setResult(sessionData.final_output)
        }
        setIsProcessing(false)
        setRetryAvailable(false)
        if (pollingRef.current) {
          clearInterval(pollingRef.current)
          pollingRef.current = null
        }
      } else if (statusData.status === 'validation_failed') {
        // Input validation failed - not business/IVR related
        const validationStep = sessionData.steps?.find(
          (s: AgentStep) => s.agent_name === 'InputValidator' || s.output?.is_valid_input === false
        )
        const validationMessage = validationStep?.output?.error ||
          'The input does not appear to be business or IVR-related. Please provide details about customer service needs, business operations, or phone menu requirements.'
        setError(validationMessage)
        setIsProcessing(false)
        setRetryAvailable(false)
        if (pollingRef.current) {
          clearInterval(pollingRef.current)
          pollingRef.current = null
        }
      } else if (statusData.status === 'optimization_failed') {
        // Optimization failed - allow retry
        setError('Optimization failed. You can retry this step.')
        setIsProcessing(false)
        setRetryAvailable(true)
        if (pollingRef.current) {
          clearInterval(pollingRef.current)
          pollingRef.current = null
        }
      } else if (statusData.status === 'error') {
        setError('Pipeline failed. Check logs for details.')
        setIsProcessing(false)
        setRetryAvailable(false)
        if (pollingRef.current) {
          clearInterval(pollingRef.current)
          pollingRef.current = null
        }
      }
    } catch (err: any) {
      console.error('Polling error:', err)
    }
  }, [])

  // Check authentication on mount
  useEffect(() => {
    const auth = sessionStorage.getItem('isAuthenticated')
    if (auth === 'true') {
      setIsAuthenticated(true)
    }
    setIsLoading(false)
  }, [])

  const handleLogin = () => {
    setIsAuthenticated(true)
  }

  const handleLogout = () => {
    sessionStorage.removeItem('isAuthenticated')
    setIsAuthenticated(false)
  }

  // Handle retry optimization
  const handleRetryOptimization = async () => {
    if (!sessionId) return

    setIsProcessing(true)
    setError(null)
    setRetryAvailable(false)

    try {
      const response = await ivrApi.retryStep(sessionId, 'optimizer')

      if (response.status === 'completed') {
        setResult(response.config)
        setIsProcessing(false)
        // Refresh steps
        const sessionData = await ivrApi.getSession(sessionId)
        if (sessionData.steps) {
          setSteps(sessionData.steps)
        }
      } else {
        // Start polling again
        if (pollingRef.current) {
          clearInterval(pollingRef.current)
        }
        pollingRef.current = setInterval(() => pollStatus(sessionId), 2000)
      }
    } catch (err: any) {
      setError(err.message || 'Retry failed')
      setIsProcessing(false)
      setRetryAvailable(true)
    }
  }

  // Handle view validation issues
  const handleViewValidationIssues = async () => {
    if (!sessionId) return

    try {
      const response = await ivrApi.getValidationIssues(sessionId)
      setValidationIssues(response.issues)
      setIsIssuesModalOpen(true)
    } catch (err: any) {
      console.error('Failed to load validation issues:', err)
      // Try to get issues from step output if API fails
      const validatorStep = steps.find(s =>
        s.agent_name === 'validator' && s.status === 'completed'
      )
      if (validatorStep?.output?.issues_found) {
        setValidationIssues(validatorStep.output.issues_found)
        setIsIssuesModalOpen(true)
      }
    }
  }

  // Clean up polling on unmount
  useEffect(() => {
    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current)
      }
    }
  }, [])

  const handleGenerate = async () => {
    if (!inputText && !selectedFile) {
      setError('Please provide text input or upload a file')
      return
    }

    setIsProcessing(true)
    setError(null)
    setSteps([])
    setCurrentStep(0)
    setResult(null)
    setSessionId(null)
    setStatus('running')

    // Clear any existing polling
    if (pollingRef.current) {
      clearInterval(pollingRef.current)
      pollingRef.current = null
    }

    try {
      let response

      if (selectedFile) {
        response = await ivrApi.generateFromFile(selectedFile, inputText || undefined)
      } else {
        response = await ivrApi.generateFromText(inputText)
      }

      if (response.session_id) {
        setSessionId(response.session_id)
        // Start polling every 2 seconds
        pollingRef.current = setInterval(() => pollStatus(response.session_id), 2000)
      }

      // Switch to agents tab to show results
      setActiveTab('agents')
    } catch (err: any) {
      setError(err.message || 'Failed to generate IVR')
      setIsProcessing(false)
    }
  }

  const handleDemo = async () => {
    setIsProcessing(true)
    setError(null)
    setSteps([])
    setCurrentStep(0)
    setResult(null)
    setSessionId(null)
    setStatus('running')

    // Clear any existing polling
    if (pollingRef.current) {
      clearInterval(pollingRef.current)
      pollingRef.current = null
    }

    try {
      const response = await ivrApi.quickDemo()

      // Demo returns immediately with full results (not async)
      if (response.steps) {
        setSteps(response.steps)
        setCurrentStep(response.steps.length)
      }

      if (response.config) {
        setResult(response.config)
        setStatus('completed')
      }

      setIsProcessing(false)
      setActiveTab('agents')
    } catch (err: any) {
      setError(err.message || 'Demo failed')
      setIsProcessing(false)
    }
  }

  const handleDownload = () => {
    if (result) {
      downloadJSON(result, `ivr-config-${result.flow?.name?.replace(/\s+/g, '_') || 'export'}.json`)
    }
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <LoginPage onLogin={handleLogin} />
  }

  return (
    <div className="min-h-screen flex flex-col bg-gradient-to-br from-gray-50 to-blue-50 dark:from-gray-900 dark:to-gray-800">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b dark:border-gray-700 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-600 rounded-lg">
                <Bot className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                  Multi-Agent AI IVR Builder
                </h1>
                <p className="text-sm text-gray-500 dark:text-gray-400">
                  Generate intelligent IVR flows using AI agents
                </p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={handleLogout}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
              >
                <LogOut className="w-4 h-4" />
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="flex-1">

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Left Column: Input */}
            <div className="space-y-6">
              {/* Input Section */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border dark:border-gray-700 p-6">
                <h2 className="text-lg font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                  <FileText className="w-5 h-5 text-blue-600" />
                  Input Requirements
                </h2>

                {/* Text Input */}
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Describe your IVR requirements
                  </label>
                  <textarea
                    value={inputText}
                    onChange={(e) => setInputText(e.target.value)}
                    placeholder="E.g., We need an IVR for a healthcare clinic. Patients should be able to book appointments, check doctor availability, request prescription refills, and speak to a nurse..."
                    className="w-full h-40 p-3 border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 resize-none"
                  />
                </div>

                {/* File Upload */}
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                    Or upload a document (optional)
                  </label>
                  <FileUpload
                    onFileSelect={setSelectedFile}
                    selectedFile={selectedFile}
                  />
                </div>

                {/* Error Message */}
                {error && (
                  <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-400 text-sm">
                    {error}
                  </div>
                )}

                {/* Generate Button */}
                <button
                  onClick={handleGenerate}
                  disabled={isProcessing || (!inputText && !selectedFile)}
                  className={cn(
                    'w-full flex items-center justify-center gap-2 px-6 py-3 text-white font-medium rounded-lg transition-all',
                    isProcessing || (!inputText && !selectedFile)
                      ? 'bg-gray-400 cursor-not-allowed'
                      : 'bg-blue-600 hover:bg-blue-700 hover:shadow-lg'
                  )}
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Play className="w-5 h-5" />
                      Generate IVR Flow
                    </>
                  )}
                </button>

                {/* Processing Status */}
                {isProcessing && (
                  <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/30 rounded-lg">
                    <div className="flex items-center gap-2 text-sm text-blue-700 dark:text-blue-300">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>
                        {steps.length > 0 && steps[steps.length - 1].status === 'running'
                          ? `Running: ${steps[steps.length - 1].agent_name.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}`
                          : `Step ${Math.min(currentStep + 1, 5)} of 5: Initializing...`
                        }
                      </span>
                    </div>
                    <div className="mt-2 h-1.5 bg-blue-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-blue-600 transition-all duration-300"
                        style={{ width: `${Math.min(((currentStep) / 5) * 100, 95)}%` }}
                      />
                    </div>
                    {sessionId && (
                      <p className="mt-2 text-xs text-blue-600 dark:text-blue-400">
                        Session: {sessionId}
                      </p>
                    )}
                  </div>
                )}
              </div>

              {/* Business Rules */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border dark:border-gray-700 p-6">
                <h3 className="text-sm font-semibold text-gray-900 dark:text-white mb-3">
                  Enforced Business Rules
                </h3>
                <ul className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    Maximum 5 options per menu
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    Maximum 3 depth levels
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    Always include retry and exit options
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    Fallback handling after 2 invalid attempts
                  </li>
                  <li className="flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-green-500" />
                    No unreachable nodes
                  </li>
                </ul>
              </div>

              {/* Logs Panel */}
              <LogsPanel
                steps={steps}
                isExpanded={logsExpanded}
                onToggle={() => setLogsExpanded(!logsExpanded)}
              />

              {/* Retry Section */}
              {retryAvailable && (
                <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-xl p-6">
                  <div className="flex items-start gap-3">
                    <div className="p-2 bg-amber-100 dark:bg-amber-800 rounded-lg">
                      <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400" />
                    </div>
                    <div className="flex-1">
                      <h3 className="font-semibold text-amber-900 dark:text-amber-400 mb-1">
                        Optimization Failed
                      </h3>
                      <p className="text-sm text-amber-700 dark:text-amber-300 mb-3">
                        The optimization step encountered an error. You can retry this step to continue the pipeline.
                      </p>
                      <button
                        onClick={handleRetryOptimization}
                        disabled={isProcessing}
                        className="flex items-center gap-2 px-4 py-2 bg-amber-600 hover:bg-amber-700 disabled:bg-gray-400 text-white rounded-lg transition-colors"
                      >
                        {isProcessing ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Retrying...
                          </>
                        ) : (
                          <>
                            <RefreshCw className="w-4 h-4" />
                            Retry Optimization
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Right Column: Results */}
            <div className="space-y-6">
              {/* Results Section */}
              <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border dark:border-gray-700">
                {/* Tabs */}
                <div className="flex border-b dark:border-gray-700">
                  <button
                    onClick={() => setActiveTab('agents')}
                    className={cn(
                      'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                      activeTab === 'agents'
                        ? 'border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400'
                        : 'border-transparent text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200'
                    )}
                  >
                    <Layout className="w-4 h-4" />
                    Agent Steps
                  </button>
                  <button
                    onClick={() => setActiveTab('visualization')}
                    disabled={!result}
                    className={cn(
                      'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                      activeTab === 'visualization'
                        ? 'border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400'
                        : 'border-transparent text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200',
                      !result && 'opacity-50 cursor-not-allowed'
                    )}
                  >
                    <GitBranch className="w-4 h-4" />
                    IVR Tree
                  </button>
                  <button
                    onClick={() => setActiveTab('json')}
                    disabled={!result}
                    className={cn(
                      'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                      activeTab === 'json'
                        ? 'border-blue-600 text-blue-600 dark:border-blue-400 dark:text-blue-400'
                        : 'border-transparent text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-200',
                      !result && 'opacity-50 cursor-not-allowed'
                    )}
                  >
                    <Code className="w-4 h-4" />
                    JSON Config
                  </button>
                </div>

                {/* Tab Content */}
                <div className="p-6">
                  {activeTab === 'agents' && (
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                        Multi-Agent Pipeline
                      </h3>
                      <AgentSteps
                        steps={steps}
                        currentStep={currentStep}
                        isProcessing={isProcessing}
                        onRetry={handleRetryOptimization}
                        retryAvailable={retryAvailable}
                        onViewIssues={handleViewValidationIssues}
                        validationIssues={validationIssues}
                        sessionId={sessionId || undefined}
                      />

                      {result && (
                        <div className="mt-6 flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/30 rounded-lg">
                          <div>
                            <p className="font-medium text-green-900 dark:text-green-400">
                              IVR Configuration Generated Successfully!
                            </p>
                            <p className="text-sm text-green-700 dark:text-green-300">
                              {result.flow?.nodes?.length} nodes •{' '}
                              {result.flow?.nodes?.filter((n: any) => n.type === 'menu').length} menus
                            </p>
                          </div>
                          <button
                            onClick={handleDownload}
                            className="flex items-center gap-2 px-4 py-2 text-green-700 dark:text-green-400 bg-green-100 dark:bg-green-900/50 hover:bg-green-200 dark:hover:bg-green-900 rounded-lg transition-colors"
                          >
                            <Download className="w-4 h-4" />
                            Download
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {activeTab === 'visualization' && result && (
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                        IVR Flow Visualization
                      </h3>
                      <IVRTreeVisualization
                        nodes={result.flow?.nodes || []}
                        start_node={result.flow?.start_node || 'welcome'}
                      />
                    </div>
                  )}

                  {activeTab === 'json' && result && (
                    <div>
                      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
                        Generated Configuration
                      </h3>
                      <JSONViewer
                        data={result}
                        filename={`ivr-config-${result.flow?.name?.replace(/\s+/g, '_') || 'export'}.json`}
                      />
                    </div>
                  )}

                  {!result && activeTab !== 'agents' && (
                    <div className="text-center py-12 text-gray-400 dark:text-gray-500">
                      <p>Generate an IVR flow to view results</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Summary Card */}
              {result && (
                <div className="bg-gradient-to-r from-blue-600 to-indigo-600 rounded-xl shadow-lg p-6 text-white">
                  <h3 className="text-lg font-semibold mb-4">Generation Summary</h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-white/10 rounded-lg p-3">
                      <p className="text-sm text-blue-100">Business Type</p>
                      <p className="text-lg font-semibold capitalize">
                        {result.flow?.metadata?.business_type || 'General'}
                      </p>
                    </div>
                    <div className="bg-white/10 rounded-lg p-3">
                      <p className="text-sm text-blue-100">Total Nodes</p>
                      <p className="text-lg font-semibold">
                        {result.flow?.nodes?.length || 0}
                      </p>
                    </div>
                    <div className="bg-white/10 rounded-lg p-3">
                      <p className="text-sm text-blue-100">Menu Nodes</p>
                      <p className="text-lg font-semibold">
                        {result.flow?.nodes?.filter((n: any) => n.type === 'menu').length || 0}
                      </p>
                    </div>
                    <div className="bg-white/10 rounded-lg p-3">
                      <p className="text-sm text-blue-100">Language</p>
                      <p className="text-lg font-semibold uppercase">
                        {result.config?.styling?.language?.split('-')[0] || 'EN'}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </main>

      <Footer />

      {/* Validation Issues Modal */}
      <ValidationIssuesModal
        isOpen={isIssuesModalOpen}
        onClose={() => setIsIssuesModalOpen(false)}
        issues={validationIssues}
        issuesCount={validationIssues.length}
      />
    </div>
  )
}
