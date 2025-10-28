import { useState, useEffect, useRef } from 'react'

/**
 * Custom hook for WebSocket connection to parking backend.
 * 
 * @param {string} serverUrl - WebSocket URL (e.g., 'ws://localhost:8000/ws/lot_001')
 * @returns {Object} { spaces, connectionStatus, lotInfo }
 */
function useParkingWebSocket(serverUrl) {
  const [spaces, setSpaces] = useState([])
  const [connectionStatus, setConnectionStatus] = useState('connecting')
  const [lotInfo, setLotInfo] = useState(null)
  const wsRef = useRef(null)
  const reconnectTimeoutRef = useRef(null)

  useEffect(() => {
    let isCleanup = false

    const connect = () => {
      if (isCleanup) return

      try {
        const ws = new WebSocket(serverUrl)
        wsRef.current = ws

        ws.onopen = () => {
          console.log('Connected to parking server')
          setConnectionStatus('connected')
        }

        ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data)
            
            if (message.type === 'initial_state' || message.type === 'parking_full_state') {
              // Full state update
              const data = message.data
              setLotInfo({
                id: data.id,
                name: data.name,
                timestamp: data.timestamp
              })
              setSpaces(data.spaces || [])
            } else if (message.type === 'parking_update') {
              // Incremental update
              const data = message.data
              if (data.changes) {
                setSpaces(prevSpaces => {
                  const updated = [...prevSpaces]
                  data.changes.forEach(change => {
                    const index = updated.findIndex(s => s.id === change.space_id)
                    if (index !== -1) {
                      updated[index] = {
                        ...updated[index],
                        occupied: change.occupied,
                        confidence: change.confidence
                      }
                    }
                  })
                  return updated
                })
              }
            }
          } catch (error) {
            console.error('Error parsing WebSocket message:', error)
          }
        }

        ws.onerror = (error) => {
          console.error('WebSocket error:', error)
          setConnectionStatus('error')
        }

        ws.onclose = () => {
          console.log('Disconnected from parking server')
          setConnectionStatus('disconnected')
          wsRef.current = null

          // Attempt reconnection after 5 seconds
          if (!isCleanup) {
            reconnectTimeoutRef.current = setTimeout(() => {
              console.log('Attempting to reconnect...')
              setConnectionStatus('connecting')
              connect()
            }, 5000)
          }
        }
      } catch (error) {
        console.error('Failed to create WebSocket:', error)
        setConnectionStatus('error')
      }
    }

    connect()

    // Cleanup function
    return () => {
      isCleanup = true
      
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [serverUrl])

  return { spaces, connectionStatus, lotInfo }
}

export default useParkingWebSocket

