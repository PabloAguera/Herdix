import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Ganaderia } from "@/types";
import { ganaderiasApi } from "@/api/ganaderias";

interface GanaderiaState {
  ganaderias: Ganaderia[];
  ganaderiaActual: Ganaderia | null;

  fetchGanaderias: () => Promise<void>;
  seleccionarGanaderia: (ganaderia: Ganaderia) => void;
  limpiar: () => void;
}

export const useGanaderiaStore = create<GanaderiaState>()(
  persist(
    (set) => ({
      ganaderias: [],
      ganaderiaActual: null,

      fetchGanaderias: async () => {
        const ganaderias = await ganaderiasApi.listar();
        set((state) => {
          const actual = state.ganaderiaActual;
          // Usa la versión recién descargada de la actual (con mi_rol actualizado);
          // si ya no está en la lista, la resetea
          const nueva = (actual && ganaderias.find((g) => g.id === actual.id)) || (ganaderias[0] ?? null);
          // Si nada ha cambiado se conserva el mismo objeto, para que las páginas no recarguen sus datos
          const igual =
            actual && nueva && actual.id === nueva.id && actual.nombre === nueva.nombre &&
            actual.tipo === nueva.tipo && actual.mi_rol === nueva.mi_rol;
          return { ganaderias, ganaderiaActual: igual ? actual : nueva };
        });
      },

      seleccionarGanaderia: (ganaderia) => set({ ganaderiaActual: ganaderia }),

      limpiar: () => set({ ganaderias: [], ganaderiaActual: null }),
    }),
    {
      name: "herdly-ganaderia",
      partialize: (state) => ({ ganaderiaActual: state.ganaderiaActual }),
    }
  )
);
