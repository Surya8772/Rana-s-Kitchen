import React from "react";

type SkeletonBlockProps = {
  width?: string | number;
  height?: string | number;
  borderRadius?: string | number;
  style?: React.CSSProperties;
};

/**
 * SkeletonBlock – shimmer placeholder used while content is loading.
 * Uses the CSS `--skeleton-shimmer` animation defined in index.css.
 */
export function SkeletonBlock({
  width = "100%",
  height = 20,
  borderRadius = 6,
  style,
}: SkeletonBlockProps) {
  return (
    <div
      aria-hidden="true"
      className="skeleton-block"
      style={{ width, height, borderRadius, ...style }}
    />
  );
}

/** Pre-composed skeleton for a menu item card */
export function MenuItemSkeleton() {
  return (
    <div className="card" style={{ padding: 0, overflow: "hidden" }}>
      <SkeletonBlock height={160} borderRadius={0} />
      <div style={{ padding: "12px 14px 14px" }}>
        <SkeletonBlock height={18} width="70%" style={{ marginBottom: 8 }} />
        <SkeletonBlock height={13} width="90%" style={{ marginBottom: 6 }} />
        <SkeletonBlock height={13} width="50%" style={{ marginBottom: 10 }} />
        <SkeletonBlock height={22} width="40%" />
      </div>
    </div>
  );
}

/** Pre-composed skeleton for an order card */
export function OrderSkeleton() {
  return (
    <div className="card" style={{ padding: 16, marginBottom: 14 }}>
      <SkeletonBlock height={16} width="45%" style={{ marginBottom: 10 }} />
      <SkeletonBlock height={13} width="65%" style={{ marginBottom: 14 }} />
      <SkeletonBlock height={13} width="90%" style={{ marginBottom: 6 }} />
      <SkeletonBlock height={13} width="80%" style={{ marginBottom: 6 }} />
      <SkeletonBlock height={36} width={120} style={{ marginTop: 10 }} />
    </div>
  );
}
