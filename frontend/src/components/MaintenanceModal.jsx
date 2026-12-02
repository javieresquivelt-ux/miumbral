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
          <button className="btn btn-ghost" onClick={onClose} aria-label="Cerrar">
            <svg className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
              <path d="M6.28 5.22a.75.75 0 0 0-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 1 0 1.06 1.06L10 11.06l3.72 3.72a.75.75 0 1 0 1.06-1.06L11.06 10l3.72-3.72a.75.75 0 0 0-1.06-1.06L10 8.94 6.28 5.22Z" />
            </svg>
          </button>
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
            <button className="btn btn-primary" onClick={crear} disabled={!cantidad || !motivo}>Bloquear</button>
          </div>

          <ul className="block-list">
            {activos.map((b) => (
              <li key={b.id}>
                <span>
                  <span className="chip chip-amber">{b.cantidad_bloqueada} cupos</span>{' '}
                  <span className="text-sm text-slate-600 dark:text-slate-300">{b.motivo}</span>
                </span>
                <button className="btn btn-ghost" onClick={() => liberar(b.id)}>Liberar</button>
              </li>
            ))}
            {activos.length === 0 && <li className="empty">Sin bloqueos activos.</li>}
          </ul>
        </div>
      </div>
    </div>
  )
}
