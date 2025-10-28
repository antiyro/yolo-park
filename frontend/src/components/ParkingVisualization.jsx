import React from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, Sky, Grid } from '@react-three/drei'
import ParkingSpace from './ParkingSpace'

/**
 * Ground plane component.
 */
function Ground() {
  return (
    <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow position={[0, -0.2, 0]}>
      <planeGeometry args={[100, 100]} />
      <meshStandardMaterial color="#2a2a2a" roughness={0.9} />
    </mesh>
  )
}

/**
 * Parking lot renderer with all spaces.
 */
function ParkingLot({ spaces, onSpaceClick }) {
  return (
    <group>
      {spaces.map(space => (
        <ParkingSpace
          key={space.id}
          position={[space.x || 0, 0, space.z || 0]}
          occupied={space.occupied}
          id={space.id}
          onClick={onSpaceClick}
        />
      ))}
    </group>
  )
}

/**
 * Main 3D visualization component.
 */
function ParkingVisualization({ spaces }) {
  const handleSpaceClick = (spaceId) => {
    console.log('Clicked space:', spaceId)
  }

  return (
    <Canvas
      camera={{ position: [25, 20, 25], fov: 50 }}
      shadows
      gl={{
        antialias: true,
        alpha: false,
        powerPreference: 'high-performance'
      }}
      onCreated={({ gl }) => {
        // Cap pixel ratio for performance
        gl.setPixelRatio(Math.min(window.devicePixelRatio, 2))
      }}
    >
      {/* Sky */}
      <Sky
        distance={450000}
        sunPosition={[100, 20, 100]}
        inclination={0.6}
        azimuth={0.25}
      />
      
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <directionalLight
        position={[20, 30, 20]}
        intensity={0.8}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-far={100}
        shadow-camera-left={-50}
        shadow-camera-right={50}
        shadow-camera-top={50}
        shadow-camera-bottom={-50}
      />
      <hemisphereLight
        color="#ffffff"
        groundColor="#444444"
        intensity={0.3}
      />
      
      {/* Scene */}
      <Ground />
      <Grid
        args={[100, 100]}
        cellSize={5}
        cellThickness={0.5}
        cellColor="#444444"
        sectionSize={10}
        sectionThickness={1}
        sectionColor="#666666"
        fadeDistance={80}
        fadeStrength={1}
        position={[0, -0.19, 0]}
      />
      
      <ParkingLot spaces={spaces} onSpaceClick={handleSpaceClick} />
      
      {/* Camera controls */}
      <OrbitControls
        maxPolarAngle={Math.PI / 2.2}
        minDistance={10}
        maxDistance={80}
        enableDamping
        dampingFactor={0.05}
      />
    </Canvas>
  )
}

export default ParkingVisualization

