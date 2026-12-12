import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Usuario } from "@/types";
import { authApi } from "@/api/auth";
import { vaciar as vaciarDatosGuardados } from "@/lib/cacheOffline";
import { olvidarDispositivo } from "@/lib/push";

interface AuthState {
  usuario: Usuario | null;
  token: string | null;
  isAuthenticated: boolean;

  login: (email: string, password: string) => Promise<void>;
  /** Inicia sesión con un token ya emitido (tras verificar el email o cambiar la contraseña). */
  iniciarSesionConToken: (token: string) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      usuario: null,
      token: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const { access_token } = await authApi.login({ email, password });
        await vaciarDatosGuardados(); // puede ser otra persona en el mismo dispositivo
        localStorage.setItem("access_token", access_token);
        const usuario = await authApi.me();
        set({ token: access_token, usuario, isAuthenticated: true });
      },

      iniciarSesionConToken: async (token) => {
        await vaciarDatosGuardados();
        localStorage.setItem("access_token", token);
        const usuario = await authApi.me();
        set({ token, usuario, isAuthenticated: true });
      },

      logout: () => {
        localStorage.removeItem("access_token");
        // Los datos guardados para el modo sin conexión no deben quedar en el dispositivo
        void vaciarDatosGuardados();
        // Este dispositivo deja de recibir los avisos de esta cuenta
        void olvidarDispositivo();
        set({ token: null, usuario: null, isAuthenticated: false });
      },

      fetchMe: async () => {
        try {
          const usuario = await authApi.me();
          set({ usuario, isAuthenticated: true });
        } catch {
          set({ token: null, usuario: null, isAuthenticated: false });
        }
      },
    }),
    {
      name: "herdly-auth",
      partialize: (state) => ({ token: state.token }),
    }
  )
);
