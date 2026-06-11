import { useEffect, useState } from 'react'
import { api } from '../api/client'
import clsx from 'clsx'

interface StatusData {
  checked_at: string
  prices: { last_update: string | null; pair_count: number; status: string }
  cot: { last_update: string | null; status: string }
  rates: { last_update: string | null; status: string }
}

export default function StatusBar() {
  const [status, setStatus] = useState<StatusData | null>(null)

  useEffect(() => {
    api.getStatus().then(setStatus).catch(() => {})
    const interval = setInterval(() => {
      api.getStatus().then(setStatus).catch(() => {})
    }, 60000)
    return () => clearInterval(interval)
  }, [])

  const dot = (s: string) => (
    <span
      className={clsx(
        'inline-block w-2 h-2 rounded-full',
        s === 'ok' ? 'bg-bull' : s === 'stale' ? 'bg-yellow-500' : 'bg-gray-500'
      )}
    />
  )

  if (!status) return null

  return (
    <div className="flex items-center gap-4 text-xs text-gray-400 px-4 py-1.5 bg-surface border-b border-surface-3">
      <span className="font-medium text-gray-300">Data Status:</span>
      <span className="flex items-center gap-1.5">
        {dot(status.prices.status)} Prices ({status.prices.pair_count} pairs)
        {status.prices.last_update && <span className="text-gray-500">· {status.prices.last_update}</span>}
      </span>
      <span className="flex items-center gap-1.5">
        {dot(status.cot.status)} COT
        {status.cot.last_update && <span className="text-gray-500">· {status.cot.last_update}</span>}
      </span>
      <span className="flex items-center gap-1.5">
        {dot(status.rates.status)} Rates
        {status.rates.last_update && <span className="text-gray-500">· {status.rates.last_update}</span>}
      </span>
    </div>
  )
}
