import { useState } from 'react'
import CountdownBadge from './CountdownBadge'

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
        <input
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filtrar por nombre / RUT / depto / patente"
        />
      </div>
      <table className="table">
        <thead>
          <tr>
            <th>Visitante</th>
            <th>RUT</th>
            <th>Depto</th>
            <th>Autorización</th>
            <th>Estacionamiento</th>
            <th>Tiempo restante</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((v) => (
            <tr key={v.id}>
              <td>{v.nombre_visitante}</td>
              <td>{v.rut_documento}</td>
              <td>{v.unidad_label}</td>
              <td>{v.estado_autorizacion}</td>
              <td>
                {v.estacionamiento
                  ? `${v.estacionamiento.patente}${v.estacionamiento.numero_box ? ' · ' + v.estacionamiento.numero_box : ''}`
                  : '—'}
              </td>
              <td>
                {v.estacionamiento ? (
                  <CountdownBadge
                    horaLimite={v.estacionamiento.hora_limite}
                    excedido={v.estacionamiento.tiempo_excedido}
                  />
                ) : (
                  '—'
                )}
              </td>
              <td>
                <button onClick={() => onCheckout(v.id)}>Salida</button>
              </td>
            </tr>
          ))}
          {rows.length === 0 && (
            <tr>
              <td colSpan="7" className="empty">
                Sin visitas activas.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  )
}
