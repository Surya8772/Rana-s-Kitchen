import { useQuery } from "@tanstack/react-query";
import { api } from "../api";

export function Header() {
  const { data: restaurant } = useQuery({
    queryKey: ["restaurant"],
    queryFn: api.getRestaurant,
  });

  const name = restaurant?.name || "RANA's Kitchen";

  return (
    <header className="header">
      <div className="header-inner">
        <div className="brand">
          {name}
          <span className="veg-mark" aria-label="Pure veg" />
        </div>
      </div>
    </header>
  );
}
