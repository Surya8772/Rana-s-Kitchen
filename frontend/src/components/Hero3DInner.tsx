/**
 * 3D hero: a slowly rotating plated dish. Loaded lazily (separate chunk).
 */
import { Canvas } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";

const Plate = () => (
  <mesh>
    <circleGeometry args={[1.6, 64]} />
    <meshStandardMaterial color="#FFFFFF" roughness={0.4} />
  </mesh>
);

const FoodMound = () => (
  <mesh position={[0, 0.35, 0]}>
    <sphereGeometry args={[0.55, 32, 32]} />
    <meshStandardMaterial color="#D9822B" roughness={0.6} />
  </mesh>
);

const HeroScene = () => {
  return (
    <>
      <ambientLight intensity={0.6} />
      <pointLight position={[5, 5, 5]} intensity={0.8} />
      <pointLight position={[-5, 0, 5]} intensity={0.4} />
      <Plate />
      <FoodMound />
      <OrbitControls
        enablePan={false}
        enableZoom={false}
        autoRotate
        autoRotateSpeed={0.5}
        makeDefault
      />
    </>
  );
};

export default function Hero3DInner() {
  return (
    <Canvas
      shadows
      camera={{ position: [0, 4, 4], fov: 45 }}
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
    >
      <HeroScene />
    </Canvas>
  );
}
