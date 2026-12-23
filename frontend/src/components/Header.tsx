import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Logo } from "./Logo";
import { useTableStore } from "../store/table";

export function Header() {
  const { data: restaurant } = useQuery({
    queryKey: ["restaurant"],
    queryFn: api.getRestaurant,
  });
  const tableNumber = useTableStore((state) => state.tableNumber);

  const name = restaurant?.name || "RANA's Kitchen";

  return (
    <header className="header">
      <div className="header-inner">
        <div className="brand" style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          <Logo size={26} />
          {name}
          <span className="veg-mark" aria-label="Pure veg" />
        </div>
        {tableNumber && (
          <Link
            to="/orders"
            className="btn"
            style={{ marginLeft: "auto", textDecoration: "none" }}
          >
            Orders
          </Link>
        )}
      </div>
    </header>
  );
}
