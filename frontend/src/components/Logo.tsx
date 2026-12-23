type LogoProps = {
  size?: number;
};

/** Brand mark: bowl with steam and a leaf, in the restaurant palette. */
export function Logo({ size = 28 }: LogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      aria-hidden="true"
      focusable="false"
      style={{ flexShrink: 0 }}
    >
      <rect width="64" height="64" rx="14" fill="#2A1F17" />
      <path
        d="M23 21c0-3 3-3 3-6M32 19c0-3 3-3 3-6M41 21c0-3 3-3 3-6"
        fill="none"
        stroke="#FAF3E8"
        strokeWidth="2.6"
        strokeLinecap="round"
      />
      <path
        d="M42 25c6-1 10-5 11-11-6 1-10 5-11 11z"
        fill="#2F5233"
        stroke="#FAF3E8"
        strokeWidth="1.4"
        strokeLinejoin="round"
      />
      <path d="M12 31h40c0 11.6-9 19-20 19s-20-7.4-20-19z" fill="#D9822B" />
      <path
        d="M12 31h40"
        fill="none"
        stroke="#FAF3E8"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}
