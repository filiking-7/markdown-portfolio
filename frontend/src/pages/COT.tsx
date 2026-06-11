import { useEffect, useState } from 'react'
import ReactECharts from 'echarts-for-react'
import { api } from '../api/client'
import clsx from 'clsx'

const CURRENCIES = ['EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD', 'USD']

function classifyColor(label: string) {
  if (label === 'Extreme Long') return 'text-emerald-400'
  if (label === 'Long') return 'text-green-400'
  if (label === 'Extreme Short') return 'text-red-400'
  if (label === 'Short') return 'text-orange-400'
  return 'text-gray-400'
}

function classifyBg(label: string) {
  if (label === 'Extreme Long') return 'bg-emerald-400/20'
  if (label === 'Long') return 'bg-green-400/20'
  if (label === 'Extreme Short') return 'bg-red-400/20'
  if (label === 'Short') return 'bg-orange-400/20'
  return 'bg-gray-400/20'
}

export default function COT() {
  const [currency, setCurrency] = useState('EUR')
  const [lookbackWeeks, setLookbackWeeks] = useState(52)
  const [data, setData] = useState<any>(null)
  const [overview, setOverview] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [cotData, overviewData] = await Promise.all([
        api.getCOT(currency, lookbackWeeks),
        api.getCOTOverview(),
      ])
      setData(cotData)
      setOverview(overviewData)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [currency, lookbackWeeks])

  const netPositionChartOption = () => {
    if (!data?.data?.length) return {}
    const records = data.data.slice(-104) // Last 2 years
    const dates = records.map((r: any) => r.date)
    const longs = records.map((r: any) => r.noncomm_long)
    const shorts = records.map((r: any) => r.noncomm_short)
    const net = records.map((r: any) => r.net_position)

    return {
      backgroundColor: 'transparent',
      grid: { left: 70, right: 20, top: 40, bottom: 40 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: { color: '#6b7280', fontSize: 10, rotate: 30 },
        axisLine: { lineStyle: { color: '#374151' } },
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#6b7280', formatter: (v: number) => v >= 1000 ? `${(v/1000).toFixed(0)}K` : v },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series: [
        {
          name: 'Non-Comm Longs',
          type: 'line',
          data: longs,
          lineStyle: { color: '#22c55e', width: 1.5 },
          itemStyle: { color: '#22c55e' },
          symbol: 'none',
        },
        {
          name: 'Non-Comm Shorts',
          type: 'line',
          data: shorts,
          lineStyle: { color: '#ef4444', width: 1.5 },
          itemStyle: { color: '#ef4444' },
          symbol: 'none',
        },
        {
          name: 'Net Position',
          type: 'line',
          data: net,
          lineStyle: { color: '#3b82f6', width: 2 },
          itemStyle: { color: '#3b82f6' },
          symbol: 'none',
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: 'rgba(59,130,246,0.3)' },
                { offset: 1, color: 'rgba(59,130,246,0.02)' },
              ],
            },
          },
        },
      ],
      legend: { data: ['Non-Comm Longs', 'Non-Comm Shorts', 'Net Position'], textStyle: { color: '#9ca3af' }, top: 5 },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1e293b',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9' },
      },
    }
  }

  const cotIndexChartOption = () => {
    if (!data?.data?.length) return {}
    const records = data.data.slice(-104)
    const dates = records.map((r: any) => r.date)
    const indices = records.map((r: any) => r.cot_index)

    return {
      backgroundColor: 'transparent',
      grid: { left: 55, right: 20, top: 40, bottom: 40 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: { color: '#6b7280', fontSize: 10, rotate: 30 },
        axisLine: { lineStyle: { color: '#374151' } },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        axisLabel: { color: '#6b7280' },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series: [{
        name: 'COT Index',
        type: 'line',
        data: indices,
        lineStyle: { color: '#f59e0b', width: 2 },
        itemStyle: { color: '#f59e0b' },
        symbol: 'none',
        markLine: {
          silent: true,
          lineStyle: { color: '#374151', type: 'dashed' },
          data: [{ yAxis: 90 }, { yAxis: 10 }],
          label: { color: '#6b7280', fontSize: 10 },
        },
      }],
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1e293b',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9' },
        formatter: (params: any[]) => `${params[0].axisValue}<br/>COT Index: ${params[0].value?.toFixed(1)}`,
      },
    }
  }

  const latestData = data?.data?.[data.data.length - 1]

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">COT Analysis</h1>
        <div className="flex items-center gap-3">
          <div className="flex gap-1">
            {CURRENCIES.map(c => (
              <button
                key={c}
                onClick={() => setCurrency(c)}
                className={clsx(
                  'px-3 py-1.5 text-xs rounded-lg font-medium font-mono transition-colors',
                  currency === c ? 'bg-accent text-white' : 'bg-surface-2 text-gray-400 hover:bg-surface-3'
                )}
              >
                {c}
              </button>
            ))}
          </div>
          <select
            value={lookbackWeeks}
            onChange={e => setLookbackWeeks(Number(e.target.value))}
            className="bg-surface-2 border border-surface-3 text-white text-sm rounded-lg px-3 py-2"
          >
            <option value={26}>26w</option>
            <option value={52}>52w</option>
            <option value={104}>104w</option>
          </select>
        </div>
      </div>

      {data?.warning && (
        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3 text-sm text-yellow-400">
          {data.warning}
        </div>
      )}

      {/* Current reading cards */}
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'COT Index', value: data?.current_index?.toFixed(1) ?? 'N/A', sub: `${lookbackWeeks}w lookback` },
          { label: 'Classification', value: data?.current_classification ?? 'N/A', colored: true },
          { label: 'Net Position', value: latestData ? `${(latestData.net_position / 1000).toFixed(1)}K` : 'N/A' },
          { label: 'Weekly Delta', value: latestData?.weekly_delta ? `${latestData.weekly_delta >= 0 ? '+' : ''}${(latestData.weekly_delta / 1000).toFixed(1)}K` : 'N/A', sub: 'contracts' },
        ].map(({ label, value, sub, colored }) => (
          <div key={label} className="bg-surface rounded-xl p-4 border border-surface-3">
            <p className="text-xs text-gray-500 mb-1">{label}</p>
            <p className={clsx('text-xl font-bold', colored ? classifyColor(value) : 'text-white')}>
              {value}
            </p>
            {sub && <p className="text-xs text-gray-600 mt-1">{sub}</p>}
          </div>
        ))}
      </div>

      {/* Net Positions Chart */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-white">Net Positions — {currency}</h2>
          {data?.data_updated_at && <span className="text-xs text-gray-500">Data as of: {data.data_updated_at}</span>}
        </div>
        {loading ? (
          <div className="h-64 flex items-center justify-center text-gray-500">Loading...</div>
        ) : (
          <ReactECharts option={netPositionChartOption()} style={{ height: 280 }} />
        )}
      </div>

      {/* COT Index Chart */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">COT Index</h2>
        {loading ? (
          <div className="h-48 flex items-center justify-center text-gray-500">Loading...</div>
        ) : (
          <ReactECharts option={cotIndexChartOption()} style={{ height: 220 }} />
        )}
        <p className="text-xs text-gray-500 mt-2">Above 90 = Extreme Long · Below 10 = Extreme Short</p>
      </div>

      {/* Recent Weekly Delta Table */}
      {data?.data && data.data.length > 0 && (
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Recent COT Data — {currency}</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 text-xs border-b border-surface-3">
                  <th className="text-left pb-2">Date</th>
                  <th className="text-right pb-2">Non-Comm Longs</th>
                  <th className="text-right pb-2">Non-Comm Shorts</th>
                  <th className="text-right pb-2">Net Position</th>
                  <th className="text-right pb-2">Weekly Delta</th>
                  <th className="text-right pb-2">COT Index</th>
                </tr>
              </thead>
              <tbody>
                {[...data.data].reverse().slice(0, 10).map((r: any, i: number) => (
                  <tr key={i} className="border-b border-surface-3/50 hover:bg-surface-2">
                    <td className="py-2 text-gray-300 font-mono text-xs">{r.date}</td>
                    <td className="py-2 text-right text-bull font-mono text-xs">{r.noncomm_long?.toLocaleString()}</td>
                    <td className="py-2 text-right text-bear font-mono text-xs">{r.noncomm_short?.toLocaleString()}</td>
                    <td className={clsx('py-2 text-right font-mono text-xs', r.net_position >= 0 ? 'text-bull' : 'text-bear')}>
                      {r.net_position >= 0 ? '+' : ''}{r.net_position?.toLocaleString()}
                    </td>
                    <td className={clsx('py-2 text-right font-mono text-xs', !r.weekly_delta ? 'text-gray-500' : r.weekly_delta >= 0 ? 'text-bull' : 'text-bear')}>
                      {r.weekly_delta != null ? `${r.weekly_delta >= 0 ? '+' : ''}${r.weekly_delta?.toLocaleString()}` : '—'}
                    </td>
                    <td className="py-2 text-right font-mono text-xs text-amber-400">
                      {r.cot_index != null ? r.cot_index.toFixed(1) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Overview Table */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">COT Overview — All Currencies</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 text-xs border-b border-surface-3">
                <th className="text-left pb-2">Currency</th>
                <th className="text-right pb-2">COT Index</th>
                <th className="text-right pb-2">Net Position</th>
                <th className="text-right pb-2">Weekly Delta</th>
                <th className="text-right pb-2">Classification</th>
                <th className="text-right pb-2">Last Date</th>
              </tr>
            </thead>
            <tbody>
              {overview?.overview?.map((item: any) => (
                <tr key={item.currency} className="border-b border-surface-3/50 hover:bg-surface-2">
                  <td className="py-2.5 font-mono font-bold text-white">{item.currency}</td>
                  <td className="py-2.5 text-right font-mono text-amber-400">
                    {item.current_index != null ? item.current_index.toFixed(1) : '—'}
                  </td>
                  <td className={clsx('py-2.5 text-right font-mono text-xs', item.net_position != null && item.net_position >= 0 ? 'text-bull' : 'text-bear')}>
                    {item.net_position != null ? `${item.net_position >= 0 ? '+' : ''}${(item.net_position / 1000).toFixed(1)}K` : '—'}
                  </td>
                  <td className={clsx('py-2.5 text-right font-mono text-xs', item.weekly_delta != null && item.weekly_delta >= 0 ? 'text-bull' : 'text-bear')}>
                    {item.weekly_delta != null ? `${item.weekly_delta >= 0 ? '+' : ''}${(item.weekly_delta / 1000).toFixed(1)}K` : '—'}
                  </td>
                  <td className="py-2.5 text-right">
                    <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', classifyBg(item.classification), classifyColor(item.classification))}>
                      {item.classification}
                    </span>
                  </td>
                  <td className="py-2.5 text-right text-gray-500 text-xs font-mono">{item.last_date ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
