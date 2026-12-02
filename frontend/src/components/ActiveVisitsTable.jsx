import { useState } from 'react'
import CountdownBadge from './CountdownBadge'

function chipAutorizacion(estado) {
  switch (estado) {
    case 'AUTORIZADO_LLAMADA':
      return { label: 'Llamada OK', className: 'chip-emerald' }
    case 'PRE_AUTORIZADO':
      return { label: 'Pre-autorizado', className: 'chip-sky' }
    case 'PENDIENTE':
      return { label: 'Pendiente', className: 'chip-amber' }
    case 'RECHAZADO':
      return { label: 'Rechazado', className: 'chip-red' }
    default:
      return { label: estado || '—', className: 'chip-slate' }
  }
}

export default function ActiveVisitsTable({ visits, onCheckout }) {
  const [filter, setFilter] = useState('')
  const query = filter.toLowerCase()

  const rows = visits.filter((v) => {
    if (!query) return true
    const patente = (v.estacionamiento && v.estacionamiento.patente) || ''
    return (
      (v.nombre_visitante || '').toLowerCase().includes(query) ||
      (v.rut_documento || '').toLowerCase().includes(query) ||
      (v.unidad_label || '').toLowerCase().includes(query) ||
      patente.toLowerCase().includes(query)
    )
  })

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>Visitas activas</h2>
        <div className="search">
          <span className="search-icon">
            <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M9 3.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11ZM2 9a7 7 0 1 1 12.45 4.4l3.58 3.58a.75.75 0 1 1-1.06 1.06l-3.58-3.58A7 7 0 0 1 2 9Z" clipRule="evenodd" />
            </svg>
          </span>
          <input
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Buscar por nombre, RUT, depto o patente"
          />
        </div>
      </div>

      <table className="table">
        <thead>
          <tr>
            <th>Visitante</th>
            <th>RUT</th>
            <th>Depto</th>
            <th>Autorización</th>
            <th>Estacionamiento</th>
            <th>Tiempo</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((v) => {
            const chip = chipAutorizacion(v.estado_autorizacion)
            return (
              <tr key={v.id}>
                <td className="font-medium">{v.nombre_visitante}</td>
                <td className="text-slate-500 dark:text-slate-400">{v.rut_documento}</td>
                <td>{v.unidad_label}</td>
                <td><span className={`chip ${chip.className}`}>{chip.label}</span></td>
                <td>
                  {v.estacionamiento ? (
                    <span className="plate">{v.estacionamiento.patente}</span>
                  ) : (
                    <span className="text-slate-400 dark:text-slate-500">—</span>
                  )}
                </td>
                <td>
                  {v.estacionamiento ? (
                    <CountdownBadge
                      horaLimite={v.estacionamiento.hora_limite}
                      excedido={v.estacionamiento.tiempo_excedido}
                    />
                  ) : (
                    <span className="text-slate-400 dark:text-slate-500">—</span>
                  )}
                </td>
                <td>
                  <button className="btn btn-secondary" onClick={() => onCheckout(v.id)}>
                    <svg className="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M3 10h11M10 5l5 5-5 5" />
                    </svg>
                    Salida
                  </button>
                </td>
              </tr>
            )
          })}
          {rows.length === 0 && (
            <tr>
              <td colSpan="7" className="empty">Sin visitas activas.</td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
