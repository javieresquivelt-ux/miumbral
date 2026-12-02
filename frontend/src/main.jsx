import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import './index.css'

const container = document.getElementById('react-parking-console')
createRoot(container).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
