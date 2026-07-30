import { Canvas, useFrame } from '@react-three/fiber'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { useAppStore } from '../store/useAppStore'
import type { NodeName } from '../types'

const NODES: Record<NodeName, { position: THREE.Vector3; color: string; label: string }> = {
  planner: { position: new THREE.Vector3(0, 0.4, 0), color: '#818cf8', label: 'Planner' },
  research: { position: new THREE.Vector3(-2.6, 1.8, 0), color: '#38bdf8', label: 'Research' },
  code: { position: new THREE.Vector3(2.6, 1.8, 0), color: '#fbbf24', label: 'Code' },
  review: { position: new THREE.Vector3(2.6, -0.9, 0), color: '#34d399', label: 'Review' },
  synthesizer: { position: new THREE.Vector3(0, -2.3, 0), color: '#f472b6', label: 'Report' },
}

const EDGES: { a: NodeName; b: NodeName }[] = [
  { a: 'planner', b: 'research' },
  { a: 'planner', b: 'code' },
  { a: 'code', b: 'review' },
  { a: 'review', b: 'planner' },
  { a: 'planner', b: 'synthesizer' },
]

const LABEL_POSITIONS: Record<NodeName, string> = {
  planner: 'left-1/2 top-1/2 -translate-x-1/2 translate-y-3',
  research: 'left-[10%] top-[16%]',
  code: 'right-[8%] top-[16%]',
  review: 'right-[8%] top-[68%]',
  synthesizer: 'left-1/2 top-[92%] -translate-x-1/2',
}

function Node({ name }: { name: NodeName }) {
  const meta = NODES[name]
  const meshRef = useRef<THREE.Mesh>(null)
  const activeNode = useAppStore((s) => s.activeNode)
  const activeKey = useAppStore((s) => s.activeKey)
  const flashUntil = useRef(0)
  const lastKeySeen = useRef(0)

  useEffect(() => {
    if (activeNode === name && activeKey !== lastKeySeen.current) {
      lastKeySeen.current = activeKey
      flashUntil.current = performance.now() + 700
    }
  }, [activeNode, activeKey, name])

  useFrame(({ clock }) => {
    const mesh = meshRef.current
    if (!mesh) return
    const t = clock.getElapsedTime()
    const breathing = 1 + Math.sin(t * 1.3 + meta.position.x) * 0.05
    const flashing = performance.now() < flashUntil.current
    mesh.scale.setScalar(flashing ? 1.35 : breathing)
    const material = mesh.material as THREE.MeshStandardMaterial
    material.emissiveIntensity = flashing ? 1.6 : 0.55
  })

  return (
    <mesh ref={meshRef} position={meta.position}>
      <sphereGeometry args={[0.32, 32, 32]} />
      <meshStandardMaterial color={meta.color} emissive={meta.color} emissiveIntensity={0.55} roughness={0.35} />
    </mesh>
  )
}

function Edge({ a, b }: { a: NodeName; b: NodeName }) {
  const from = NODES[a].position
  const to = NODES[b].position
  const points = useMemo(
    () => new Float32Array([from.x, from.y, from.z, to.x, to.y, to.z]),
    [from, to],
  )
  return (
    <line>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[points, 3]} />
      </bufferGeometry>
      <lineBasicMaterial color="#3f3f46" transparent opacity={0.6} />
    </line>
  )
}

const PULSE_DURATION = 700

function Pulse({ a, b }: { a: NodeName; b: NodeName }) {
  const ref = useRef<THREE.Mesh>(null)
  const transition = useAppStore((s) => s.transition)
  const startedAt = useRef<number | null>(null)
  const fromPos = useRef(new THREE.Vector3())
  const toPos = useRef(new THREE.Vector3())
  const isRetry = useRef(false)

  useEffect(() => {
    if (!transition) return
    const matches =
      (transition.from === a && transition.to === b) || (transition.from === b && transition.to === a)
    if (!matches) return
    fromPos.current.copy(NODES[transition.from].position)
    toPos.current.copy(NODES[transition.to].position)
    isRetry.current = transition.retry
    startedAt.current = performance.now()
  }, [transition, a, b])

  useFrame(() => {
    const mesh = ref.current
    if (!mesh) return
    if (startedAt.current === null) {
      mesh.visible = false
      return
    }
    const elapsed = performance.now() - startedAt.current
    const t = elapsed / PULSE_DURATION
    if (t >= 1) {
      startedAt.current = null
      mesh.visible = false
      return
    }
    mesh.visible = true
    mesh.position.lerpVectors(fromPos.current, toPos.current, t)
    const material = mesh.material as THREE.MeshBasicMaterial
    material.color.set(isRetry.current ? '#f87171' : '#34d399')
  })

  return (
    <mesh ref={ref} visible={false}>
      <sphereGeometry args={[0.09, 16, 16]} />
      <meshBasicMaterial color="#34d399" toneMapped={false} />
    </mesh>
  )
}

function Scene() {
  return (
    <>
      <ambientLight intensity={0.4} />
      <pointLight position={[0, 2, 5]} intensity={40} color="#34d399" />
      {(Object.keys(NODES) as NodeName[]).map((name) => (
        <Node key={name} name={name} />
      ))}
      {EDGES.map((edge) => (
        <group key={`${edge.a}-${edge.b}`}>
          <Edge a={edge.a} b={edge.b} />
          <Pulse a={edge.a} b={edge.b} />
        </group>
      ))}
    </>
  )
}

export function GraphView() {
  return (
    <div className="relative h-72 w-full overflow-hidden rounded-2xl border border-white/10">
      <Canvas camera={{ position: [0, 0, 7], fov: 50 }}>
        <Scene />
      </Canvas>
      <div className="pointer-events-none absolute inset-0 text-[11px] font-medium text-gray-400">
        {(Object.keys(NODES) as NodeName[]).map((name) => (
          <span key={name} className={`absolute ${LABEL_POSITIONS[name]}`}>
            {NODES[name].label}
          </span>
        ))}
      </div>
    </div>
  )
}
