import { resolveBackendUrl } from "../api";
import type { MenuItem } from "../types/menu";

type FoodImageProps = {
  item: MenuItem;
  className?: string;
  width?: number | string;
  height?: number | string;
  borderRadius?: number | string;
};

/**
 * Renders a food image with srcset and lazy loading.
 * Until a real image exists at /public/food/<slug>.webp, shows a deliberate
 * typographic placeholder (never a broken image).
 * image_is_placeholder stays True until the owner uploads a real photo (Step 4.3).
 */
export function FoodImage({
  item,
  className = "",
  width = 800,
  height = 800,
  borderRadius = 12,
}: FoodImageProps) {
  const slug = item.slug;
  const uploadedUrl = resolveBackendUrl(item.image_url);
  const src = uploadedUrl || `/food/${slug}.webp`;
  const srcSet = uploadedUrl
    ? undefined
    : [`/food/${slug}.webp 400w`, `/food/${slug}.webp 800w`].join(", ");
  const showImage = Boolean(uploadedUrl) || !item.image_is_placeholder;

  return (
    <figure
      style={{
        margin: 0,
        position: "relative",
        width,
        height,
        borderRadius,
        overflow: "hidden",
        backgroundColor: "#F5EBD6",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
      className={className}
    >
      {showImage ? (
        <img
          src={src}
          srcSet={srcSet}
          sizes={srcSet ? "(max-width: 600px) 100vw, 800px" : undefined}
          alt={item.name}
          loading="lazy"
          decoding="async"
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            display: "block",
          }}
        />
      ) : (
        <div
          style={{
            width: "100%",
            height: "100%",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            color: "#6B5B4A",
          }}
        >
          <span
            style={{
              fontFamily: "Georgia, Cambria, serif",
              fontSize: 20,
              fontWeight: 500,
              letterSpacing: "0.05em",
            }}
          >
            {item.name.slice(0, 1)}
          </span>
          <span style={{ fontSize: 11, marginTop: 4, textTransform: "uppercase", letterSpacing: "0.1em" }}>
            {item.name}
          </span>
        </div>
      )}
    </figure>
  );
}
