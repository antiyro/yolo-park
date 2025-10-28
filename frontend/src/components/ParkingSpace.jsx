import React, { useRef, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

/**
 * Individual parking space with smooth color transitions.
 */
function ParkingSpace({ position, occupied, id, onClick }) {
  const meshRef = useRef()
  const targetColor = useRef(new THREE.Color())
  const currentColor = useRef(new THREE.Color(occupied ? '#FF3333' : '#33FF33'))
  
  // Update target color when occupancy changes
  useMemo(() => {
    targetColor.current.set(occupied ? '#FF3333' : '#33FF33')
  }, [occupied])
  
  // Smooth color transitions using lerp
  useFrame((state, delta) => {
    if (!meshRef.current) return
    
    // Interpolate color smoothly
    currentColor.current.lerp(targetColor.current, delta * 5)
    meshRef.current.material.color.copy(currentColor.current)
    
    // Subtle hover animation
    const time = state.clock.getElapsedTime()
    meshRef.current.position.y = position[1] + Math.sin(time * 2 + id) * 0.01
  })
  
  return (
    <mesh
      ref={meshRef}
      position={position}
      onClick={() => onClick && onClick(id)}
      castShadow
      receiveShadow
    >
      {/* Standard parking space: 2.5m x 5m x 0.15m */}
      <boxGeometry args={[2.5, 0.15, 5]} />
      <meshStandardMaterial 
        roughness={0.8} 
        metalness={0.2}
        emissive={currentColor.current}
        emissiveIntensity={0.2}
      />
    </mesh>
  )
}

export default ParkingSpace

