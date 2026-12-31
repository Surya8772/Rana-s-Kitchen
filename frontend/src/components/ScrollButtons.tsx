import React, { useCallback, useEffect, useRef, useState } from "react";

type ScrollButtonsProps = {
  /** options: horizontal scrolling (default) or vertical */
  direction?: "horizontal" | "vertical";
  /** px scrolled per click */
  step?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
  viewportStyle?: React.CSSProperties;
  className?: string;
};

/**
 * ScrollButtons – replaces thick native scrollbars with accessible
 * prev/next buttons. Hides the native scrollbar visually while preserving
 * touch, wheel, and keyboard scrolling.
 */
export function ScrollButtons({
  direction = "horizontal",
  step = 240,
  children,
  style,
  viewportStyle,
  className,
}: ScrollButtonsProps) {
  const scrollerRef = useRef<HTMLDivElement>(null);
  const [canPrev, setCanPrev] = useState(false);
  const [canNext, setCanNext] = useState(false);

  const update = useCallback(() => {
    const el = scrollerRef.current;
    if (!el) return;
    if (direction === "horizontal") {
      setCanPrev(el.scrollLeft > 1);
      setCanNext(el.scrollLeft + el.clientWidth < el.scrollWidth - 1);
    } else {
      setCanPrev(el.scrollTop > 1);
      setCanNext(el.scrollTop + el.clientHeight < el.scrollHeight - 1);
    }
  }, [direction]);

  useEffect(() => {
    update();
    const el = scrollerRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(update);
    ro.observe(el);
    const first = el.firstElementChild;
    if (first) ro.observe(first);
    return () => ro.disconnect();
  }, [update, children]);

  function scrollByStep(sign: 1 | -1) {
    const el = scrollerRef.current;
    if (!el) return;
    if (direction === "horizontal") {
      el.scrollBy({ left: sign * step, behavior: "smooth" });
    } else {
      el.scrollBy({ top: sign * step, behavior: "smooth" });
    }
  }

  return (
    <div
      className={className}
      style={{
        position: "relative",
        display: direction === "horizontal" ? "flex" : "block",
        alignItems: "center",
        gap: 6,
        ...style,
      }}
    >
      {canPrev && (
        <button
          type="button"
          aria-label={direction === "horizontal" ? "Scroll left" : "Scroll up"}
          onClick={() => scrollByStep(-1)}
          className="scroll-btn"
          style={
            direction === "horizontal"
              ? { flexShrink: 0 }
              : { position: "absolute", top: 4, right: 4, zIndex: 2 }
          }
        >
          {direction === "horizontal" ? "‹" : "↑"}
        </button>
      )}

      <div
        ref={scrollerRef}
        onScroll={update}
        className="scroll-buttons-viewport"
        style={{
          flex: direction === "horizontal" ? 1 : undefined,
          minWidth: 0,
          overflowX: direction === "horizontal" ? "auto" : undefined,
          overflowY: direction === "vertical" ? "auto" : undefined,
          scrollbarWidth: "none",
          msOverflowStyle: "none",
          ...viewportStyle,
        }}
      >
        {children}
      </div>

      {canNext && (
        <button
          type="button"
          aria-label={direction === "horizontal" ? "Scroll right" : "Scroll down"}
          onClick={() => scrollByStep(1)}
          className="scroll-btn"
          style={
            direction === "horizontal"
              ? { flexShrink: 0 }
              : { position: "absolute", bottom: 4, right: 4, zIndex: 2 }
          }
        >
          {direction === "horizontal" ? "›" : "↓"}
        </button>
      )}
    </div>
  );
}
