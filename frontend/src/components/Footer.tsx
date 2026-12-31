import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div>
          <div className="footer-brand">RANA's Kitchen</div>
          <p className="footer-address">
            Okni, Hazaribagh, Jharkhand
          </p>
          <p style={{ margin: "0 0 8px 0", fontSize: 14 }}>
            <Link to="/reviews" style={{ color: "var(--turmeric)", fontWeight: 600 }}>
              Customer reviews
            </Link>
          </p>
        </div>
        <div>
          <p className="contact-slot empty">
            <span className="contact-label">Phone:</span>
            Phone not set
          </p>
          <p className="contact-slot empty">
            <span className="contact-label">Email:</span>
            Email not set
          </p>
        </div>
      </div>
    </footer>
  );
}
