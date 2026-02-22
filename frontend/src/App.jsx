import { useState, useRef, useEffect } from 'react'
import { Send, User, Bot, Mail, CheckCircle, Loader2 } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
const SESSION_ID = Math.random().toString(36).substring(7)
const API_URL = import.meta.env.VITE_BACKEND_URL
export default function App() {
  const [messages, setMessages] = useState([
    {
      role: 'agent',
      text: 'Cześć! W czym mogę Ci dzisiaj pomóc? Chcesz napisać maila?',
    },
  ])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [emailState, setEmailState] = useState({
    to_email: '',
    subject: '',
    content: '',
    is_sent: false,
  })

  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }
  useEffect(() => scrollToBottom(), [messages])

  const handleSend = async (e) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMsg = input.trim()
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', text: userMsg }])
    setIsLoading(true)

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: SESSION_ID,
          prompt: userMsg,
        }),
      })

      if (!response.ok) throw new Error('Błąd połączenia z serwerem')

      const data = await response.json()

      setMessages((prev) => [...prev, { role: 'agent', text: data.reply }])

      if (data.current_email_state) {
        setEmailState(data.current_email_state)
      }
    } catch (error) {
      console.error(error)
      setMessages((prev) => [
        ...prev,
        {
          role: 'agent',
          text: 'Wystąpił błąd podczas łączenia z serwerem. Sprawdź, czy FastAPI działa.',
        },
      ])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex h-screen bg-gray-100 p-4 gap-4 font-sans text-gray-800">
      {/* LEWA STRONA */}
      <div className="flex flex-col flex-1 bg-white rounded-2xl shadow-lg border border-gray-200 overflow-hidden">
        <div className="bg-indigo-600 text-white p-4 shadow-md flex items-center gap-2">
          <Bot size={24} />
          <h1 className="font-semibold text-lg">Asystent Poczty AI</h1>
        </div>

        <div className="flex-1 p-4 overflow-y-auto space-y-4 bg-gray-50">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              {msg.role === 'agent' && (
                <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-600 flex-shrink-0">
                  <Bot size={18} />
                </div>
              )}

              <div
                className={`p-3 rounded-2xl max-w-[75%]  ${
                  msg.role === 'user'
                    ? 'bg-indigo-600 text-white rounded-tr-none'
                    : 'bg-white border border-gray-200 shadow-sm rounded-tl-none'
                }`}
              >
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    p: ({ children }) => (
                      <p className="mb-2 last:mb-0">{children}</p>
                    ),
                    strong: ({ children }) => (
                      <strong className="font-semibold">{children}</strong>
                    ),
                    h1: ({ children }) => (
                      <h1 className="text-lg font-bold mb-2">{children}</h1>
                    ),
                    h2: ({ children }) => (
                      <h2 className="text-md font-semibold mb-2">{children}</h2>
                    ),
                    ul: ({ children }) => (
                      <ul className="list-disc pl-5 mb-2">{children}</ul>
                    ),
                    ol: ({ children }) => (
                      <ol className="list-decimal pl-5 mb-2">{children}</ol>
                    ),
                    li: ({ children }) => <li className="mb-1">{children}</li>,
                    code: ({ inline, children }) =>
                      inline ? (
                        <code className="bg-gray-200 px-1 rounded text-sm">
                          {children}
                        </code>
                      ) : (
                        <pre className="bg-gray-900 text-gray-100 p-3 rounded-lg overflow-x-auto text-sm">
                          <code>{children}</code>
                        </pre>
                      ),
                  }}
                >
                  {msg.text}
                </ReactMarkdown>
              </div>

              {msg.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center text-gray-500 flex-shrink-0">
                  <User size={18} />
                </div>
              )}
            </div>
          ))}
          {isLoading && (
            <div className="flex gap-3 justify-start">
              <div className="w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center text-indigo-600 flex-shrink-0">
                <Loader2 size={18} className="animate-spin" />
              </div>
              <div className="p-3 bg-white border border-gray-200 rounded-2xl rounded-tl-none shadow-sm text-gray-500 flex items-center gap-2">
                <span>Agent myśli...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        <form
          onSubmit={handleSend}
          className="p-3 bg-white border-t border-gray-200 flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Napisz do agenta..."
            className="flex-1 bg-gray-100 outline-none rounded-xl px-4 py-3 focus:ring-2 focus:ring-indigo-500 transition-all"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            className="bg-indigo-600 hover:bg-indigo-700 text-white p-3 rounded-xl transition-colors disabled:opacity-50 flex items-center justify-center"
          >
            <Send size={20} />
          </button>
        </form>
      </div>

      {/* PRAWA STRONA */}
      <div className="w-96 bg-white rounded-2xl shadow-lg border border-gray-200 flex flex-col overflow-hidden hidden md:flex">
        <div className="bg-gray-800 text-white p-4 shadow-md flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Mail size={20} />
            <h2 className="font-semibold text-md">Wersja Robocza</h2>
          </div>
          {emailState.is_sent && (
            <span className="flex items-center gap-1 bg-green-500 text-white text-xs px-2 py-1 rounded-full font-medium shadow-sm">
              <CheckCircle size={14} /> Wysłano
            </span>
          )}
        </div>

        <div className="p-5 flex-1 overflow-y-auto space-y-4">
          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
              Do kogo
            </label>
            <div
              className={`p-2 rounded-lg border ${emailState.to_email ? 'bg-gray-50 border-gray-300' : 'bg-red-50 border-red-200 text-red-400 border-dashed'}`}
            >
              {emailState.to_email || 'Brak adresu'}
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
              Temat
            </label>
            <div
              className={`p-2 rounded-lg border font-medium ${emailState.subject ? 'bg-gray-50 border-gray-300' : 'bg-red-50 border-red-200 text-red-400 border-dashed'}`}
            >
              {emailState.subject || 'Brak tematu'}
            </div>
          </div>

          <div className="flex-1 flex flex-col">
            <label className="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">
              Treść
            </label>
            <div
              className={`p-3 rounded-lg border flex-1 whitespace-pre-wrap ${emailState.content ? 'bg-gray-50 border-gray-300' : 'bg-red-50 border-red-200 text-red-400 border-dashed h-40'}`}
            >
              {emailState.content || 'Agent jeszcze nie wygenerował treści...'}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
