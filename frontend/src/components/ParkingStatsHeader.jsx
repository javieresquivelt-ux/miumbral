export default function ParkingStatsHeader({ status, onMaintenance }) {
  if (!status) return <div className="panel">Cargando estado de estacionamientos…</div>

  const cards = [
    { label: 'Totales', value: status.capacidad_total },
    { label: 'Operativos', value: status.capacidad_operativa },
    { label: 'Ocupados', value: status.ocupados_actuales },
    { label: 'Libres', value: status.cupos_libres },
  ]

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>Estacionamientos de visita</h2>
        <button onClick={onMaintenance}>Ajustar mantención</button>
      </div>
      <div className="stats-cards">
        {cards.map((card) => (
          <div key={card.label} className="stat-card">
            <span className="stat-label">{card.label}</span>
            <span className="stat-value">{card.value}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
