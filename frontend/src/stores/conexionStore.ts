import { create } from "zustand";

interface ConexionState {
  /** La última petición a la API no llegó al servidor: se muestran los datos guardados */
  sinConexion: boolean;
  /** Se ha vuelto a tener conexión, pero la página aún muestra datos guardados */
  recuperada: boolean;
  /** Fecha (ms) del dato guardado más antiguo que se está mostrando */
  datosDe: number | null;
  marcarSinConexion: () => void;
  usandoDatosDe: (fecha: number) => void;
  marcarConConexion: () => void;
  ocultarRecuperada: () => void;
}

/** Estado de la conexión con la API (no se guarda entre sesiones) */
export const useConexionStore = create<ConexionState>()((set, get) => ({
  sinConexion: typeof navigator !== "undefined" && navigator.onLine === false,
  recuperada: false,
  datosDe: null,
  marcarSinConexion: () => { if (!get().sinConexion) set({ sinConexion: true, recuperada: false }); },
  usandoDatosDe: (fecha) => {
    const actual = get().datosDe;
    if (actual === null || fecha < actual) set({ datosDe: fecha });
  },
  marcarConConexion: () => {
    if (get().sinConexion) set({ sinConexion: false, recuperada: true });
  },
  ocultarRecuperada: () => set({ recuperada: false, datosDe: null }),
}));
