import { Html, OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";

import type { ObservationResponse } from "../lib/api";
import { zoneCoordinates } from "../lib/observations";

interface RoomLayoutSceneProps {
  observations: ObservationResponse[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  reducedMotion: boolean;
  compact: boolean;
}

const severityColor: Record<number, string> = {
  1: "#8a6d00",
  2: "#8a6d00",
  3: "#c45b12",
  4: "#b4232c",
  5: "#8f1018",
};

function Box({ position, size, color }: { position: [number, number, number]; size: [number, number, number]; color: string }) {
  return (
    <mesh position={position} receiveShadow castShadow>
      <boxGeometry args={size} />
      <meshStandardMaterial color={color} roughness={0.78} />
    </mesh>
  );
}

function Scene({ observations, selectedId, onSelect, reducedMotion }: Omit<RoomLayoutSceneProps, "compact">) {
  return (
    <>
      <ambientLight intensity={1.4} />
      <directionalLight position={[4, 7, 5]} intensity={1.8} castShadow />
      <Box position={[0, -0.08, 0]} size={[6, 0.16, 6]} color="#d8b58d" />
      <Box position={[0, 1.6, -3]} size={[6, 3.2, 0.12]} color="#f1e7d5" />
      <Box position={[-3, 1.6, 0]} size={[0.12, 3.2, 6]} color="#eadcc6" />
      <Box position={[0.6, 0.55, -1.9]} size={[2.8, 1.05, 0.78]} color="#39747a" />
      <Box position={[0.6, 0.35, -1.15]} size={[2.2, 0.22, 0.65]} color="#76a4a3" />
      <Box position={[0, 0.04, 0.65]} size={[2.6, 0.05, 2]} color="#c65f4b" />
      <Box position={[1.75, 0.42, 0.55]} size={[1.1, 0.75, 0.75]} color="#8d5d3e" />
      <Box position={[-2.2, 0.75, -1]} size={[0.65, 1.5, 0.6]} color="#9a6846" />
      <mesh position={[2.25, 1.25, -2.25]} castShadow>
        <cylinderGeometry args={[0.08, 0.08, 2.4, 10]} />
        <meshStandardMaterial color="#4e514d" />
      </mesh>
      <mesh position={[2.25, 2.4, -2.25]} castShadow>
        <coneGeometry args={[0.52, 0.7, 16]} />
        <meshStandardMaterial color="#f0cb69" />
      </mesh>
      <group position={[1.9, 1.45, -2.94]}>
        <Box position={[-0.5, 0, 0]} size={[0.1, 2.8, 0.16]} color="#2f5e62" />
        <Box position={[0.5, 0, 0]} size={[0.1, 2.8, 0.16]} color="#2f5e62" />
        <Box position={[0, 1.35, 0]} size={[1.1, 0.1, 0.16]} color="#2f5e62" />
      </group>

      {observations.map((observation, index) => {
        const base = zoneCoordinates[observation.position] ?? [0, 0.3, 0];
        const selected = selectedId === observation.id;
        return (
          <group
            key={observation.id}
            position={[base[0], base[1] + 0.35, base[2]]}
            scale={selected ? 1.28 : 1}
            onClick={(event) => {
              event.stopPropagation();
              onSelect(observation.id);
            }}
          >
            <mesh castShadow>
              <octahedronGeometry args={[0.32, 0]} />
              <meshStandardMaterial color={severityColor[observation.severity]} />
            </mesh>
            <mesh position={[0, -0.34, 0]}>
              <coneGeometry args={[0.12, 0.42, 8]} />
              <meshStandardMaterial color={severityColor[observation.severity]} />
            </mesh>
            {selected && (
              <mesh>
                <ringGeometry args={[0.4, 0.52, 24]} />
                <meshBasicMaterial color="#ffffff" />
              </mesh>
            )}
            <Html center position={[0, 0.05, 0]}>
              <button
                type="button"
                className="layout-marker-label"
                aria-label={`Select observation ${index + 1}`}
                aria-pressed={selected}
                onClick={(event) => {
                  event.stopPropagation();
                  onSelect(observation.id);
                }}
              >
                {index + 1}
              </button>
            </Html>
          </group>
        );
      })}
      <OrbitControls
        makeDefault
        target={[0, 0.9, -0.3]}
        enablePan={false}
        minDistance={6}
        maxDistance={11}
        minPolarAngle={0.65}
        maxPolarAngle={1.35}
        autoRotate={!reducedMotion}
        autoRotateSpeed={0.35}
        enableDamping={!reducedMotion}
      />
    </>
  );
}

export default function RoomLayoutScene(props: RoomLayoutSceneProps) {
  return (
    <Canvas
      camera={{ position: props.compact ? [7.8, 6.4, 8.2] : [7, 5.5, 7], fov: props.compact ? 48 : 42 }}
      dpr={[1, 1.5]}
      shadows
      frameloop={props.reducedMotion ? "demand" : "always"}
    >
      <Scene {...props} />
    </Canvas>
  );
}
