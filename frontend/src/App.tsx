import { useEffect, useState } from 'react'

function App() {
  const [backendStatus, setBackendStatus] = useState('checking')

  useEffect(() => {
    async function checkBackend() {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_URL}/health`
        )

        if (!response.ok) {
          throw new Error('Backend request failed')
        }

        const data = await response.json()

        if (data.status === 'ok') {
          setBackendStatus('connected')
        } else {
          setBackendStatus('disconnected')
        }
      } catch {
        setBackendStatus('disconnected')
      }
    }

    checkBackend()
  }, [])

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 p-6">
      <div className="w-full max-w-xl rounded-xl bg-white p-10 text-center shadow-md">
        <h1 className="mb-4 text-4xl font-bold text-blue-600">
          ProjectFlow
        </h1>

        <p className="mb-6 text-lg text-slate-600">
          AI-powered project and task management platform
        </p>

        <div className="mb-3 rounded-lg bg-green-50 p-4 text-green-700">
          Frontend setup successful
        </div>

        {backendStatus === 'checking' && (
          <div className="rounded-lg bg-yellow-50 p-4 text-yellow-700">
            Checking backend connection...
          </div>
        )}

        {backendStatus === 'connected' && (
          <div className="rounded-lg bg-green-50 p-4 text-green-700">
            Backend connected successfully
          </div>
        )}

        {backendStatus === 'disconnected' && (
          <div className="rounded-lg bg-red-50 p-4 text-red-700">
            Backend connection failed
          </div>
        )}

        <p className="mt-6 text-sm text-slate-500">
          ProjectFlow is currently under development.
        </p>
      </div>
    </main>
  )
}

export default App