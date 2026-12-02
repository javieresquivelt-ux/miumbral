import { useState, useEffect, useCallback } from 'react'
import { apiFetch } from './api/client'
import ParkingStatsHeader from './components/ParkingStatsHeader'
import ActiveVisitsTable from './components/ActiveVisitsTable'
import MaintenanceModal from './components/MaintenanceModal'

export default function App() {
  const [status, setStatus] = useState(null)
  const [visits, setVisits] = useState([])
  const [error, setError] = useState(null)
  const [showMaintenance, setShowMaintenance] = useState(false)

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

  const handleMaintenanceSaved = () => {
    setShowMaintenance(false)
    loadData()
  }

  return (
    <div>
      {error && <div className="banner-error">Error: {error}</div>}
      <ParkingStatsHeader status={status} onMaintenance={() => setShowMaintenance(true)} />
      <ActiveVisitsTable visits={visits} onCheckout={handleCheckout} />
      {showMaintenance && (
        <MaintenanceModal onClose={() => setShowMaintenance(false)} onSaved={handleMaintenanceSaved} />
      )}
    </div>
  )
}
