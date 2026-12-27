import React, { useState } from 'react'
import { Bot, Send, Sparkles } from 'lucide-react'
import { api } from '../api/client'
import { useApp } from '../context/AppContext'

interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
  sources?: { title: string; source: string }[]
  llmMode?: string
  disclaimer?: string
}

const SUGGESTED_PROMPTS = [
  'Why did HDFCBANK get flagged?',
  'What happened in the Indian market today?',
  'Which sectors have unusual activity?',
  'Are there relevant cybersecurity incidents for INFY?',
  'Explain this investigation in beginner-friendly language.',
  'Compare HDFCBANK and ICICIBANK.',
]

export function AssistantPage() {
  const { selectedSymbol, selectedInvestigationId, pushToast } = useApp()
  const [question, setQuestion] = useState('')
  const [beginnerFriendly, setBeginnerFriendly] = useState(true)
  const [sending, setSending] = useState(false)
  const [messages, setMessages] = useState<ChatTurn[]>([
    {
      role: 'assistant',
      content:
        'Hello! I am the MarketPilot AI Assistant. Ask me about Indian market benchmarks (NIFTY 50 / SENSEX), flagged anomalies, active investigations, cybersecurity advisories, or company comparisons. All answers are strictly grounded in MarketPilot platform records.',
    },
  ])

  const sendPrompt = async (q: string) => {
    const trimmed = q.trim()
    if (!trimmed || sending) return
    setMessages((prev) => [...prev, { role: 'user', content: trimmed }])
    setQuestion('')
    setSending(true)
    try {
      const res = await api.askAssistant({
        question: trimmed,
        symbol: selectedSymbol,
        investigation_id: selectedInvestigationId || undefined,
        beginner_friendly: beginnerFriendly,
      })
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.answer,
          sources: res.sources_used,
          llmMode: res.llm_mode,
          disclaimer: res.disclaimer,
        },
      ])
    } catch (err) {
      pushToast({
        type: 'error',
        title: 'Assistant error',
        detail: err instanceof Error ? err.message : 'Failed to query assistant',
      })
    } finally {
      setSending(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    sendPrompt(question)
  }

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Bot className="h-5 w-5 text-cyan-400" />
            Conversational AI Market Assistant
          </h1>
          <p className="text-xs text-slate-400">
            Grounded in platform market feeds, Watchtower alerts, investigations & cyber intelligence.
          </p>
        </div>
        <label className="flex items-center gap-2 rounded-xl border border-slate-800 bg-[#070C17] px-3 py-1.5 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={beginnerFriendly}
            onChange={(e) => setBeginnerFriendly(e.target.checked)}
            className="rounded border-slate-700 bg-slate-900"
          />
          Beginner-Friendly Mode
        </label>
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => sendPrompt(p)}
            disabled={sending}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-800 bg-[#0B1221] px-3 py-1.5 text-xs text-slate-300 transition hover:border-cyan-500/40 hover:text-cyan-300"
          >
            <Sparkles className="h-3 w-3 text-cyan-400" />
            {p}
          </button>
        ))}
      </div>

      {/* Chat Thread */}
      <div className="flex-1 space-y-4 overflow-y-auto rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div
              className={`max-w-3xl rounded-2xl px-4 py-3 text-xs leading-relaxed ${
                m.role === 'user'
                  ? 'bg-gradient-to-r from-blue-600 to-cyan-600 text-white'
                  : 'border border-slate-800 bg-[#070C17] text-slate-200'
              }`}
            >
              <div className="whitespace-pre-wrap">{m.content}</div>
              {m.sources && m.sources.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-slate-800 pt-2 text-[10px] text-slate-400">
                  <span className="text-slate-500">Sources:</span>
                  {m.sources.map((s, sIdx) => (
                    <span key={sIdx} className="rounded bg-slate-800 px-1.5 py-0.5 text-cyan-300">
                      {s.title}
                    </span>
                  ))}
                  {m.llmMode && <span className="ml-auto text-slate-500">Engine: {m.llmMode}</span>}
                </div>
              )}
              {m.disclaimer && <div className="mt-1.5 text-[10px] text-slate-500">{m.disclaimer}</div>}
            </div>
          </div>
        ))}
        {sending && (
          <div className="flex justify-start">
            <div className="rounded-2xl border border-slate-800 bg-[#070C17] px-4 py-3 text-xs text-cyan-300">
              Checking MarketPilot intelligence records...
            </div>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about NIFTY 50, HDFCBANK, INFY cyber incident, sector activity, or compare two companies..."
          className="flex-1 rounded-xl border border-slate-800 bg-[#0B1221] px-4 py-3 text-sm text-white outline-none focus:border-cyan-500"
        />
        <button
          type="submit"
          disabled={sending || !question.trim()}
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 px-5 py-3 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          Send
        </button>
      </form>
    </div>
  )
}
