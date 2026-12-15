const API_BASE_URL = import.meta.env.VITE_API_URL?.replace(/\/$/, '') ?? 'http://localhost:8000'

export class ApiError extends Error {
  readonly retryable: boolean

  constructor(
    message: string,
    retryable: boolean,
  ) {
    super(message)
    this.name = 'ApiError'
    this.retryable = retryable
  }
}

export interface UploadResponse {
  message: string
  document_id: string
  document_name: string
  total_chunks_created: number
  total_chunks_in_database: number
}

export interface Citation {
  document_name?: string
  page_number?: number
  section?: string
  text?: string
  excerpt?: string
  [key: string]: unknown
}

export interface Verification {
  status: string
  reason?: string
}

export interface AskResponse {
  question: string
  answer: string
  citations: Citation[]
  verification: Verification
  conversation_id?: string
}

export interface ConversationMessage {
  id: string
  conversation_id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  citations: Citation[]
  verification: Verification
}

export interface Conversation {
  id: string
  title: string
  selected_document?: string
  metadata: Record<string, unknown>
  created_at: string
  updated_at: string
  messages: ConversationMessage[]
}

export interface ConversationSummary {
  id: string
  title: string
  selected_document?: string
  created_at: string
  updated_at: string
}

export interface DocumentRecord {
  document_id: string
  document_name: string
  display_name: string
  chunks: number
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === 'object'
}

function isAskResponse(payload: unknown): payload is AskResponse {
  if (!isRecord(payload) || !isRecord(payload.verification)) return false

  return typeof payload.question === 'string'
    && typeof payload.answer === 'string'
    && Array.isArray(payload.citations)
    && typeof payload.verification.status === 'string'
}

function getSafeErrorDetail(payload: unknown): string | undefined {
  if (!isRecord(payload)) return undefined

  const detail = payload.detail
  if (typeof detail !== 'string') return undefined

  const message = detail.trim()
  if (
    !message
    || message.length > 500
    || /traceback|authorization|bearer\s|api[_\s-]?key|(?:gsk_|AIza|sk-[A-Za-z0-9])|(?:[A-Za-z]:\\|\/(?:home|Users|var|etc|app|tmp|opt|srv|mnt|workspace)\/)/i.test(message)
  ) {
    return undefined
  }

  return message
}

export function getDocumentUrl(documentName: string): string {
  return `${API_BASE_URL}/documents/${encodeURIComponent(documentName)}/pdf`
}

export function getDisplayName(documentName: string): string {
  return documentName.replace(/_[0-9a-f]{8}$/i, '')
}

export async function uploadDocument(
  file: File,
  onProgress?: (progress: number) => void,
): Promise<UploadResponse> {
  const formData = new FormData()
  formData.append('file', file)

  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest()
    request.open('POST', `${API_BASE_URL}/documents/upload`)

    request.upload.addEventListener('progress', (event) => {
      if (event.lengthComputable) {
        onProgress?.(Math.round((event.loaded / event.total) * 100))
      }
    })

    request.addEventListener('load', () => {
      let payload: (UploadResponse & { detail?: string }) | null = null

      try {
        payload = JSON.parse(request.responseText) as UploadResponse & { detail?: string }
      } catch {
        reject(new ApiError(
          'We couldn’t add your paper right now. Please try again.',
          true,
        ))
        return
      }

      if (request.status >= 200 && request.status < 300 && payload) {
        resolve(payload)
        return
      }

      reject(new ApiError(
        request.status >= 500
          ? 'We couldn’t add your paper right now. Please try again.'
          : 'We couldn’t add this paper. Check the file and try again.',
        request.status >= 500,
      ))
    })

    request.addEventListener('error', () => {
      reject(new ApiError(
        'We couldn’t reach the research service. Please check your connection and try again.',
        true,
      ))
    })

    request.addEventListener('abort', () => {
      reject(new ApiError('The upload was cancelled. Please try again.', true))
    })

    request.send(formData)
  })
}

export async function askQuestion(
  question: string,
  documentName?: string,
  conversationId?: string,
): Promise<AskResponse> {
  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}/chat/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        document_name: documentName,
        conversation_id: conversationId,
      }),
    })
  } catch {
    throw new ApiError(
      'We couldn’t reach the research service. Check your connection and try again.',
      true,
    )
  }

  let payload: unknown = null
  try {
    payload = await response.json()
  } catch {
    // The response body may be empty or not valid JSON.
  }

  if (!response.ok) {
    const fallbackMessage = response.status >= 500
      ? 'PaperMind couldn’t process your message right now. Please try again in a moment.'
      : `The request was rejected (HTTP ${response.status}). Please check your message and try again.`

    throw new ApiError(
      getSafeErrorDetail(payload) ?? fallbackMessage,
      response.status >= 500,
    )
  }

  if (!isAskResponse(payload)) {
    throw new ApiError(
      'PaperMind returned an invalid response. Please try again.',
      true,
    )
  }

  return payload
}

export async function listDocuments(): Promise<DocumentRecord[]> {
  const response = await fetch(`${API_BASE_URL}/documents`)
  if (!response.ok) throw new ApiError('Couldn’t load your saved papers.', response.status >= 500)
  const payload = await response.json() as { documents?: DocumentRecord[] }
  return payload.documents ?? []
}

export async function deleteDocument(documentName: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/documents/${encodeURIComponent(documentName)}`,
    { method: 'DELETE' },
  )
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new ApiError(
      getSafeErrorDetail(payload) ?? 'The paper could not be deleted.',
      response.status >= 500,
    )
  }
}

export async function comparePapers(
  firstDocumentName: string,
  secondDocumentName: string,
  question: string,
): Promise<AskResponse> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}/papers/compare`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        first_document_name: firstDocumentName,
        second_document_name: secondDocumentName,
        question,
      }),
    })
  } catch {
    throw new ApiError('We couldn’t reach the research service. Please try again.', true)
  }

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(
      getSafeErrorDetail(payload) ?? 'The comparison couldn’t be completed.',
      response.status >= 500,
    )
  }
  if (!isAskResponse(payload)) {
    throw new ApiError('PaperMind returned an invalid comparison.', true)
  }
  return payload
}

export async function listConversations(): Promise<ConversationSummary[]> {
  const response = await fetch(`${API_BASE_URL}/conversations`)
  if (!response.ok) throw new ApiError('Couldn’t load saved conversations.', response.status >= 500)
  const payload = await response.json() as { conversations?: ConversationSummary[] }
  return payload.conversations ?? []
}

export async function getConversation(conversationId: string): Promise<Conversation> {
  const response = await fetch(`${API_BASE_URL}/conversations/${encodeURIComponent(conversationId)}`)
  if (!response.ok) throw new ApiError('Couldn’t reopen this conversation.', response.status >= 500)
  return await response.json() as Conversation
}

export async function createConversation(
  title = 'New conversation',
  selectedDocument?: string,
): Promise<Conversation> {
  const response = await fetch(`${API_BASE_URL}/conversations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, selected_document: selectedDocument }),
  })
  if (!response.ok) throw new ApiError('Couldn’t start a conversation.', response.status >= 500)
  return await response.json() as Conversation
}

export async function deleteConversation(conversationId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/conversations/${encodeURIComponent(conversationId)}`, {
    method: 'DELETE',
  })
  if (!response.ok) throw new ApiError('Couldn’t delete this conversation.', response.status >= 500)
}
