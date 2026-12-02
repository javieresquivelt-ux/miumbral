function getCookie(name) {
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) return parts.pop().split(';').shift()
  return null
}

export async function apiFetch(url, options = {}) {
  const method = (options.method || 'GET').toUpperCase()
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }

  if (['POST', 'PATCH', 'PUT', 'DELETE'].includes(method)) {
    const csrf = getCookie('csrftoken') || document.querySelector('meta[name="csrf-token"]')?.content
    if (csrf) headers['X-CSRFToken'] = csrf
  }

  const response = await fetch(url, { ...options, method, headers, credentials: 'same-origin' })
  if (!response.ok) {
    let detail = `HTTP ${response.status}`
    try {
      const data = await response.json()
      if (data && data.detail) detail = data.detail
    } catch (e) {
      // respuesta sin cuerpo JSON
    }
    throw new Error(detail)
  }
  return response.json()
}
