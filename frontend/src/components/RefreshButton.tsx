import { useState } from 'react'
import { api } from '../api/client'
import clsx from 'clsx'

interface Props {
  module?: string
  onRefreshed?: () => void
  size?: 'sm' | 'md'
}

export default function RefreshButton({ module = 'all', onRefreshed, size = 'md' }: Props) {
  const [loading, setLoading] = useState(false)
  const [done, setDone] = useState(false)

  const handleRefresh = async () => {
    setLoading(true)
    setDone(false)
    try {
      await api.refresh(module)
      setDone(true)
      onRefreshed?.()
      setTimeout(() => setDone(false), 3000)
    } catch (e) {
      // ignore
    } finally {
      setLoading(false)
    }
  }

  return (
    <button
      onClick={handleRefresh}
      disabled={loading}
      className={clsx(
        'flex items-center gap-1.5 rounded-lg font-medium transition-colors',
        size === 'sm' ? 'px-2.5 py-1.5 text-xs' : 'px-3 py-2 text-sm',
        done
          ? 'bg-bull/20 text-bull'
          : 'bg-surface-2 text-gray-300 hover:bg-surface-3 hover:text-white',
        loading && 'opacity-60 cursor-not-allowed'
      )}
    >
      <span className={clsx(loading && 'animate-spin')}>↻</span>
      {loading ? 'Refreshing...' : done ? 'Done!' : 'Refresh'}
    </button>
  )
}
