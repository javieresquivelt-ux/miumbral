import { useState, useEffect } from 'react'
import { apiFetch } from '../api/client'

export default function MaintenanceModal({ onClose, onSaved }) {
  const [blocks, setBlocks] = useState([])
  const [cantidad, setCantidad] = useState('')
  const [motivo, setMotivo] = useState('')
  const [error, setError] = useState(null)

  const loadBlocks = async () => {
    try {
      const data = await apiFetch('/api/v1/parking/blocks/')
      setBlocks(data)
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => {
    loadBlocks()
  }, [])

  useEffect(() => {
    const handler = () => onClose()
    window.addEventListener('miumbral:esc', handler)
    return () => window.removeEventListener('miumbral:esc', handler)
  }, [onClose])

  const crear = async () => {
    try {
      await apiFetch('/api/v1/parking/blocks/', {
        method: 'POST',
        body: JSON.stringify({ cantidad_bloqueada: Number(cantidad), motivo }),
      })
      setCantidad('')
      setMotivo('')
      await loadBlocks()
    } catch (e) {
      setError(e.message)
    }
  }

  const liberar = async (id) => {
    try {
      await apiFetch(`/api/v1/parking/blocks/${id}/`, {
        method: 'PATCH',
        body: JSON.stringify({ activo: false }),
      })
      await loadBlocks()
      if (onSaved) onSaved()
    } catch (e) {
      setError(e.message)
    }
  }

  const activos = blocks.filter((b) => b.activo)

  return (
    <div className="modal-backdrop">
      <div className="modal">
        <div className="modal-header">
          <h2>Bloqueos por mantención</h2>
          <button onClick={onClose} aria-label="Cerrar">✕</button>
        </div>
        {error && <div className="banner-error">{error}</div>}
        <div className="modal-body">
          <div className="row">
            <input
              type="number"
              min="1"
              value={cantidad}
              onChange={(e) => setCantidad(e.target.value)}
              placeholder="Cupos a bloquear"
            />
            <input
              type="text"
              value={motivo}
              onChange={(e) => setMotivo(e.target.value)}
              placeholder="Motivo"
            />
            <button onClick={crear} disabled={!cantidad || !motivo}>Bloquear</button>
          </div>
          <ul className="block-list">
            {activos.map((b) => (
              <li key={b.id}>
                <span>{b.cantidad_bloqueada} cupos — {b.motivo}</span>
                <button onClick={() => liberar(b.id)}>Liberar</button>
              </li>
            ))}
            {activos.length === 0 && <li className="empty">Sin bloqueos activos.</li>}
          </ul>
        </div>
      </div>
    </div>
  )
}
