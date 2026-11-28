import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { clearPersistedSession, setAuthToken } from './lib/api'
import './index.css'

// Hard rule: every fresh load opens login — never restore marketplace session
clearPersistedSession()
setAuthToken(null)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
