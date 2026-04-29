import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'
import { Toaster } from 'react-hot-toast'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
    <Toaster
      position="bottom-right"
      toastOptions={{
        style: {
          background: 'rgba(20,22,40,0.95)',
          color: '#e8eaf2',
          border: '1px solid rgba(255,255,255,0.1)',
          borderRadius: '10px',
          backdropFilter: 'blur(12px)',
          fontFamily: 'Inter, sans-serif',
          fontSize: '0.9rem',
        },
        success: { iconTheme: { primary: '#00c98b', secondary: '#fff' } },
        error:   { iconTheme: { primary: '#ff5e57', secondary: '#fff' } },
      }}
    />
  </React.StrictMode>
)
