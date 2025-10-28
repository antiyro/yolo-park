import React from 'react'

/**
 * Status overlay showing parking statistics and connection status.
 */
function StatusOverlay({ summary, connectionStatus, lotName }) {
  const statusColor = {
    connected: '#33FF33',
    connecting: '#FFAA33',
    disconnected: '#FF3333',
    error: '#FF3333'
  }[connectionStatus] || '#888888'

  const statusText = {
    connected: 'Connected',
    connecting: 'Connecting...',
    disconnected: 'Disconnected',
    error: 'Connection Error'
  }[connectionStatus] || 'Unknown'

  return (
    <div style={{
      position: 'absolute',
      top: 20,
      left: 20,
      background: 'rgba(0, 0, 0, 0.8)',
      color: 'white',
      padding: '20px',
      borderRadius: '12px',
      zIndex: 1000,
      minWidth: '250px',
      fontFamily: 'monospace',
      backdropFilter: 'blur(10px)',
      border: '1px solid rgba(255, 255, 255, 0.1)',
      boxShadow: '0 8px 32px rgba(0, 0, 0, 0.4)'
    }}>
      <h2 style={{ 
        margin: '0 0 15px 0', 
        fontSize: '20px',
        fontWeight: 'bold',
        borderBottom: '2px solid rgba(255, 255, 255, 0.2)',
        paddingBottom: '10px'
      }}>
        {lotName}
      </h2>
      
      <div style={{ marginBottom: '15px' }}>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          marginBottom: '8px',
          fontSize: '16px'
        }}>
          <span>Available:</span>
          <span style={{ 
            color: '#33FF33', 
            fontWeight: 'bold',
            fontSize: '18px'
          }}>
            {summary.available}
          </span>
        </div>
        
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          marginBottom: '8px',
          fontSize: '16px'
        }}>
          <span>Occupied:</span>
          <span style={{ 
            color: '#FF3333', 
            fontWeight: 'bold',
            fontSize: '18px'
          }}>
            {summary.occupied}
          </span>
        </div>
        
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between',
          fontSize: '16px',
          color: '#AAAAAA'
        }}>
          <span>Total:</span>
          <span style={{ fontWeight: 'bold' }}>{summary.total}</span>
        </div>
      </div>

      <div style={{
        borderTop: '1px solid rgba(255, 255, 255, 0.2)',
        paddingTop: '12px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <span style={{ fontSize: '14px' }}>Status:</span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{
            width: '10px',
            height: '10px',
            borderRadius: '50%',
            backgroundColor: statusColor,
            boxShadow: `0 0 10px ${statusColor}`,
            animation: connectionStatus === 'connecting' ? 'pulse 1.5s infinite' : 'none'
          }} />
          <span style={{ 
            color: statusColor,
            fontSize: '14px',
            fontWeight: 'bold'
          }}>
            {statusText}
          </span>
        </div>
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  )
}

export default StatusOverlay

