import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

// StrictMode disabled to prevent WebSocket double-connections in Terminal and VNC
createRoot(document.getElementById('root')).render(
  <App />
)
