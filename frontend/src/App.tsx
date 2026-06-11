import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import StatusBar from './components/StatusBar'
import Overview from './pages/Overview'
import Seasonality from './pages/Seasonality'
import COT from './pages/COT'
import Rates from './pages/Rates'

export default function App() {
  return (
    <div className="flex h-screen bg-gray-950 overflow-hidden">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <StatusBar />
        <main className="flex-1 overflow-y-auto scrollbar-thin p-6">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/seasonality" element={<Seasonality />} />
            <Route path="/cot" element={<COT />} />
            <Route path="/rates" element={<Rates />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
