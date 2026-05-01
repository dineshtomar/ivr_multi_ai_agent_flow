'use client'

import React, { useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, File, X } from 'lucide-react'
import { cn } from '@/lib/utils'

interface FileUploadProps {
  onFileSelect: (file: File | null) => void
  selectedFile: File | null
  accept?: string
}

export function FileUpload({ onFileSelect, selectedFile, accept }: FileUploadProps) {
  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        onFileSelect(acceptedFiles[0])
      }
    },
    [onFileSelect]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: accept
      ? {
          'application/pdf': ['.pdf'],
          'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
          'text/plain': ['.txt'],
        }
      : undefined,
    maxFiles: 1,
  })

  const handleRemove = () => {
    onFileSelect(null)
  }

  if (selectedFile) {
    return (
      <div className="flex items-center gap-3 p-4 bg-blue-50 dark:bg-blue-900/30 border border-blue-200 dark:border-blue-800 rounded-lg">
        <File className="w-8 h-8 text-blue-500 dark:text-blue-400" />
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
            {selectedFile.name}
          </p>
          <p className="text-xs text-gray-500 dark:text-gray-400">
            {(selectedFile.size / 1024).toFixed(1)} KB
          </p>
        </div>
        <button
          onClick={handleRemove}
          className="p-1 hover:bg-blue-100 dark:hover:bg-blue-800 rounded-full transition-colors"
        >
          <X className="w-5 h-5 text-gray-500 dark:text-gray-400" />
        </button>
      </div>
    )
  }

  return (
    <div
      {...getRootProps()}
      className={cn(
        'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
        isDragActive
          ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/30'
          : 'border-gray-300 dark:border-gray-600 hover:border-gray-400 dark:hover:border-gray-500'
      )}
    >
      <input {...getInputProps()} />
      <Upload className="w-10 h-10 mx-auto mb-3 text-gray-400 dark:text-gray-500" />
      <p className="text-sm text-gray-600 dark:text-gray-300 mb-1">
        {isDragActive ? 'Drop the file here' : 'Drag & drop a file here'}
      </p>
      <p className="text-xs text-gray-400 dark:text-gray-500">or click to select</p>
      <p className="text-xs text-gray-400 dark:text-gray-500 mt-2">
        Supports: PDF, DOCX, TXT
      </p>
    </div>
  )
}
