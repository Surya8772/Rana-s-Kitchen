import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export function AdminQrsPage() {
  const { data: tables, isLoading, error } = useQuery({
    queryKey: ["admin-table-qrs"],
    queryFn: api.getAdminTableQrs,
  });

  if (isLoading) {
    return <p style={{ color: "#6B5B4A" }}>Loading table QR codes…</p>;
  }

  if (error || !tables) {
    return (
      <p role="alert" style={{ color: "#B5542F" }}>
        {error instanceof Error ? error.message : "Failed to load table QR codes."}
      </p>
    );
  }

  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: 12,
          flexWrap: "wrap",
          marginBottom: 16,
        }}
      >
        <div>
          <h1 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 24, margin: 0, color: "#2A1F17" }}>
            Table QR Codes
          </h1>
          <p style={{ margin: "4px 0 0", fontSize: 14, color: "#6B5B4A" }}>
            Scan, open, download, or print QR codes for each table directly.
          </p>
        </div>
        <button type="button" className="btn" onClick={() => window.print()}>
          Print QRs
        </button>
      </div>

      {tables.length === 0 ? (
        <p style={{ color: "#6B5B4A" }}>No tables configured yet.</p>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
            gap: 16,
          }}
        >
          {tables.map((table) => (
            <div
              key={table.id}
              className="card"
              style={{
                padding: 16,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 10,
                textAlign: "center",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <h2 style={{ fontFamily: "Georgia, Cambria, serif", fontSize: 20, margin: 0, color: "#2A1F17" }}>
                  Table {table.number}
                </h2>
                <span
                  style={{
                    fontSize: 12,
                    fontWeight: 600,
                    padding: "2px 8px",
                    borderRadius: 999,
                    backgroundColor: table.active ? "#E8F0E8" : "#F8E5DE",
                    color: table.active ? "#2F5233" : "#B5542F",
                  }}
                >
                  {table.active ? "Active" : "Inactive"}
                </span>
              </div>
              {table.label && (
                <p style={{ margin: 0, fontSize: 13, color: "#6B5B4A" }}>{table.label}</p>
              )}
              <img
                src={table.qr_data_url}
                alt={`QR code for Table ${table.number}`}
                width={180}
                height={180}
                style={{
                  borderRadius: 8,
                  border: "1px solid #E7D9C0",
                  backgroundColor: "#FFFFFF",
                }}
              />
              <div style={{ display: "flex", gap: 8, width: "100%", marginTop: 4 }}>
                <a
                  href={table.qr_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn"
                  style={{ flex: 1, textDecoration: "none", fontSize: 13, height: 36 }}
                >
                  Open
                </a>
                <a
                  href={table.qr_data_url}
                  download={`table-${table.number}-qr.png`}
                  className="btn accent"
                  style={{ flex: 1, textDecoration: "none", fontSize: 13, height: 36 }}
                >
                  Download
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
