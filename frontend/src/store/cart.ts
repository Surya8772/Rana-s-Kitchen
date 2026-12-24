import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";

export type CartLine = { menuItemId: number; quantity: number; note?: string };

type CartState = {
  lines: CartLine[];
  addItem: (id: number) => void;
  removeItem: (id: number) => void;
  setQuantity: (id: number, qty: number) => void;
  setNote: (id: number, note: string) => void;
  clear: () => void;
  totalQuantity: () => number;
  lineQuantity: (id: number) => number;
  lineNote: (id: number) => string;
};

// sessionStorage with a safe in-memory fallback when storage is unavailable
// (private mode, disabled cookies/storage, etc.).
function safeSessionStorage(): Storage {
  try {
    const probe = "__ranas_storage_probe__";
    sessionStorage.setItem(probe, probe);
    sessionStorage.removeItem(probe);
    return sessionStorage;
  } catch {
    const store: Record<string, string> = {};
    return {
      getItem: (k) => (k in store ? store[k] : null),
      setItem: (k, v) => {
        store[k] = String(v);
      },
      removeItem: (k) => {
        delete store[k];
      },
      clear: () => {
        Object.keys(store).forEach((k) => delete store[k]);
      },
      get length() {
        return Object.keys(store).length;
      },
      key: () => null,
    } as Storage;
  }
}

const STORAGE_KEY = "ranas_cart";

export const useCartStore = create<CartState>()(
  persist(
    (set, get) => ({
      lines: [],
      addItem: (id) =>
        set((state) => {
          const existing = state.lines.find((l) => l.menuItemId === id);
          if (existing) {
            return {
              lines: state.lines.map((l) =>
                l.menuItemId === id ? { ...l, quantity: l.quantity + 1 } : l
              ),
            };
          }
          return { lines: [...state.lines, { menuItemId: id, quantity: 1 }] };
        }),
      removeItem: (id) =>
        set((state) => ({ lines: state.lines.filter((l) => l.menuItemId !== id) })),
      setQuantity: (id, qty) => {
        if (qty <= 0) {
          get().removeItem(id);
          return;
        }
        set((state) => ({
          lines: state.lines.map((l) =>
            l.menuItemId === id ? { ...l, quantity: qty } : l
          ),
        }));
      },
      setNote: (id, note) =>
        set((state) => ({
          lines: state.lines.map((l) =>
            l.menuItemId === id ? { ...l, note: note.slice(0, 200) } : l
          ),
        })),
      clear: () => set({ lines: [] }),
      totalQuantity: () => get().lines.reduce((sum, l) => sum + l.quantity, 0),
      lineQuantity: (id) => {
        const line = get().lines.find((l) => l.menuItemId === id);
        return line ? line.quantity : 0;
      },
      lineNote: (id) => {
        const line = get().lines.find((l) => l.menuItemId === id);
        return line?.note || "";
      },
    }),
    {
      name: STORAGE_KEY,
      storage: createJSONStorage(() => safeSessionStorage()),
      partialize: (state) => ({ lines: state.lines }),
    }
  )
);
