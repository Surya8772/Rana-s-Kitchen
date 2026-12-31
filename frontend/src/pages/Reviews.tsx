import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../api";
import { useTableStore } from "../store/table";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";
import { OrderSkeleton } from "../components/SkeletonBlock";
import { useHaptic } from "../hooks/useHaptic";
import { NumberRoll } from "../components/NumberRoll";
import type { Review, ReviewsResponse } from "../types/review";

function Stars({ value, size = 18 }: { value: number; size?: number }) {
  return (
    <span aria-label={`${value} out of 5 stars`} style={{ display: "inline-flex", gap: 2 }}>
      {[1, 2, 3, 4, 5].map((n) => (
        <svg
          key={n}
          width={size}
          height={size}
          viewBox="0 0 24 24"
          aria-hidden="true"
          fill={n <= value ? "#D9822B" : "none"}
          stroke={n <= value ? "#D9822B" : "#C9B79C"}
          strokeWidth={1.6}
        >
          <path d="M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.4 6.2 20.5l1.1-6.5L2.6 9.4l6.5-.9z" />
        </svg>
      ))}
    </span>
  );
}

function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "numeric",
      month: "short",
      year: "numeric",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function ReviewsPage() {
  const queryClient = useQueryClient();
  const tableNumber = useTableStore((s) => s.tableNumber);
  const haptic = useHaptic();

  const { data, isLoading, error } = useQuery<ReviewsResponse, Error>({
    queryKey: ["reviews"],
    queryFn: api.getReviews,
  });

  const [rating, setRating] = useState(0);
  const [hovered, setHovered] = useState(0);
  const [name, setName] = useState("");
  const [comment, setComment] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (rating < 1) {
      setSubmitError("Pick a star rating first.");
      return;
    }
    setSubmitting(true);
    setSubmitError(null);
    try {
      await api.submitReview({
        rating,
        comment: comment.trim(),
        customer_name: name.trim(),
      });
      haptic([10, 30, 10]);
      setSubmitted(true);
      setRating(0);
      setName("");
      setComment("");
      await queryClient.invalidateQueries({ queryKey: ["reviews"] });
      setTimeout(() => setSubmitted(false), 3000);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Could not submit your review.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="app-shell">
      <Header />
      <main className="main">
        <div className="container">
          <h1 className="section-title" style={{ marginBottom: 4 }}>Customer reviews</h1>
          <p style={{ color: "#6B5B4A", margin: "0 0 20px" }}>
            {tableNumber ? `Table ${tableNumber}` : "Tell us how your meal was"}
          </p>

          {/* Summary card */}
          <section className="card" style={{ padding: 18, marginBottom: 18, display: "flex", alignItems: "center", gap: 16, flexWrap: "wrap" }}>
            <div>
              <div style={{ display: "flex", alignItems: "baseline", gap: 6 }}>
                <span style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 38, color: "#2A1F17", lineHeight: 1 }}>
                  <NumberRoll value={data?.summary.average ?? 0} decimals={1} format={(n) => n.toFixed(1)} />
                </span>
                <span style={{ fontSize: 14, color: "#6B5B4A" }}>/ 5</span>
              </div>
              <Stars value={Math.round(data?.summary.average ?? 0)} size={16} />
              <div style={{ fontSize: 13, color: "#6B5B4A", marginTop: 4 }}>
                Based on {data?.summary.count ?? 0} review{(data?.summary.count ?? 0) === 1 ? "" : "s"}
              </div>
            </div>
          </section>

          {/* Review form */}
          <form onSubmit={handleSubmit} className="card" style={{ padding: 18, marginBottom: 22 }}>
            <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 20, margin: "0 0 12px" }}>
              Leave a review
            </h2>

            <div style={{ marginBottom: 14 }}>
              <span style={{ display: "block", fontSize: 14, color: "#2A1F17", marginBottom: 6 }}>
                Your rating
              </span>
              <div
                role="radiogroup"
                aria-label="Star rating"
                style={{ display: "inline-flex", gap: 4 }}
                onMouseLeave={() => setHovered(0)}
              >
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    role="radio"
                    aria-checked={rating === n}
                    aria-label={`${n} star${n === 1 ? "" : "s"}`}
                    onMouseEnter={() => setHovered(n)}
                    onClick={() => { setRating(n); haptic(8); }}
                    style={{
                      background: "none",
                      border: "none",
                      padding: 2,
                      cursor: "pointer",
                      lineHeight: 0,
                    }}
                  >
                    <svg
                      width={30}
                      height={30}
                      viewBox="0 0 24 24"
                      aria-hidden="true"
                      fill={n <= (hovered || rating) ? "#D9822B" : "none"}
                      stroke={n <= (hovered || rating) ? "#D9822B" : "#C9B79C"}
                      strokeWidth={1.6}
                    >
                      <path d="M12 2.6l2.9 5.9 6.5.9-4.7 4.6 1.1 6.5L12 17.4 6.2 20.5l1.1-6.5L2.6 9.4l6.5-.9z" />
                    </svg>
                  </button>
                ))}
              </div>
            </div>

            <div style={{ marginBottom: 12 }}>
              <label htmlFor="review-name" style={{ display: "block", fontSize: 14, color: "#2A1F17", marginBottom: 4 }}>
                Your name (optional)
              </label>
              <input
                id="review-name"
                type="text"
                maxLength={80}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. Aman"
                style={{
                  width: "100%",
                  height: 40,
                  padding: "0 10px",
                  border: "1px solid #E7D9C0",
                  borderRadius: 8,
                  fontFamily: "inherit",
                  fontSize: 14,
                }}
              />
            </div>

            <div style={{ marginBottom: 14 }}>
              <label htmlFor="review-comment" style={{ display: "block", fontSize: 14, color: "#2A1F17", marginBottom: 4 }}>
                Comment (optional)
              </label>
              <textarea
                id="review-comment"
                rows={3}
                maxLength={1000}
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="How were the food and service?"
                style={{
                  width: "100%",
                  padding: 10,
                  border: "1px solid #E7D9C0",
                  borderRadius: 8,
                  fontFamily: "inherit",
                  fontSize: 14,
                  resize: "vertical",
                }}
              />
            </div>

            <button type="submit" className="btn accent" disabled={submitting || !tableNumber}>
              {submitting ? "Submitting…" : "Submit review"}
            </button>
            {!tableNumber && (
              <p style={{ fontSize: 13, color: "#6B5B4A", marginTop: 8 }}>
                Scan your table QR code to leave a review.
              </p>
            )}
            {submitError && (
              <p role="alert" style={{ color: "#B5542F", fontSize: 13, marginTop: 8 }}>
                {submitError}
              </p>
            )}
            <AnimatePresence>
              {submitted && (
                <motion.p
                  role="status"
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  style={{ color: "#2F5233", fontSize: 13, fontWeight: 600, marginTop: 8 }}
                >
                  Thank you for your review.
                </motion.p>
              )}
            </AnimatePresence>
          </form>

          <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 22, margin: "0 0 12px" }}>
            Recent reviews
          </h2>

          {isLoading && (
            <div>
              <OrderSkeleton />
              <OrderSkeleton />
              <OrderSkeleton />
            </div>
          )}

          {error && (
            <div className="state">
              <div className="state-title">Unable to load reviews</div>
              <p style={{ margin: 0, color: "#6B5B4A" }}>{error.message}</p>
            </div>
          )}

          {data && data.reviews.length === 0 && (
            <div className="state">
              <div className="state-title">No reviews yet</div>
              <p style={{ margin: 0, color: "#6B5B4A" }}>Be the first to share your experience.</p>
            </div>
          )}

          {data?.reviews.map((review: Review) => (
            <article key={review.id} className="card" style={{ padding: 16, marginBottom: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <div>
                  <strong style={{ color: "#2A1F17", fontSize: 15 }}>
                    {review.customer_name || "Guest"}
                  </strong>
                  <div style={{ fontSize: 12, color: "#6B5B4A" }}>{formatDate(review.created_at)}</div>
                </div>
                <Stars value={review.rating} size={15} />
              </div>
              {review.comment && (
                <p style={{ margin: "10px 0 0", color: "#2A1F17", fontSize: 14, lineHeight: 1.5 }}>
                  {review.comment}
                </p>
              )}
            </article>
          ))}

          {tableNumber && (
            <div style={{ marginTop: 18 }}>
              <Link to="/menu" className="btn" style={{ textDecoration: "none" }}>
                Back to menu
              </Link>
            </div>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}

