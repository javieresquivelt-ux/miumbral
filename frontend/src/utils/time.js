export function msUntil(iso) {
  return new Date(iso).getTime() - Date.now()
}

export function formatCountdown(ms) {
  if (ms <= 0) return 'EXCEDIDO'
  const total = Math.floor(ms / 1000)
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  return `${h}h ${String(m).padStart(2, '0')}m ${String(s).padStart(2, '0')}s`
}
