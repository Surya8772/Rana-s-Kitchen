import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Logo } from "../components/Logo";
import { useTableStore } from "../store/table";

/**
 * Table entry page: customer lands here after scanning the QR.
 * Validates the token, creates/joins a session, stores table context,
 * then redirects to the menu.
 */
export function TableEntry() {
  const { token } = useParams<{ token: string }>();
  const navigate = useNavigate();
  const setTable = useTableStore((state) => state.setTable);
  const [error, setError] = useState<string | null>(null);
  const [validating, setValidating] = useState(false);

  useEffect(() => {
    if (!token) {
      setError("No table token provided.");
      return;
    }

    let cancelled = false;

    const validateAndJoin = async () => {
      setValidating(true);
      try {
        // 1. Validate the token
        const validateRes = await fetch(`/api/v1/tables/validate/${token}/`);
        if (!validateRes.ok) {
          setError("Invalid or rotated QR code. Please ask staff for help.");
          setValidating(false);
          return;
        }
        const validateData = await validateRes.json();
        if (!validateData.valid) {
          setError(validateData.error || "Invalid QR code. Please ask staff for help.");
          setValidating(false);
          return;
        }

        // 2. Create or join the session (sets the HttpOnly cookie)
        const sessionRes = await fetch("/api/v1/sessions/", {
          method: "POST",
          headers: { "Content-Type": "application/json", Accept: "application/json" },
          body: JSON.stringify({ token }),
        });
        if (!sessionRes.ok) {
          setError("Unable to start a table session. Please ask staff for help.");
          setValidating(false);
          return;
        }
        const sessionData = await sessionRes.json();

        // 3. Store table context
        if (!cancelled) {
          setTable(
            validateData.table_number,
            validateData.table_label || "",
            token,
            sessionData.id,
          );
          navigate("/menu");
        }
      } catch {
        if (!cancelled) {
          setError("Network error. Please ask staff for help.");
        }
      } finally {
        if (!cancelled) setValidating(false);
      }
    };

    validateAndJoin();
    return () => {
      cancelled = true;
    };
  }, [token, navigate, setTable]);

  return (
    <div style={{ padding: 24, textAlign: "center" }}>
      <div style={{ display: "flex", justifyContent: "center", marginBottom: 12 }}>
        <Logo size={56} />
      </div>
      <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, color: "#2A1F17" }}>
        {validating ? "Setting up your table…" : error ? "Table setup" : "Welcome"}
      </h1>
      {error && (
        <p style={{ color: "#B5542F", margin: 12, fontSize: 15 }}>
          {error}
        </p>
      )}
    </div>
  );
}
