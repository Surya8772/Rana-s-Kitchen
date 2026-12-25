import { formatPrice } from "../api";
import { useT } from "../lib/i18n";
import { useCartStore } from "../store/cart";

type CartBarProps = {
  totalPaise: number;
  onOpen: () => void;
  style?: React.CSSProperties;
};

export function CartBar({ totalPaise, onOpen, style }: CartBarProps) {
  const { totalQuantity } = useCartStore();
  const t = useT();
  const count = totalQuantity();

  return (
    <div className="cart-bar" style={style}>
      <button
        type="button"
        className="cart-bar-button"
        onClick={onOpen}
        aria-label="View your cart"
      >
        <span className="cart-bar-count">{count}</span>
        <span className="cart-bar-label">{t("cart")}</span>
        <span className="cart-bar-total" aria-hidden="true">{formatPrice(totalPaise)}</span>
      </button>
    </div>
  );
}
