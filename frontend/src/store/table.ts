import { create } from "zustand";

type TableSessionState = {
  tableNumber: number | null;
  tableLabel: string | null;
  token: string | null;
  sessionId: string | null;
  setTable: (n: number, label: string, token: string, sessionId: string) => void;
  clearTable: () => void;
};

export const useTableStore = create<TableSessionState>((set) => ({
  tableNumber: null,
  tableLabel: null,
  token: null,
  sessionId: null,
  setTable: (tableNumber, tableLabel, token, sessionId) =>
    set({ tableNumber, tableLabel, token, sessionId }),
  clearTable: () =>
    set({ tableNumber: null, tableLabel: null, token: null, sessionId: null }),
}));
