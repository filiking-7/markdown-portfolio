import { useEffect, useState } from 'react'
import { api } from '../api/client'
import RefreshButton from '../components/RefreshButton'
import clsx from 'clsx'

function classifyColor(label: string) {
  if (label === 'Extreme Long') return 'text-emerald-400'
  if (label === 'Long') return 'text-green-400'
  if (label === 'Extreme Short') return 'text-red-400'
  if (label === 'Short') return 'text-orange-400'
  return 'text-gray-400'
}

export default function Overview() {
  const [cotOverview, setCotOverview] = useState<any>(null)
  const [rates, setRates] = useState<any>(null)
  const [status, setStatus] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  const loadData = async () => {
    setLoading(true)
    try {
      const [cot, ratesData, statusData] = await Promise.all([
        api.getCOTOverview(),
        api.getRates(),
        api.getStatus(),
      ])
      setCotOverview(cot)
      setRates(ratesData)
      setStatus(statusData)
    } catch (e) {
      console.error('Failed to load overview', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadData() }, [])

  const extremeCOT = cotOverview?.overview?.filter(
    (c: any) => c.classification === 'Extreme Long' || c.classification === 'Extreme Short'
  ).slice(0, 3) ?? []

  const upcomingMeetings = rates?.upcoming_meetings?.slice(0, 3) ?? []

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Overview</h1>
          <p className="text-sm text-gray-400 mt-1">Forex Dashboard · {new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</p>
        </div>
        <RefreshButton onRefreshed={loadData} />
      </div>

      {/* Status cards */}
      <div className="grid grid-cols-3 gap-4">
        {[
          { label: 'Prices', data: status?.prices, unit: `${status?.prices?.pair_count ?? 0} pairs` },
          { label: 'COT Data', data: status?.cot, unit: 'CFTC weekly' },
          { label: 'Rates', data: status?.rates, unit: '8 central banks' },
        ].map(({ label, data, unit }) => (
          <div key={label} className="bg-surface rounded-xl p-4 border border-surface-3">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-300">{label}</span>
              <span className={clsx(
                'text-xs px-2 py-0.5 rounded-full',
                data?.status === 'ok' ? 'bg-bull/20 text-bull' :
                data?.status === 'stale' ? 'bg-yellow-500/20 text-yellow-400' :
                'bg-gray-500/20 text-gray-400'
              )}>
                {data?.status ?? 'unknown'}
              </span>
            </div>
            <p className="text-xs text-gray-500">{unit}</p>
            {data?.last_update && (
              <p className="text-xs text-gray-600 mt-1">Updated: {data.last_update}</p>
            )}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* Extreme COT Positions */}
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">Extreme COT Positions</h2>
          {loading ? (
            <div className="text-gray-500 text-sm py-4 text-center">Loading...</div>
          ) : extremeCOT.length === 0 ? (
            <div className="text-gray-500 text-sm py-4 text-center">No extreme positions found</div>
          ) : (
            <div className="space-y-3">
              {extremeCOT.map((item: any) => (
                <div key={item.currency} className="flex items-center justify-between p-3 bg-surface-2 rounded-lg">
                  <div>
                    <span className="font-mono font-bold text-white">{item.currency}</span>
                    <p className={clsx('text-sm font-medium mt-0.5', classifyColor(item.classification))}>
                      {item.classification}
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold text-white">
                      {item.current_index !== null ? `${item.current_index.toFixed(1)}` : 'N/A'}
                    </div>
                    <div className="text-xs text-gray-500">COT Index</div>
                  </div>
                </div>
              ))}
            </div>
          )}
          {!loading && cotOverview?.overview && (
            <div className="mt-4 pt-4 border-t border-surface-3">
              <p className="text-xs text-gray-500">
                Data as of: {cotOverview.data_updated_at ?? 'N/A'}
              </p>
            </div>
          )}
        </div>

        {/* All COT Summary */}
        <div className="bg-surface rounded-xl p-5 border border-surface-3">
          <h2 className="text-base font-semibold text-white mb-4">COT Summary</h2>
          {loading ? (
            <div className="text-gray-500 text-sm py-4 text-center">Loading...</div>
          ) : (
            <div className="space-y-2">
              {cotOverview?.overview?.map((item: any) => (
                <div key={item.currency} className="flex items-center justify-between py-1.5 border-b border-surface-3 last:border-0">
                  <span className="font-mono text-sm font-medium text-gray-200 w-10">{item.currency}</span>
                  <div className="flex-1 mx-3">
                    {item.current_index !== null ? (
                      <div className="relative h-1.5 bg-surface-3 rounded-full">
                        <div
                          className={clsx(
                            'absolute top-0 left-0 h-full rounded-full',
                            item.current_index > 60 ? 'bg-bull' : item.current_index < 40 ? 'bg-bear' : 'bg-yellow-500'
                          )}
                          style={{ width: `${Math.min(100, Math.max(0, item.current_index))}%` }}
                        />
                      </div>
                    ) : (
                      <div className="h-1.5 bg-surface-3 rounded-full" />
                    )}
                  </div>
                  <span className={clsx('text-xs font-medium w-24 text-right', classifyColor(item.classification))}>
                    {item.classification}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Upcoming Rate Decisions */}
      <div className="bg-surface rounded-xl p-5 border border-surface-3">
        <h2 className="text-base font-semibold text-white mb-4">Next Rate Decisions</h2>
        {loading ? (
          <div className="text-gray-500 text-sm py-4 text-center">Loading...</div>
        ) : upcomingMeetings.length === 0 ? (
          <div className="text-gray-500 text-sm py-4 text-center">No upcoming meetings found</div>
        ) : (
          <div className="grid grid-cols-3 gap-4">
            {upcomingMeetings.map((meeting: any, i: number) => {
              const rateInfo = rates?.rates?.find((r: any) => r.currency === meeting.currency)
              return (
                <div key={i} className="bg-surface-2 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-medium text-white">{meeting.bank}</span>
                    <span className="font-mono text-xs bg-surface-3 px-2 py-0.5 rounded text-gray-300">{meeting.currency}</span>
                  </div>
                  <p className="text-sm text-accent">{meeting.date}</p>
                  <p className="text-xs text-gray-500 mt-1">{meeting.type}</p>
                  {rateInfo?.current_rate !== undefined && (
                    <p className="text-lg font-bold text-white mt-2">
                      {rateInfo.current_rate.toFixed(2)}%
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
