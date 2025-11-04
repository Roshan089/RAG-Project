import { ChatRequest, ChatResponse, Document, UploadResponse } from '../types'

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message)
    this.name = 'ApiError'
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const errorText = await response.text()
    throw new ApiError(errorText || 'Request failed', response.status)
  }
  
  return response.json()
}

export async function sendMessage(request: ChatRequest): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })

  return handleResponse<ChatResponse>(response)
}

export async function uploadDocuments(files: FormData): Promise<UploadResponse> {
  const response = await fetch(`${API_BASE_URL}/api/upload`, {
    method: 'POST',
    body: files,
  })

  return handleResponse<UploadResponse>(response)
}

export async function getDocuments(): Promise<Document[]> {
  const response = await fetch(`${API_BASE_URL}/api/documents`)
  return handleResponse<Document[]>(response)
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: 'DELETE',
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new ApiError(errorText || 'Failed to delete document', response.status)
  }
}

export async function searchDocuments(query: string, limit: number = 5) {
  const response = await fetch(`${API_BASE_URL}/api/search`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ query, limit }),
  })

  return handleResponse(response)
}

export async function getSystemStatus() {
  const response = await fetch(`${API_BASE_URL}/api/status`)
  return handleResponse(response)
}

export async function reindexDocuments() {
  const response = await fetch(`${API_BASE_URL}/api/reindex`, {
    method: 'POST',
  })

  return handleResponse(response)
}

export async function checkHealth(): Promise<{ status: string; message: string }> {
  const response = await fetch(`${API_BASE_URL}/api/health`)
  return handleResponse(response)
}
