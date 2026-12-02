import { useState, useEffect } from 'react'
import { msUntil, formatCountdown } from '../utils/time'

export default function CountdownBadge({ horaLimite, excedido }) {
  const [now, setNow] = useState(Date.now())

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(id)
  }, [])

  const ms = msUntil(horaLimite)
  const isExcedido = excedido || ms <= 0
  let className = 'badge badge-green'
  if (ms <= 30 * 60 * 1000 && ms > 0) className = 'badge badge-yellow'
  if (isExcedido) className = 'badge badge-red'

  return (
    <span className={className}>
      {isExcedido ? 'Excedido' : formatCountdown(ms)}
    </span>
  )
}
