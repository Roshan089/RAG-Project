export interface ChatMessage {
  id: string
  content: string
  role: 'user' | 'assistant'
  timestamp: string
  sources?: Source[]
}

export interface Source {
  document_id: string
  chunk_id: string
  content: string
  score: number
}

export interface Document {
  id: string
  filename: string
  file_type: string
  size: number
  processed: boolean
  chunks: number
  status: string
  created_at: string
  updated_at: string
}

export interface ChatRequest {
  message: string
  conversation_id?: string
  include_sources?: boolean
}

export interface ChatResponse {
  response: string
  sources: Source[]
  timestamp: string
  conversation_id?: string
}

export interface UploadResponse {
  message: string
  uploaded_files: Array<{
    filename: string
    size: number
    path: string
  }>
  processed_files: Array<{
    document_id: string
    filename: string
    status: string
  }>
}
