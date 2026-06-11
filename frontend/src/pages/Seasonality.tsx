import { useEffect, useState } from 'react'
import ReactECharts from 'echarts-for-react'
import { api } from '../api/client'
import clsx from 'clsx'

const PAIRS = [
  'EURUSD','EURGBP','EURCHF','EURJPY','EURCAD','EURNZD','EURAUD',
  'GBPUSD','GBPJPY','GBPCHF','GBPCAD','GBPNZD','GBPAUD',
  'USDJPY','USDCAD',
  'AUDUSD','AUDCAD','AUDJPY','AUDNZD','AUDCHF',
  'NZDUSD','NZDCAD','NZDJPY','NZDCHF',
  'CADCHF','CADJPY','CHFJPY',
]

const LOOKBACK_OPTIONS = [5, 10, 15, 20, 25]

export default function Seasonality() {
  const [pair, setPair] = useState('EURUSD')
  const [lookback, setLookback] = useState(10)
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [rangeStart, setRangeStart] = useState('2020-01-01')
  const [rangeEnd, setRangeEnd] = useState('2020-12-31')
  const [rangeData, setRangeData] = useState<any>(null)

  const load = async () => {
    setLoading(true)
    try {
      const d = await api.getSeasonality(pair, lookback)
      setData(d)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [pair, lookback])

  const loadRange = async () => {
    try {
      const d = await api.getSeasonalityRange(pair, rangeStart, rangeEnd)
      setRangeData(d)
    } catch (e) {
      console.error(e)
    }
  }

  const seasonalChartOption = () => {
    if (!data?.seasonality) return {}
    const { avg, years, current_year, trading_days } = data.seasonality

    const series: any[] = []

    // Historical year lines (faint)
    Object.entries(years ?? {}).forEach(([year, yearData]: any) => {
      series.push({
        name: year,
        type: 'line',
        data: yearData.values?.slice(0, 252),
        lineStyle: { color: '#374151', width: 1 },
        itemStyle: { color: '#374151' },
        symbol: 'none',
        z: 1,
      })
    })

    // Average line
    series.push({
      name: 'Average',
      type: 'line',
      data: avg?.slice(0, 252),
      lineStyle: { color: '#3b82f6', width: 2.5 },
      itemStyle: { color: '#3b82f6' },
      symbol: 'none',
      z: 3,
    })

    // Current year overlay
    if (current_year?.length > 0) {
      series.push({
        name: 'Current Year',
        type: 'line',
        data: current_year,
        lineStyle: { color: '#f59e0b', width: 2, type: 'dashed' },
        itemStyle: { color: '#f59e0b' },
        symbol: 'none',
        z: 4,
      })
    }

    return {
      backgroundColor: 'transparent',
      grid: { left: 60, right: 20, top: 40, bottom: 40 },
      xAxis: {
        type: 'category',
        data: trading_days?.slice(0, 252),
        name: 'Trading Day',
        axisLabel: { color: '#6b7280', fontSize: 11 },
        axisLine: { lineStyle: { color: '#374151' } },
        splitLine: { show: false },
      },
      yAxis: {
        type: 'value',
        name: '% Change',
        axisLabel: { color: '#6b7280', fontSize: 11, formatter: (v: number) => `${v.toFixed(1)}%` },
        axisLine: { lineStyle: { color: '#374151' } },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series,
      legend: {
        data: ['Average', 'Current Year'],
        textStyle: { color: '#9ca3af' },
        top: 5,
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1e293b',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9' },
        formatter: (params: any[]) => {
          const day = params[0]?.axisValue
          const lines = params
            .filter(p => ['Average', 'Current Year'].includes(p.seriesName))
            .map(p => `${p.seriesName}: ${p.value?.toFixed(3)}%`)
          return `Day ${day}<br/>${lines.join('<br/>')}`
        },
      },
    }
  }

  const monthlyChartOption = () => {
    if (!data?.monthly_stats) return {}
    const stats = data.monthly_stats
    return {
      backgroundColor: 'transparent',
      grid: { left: 50, right: 20, top: 20, bottom: 40 },
      xAxis: {
        type: 'category',
        data: stats.map((m: any) => m.month_name),
        axisLabel: { color: '#6b7280' },
        axisLine: { lineStyle: { color: '#374151' } },
      },
      yAxis: {
        type: 'value',
        axisLabel: { color: '#6b7280', formatter: (v: number) => `${v.toFixed(2)}%` },
        splitLine: { lineStyle: { color: '#1f2937' } },
      },
      series: [{
        type: 'bar',
        data: stats.map((m: any) => ({
          value: m.avg_return,
          itemStyle: { color: m.avg_return >= 0 ? '#22c55e' : '#ef4444' },
        })),
      }],
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#1e293b',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9' },
        formatter: (params: any[]) => {
          const m = stats[params[0].dataIndex]
          return `${m.month_name}<br/>Avg Return: ${m.avg_return.toFixed(3)}%<br/>Win Rate: ${(m.win_rate * 100).toFixed(1)}%`
        },
      },
    }
  }

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Seasonality</h1>
        <div className="flex items-center gap-3">
          <select
            value={pair}
            onChange={e => setPair(e.target.value)}
            className="bg-surface-2 border border-surface-3 text-white text-sm rounded-lg px-3 py-2 focus:outline-none focus:border-accent"
          >
            {PAIRS.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <div className="flex gap-1">
            {LOOKBACK_OPTIONS.map(y => (
              <button
                key={y}
                onClick={() => setLookback(y)}
                className={clsx(
                  'px-3 py-1.5 text-xs rounded-lg font-medium transition-colors',
                  lookback === y ? 'bg-accent text-white' : 'bg-surface-2 text-gray-400 hover:bg-surface-3'
                )}
              >
                {y}Y
              </button>
            ))}
          </div>
        </div>
      </div>

      {data?.warning && (
        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-lg p-3 text-sm text-yellow-400">
          {data.warning}
        </div>
      )}

      {/* Seasonal Chart */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold text-white">Seasonal Curve — {pair}</h2>
          {data?.data_updated_at && (
            <span className="text-xs text-gray-500">Data as of: {data.data_updated_at.slice(0, 10)}</span>
          )}
        </div>
        {loading ? (
          <div className="h-64 flex items-center justify-center text-gray-500">Loading...</div>
        ) : (
          <ReactECharts option={seasonalChartOption()} style={{ height: 320 }} />
        )}
        {data?.seasonality && (
          <p className="text-xs text-gray-500 mt-2">
            Based on {data.seasonality.num_years} years of data · Blue = avg · Yellow dashed = current year
          </p>
        )}
      </div>

      {/* Monthly Stats */}
      <div className="grid grid-cols-2 gap-6">
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Monthly Avg Returns</h2>
          {loading ? (
            <div className="h-40 flex items-center justify-center text-gray-500">Loading...</div>
          ) : (
            <ReactECharts option={monthlyChartOption()} style={{ height: 200 }} />
          )}
        </div>

        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Monthly Stats Table</h2>
          <div className="overflow-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 text-xs border-b border-surface-3">
                  <th className="text-left pb-2">Month</th>
                  <th className="text-right pb-2">Avg Return</th>
                  <th className="text-right pb-2">Win Rate</th>
                </tr>
              </thead>
              <tbody>
                {data?.monthly_stats?.map((m: any) => (
                  <tr key={m.month} className="border-b border-surface-3/50 hover:bg-surface-2 transition-colors">
                    <td className="py-1.5 text-gray-300">{m.month_name}</td>
                    <td className={clsx('py-1.5 text-right font-mono', m.avg_return >= 0 ? 'text-bull' : 'text-bear')}>
                      {m.avg_return >= 0 ? '+' : ''}{m.avg_return.toFixed(3)}%
                    </td>
                    <td className="py-1.5 text-right text-gray-300 font-mono">
                      {(m.win_rate * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Pattern Finder */}
      {data?.patterns?.windows && Object.keys(data.patterns.windows).length > 0 && (
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Pattern Finder</h2>
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(data.patterns.windows).map(([days, info]: any) => (
              <div key={days} className="bg-surface-2 rounded-lg p-4">
                <h3 className="text-sm font-medium text-gray-300 mb-3">{days}-Day Window</h3>
                <div className="space-y-2">
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Best end date</span>
                    <span className="text-bull font-mono">{info.best?.end_date?.slice(0, 7)}</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Best return</span>
                    <span className="text-bull font-mono">+{info.best?.return_pct?.toFixed(2)}%</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Worst return</span>
                    <span className="text-bear font-mono">{info.worst?.return_pct?.toFixed(2)}%</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Avg return</span>
                    <span className={clsx('font-mono', info.avg_return >= 0 ? 'text-bull' : 'text-bear')}>
                      {info.avg_return >= 0 ? '+' : ''}{info.avg_return?.toFixed(3)}%
                    </span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">Win rate</span>
                    <span className="text-gray-300 font-mono">{(info.win_rate * 100).toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Custom Range Analysis */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">Custom Range Analysis</h2>
        <div className="flex items-center gap-3 mb-4">
          <input
            type="date"
            value={rangeStart}
            onChange={e => setRangeStart(e.target.value)}
            className="bg-surface-2 border border-surface-3 text-white text-sm rounded-lg px-3 py-2"
          />
          <span className="text-gray-500">to</span>
          <input
            type="date"
            value={rangeEnd}
            onChange={e => setRangeEnd(e.target.value)}
            className="bg-surface-2 border border-surface-3 text-white text-sm rounded-lg px-3 py-2"
          />
          <button
            onClick={loadRange}
            className="px-4 py-2 bg-accent text-white text-sm rounded-lg hover:bg-accent/80 transition-colors"
          >
            Analyze
          </button>
        </div>
        {rangeData && !rangeData.error && (
          <div className="grid grid-cols-4 gap-4">
            {[
              { label: 'Total Return', value: `${rangeData.total_return_pct >= 0 ? '+' : ''}${rangeData.total_return_pct?.toFixed(3)}%`, color: rangeData.total_return_pct >= 0 ? 'text-bull' : 'text-bear' },
              { label: 'Trading Days', value: rangeData.trading_days, color: 'text-white' },
              { label: 'Volatility', value: `${rangeData.volatility?.toFixed(4)}%`, color: 'text-white' },
              { label: 'Max Drawdown', value: `${rangeData.max_drawdown?.toFixed(3)}%`, color: 'text-bear' },
            ].map(({ label, value, color }) => (
              <div key={label} className="bg-surface-2 rounded-lg p-3">
                <p className="text-xs text-gray-500">{label}</p>
                <p className={clsx('text-lg font-bold font-mono mt-1', color)}>{value}</p>
              </div>
            ))}
          </div>
        )}
        {rangeData?.error && (
          <p className="text-red-400 text-sm">{rangeData.error}</p>
        )}
      </div>
    </div>
  )
}
