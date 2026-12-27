import { useEffect, useState } from 'react'
import { ExternalLink, Globe, Newspaper } from 'lucide-react'
import { api } from '../api/client'
import type { EconomicIndicator, NewsItem } from '../types'

const CATEGORIES = ['all', 'earnings', 'macro', 'regulation', 'cybersecurity', 'corporate_action', 'sector', 'market']

export function NewsIntelligencePage() {
  const [news, setNews] = useState<NewsItem[]>([])
  const [economic, setEconomic] = useState<EconomicIndicator[]>([])
  const [category, setCategory] = useState('all')
  const [symbolFilter, setSymbolFilter] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let mounted = true
    setLoading(true)
    Promise.all([
      api.getNews(symbolFilter || undefined, category),
      api.getEconomic(symbolFilter || undefined),
    ])
      .then(([n, e]) => {
        if (!mounted) return
        setNews(n)
        setEconomic(e)
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [category, symbolFilter])

  const sentColor = (s: string) => {
    if (s === 'positive') return 'bg-emerald-500/15 text-emerald-300'
    if (s === 'negative') return 'bg-rose-500/15 text-rose-300'
    if (s === 'mixed') return 'bg-amber-500/15 text-amber-300'
    return 'bg-slate-800 text-slate-300'
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-[#0B1221] p-5">
        <div>
          <h1 className="flex items-center gap-2 text-lg font-bold text-white">
            <Newspaper className="h-5 w-5 text-cyan-400" />
            News & Macroeconomic Intelligence
          </h1>
          <p className="mt-1 text-xs text-slate-400">
            Classified Indian financial news, source credibility tiering, and RBI / MoSPI macroeconomic context.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            placeholder="Filter symbol (e.g. HDFCBANK)"
            value={symbolFilter}
            onChange={(e) => setSymbolFilter(e.target.value.toUpperCase())}
            className="w-48 rounded-xl border border-slate-800 bg-[#070C17] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
          />
        </div>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            onClick={() => setCategory(cat)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
              category === cat
                ? 'bg-cyan-500/20 text-cyan-300 ring-1 ring-cyan-500/40'
                : 'border border-slate-800 bg-[#0B1221] text-slate-400 hover:text-slate-200'
            }`}
          >
            {cat.replace('_', ' ')}
          </button>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-3 xl:col-span-2">
          {loading ? (
            <div className="h-64 animate-pulse rounded-2xl bg-slate-900/70" />
          ) : news.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-800 bg-[#0B1221] p-8 text-center text-xs text-slate-400">
              No news dispatches match the selected filter.
            </div>
          ) : (
            news.map((item) => (
              <div key={item.id} className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-cyan-300">
                      {item.category.replace('_', ' ')}
                    </span>
                    <span className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${sentColor(item.sentiment)}`}>
                      {item.sentiment} ({item.sentiment_score >= 0 ? '+' : ''}
                      {item.sentiment_score.toFixed(2)})
                    </span>
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        item.credibility_tier === 'unverified_social'
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-blue-500/15 text-blue-300'
                      }`}
                    >
                      {item.credibility_tier.replace('_', ' ')}
                    </span>
                    {item.is_simulated_or_historical && (
                      <span className="rounded bg-amber-500/15 px-2 py-0.5 text-[10px] text-amber-300">
                        HISTORICAL ARCHIVE
                      </span>
                    )}
                  </div>
                  <span className="text-[11px] text-slate-500">{item.published_at}</span>
                </div>

                <h3 className="mt-2 text-sm font-semibold text-white">{item.title}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-300">{item.summary}</p>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <div className="flex flex-wrap gap-1.5">
                    {item.related_symbols.map((sym) => (
                      <span
                        key={sym}
                        className="rounded border border-slate-700 bg-[#070C17] px-2 py-0.5 font-mono-num text-cyan-300"
                      >
                        {sym}
                      </span>
                    ))}
                  </div>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-cyan-400 hover:underline"
                  >
                    {item.source}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              </div>
            ))
          )}
        </div>

        {/* RBI & Macro Indicators Panel */}
        <div className="space-y-3">
          <div className="rounded-2xl border border-slate-800 bg-[#0B1221] p-4">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Globe className="h-4 w-4 text-violet-400" />
              RBI & India Economic Indicators
            </h2>
            <div className="mt-3 space-y-3">
              {economic.map((ind) => (
                <div key={ind.id} className="rounded-xl border border-slate-800 bg-[#070C17] p-3">
                  <div className="flex items-baseline justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-200">{ind.name}</span>
                    <span className="font-mono-num text-base font-bold text-cyan-300">{ind.value}</span>
                  </div>
                  <div className="mt-1 text-[11px] text-slate-500">
                    Prev: {ind.previous_value} · {ind.change_note}
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">{ind.impact_summary}</p>
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-500">
                    <span>Sectors: {ind.affected_sectors.join(', ')}</span>
                    <a href={ind.source_url} target="_blank" rel="noreferrer" className="text-cyan-400 hover:underline">
                      {ind.source}
                    </a>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
