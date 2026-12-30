import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// Remove tracking parameters from the browser URL.
const currentUrl = new URL(window.location.href)

const trackingParameters = [
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
]

let urlChanged = false

trackingParameters.forEach((parameter) => {
  if (currentUrl.searchParams.has(parameter)) {
    currentUrl.searchParams.delete(parameter)
    urlChanged = true
  }
})

if (urlChanged) {
  window.history.replaceState(
    window.history.state,
    '',
    `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)