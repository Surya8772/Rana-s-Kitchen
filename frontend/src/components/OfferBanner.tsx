import { resolveBackendUrl } from "../api";

export type BannerTheme = "ink" | "leaf" | "turmeric" | "clay";

const THEME_STYLES: Record<BannerTheme, { bg: string; text: string; sub: string; badgeBg: string; badgeText: string }> = {
  ink: { bg: "#2A1F17", text: "#FAF3E8", sub: "#D9C7B0", badgeBg: "#D9822B", badgeText: "#FFFFFF" },
  leaf: { bg: "#2F5233", text: "#FAF3E8", sub: "#DDE8DD", badgeBg: "#FAF3E8", badgeText: "#2F5233" },
  turmeric: { bg: "#D9822B", text: "#FFFFFF", sub: "#FFF5E8", badgeBg: "#2A1F17", badgeText: "#FAF3E8" },
  clay: { bg: "#B5542F", text: "#FFFFFF", sub: "#FCEEE8", badgeBg: "#2A1F17", badgeText: "#FAF3E8" },
};

type OfferBannerProps = {
  title?: string;
  subtitle?: string;
  discountLabel?: string;
  themeVariant?: BannerTheme;
  imageUrl?: string | null;
  ctaLabel?: string;
  onCta?: () => void;
};

export function OfferBanner({
  title = "Special Offer",
  subtitle = "",
  discountLabel = "",
  themeVariant = "ink",
  imageUrl = null,
  ctaLabel = "View offer",
  onCta,
}: OfferBannerProps) {
  const palette = THEME_STYLES[themeVariant] || THEME_STYLES.ink;

  return (
    <section
      className="offer-banner"
      role="region"
      aria-label="Offer banner"
      style={{
        backgroundColor: palette.bg,
        color: palette.text,
        borderRadius: 16,
        padding: 20,
        marginBottom: 20,
        display: "flex",
        flexDirection: "column",
        gap: 8,
      }}
    >
      {discountLabel && (
        <span
          style={{
            alignSelf: "flex-start",
            backgroundColor: palette.badgeBg,
            color: palette.badgeText,
            borderRadius: 6,
            padding: "2px 8px",
            fontSize: 11,
            fontWeight: 700,
            letterSpacing: "0.05em",
            textTransform: "uppercase",
          }}
        >
          {discountLabel}
        </span>
      )}
      {imageUrl && (
        <img
          src={resolveBackendUrl(imageUrl)}
          alt={title}
          style={{ width: "100%", maxHeight: 160, objectFit: "cover", borderRadius: 10 }}
        />
      )}
      <h2
        style={{
          fontFamily: "Georgia, Cambria, serif",
          fontSize: 20,
          margin: 0,
          color: palette.text,
          fontWeight: 400,
        }}
      >
        {title}
      </h2>
      {subtitle && (
        <p style={{ margin: 0, fontSize: 14, color: palette.sub, lineHeight: 1.5 }}>
          {subtitle}
        </p>
      )}
      {onCta && (
        <button
          type="button"
          onClick={onCta}
          style={{
            alignSelf: "flex-start",
            backgroundColor: "transparent",
            color: palette.text,
            border: `1px solid ${palette.text}`,
            borderRadius: 8,
            padding: "8px 16px",
            fontSize: 14,
            fontWeight: 500,
            cursor: "pointer",
            marginTop: 4,
          }}
        >
          {ctaLabel}
        </button>
      )}
    </section>
  );
}
