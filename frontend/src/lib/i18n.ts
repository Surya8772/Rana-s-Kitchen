import { create } from "zustand";

export type Lang = "en" | "hi";

const STORAGE_KEY = "ranas_lang";

function loadLang(): Lang {
  try {
    const v = localStorage.getItem(STORAGE_KEY);
    return v === "hi" ? "hi" : "en";
  } catch {
    return "en";
  }
}

type LangState = {
  lang: Lang;
  setLang: (lang: Lang) => void;
  toggle: () => void;
};

export const useLangStore = create<LangState>((set, get) => ({
  lang: loadLang(),
  setLang: (lang) => {
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch {
      // ignore storage errors
    }
    if (typeof document !== "undefined") {
      document.documentElement.lang = lang;
    }
    set({ lang });
  },
  toggle: () => get().setLang(get().lang === "en" ? "hi" : "en"),
}));

export const TRANSLATIONS = {
  en: {
    menu: "Menu",
    popularDishes: "Popular dishes",
    jainFriendly: "Jain-friendly",
    mildOnly: "Mild only (≤1)",
    noMatching: "No matching items",
    orders: "Orders",
    callWaiter: "Call waiter",
    calling: "Calling…",
    waiterNotified: "Waiter notified",
    cart: "Cart",
    yourOrders: "Your orders",
    requestBill: "Request bill",
    requestingBill: "Requesting bill…",
    backToMenu: "Back to menu",
    noOrdersYet: "No orders yet",
    browseMenu: "Browse the menu",
    billRequestedBanner: "Bill requested. Waiting for counter to issue your bill (ordering is paused).",
    sendBillWhatsapp: "Send my bill on WhatsApp",
    downloadPdf: "Download PDF e-bill",
    reviews: "Reviews",
  },
  hi: {
    menu: "मेनू",
    popularDishes: "लोकप्रिय व्यंजन",
    jainFriendly: "जैन अनुकूल",
    mildOnly: "कम तीखा (≤1)",
    noMatching: "कोई व्यंजन नहीं मिला",
    orders: "ऑर्डर",
    callWaiter: "वेटर बुलाएं",
    calling: "बुला रहे हैं…",
    waiterNotified: "वेटर को सूचना भेजी गई",
    cart: "कार्ट",
    yourOrders: "आपके ऑर्डर",
    requestBill: "बिल मंगवाएं",
    requestingBill: "बिल मंगवा रहे हैं…",
    backToMenu: "मेनू पर वापस जाएं",
    noOrdersYet: "अभी कोई ऑर्डर नहीं है",
    browseMenu: "मेनू देखें",
    billRequestedBanner: "बिल का अनुरोध किया गया है। काउंटर से बिल जारी होने की प्रतीक्षा करें।",
    sendBillWhatsapp: "मेरा बिल व्हाट्सऐप पर भेजें",
    downloadPdf: "PDF ई-बिल डाउनलोड करें",
    reviews: "समीक्षाएं",
  },
} as const;

export type TranslationKey = keyof typeof TRANSLATIONS.en;

export function useT() {
  const lang = useLangStore((s) => s.lang);
  return (key: TranslationKey) => TRANSLATIONS[lang][key];
}
