const ICONS = {
  slate: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M3 9h18M9 21V9" />
    </svg>
  ),
  sky: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
    </svg>
  ),
  amber: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 16l-2 4h18l-2-4M7 16l5-8 5 8H7zM12 8V4" />
    </svg>
  ),
  emerald: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M8 12l3 3 5-6" />
    </svg>
  ),
}

export default function ParkingStatsHeader({ status }) {
  if (!status) return <div className="panel">Cargando estado de estacionamientos…</div>

  const ocupacion = status.capacidad_operativa > 0
    ? Math.round((status.ocupados_actuales / status.capacidad_operativa) * 100)
    : 0

  let progressClass = ''
  if (ocupacion >= 80) progressClass = 'danger'
  else if (ocupacion >= 60) progressClass = 'warn'

  const cards = [
    { key: 'slate', label: 'Totales', value: status.capacidad_total },
    { key: 'sky', label: 'Operativos', value: status.capacidad_operativa },
    { key: 'amber', label: 'Ocupados', value: status.ocupados_actuales },
    { key: 'emerald', label: 'Libres', value: status.cupos_libres },
  ]

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>Estacionamientos de visita</h2>
      </div>

      <div className="stats-cards">
        {cards.map((card) => (
          <div key={card.label} className="kpi-card">
            <span className={`kpi-icon ${card.key}`}>{ICONS[card.key]}</span>
            <div>
              <span className="kpi-label">{card.label}</span>
              <span className="kpi-value">{card.value}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="progress">
        <div className={`progress-bar ${progressClass}`} style={{ width: `${ocupacion}%` }} />
      </div>
      <div className="progress-caption">
        <span>Ocupación operativa</span>
        <span>{ocupacion}%</span>
      </div>
    </div>
  )
}
