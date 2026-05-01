'use client'

import React, { useMemo, useState, useEffect } from 'react'
import ReactFlow, {
  Node,
  Edge,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  Position,
  Handle,
} from 'reactflow'
import 'reactflow/dist/style.css'
import { Maximize2, X } from 'lucide-react'
import { cn } from '@/lib/utils'

interface IVRNodeData {
  id: string
  type: string
  message: string
  options?: { key: string; label: string; next_node: string }[]
  action?: string
  destination?: string
  next_node?: string
  retry_count?: number
}

interface IVRTreeProps {
  nodes: IVRNodeData[]
  start_node: string
}

// Custom node component
function IVRNodeComponent({ data }: { data: IVRNodeData }) {
  const nodeStyles: Record<string, string> = {
    menu: 'bg-blue-900/50 border-blue-500 text-blue-100',
    action: 'bg-green-900/50 border-green-500 text-green-100',
    transfer: 'bg-orange-900/50 border-orange-500 text-orange-100',
    exit: 'bg-red-900/50 border-red-500 text-red-100',
    retry: 'bg-yellow-900/50 border-yellow-500 text-yellow-100',
    fallback: 'bg-gray-800 border-gray-500 text-gray-100',
  }

  const typeIcons: Record<string, string> = {
    menu: '☰',
    action: '▶',
    transfer: '📞',
    exit: '🚪',
    retry: '↻',
    fallback: '⚠',
  }

  return (
    <div
      className={cn(
        'px-4 py-3 rounded-lg border-2 shadow-sm min-w-[200px] max-w-[300px]',
        nodeStyles[data.type] || nodeStyles.menu
      )}
    >
      <Handle type="target" position={Position.Top} className="w-2 h-2" />
      
      <div className="flex items-start gap-2">
        <span className="text-lg">{typeIcons[data.type] || '●'}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs font-mono font-semibold uppercase text-gray-400">
              {data.id}
            </span>
            <span className="text-xs px-1.5 py-0.5 rounded bg-white/10 text-gray-300">
              {data.type}
            </span>
          </div>
          
          <p className="text-sm font-medium line-clamp-3">
            {data.message.length > 100 
              ? data.message.substring(0, 100) + '...' 
              : data.message}
          </p>
          
          {data.options && data.options.length > 0 && (
            <div className="mt-2 space-y-1">
              <p className="text-xs font-semibold text-gray-400">Options:</p>
              {data.options.slice(0, 4).map((opt, idx) => (
                <div key={idx} className="flex items-center gap-2 text-xs">
                  <span className="w-5 h-5 rounded bg-white/20 flex items-center justify-center font-mono text-gray-200">
                    {opt.key}
                  </span>
                  <span className="truncate text-gray-300">{opt.label}</span>
                </div>
              ))}
              {data.options.length > 4 && (
                <p className="text-xs text-gray-500 italic">
                  +{data.options.length - 4} more...
                </p>
              )}
            </div>
          )}
          
          {data.action && (
            <p className="mt-2 text-xs font-mono bg-white/10 px-2 py-1 rounded text-gray-300">
              Action: {data.action}
            </p>
          )}
          
          {data.destination && (
            <p className="mt-2 text-xs font-mono bg-white/10 px-2 py-1 rounded text-gray-300">
              Transfer: {data.destination}
            </p>
          )}
          
          {data.retry_count !== undefined && data.retry_count > 0 && (
            <p className="mt-1 text-xs text-gray-400">
              Retries: {data.retry_count}
            </p>
          )}
        </div>
      </div>
      
      <Handle type="source" position={Position.Bottom} className="w-2 h-2" />
    </div>
  )
}

const nodeTypes = {
  ivrNode: IVRNodeComponent,
}

export function IVRTreeVisualization({ nodes, start_node }: IVRTreeProps) {
  const [reactNodes, setReactNodes, onNodesChange] = useNodesState([])
  const [reactEdges, setReactEdges, onEdgesChange] = useEdgesState([])
  const [isFullscreen, setIsFullscreen] = useState(false)

  // Handle ESC key to close fullscreen
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isFullscreen) {
        setIsFullscreen(false)
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isFullscreen])

  // Convert IVR nodes to ReactFlow format
  useMemo(() => {
    const nodeMap = new Map(nodes.map((n) => [n.id, n]))
    const visited = new Set<string>()
    const positions: Record<string, { x: number; y: number }> = {}

    // Calculate positions using simple tree layout
    const calculatePositions = (
      nodeId: string,
      depth: number = 0,
      index: number = 0,
      siblingCount: number = 1
    ) => {
      if (visited.has(nodeId) || !nodeMap.has(nodeId)) return
      visited.add(nodeId)

      const node = nodeMap.get(nodeId)!
      
      // Horizontal spacing based on depth and position
      const xOffset = (index - (siblingCount - 1) / 2) * 250
      const x = depth === 0 ? 400 : 400 + xOffset
      const y = depth * 180

      positions[nodeId] = { x: Math.max(100, x), y }

      // Process children
      if (node.options) {
        const childCount = node.options.length
        node.options.forEach((opt, idx) => {
          if (opt.next_node) {
            calculatePositions(opt.next_node, depth + 1, idx, childCount)
          }
        })
      }

      if (node.next_node) {
        calculatePositions(node.next_node, depth + 1, 0, 1)
      }
    }

    calculatePositions(start_node)

    // Create ReactFlow nodes
    const flowNodes: Node[] = nodes.map((node) => ({
      id: node.id,
      type: 'ivrNode',
      position: positions[node.id] || { x: 100, y: 100 },
      data: node,
    }))

    // Create ReactFlow edges
    const flowEdges: Edge[] = []
    
    nodes.forEach((node) => {
      // Handle menu options
      if (node.options) {
        node.options.forEach((opt) => {
          if (opt.next_node && positions[opt.next_node]) {
            flowEdges.push({
              id: `${node.id}-${opt.next_node}-${opt.key}`,
              source: node.id,
              target: opt.next_node,
              label: `${opt.key}: ${opt.label.substring(0, 15)}${opt.label.length > 15 ? '...' : ''}`,
              labelStyle: { fontSize: 10, fill: '#9ca3af' },
              style: { stroke: '#4b5563', strokeWidth: 2 },
              animated: true,
            })
          }
        })
      }

      // Handle next_node
      if (node.next_node && positions[node.next_node]) {
        const existingEdge = flowEdges.find(
          (e) => e.source === node.id && e.target === node.next_node
        )
        if (!existingEdge) {
          flowEdges.push({
            id: `${node.id}-${node.next_node}`,
            source: node.id,
            target: node.next_node,
            style: { stroke: '#4b5563', strokeWidth: 2 },
            animated: false,
          })
        }
      }
    })

    setReactNodes(flowNodes)
    setReactEdges(flowEdges)
  }, [nodes, start_node, setReactNodes, setReactEdges])

  const flowContent = (
    <ReactFlow
      nodes={reactNodes}
      edges={reactEdges}
      onNodesChange={onNodesChange}
      onEdgesChange={onEdgesChange}
      nodeTypes={nodeTypes}
      fitView
      attributionPosition="bottom-left"
      minZoom={0.3}
      maxZoom={1.5}
    >
      <Background color="#374151" gap={16} />
      <Controls />
      <MiniMap
        nodeStrokeWidth={3}
        zoomable
        pannable
        className="bg-gray-800/80"
      />
    </ReactFlow>
  )

  return (
    <>
      {/* Normal View */}
      <div className="border border-gray-700 rounded-lg overflow-hidden bg-gray-900">
        {/* Header with Fullscreen Button */}
        <div className="flex items-center justify-between px-4 py-2 bg-gray-800 border-b border-gray-700">
          <span className="text-sm font-medium text-gray-300">
            IVR Flow Diagram ({nodes.length} nodes)
          </span>
          <button
            onClick={() => setIsFullscreen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-gray-400 hover:text-gray-100 hover:bg-gray-700 rounded transition-colors"
            title="Open full view"
          >
            <Maximize2 className="w-4 h-4" />
            <span>Full View</span>
          </button>
        </div>
        {/* Flow Container */}
        <div className="h-[560px] w-full">
          {flowContent}
        </div>
      </div>

      {/* Fullscreen Modal */}
      {isFullscreen && (
        <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4">
          <div className="w-full h-full max-w-[95vw] max-h-[95vh] bg-gray-900 rounded-xl overflow-hidden shadow-2xl flex flex-col border border-gray-700">
            {/* Modal Header */}
            <div className="flex items-center justify-between px-6 py-4 bg-gray-800 border-b border-gray-700">
              <div>
                <h2 className="text-lg font-semibold text-gray-100">IVR Flow Diagram</h2>
                <p className="text-sm text-gray-400">{nodes.length} nodes • Press ESC or click close to exit</p>
              </div>
              <button
                onClick={() => setIsFullscreen(false)}
                className="flex items-center gap-1.5 px-4 py-2 text-sm text-gray-400 hover:text-gray-100 hover:bg-gray-700 rounded-lg transition-colors"
              >
                <X className="w-4 h-4" />
                <span>Close</span>
              </button>
            </div>
            {/* Modal Content */}
            <div className="flex-1 w-full">
              {flowContent}
            </div>
          </div>
        </div>
      )}
    </>
  )
}
