import { useState } from 'react'
import { Upload, FileText, Settings, Plus } from 'lucide-react'
import { Document } from '../types'

interface SidebarProps {
  documents: Document[]
  onUploadClick: () => void
}

export default function Sidebar({ documents, onUploadClick }: SidebarProps) {
  const [isCollapsed, setIsCollapsed] = useState(false)

  return (
    <div className={`bg-white border-r border-gray-200 transition-all duration-300 ${
      isCollapsed ? 'w-16' : 'w-64'
    }`}>
      <div className="p-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          {!isCollapsed && (
            <h2 className="text-lg font-semibold text-gray-900">Documents</h2>
          )}
          <button
            onClick={() => setIsCollapsed(!isCollapsed)}
            className="p-1 rounded hover:bg-gray-100"
          >
            <Settings className="w-4 h-4 text-gray-500" />
          </button>
        </div>

        {/* Upload Button */}
        <button
          onClick={onUploadClick}
          className={`w-full flex items-center space-x-3 px-4 py-3 bg-blue-500 text-white rounded-lg hover:bg-blue-600 transition-colors ${
            isCollapsed ? 'justify-center' : ''
          }`}
        >
          <Plus className="w-5 h-5" />
          {!isCollapsed && <span>Upload Documents</span>}
        </button>

        {/* Documents List */}
        {!isCollapsed && (
          <div className="mt-6">
            <h3 className="text-sm font-medium text-gray-500 mb-3">
              Your Documents ({documents.length})
            </h3>
            
            {documents.length === 0 ? (
              <div className="text-center py-8">
                <FileText className="mx-auto h-8 w-8 text-gray-400 mb-2" />
                <p className="text-sm text-gray-500">No documents yet</p>
                <p className="text-xs text-gray-400 mt-1">
                  Upload your first document to get started
                </p>
              </div>
            ) : (
              <div className="space-y-2">
                {documents.map((doc) => (
                  <div
                    key={doc.id}
                    className="flex items-center space-x-3 p-3 rounded-lg hover:bg-gray-50 cursor-pointer"
                  >
                    <FileText className="w-4 h-4 text-gray-400 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {doc.filename}
                      </p>
                      <p className="text-xs text-gray-500">
                        {doc.chunks} chunks • {doc.status}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Collapsed Icons */}
        {isCollapsed && (
          <div className="mt-6 space-y-2">
            <button
              onClick={onUploadClick}
              className="w-full p-3 rounded-lg hover:bg-gray-100 flex items-center justify-center"
              title="Upload Documents"
            >
              <Upload className="w-5 h-5 text-gray-500" />
            </button>
            
            {documents.length > 0 && (
              <div className="w-full p-3 rounded-lg bg-gray-100 flex items-center justify-center">
                <span className="text-xs font-medium text-gray-600">
                  {documents.length}
                </span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
