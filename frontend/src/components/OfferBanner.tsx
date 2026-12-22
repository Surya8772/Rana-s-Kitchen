/**
 * Dark offer-banner slot. Static content for now; wired to real banners from
 * the admin offers studio in Step 4.4. No emojis, no hype copy.
 */
type OfferBannerProps = {
  title?: string;
  subtitle?: string;
  ctaLabel?: string;
  onCta?: () => void;
};

export function OfferBanner({
  title = "Weekend special",
  subtitle = "10% off all North Indian thalis",
  ctaLabel = "View offer",
  onCta,
}: OfferBannerProps) {
  return (
    <section
      className="offer-banner"
      role="region"
      aria-label="Offer banner"
      style={{
        backgroundColor: "#2A1F17",
        color: "#FAF3E8",
        borderRadius: 16,
        padding: 24,
        marginBottom: 24,
        display: "flex",
        flexDirection: "column",
        gap: 8,
      }}
    >
      <h2
        style={{
          fontFamily: "Georgia, Cambria, serif",
          fontSize: 20,
          margin: 0,
          color: "#FAF3E8",
          fontWeight: 400,
        }}
      >
        {title}
      </h2>
      <p style={{ margin: 0, fontSize: 14, color: "#D9C7B0", lineHeight: 1.5 }}>
        {subtitle}
      </p>
      {onCta && (
        <button
          type="button"
          onClick={onCta}
          style={{
            alignSelf: "flex-start",
            backgroundColor: "transparent",
            color: "#D9822B",
            border: "1px solid #D9822B",
            borderRadius: 8,
            padding: "8px 16px",
            fontSize: 14,
            fontWeight: 500,
            cursor: "pointer",
          }}
        >
          {ctaLabel}
        </button>
      )}
    </section>
  );
}
