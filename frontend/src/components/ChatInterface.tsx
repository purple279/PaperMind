import { LoaderCircle, RefreshCw, Send, Sparkles } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import {
  ApiError,
  askQuestion,
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  type AskResponse,
  type ConversationSummary,
} from '../services/api'
import { CitationCard } from './CitationCard'
import { MarkdownAnswer } from './MarkdownAnswer'

interface ChatInterfaceProps {
  documentName?: string
  onDocumentNameChange?: (documentName?: string) => void
}

const suggestedQuestions = [
  'What is the main contribution of this research?',
  'What methods were used?',
  'What are the key findings and limitations?',
]

export function ChatInterface({ documentName, onDocumentNameChange }: ChatInterfaceProps) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<AskResponse[]>([])
  const [conversationId, setConversationId] = useState<string | undefined>(
    () => localStorage.getItem('activeConversationId') || undefined,
  )
  const [conversations, setConversations] = useState<ConversationSummary[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [canRetry, setCanRetry] = useState(false)
  const [lastQuestion, setLastQuestion] = useState('')
  const [isRestoring, setIsRestoring] = useState(false)

  useEffect(() => {
    let cancelled = false
    void listConversations().then((items) => {
      if (cancelled) return
      setConversations(items)
    }).catch(() => {})
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    if (!conversationId) {
      localStorage.removeItem('activeConversationId')
      setMessages([])
      return
    }
    localStorage.setItem('activeConversationId', conversationId)
    let cancelled = false
    setIsRestoring(true)
    void getConversation(conversationId).then((conversation) => {
      if (cancelled) return
      const pairs: AskResponse[] = []
      let pendingUser: typeof conversation.messages[number] | undefined
      for (const message of conversation.messages) {
        if (message.role === 'user') {
          pendingUser = message
        } else if (message.role === 'assistant' && pendingUser) {
          pairs.push({
            question: pendingUser.content,
            answer: message.content,
            citations: message.citations,
            verification: message.verification,
            conversation_id: conversation.id,
          })
          pendingUser = undefined
        }
      }
      setMessages(pairs)
      onDocumentNameChange?.(conversation.selected_document || undefined)
    }).catch(() => {
      if (!cancelled) setMessages([])
    }).finally(() => {
      if (!cancelled) setIsRestoring(false)
    })
    return () => { cancelled = true }
  }, [conversationId])

  const sendQuestion = async (requestedQuestion: string) => {
    const trimmedQuestion = requestedQuestion.trim()
    if (!trimmedQuestion || isLoading) return

    setIsLoading(true)
    setError('')
    setCanRetry(false)
    setLastQuestion(trimmedQuestion)

    try {
      const response = await askQuestion(trimmedQuestion, documentName, conversationId)
      if (response.conversation_id) {
        setConversationId(response.conversation_id)
        void listConversations().then(setConversations).catch(() => {})
      }
      setMessages((current) => [...current, response])
      setQuestion('')
    } catch (requestError) {
      if (requestError instanceof ApiError) {
        setError(requestError.message)
        setCanRetry(requestError.retryable)
      } else {
        setError('We couldn’t answer that question. Please try again.')
        setCanRetry(false)
      }
    } finally {
      setIsLoading(false)
    }
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void sendQuestion(question)
  }

  const startNewConversation = async () => {
    try {
      const conversation = await createConversation('New conversation', documentName)
      setConversationId(conversation.id)
      setMessages([])
      setConversations((current) => [
        {
          id: conversation.id,
          title: conversation.title,
          selected_document: conversation.selected_document,
          created_at: conversation.created_at,
          updated_at: conversation.updated_at,
        },
        ...current,
      ])
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Couldn’t start a conversation.')
    }
  }

  const removeConversation = async () => {
    if (!conversationId) return
    try {
      await deleteConversation(conversationId)
      setConversationId(undefined)
      setMessages([])
      setConversations((current) => current.filter((item) => item.id !== conversationId))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Couldn’t delete the conversation.')
    }
  }

  return (
    <section className="chat-panel">
      <div className="conversation-toolbar">
        <select
          aria-label="Saved conversations"
          value={conversationId ?? ''}
          onChange={(event) => setConversationId(event.target.value || undefined)}
        >
          <option value="">New conversation</option>
          {conversations.map((conversation) => (
            <option value={conversation.id} key={conversation.id}>{conversation.title}</option>
          ))}
        </select>
        <button className="secondary-button" type="button" onClick={() => void startNewConversation()}>
          New
        </button>
        {conversationId ? (
          <button className="secondary-button" type="button" onClick={() => void removeConversation()}>
            Delete
          </button>
        ) : null}
      </div>
      <div className="chat-history" aria-live="polite">
        {isRestoring ? (
          <div className="empty-state"><p>Restoring conversation...</p></div>
        ) : messages.length === 0 ? (
          <div className="empty-state">
            <div className="welcome-icon"><Sparkles size={22} /></div>
            <h2>Welcome to your research assistant</h2>
            <p>Ask about your uploaded papers and I’ll connect every answer to its source.</p>
            <div className="suggested-questions" aria-label="Suggested research questions">
              {suggestedQuestions.map((suggestion) => (
                <button
                  type="button"
                  key={suggestion}
                  disabled={isLoading}
                  onClick={() => void sendQuestion(suggestion)}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((message, messageIndex) => (
            <article className="chat-thread" key={`${message.question}-${messageIndex}`}>
              <div className="user-message">{message.question}</div>
              <div className="assistant-message">
                <MarkdownAnswer content={message.answer} />
                {message.verification.status === 'needs_review' ? (
                  <span className="verification-warning">
                    Some claims may need a closer look.
                  </span>
                ) : message.verification.status === 'not_verifiable' ? (
                  <span className="verification-warning">
                    I couldn’t find enough evidence in your papers.
                  </span>
                ) : null}
                {message.citations.length > 0 ? (
                  <div className="citations">
                    <h3>Sources</h3>
                    {message.citations.map((citation, index) => (
                      <CitationCard citation={citation} index={index} key={index} />
                    ))}
                  </div>
                ) : null}
              </div>
            </article>
          ))
        )}
        {isLoading ? (
          <div className="thinking-message" role="status" aria-live="polite">
            <span className="thinking-dots" aria-hidden="true"><i /><i /><i /></span>
            <span>Thinking...</span>
          </div>
        ) : null}
      </div>

      {error ? (
        <div className="chat-error" role="alert">
          <p>{error}</p>
          {canRetry ? (
            <button
              className="secondary-button"
              type="button"
              onClick={() => void sendQuestion(lastQuestion)}
            >
              <RefreshCw size={16} /> Retry
            </button>
          ) : null}
        </div>
      ) : null}

      <form className="chat-form" onSubmit={submit}>
        <input
          value={question}
          placeholder="Ask about methods, findings, limitations..."
          aria-label="Research question"
          onChange={(event) => setQuestion(event.target.value)}
        />
        <button className="primary-button" type="submit" disabled={!question.trim() || isLoading}>
          {isLoading ? <LoaderCircle className="spin" size={18} /> : <Send size={18} />}
          <span>Ask</span>
        </button>
      </form>
    </section>
  )
}
