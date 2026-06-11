import { useEffect, useState } from 'react'
import ReactECharts from 'echarts-for-react'
import { api } from '../api/client'
import clsx from 'clsx'

const CURRENCIES = ['USD', 'EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD']
const PERIOD_OPTIONS = [
  { label: '1Y', months: 12 },
  { label: '5Y', months: 60 },
  { label: '10Y', months: 120 },
  { label: 'Max', months: 9999 },
]

const CCY_COLORS: Record<string, string> = {
  USD: '#3b82f6',
  EUR: '#8b5cf6',
  GBP: '#ec4899',
  JPY: '#f59e0b',
  CHF: '#10b981',
  CAD: '#ef4444',
  AUD: '#f97316',
  NZD: '#06b6d4',
}

export default function Rates() {
  const [ratesData, setRatesData] = useState<any>(null)
  const [matrix, setMatrix] = useState<any>(null)
  const [histories, setHistories] = useState<Record<string, any[]>>({})
  const [period, setPeriod] = useState('5Y')
  const [selectedBank, setSelectedBank] = useState('USD')
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [rates, mat] = await Promise.all([api.getRates(), api.getRatesMatrix()])
      setRatesData(rates)
      setMatrix(mat)

      // Load history for all currencies
      const histEntries = await Promise.all(
        CURRENCIES.map(async c => {
          const h = await api.getRateHistory(c)
          return [c, h.history ?? []]
        })
      )
      setHistories(Object.fromEntries(histEntries))
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const filterHistory = (hist: any[]) => {
    const months = PERIOD_OPTIONS.find(p => p.label === period)?.months ?? 60
    if (months >= 9999) return hist
    const cutoff = new Date()
    cutoff.setMonth(cutoff.getMonth() - months)
    const cutoffStr = cutoff.toISOString().slice(0, 7)
    return hist.filter((h: any) => h.date.slice(0, 7) >= cutoffStr)
  }

  const multiLineChartOption = () => {
    const series = CURRENCIES.map(ccy => {
      const hist = filterHistory(histories[ccy] ?? [])
      return {
        name: ccy,
        type: 'line',
        data: hist.map((h: any) => [h.date, h.rate]),
        lineStyle: { color: CCY_COLORS[ccy], width: 2 },
        itemStyle: { color: CCY_COLORS[ccy] },
        symbol: 'none',
        step: 'end',
      }
    })

    return {
      backgroundColor: 'transparent',
      grid: { left: 60, right: 20, top: 40, bottom: 40 },
      xAxis: {
        type: 'time',
        axisLabel: { color: '#6b7280', fontSize: 10 },
        axisLine: { lineStyle: { color: '#374151' } },
        splitLine: { show: false },
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#6b7280', formatter: (v: number) => `${v.toFixed(2)}%` },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series,
      legend: {
        data: CURRENCIES,
        textStyle: { color: '#9ca3af', fontSize: 11 },
        top: 5,
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1e293b',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9', fontSize: 11 },
        formatter: (params: any[]) => {
          const date = params[0]?.axisValue?.slice(0, 7)
          const lines = params.map(p => `<span style="color:${CCY_COLORS[p.seriesName]}">${p.seriesName}</span>: ${p.value?.[1]?.toFixed(2)}%`)
          return `${date}<br/>${lines.join('<br/>')}`
        },
      },
    }
  }

  const bankHistory = filterHistory(histories[selectedBank] ?? [])

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Interest Rates</h1>
        <div className="flex gap-1">
          {PERIOD_OPTIONS.map(({ label }) => (
            <button
              key={label}
              onClick={() => setPeriod(label)}
              className={clsx(
                'px-3 py-1.5 text-xs rounded-lg font-medium transition-colors',
                period === label ? 'bg-accent text-white' : 'bg-surface-2 text-gray-400 hover:bg-surface-3'
              )}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Bank cards */}
      <div className="grid grid-cols-4 gap-4">
        {ratesData?.rates?.map((r: any) => {
          const nextMeeting = ratesData?.upcoming_meetings?.find((m: any) => m.currency === r.currency)
          return (
            <div key={r.currency} className="bg-surface rounded-xl p-4 border border-surface-3">
              <div className="flex items-center justify-between mb-2">
                <span className="font-mono text-xs text-gray-400 bg-surface-2 px-2 py-0.5 rounded">{r.currency}</span>
                <span className="text-xs text-gray-500">{r.short_name}</span>
              </div>
              <p className="text-2xl font-bold font-mono text-white mt-1">
                {r.current_rate != null ? `${r.current_rate.toFixed(2)}%` : 'N/A'}
              </p>
              <p className="text-xs text-gray-500 mt-1 truncate">{r.bank}</p>
              {nextMeeting && (
                <p className="text-xs text-accent mt-2">Next: {nextMeeting.date}</p>
              )}
            </div>
          )
        })}
      </div>

      {/* Multi-line chart */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">Rate History — All Banks</h2>
        {loading ? (
          <div className="h-64 flex items-center justify-center text-gray-500">Loading...</div>
        ) : (
          <ReactECharts option={multiLineChartOption()} style={{ height: 320 }} />
        )}
        {ratesData?.data_updated_at && (
          <p className="text-xs text-gray-500 mt-2">Data as of: {ratesData.data_updated_at}</p>
        )}
      </div>

      {/* Single bank history + Rate differential matrix */}
      <div className="grid grid-cols-2 gap-6">
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-white">Rate History</h2>
            <select
              value={selectedBank}
              onChange={e => setSelectedBank(e.target.value)}
              className="bg-surface-2 border border-surface-3 text-white text-xs rounded-lg px-2 py-1.5"
            >
              {CURRENCIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div className="overflow-y-auto max-h-64 scrollbar-thin">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-surface">
                <tr className="text-gray-500 border-b border-surface-3">
                  <th className="text-left pb-2">Date</th>
                  <th className="text-right pb-2">Rate</th>
                </tr>
              </thead>
              <tbody>
                {[...bankHistory].reverse().map((h: any, i: number) => (
                  <tr key={i} className="border-b border-surface-3/50 hover:bg-surface-2">
                    <td className="py-1.5 font-mono text-gray-400">{h.date}</td>
                    <td className="py-1.5 text-right font-mono text-white">{h.rate.toFixed(2)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Rate Differential Matrix */}
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Rate Differential Matrix</h2>
          {matrix?.matrix ? (
            <div className="overflow-auto max-h-64 scrollbar-thin">
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-surface">
                  <tr className="text-gray-500 border-b border-surface-3">
                    <th className="text-left pb-2">Pair</th>
                    <th className="text-right pb-2">Base Rate</th>
                    <th className="text-right pb-2">Quote Rate</th>
                    <th className="text-right pb-2">Differential</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(matrix.matrix)
                    .filter(([, v]) => v != null)
                    .sort(([, a], [, b]) => Math.abs(b as number) - Math.abs(a as number))
                    .map(([pair, diff]) => {
                      const base = pair.slice(0, 3)
                      const quote = pair.slice(3, 6)
                      const diffNum = diff as number
                      return (
                        <tr key={pair} className="border-b border-surface-3/50 hover:bg-surface-2">
                          <td className="py-1.5 font-mono font-medium text-white">{pair}</td>
                          <td className="py-1.5 text-right font-mono text-gray-400">
                            {matrix.rates[base]?.toFixed(2)}%
                          </td>
                          <td className="py-1.5 text-right font-mono text-gray-400">
                            {matrix.rates[quote]?.toFixed(2)}%
                          </td>
                          <td className={clsx('py-1.5 text-right font-mono font-medium', diffNum >= 0 ? 'text-bull' : 'text-bear')}>
                            {diffNum >= 0 ? '+' : ''}{diffNum.toFixed(2)}%
                          </td>
                        </tr>
                      )
                    })}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-gray-500 text-sm text-center py-8">No matrix data</div>
          )}
        </div>
      </div>

      {/* Upcoming Meetings */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">Upcoming Rate Decisions</h2>
        <div className="space-y-2">
          {ratesData?.upcoming_meetings?.slice(0, 8).map((m: any, i: number) => {
            const rateInfo = ratesData?.rates?.find((r: any) => r.currency === m.currency)
            return (
              <div key={i} className="flex items-center justify-between py-2.5 border-b border-surface-3/50 hover:bg-surface-2 rounded-lg px-2 transition-colors">
                <div className="flex items-center gap-3">
                  <span
                    className="w-2.5 h-2.5 rounded-full flex-shrink-0"
                    style={{ backgroundColor: CCY_COLORS[m.currency] ?? '#6b7280' }}
                  />
                  <span className="font-medium text-white text-sm">{m.bank}</span>
                  <span className="font-mono text-xs text-gray-400 bg-surface-2 px-1.5 py-0.5 rounded">{m.currency}</span>
                </div>
                <div className="flex items-center gap-6">
                  <span className="text-xs text-gray-500">{m.type}</span>
                  <span className="text-sm font-mono text-accent">{m.date}</span>
                  {rateInfo?.current_rate != null && (
                    <span className="text-sm font-mono text-white w-16 text-right">
                      {rateInfo.current_rate.toFixed(2)}%
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
