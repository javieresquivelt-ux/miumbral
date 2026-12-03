import { useState, useEffect, useCallback } from 'react'
import { apiFetch } from './api/client'
import ParkingStatsHeader from './components/ParkingStatsHeader'
import ActiveVisitsTable from './components/ActiveVisitsTable'

export default function App() {
  const [status, setStatus] = useState(null)
  const [visits, setVisits] = useState([])
  const [error, setError] = useState(null)

  const loadData = useCallback(async () => {
    try {
      const [statusData, visitsData] = await Promise.all([
        apiFetch('/api/v1/parking/status/'),
        apiFetch('/api/v1/visits/active/'),
      ])
      setStatus(statusData)
      setVisits(visitsData)
      setError(null)
    } catch (e) {
      setError(e.message)
    }
  }, [])

  useEffect(() => {
    loadData()
    const id = setInterval(loadData, 5000)
    return () => clearInterval(id)
  }, [loadData])

  const handleCheckout = async (id) => {
    try {
      await apiFetch(`/api/v1/visits/${id}/checkout/`, { method: 'POST' })
      await loadData()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div>
      {error && <div className="banner-error">Error: {error}</div>}
      <ParkingStatsHeader status={status} />
      <ActiveVisitsTable visits={visits} onCheckout={handleCheckout} />
    </div>
  )
}
