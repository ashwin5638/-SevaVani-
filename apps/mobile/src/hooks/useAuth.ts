import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import AsyncStorage from "@react-native-async-storage/async-storage";
import { api, setAuthHandlers } from "@/api/client";

interface Worker {
  id: string;
  name: string;
  phone: string;
  role: string;
  language: string;
  village?: string;
  district?: string;
  state?: string;
}

interface AuthState {
  worker: Worker | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  login: (phone: string, otp: string) => Promise<void>;
  logout: () => void;
  initializeAuth: () => Promise<void>;
  refreshAccessToken: () => Promise<void>;
  setWorker: (worker: Worker) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      worker: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,

      login: async (phone: string, otp: string) => {
        const res = await api.post("/v1/auth/otp/verify", { phone, otp });
        const { access_token, refresh_token, worker } = res.data;
        set({
          worker,
          accessToken: access_token,
          refreshToken: refresh_token,
          isAuthenticated: true,
        });
      },

      logout: () => {
        set({
          worker: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
        });
      },

      initializeAuth: async () => {
        const state = get();
        if (state.refreshToken) {
          try {
            await get().refreshAccessToken();
          } catch {
            get().logout();
          }
        }
      },

      refreshAccessToken: async () => {
        const { refreshToken } = get();
        if (!refreshToken) throw new Error("No refresh token");

        const res = await api.post("/v1/auth/refresh", { refresh_token: refreshToken });
        set({
          accessToken: res.data.access_token,
          refreshToken: res.data.refresh_token,
        });
      },

      setWorker: (worker: Worker) => {
        set({ worker });
      },
    }),
    {
      name: "sevavani-auth",
      storage: createJSONStorage(() => AsyncStorage),
      partialize: (state) => ({
        worker: state.worker,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);

setAuthHandlers({
  getAccessToken: () => useAuthStore.getState().accessToken,
  refreshAccessToken: () => useAuthStore.getState().refreshAccessToken(),
  logout: () => useAuthStore.getState().logout(),
});

export const useAuth = () => {
  const { worker, accessToken, isAuthenticated, login, logout, initializeAuth, refreshAccessToken, setWorker } =
    useAuthStore();
  return { worker, accessToken, isAuthenticated, login, logout, initializeAuth, refreshAccessToken, setWorker };
};