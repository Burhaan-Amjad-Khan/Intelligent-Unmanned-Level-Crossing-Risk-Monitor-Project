"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Environment, ContactShadows } from "@react-three/drei";
import { Suspense, useMemo, useRef } from "react";
import * as THREE from "three";
import type { RiskLevel, TrackedObject } from "../../lib/engine/types";

interface TwinSceneProps {
  level: RiskLevel;
  score: number;
  tracks: TrackedObject[];
}

const levelColor: Record<RiskLevel, string> = {
  safe: "#34d399",
  caution: "#f59e0b",
  danger: "#f43f5e",
  critical: "#fb7185",
};

/** Inner scene: R3F hooks (useFrame) are only valid inside <Canvas>, so all
 *  3D content lives in this component which is rendered within the Canvas. */
function CrossingScene({ level, score, tracks }: TwinSceneProps) {
  const signalRef = useRef<THREE.Mesh>(null);
  const beamRef = useRef<THREE.Group>(null);
  const lightColor = levelColor[level];

  useFrame((state) => {
    const t = state.clock.elapsedTime;
    if (signalRef.current) {
      const mat = signalRef.current.material as THREE.MeshStandardMaterial;
      mat.emissiveIntensity = 1.2 + Math.sin(t * (level === "safe" ? 2 : 8)) * 0.8;
    }
    if (beamRef.current && level !== "safe") {
      beamRef.current.rotation.x = Math.min(1.35, beamRef.current.rotation.x + 0.02);
    } else if (beamRef.current) {
      beamRef.current.rotation.x = Math.max(0, beamRef.current.rotation.x - 0.02);
    }
  });

  const actors = useMemo(() => tracks.slice(0, 8), [tracks]);

  return (
    <>
      <color attach="background" args={["#060a12"]} />
      <fog attach="fog" args={["#060a12", 22, 55]} />
      <ambientLight intensity={0.35} />
      <directionalLight position={[10, 14, 6]} intensity={1.1} castShadow />
      <Suspense fallback={null}>
        <Environment preset="night" />
      </Suspense>

      {/* Terrain */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow position={[0, -0.01, 0]}>
        <planeGeometry args={[80, 80]} />
        <meshStandardMaterial color="#0c1524" />
      </mesh>

      {/* Rails */}
      <group>
        {[-0.75, 0.75].map((x) => (
          <mesh key={x} position={[x, 0.06, 0]} castShadow>
            <boxGeometry args={[0.12, 0.12, 40]} />
            <meshStandardMaterial color="#9aa7b8" metalness={0.9} roughness={0.3} />
          </mesh>
        ))}
        {Array.from({ length: 26 }, (_, i) => (
          <mesh key={i} position={[0, 0.03, -19 + i * 1.5]}>
            <boxGeometry args={[3.2, 0.06, 0.5]} />
            <meshStandardMaterial color="#3b2f26" roughness={0.9} />
          </mesh>
        ))}
      </group>

      {/* Road */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.005, 8]} receiveShadow>
        <planeGeometry args={[6, 24]} />
        <meshStandardMaterial color="#1a2333" roughness={0.85} />
      </mesh>

      {/* Signal post with risk-colored beacon */}
      <group position={[3.4, 0, 2]}>
        <mesh position={[0, 2, 0]} castShadow>
          <cylinderGeometry args={[0.08, 0.1, 4, 12]} />
          <meshStandardMaterial color="#26324a" metalness={0.6} />
        </mesh>
        <mesh ref={signalRef} position={[0, 4.2, 0]}>
          <sphereGeometry args={[0.28, 24, 24]} />
          <meshStandardMaterial color={lightColor} emissive={lightColor} emissiveIntensity={1.5} />
        </mesh>
        <pointLight position={[0, 4.2, 0]} color={lightColor} intensity={score > 45 ? 6 : 2} distance={10} />
      </group>

      {/* Barrier that lowers on danger */}
      <group ref={beamRef} position={[-3.2, 1.2, 4]}>
        <mesh position={[0, 0, 0]} castShadow>
          <boxGeometry args={[6.4, 0.16, 0.16]} />
          <meshStandardMaterial color="#e11d48" />
        </mesh>
        {[1.6, 3.2, 4.8].map((x) => (
          <mesh key={x} position={[-x, 0, 0]}>
            <boxGeometry args={[0.8, 0.18, 0.18]} />
            <meshStandardMaterial color="#f8fafc" />
          </mesh>
        ))}
      </group>

      {/* Detected actors mapped into the scene */}
      {actors.map((t) => {
        const px = (t.bbox[0] + t.bbox[2] / 2 - 0.5) * 10;
        const pz = 4 + (t.bbox[1] + t.bbox[3]) * 6;
        return (
          <mesh key={t.id} position={[px, 0.5, pz]} castShadow>
            <capsuleGeometry args={[0.28, 0.5, 4, 8]} />
            <meshStandardMaterial color={lightColor} emissive={lightColor} emissiveIntensity={0.25} />
          </mesh>
        );
      })}

      <ContactShadows position={[0, 0.001, 0]} opacity={0.6} scale={40} blur={2.5} far={8} />
      <OrbitControls enablePan={false} minDistance={6} maxDistance={26} maxPolarAngle={Math.PI / 2.1} />
    </>
  );
}

/** Realistic 3D digital twin of an unmanned level crossing. */
export function CrossingTwin(props: TwinSceneProps) {
  return (
    <Canvas
      dpr={[1, 1.75]}
      camera={{ position: [9, 6.5, 9], fov: 42 }}
      gl={{ antialias: true, powerPreference: "high-performance" }}
      className="!absolute inset-0"
    >
      <CrossingScene {...props} />
    </Canvas>
  );
}