import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { OHLCVPoint } from '../types'

export function PriceVolumeAnomalyChart({
  data,
  symbol,
}: {
  data: OHLCVPoint[]
  symbol: string
}) {
  if (!data || data.length === 0) {
    return (
      <div className="flex h-72 items-center justify-center rounded-xl border border-slate-800/80 bg-slate-900/40 text-sm text-slate-400">
        No chart series available.
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id={`priceGrad-${symbol}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.35} />
                <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
            <XAxis
              dataKey="date"
              tick={{ fill: '#64748b', fontSize: 11 }}
              tickFormatter={(v: string) => v.slice(5)}
              minTickGap={24}
            />
            <YAxis
              domain={['auto', 'auto']}
              tick={{ fill: '#64748b', fontSize: 11 }}
              tickFormatter={(v: number) => `₹${v.toLocaleString('en-IN')}`}
              width={70}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0b1221',
                border: '1px solid #1e293b',
                borderRadius: '10px',
                fontSize: '12px',
                color: '#e2e8f0',
              }}
              formatter={(value: number, name: string) => {
                if (name === 'close') return [`₹${Number(value).toLocaleString('en-IN')}`, 'Close']
                return [value, name]
              }}
            />
            <Area
              type="monotone"
              dataKey="close"
              stroke="#06b6d4"
              strokeWidth={2}
              fill={`url(#priceGrad-${symbol})`}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="h-40 w-full">
        <div className="mb-1 flex items-center justify-between text-xs text-slate-400">
          <span>Daily Volume vs 20-Day Rolling Baseline</span>
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-sm bg-blue-500/70" /> Normal Volume
            </span>
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-2.5 w-2.5 rounded-sm bg-rose-500" /> Statistical Anomaly
            </span>
          </div>
        </div>
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 4, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
            <XAxis
              dataKey="date"
              tick={{ fill: '#64748b', fontSize: 10 }}
              tickFormatter={(v: string) => v.slice(5)}
              minTickGap={24}
            />
            <YAxis
              tick={{ fill: '#64748b', fontSize: 10 }}
              tickFormatter={(v: number) => `${(v / 1_000_000).toFixed(1)}M`}
              width={52}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0b1221',
                border: '1px solid #1e293b',
                borderRadius: '10px',
                fontSize: '12px',
              }}
              formatter={(value: number, name: string) => {
                if (name === 'volume') return [Number(value).toLocaleString('en-IN'), 'Volume']
                if (name === 'rolling_avg_volume_20')
                  return [Number(value).toLocaleString('en-IN'), '20D Avg Vol']
                return [value, name]
              }}
            />
            <Bar dataKey="volume" radius={[3, 3, 0, 0]}>
              {data.map((entry, idx) => (
                <Cell
                  key={`vol-${idx}`}
                  fill={entry.is_anomaly ? '#f43f5e' : '#3b82f6'}
                  fillOpacity={entry.is_anomaly ? 0.95 : 0.65}
                />
              ))}
            </Bar>
            <Line
              type="monotone"
              dataKey="rolling_avg_volume_20"
              stroke="#a855f7"
              strokeWidth={1.75}
              dot={false}
              connectNulls
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function IndexSparkChart({
  data,
  positive,
}: {
  data: { date: string; close: number }[]
  positive: boolean
}) {
  const color = positive ? '#10b981' : '#f43f5e'
  return (
    <div className="h-24 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 4, right: 0, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id={`idxGrad-${positive ? 'p' : 'n'}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.35} />
              <stop offset="95%" stopColor={color} stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <YAxis domain={['auto', 'auto']} hide />
          <Tooltip
            contentStyle={{
              backgroundColor: '#0b1221',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              fontSize: '11px',
            }}
            formatter={(val: number) => [Number(val).toLocaleString('en-IN'), 'Index']}
          />
          <Area
            type="monotone"
            dataKey="close"
            stroke={color}
            strokeWidth={2}
            fill={`url(#idxGrad-${positive ? 'p' : 'n'})`}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function PortfolioHistoryChart({
  data,
}: {
  data: { date: string; portfolio_value: number }[]
}) {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="portGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.35} />
              <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: '#64748b', fontSize: 11 }}
            tickFormatter={(v: string) => v.slice(5)}
            minTickGap={16}
          />
          <YAxis
            domain={['auto', 'auto']}
            tick={{ fill: '#64748b', fontSize: 11 }}
            tickFormatter={(v: number) => `₹${(v / 1000).toFixed(0)}k`}
            width={58}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#0b1221',
              border: '1px solid #1e293b',
              borderRadius: '10px',
              fontSize: '12px',
            }}
            formatter={(val: number) => [`₹${Number(val).toLocaleString('en-IN')}`, 'Portfolio Value']}
          />
          <Area
            type="monotone"
            dataKey="portfolio_value"
            stroke="#8b5cf6"
            strokeWidth={2}
            fill="url(#portGrad)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function SectorPerformanceBarChart({
  data,
}: {
  data: { sector: string; avg_change_pct: number }[]
}) {
  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 10, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
          <XAxis
            type="number"
            tick={{ fill: '#64748b', fontSize: 11 }}
            tickFormatter={(v: number) => `${v}%`}
          />
          <YAxis
            type="category"
            dataKey="sector"
            width={150}
            tick={{ fill: '#cbd5e1', fontSize: 11 }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#0b1221',
              border: '1px solid #1e293b',
              borderRadius: '10px',
              fontSize: '12px',
            }}
            formatter={(v: number) => [`${v > 0 ? '+' : ''}${v}%`, 'Avg Change']}
          />
          <Bar dataKey="avg_change_pct" radius={[0, 4, 4, 0]}>
            {data.map((entry, idx) => (
              <Cell
                key={`sec-${idx}`}
                fill={entry.avg_change_pct >= 0 ? '#10b981' : '#f43f5e'}
                fillOpacity={0.85}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
