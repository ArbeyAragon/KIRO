import { Html, OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";

import type { ObservationResponse } from "../lib/api";
import { zoneCoordinates } from "../lib/observations";

interface ApproximateRoomLayoutProps {
  observations: ObservationResponse[];
}

function LayoutScene({ observations }: ApproximateRoomLayoutProps) {
  return (
    <>
      <ambientLight intensity={1.3} />
      <directionalLight position={[4, 6, 4]} intensity={1.5} />
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[6, 0.15, 6]} />
        <meshStandardMaterial color="#d9e3e8" />
      </mesh>
      {observations.map((observation, index) => {
        const position = zoneCoordinates[observation.position] ?? [0, 0.3, 0];
        return (
          <mesh key={observation.id} position={position}>
            <sphereGeometry args={[0.32, 24, 24]} />
            <meshStandardMaterial color={observation.severity >= 4 ? "#b1121b" : observation.severity === 3 ? "#c65b00" : "#8a6d00"} />
            <Html center><span className="layout-marker-label">{index + 1}</span></Html>
          </mesh>
        );
      })}
      <OrbitControls enablePan={false} minDistance={5} maxDistance={10} />
    </>
  );
}

export function ApproximateRoomLayout({ observations }: ApproximateRoomLayoutProps) {
  const supportsWebGL = typeof WebGLRenderingContext !== "undefined";
  return (
    <section aria-labelledby="approximate-layout-heading">
      <h2 id="approximate-layout-heading">Approximate room layout</h2>
      <p>This generic layout shows coarse marker positions. It is not measured geometry.</p>
      {supportsWebGL ? (
        <div className="room-layout-canvas" role="img" aria-label={`Approximate room layout with ${observations.length} numbered observations`}>
          <Canvas camera={{ position: [6, 6, 7], fov: 45 }}>
            <LayoutScene observations={observations} />
          </Canvas>
        </div>
      ) : (
        <div className="layout-text-fallback" role="img" aria-label={`Approximate room layout with ${observations.length} numbered observations`}>
          {observations.map((observation, index) => (
            <span key={observation.id}>#{index + 1} {observation.position.replaceAll("_", " ")}</span>
          ))}
        </div>
      )}
    </section>
  );
}
