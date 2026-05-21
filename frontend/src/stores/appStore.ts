import { create } from "zustand";

type AppState = {
  token: string | null;
  activeCollectionId: string | null;
  activeChatId: string | null;
  theme: "dark" | "light";
  setToken: (token: string | null) => void;
  setActiveCollectionId: (id: string | null) => void;
  setActiveChatId: (id: string | null) => void;
  toggleTheme: () => void;
};

export const useAppStore = create<AppState>((set) => ({
  token: localStorage.getItem("token"),
  activeCollectionId: localStorage.getItem("activeCollectionId"),
  activeChatId: localStorage.getItem("activeChatId"),
  theme: (localStorage.getItem("theme") as "dark" | "light") || "dark",
  setToken: (token) => {
    if (token) localStorage.setItem("token", token);
    else localStorage.removeItem("token");
    set({ token });
  },
  setActiveCollectionId: (id) => {
    if (id) localStorage.setItem("activeCollectionId", id);
    else localStorage.removeItem("activeCollectionId");
    set({ activeCollectionId: id });
  },
  setActiveChatId: (id) => {
    if (id) localStorage.setItem("activeChatId", id);
    else localStorage.removeItem("activeChatId");
    set({ activeChatId: id });
  },
  toggleTheme: () =>
    set((state) => {
      const theme = state.theme === "dark" ? "light" : "dark";
      localStorage.setItem("theme", theme);
      return { theme };
    })
}));
