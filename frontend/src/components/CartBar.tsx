import { formatPrice } from "../api";
import { useCartStore } from "../store/cart";

type CartBarProps = {
  totalPaise: number;
  onOpen: () => void;
};

export function CartBar({ totalPaise, onOpen }: CartBarProps) {
  const { totalQuantity } = useCartStore();
  const count = totalQuantity();

  return (
    <div className="cart-bar">
      <button
        type="button"
        className="cart-bar-button"
        onClick={onOpen}
        aria-label="View your cart"
      >
        <span className="cart-bar-count">{count}</span>
        <span className="cart-bar-label">Cart</span>
        <span className="cart-bar-total" aria-hidden="true">{formatPrice(totalPaise)}</span>
      </button>
    </div>
  );
}
