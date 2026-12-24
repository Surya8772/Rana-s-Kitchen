type LogoProps = {
  size?: number;
};

/** Brand mark: RANA's Kitchen logo. */
export function Logo({ size = 28 }: LogoProps) {
  return (
    <img
      src="/Rana's Kitchen Logo.png"
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
      style={{ flexShrink: 0, objectFit: "contain", borderRadius: 6 }}
    />
  );
}
