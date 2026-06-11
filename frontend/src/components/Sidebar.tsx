import { NavLink } from 'react-router-dom'
import clsx from 'clsx'

const navItems = [
  { path: '/', label: 'Overview', icon: '⊞' },
  { path: '/seasonality', label: 'Seasonality', icon: '📈' },
  { path: '/cot', label: 'COT', icon: '📊' },
  { path: '/rates', label: 'Rates', icon: '🏦' },
]

export default function Sidebar() {
  return (
    <aside className="w-56 min-h-screen bg-surface flex flex-col border-r border-surface-3">
      {/* Logo */}
      <div className="px-5 py-4 border-b border-surface-3">
        <div className="flex items-center gap-2">
          <span className="text-accent text-2xl font-bold">₣X</span>
          <div>
            <div className="text-white font-semibold text-sm leading-tight">Forex</div>
            <div className="text-gray-400 text-xs">Dashboard</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map(({ path, label, icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === '/'}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-accent/20 text-accent'
                  : 'text-gray-400 hover:text-gray-100 hover:bg-surface-2'
              )
            }
          >
            <span className="text-base">{icon}</span>
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-5 py-3 border-t border-surface-3">
        <p className="text-xs text-gray-500">v1.0.0 · Local</p>
      </div>
    </aside>
  )
}
