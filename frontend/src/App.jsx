import React, { useMemo } from 'react'
import ParkingVisualization from './components/ParkingVisualization'
import StatusOverlay from './components/StatusOverlay'
import useParkingWebSocket from './hooks/useParkingWebSocket'

function App() {
  const { spaces, connectionStatus, lotInfo } = useParkingWebSocket(
    'ws://localhost:8000/ws/lot_001'
  )

  const summary = useMemo(() => ({
    total: spaces.length,
    occupied: spaces.filter(s => s.occupied).length,
    available: spaces.filter(s => !s.occupied).length
  }), [spaces])

  return (
    <div style={{ width: '100vw', height: '100vh', position: 'relative' }}>
      <StatusOverlay
        summary={summary}
        connectionStatus={connectionStatus}
        lotName={lotInfo?.name || 'Loading...'}
      />
      
      <ParkingVisualization spaces={spaces} />
    </div>
  )
}

export default App

