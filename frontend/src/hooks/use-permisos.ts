import { useGanaderiaStore } from "@/stores/ganaderiaStore";

/**
 * Permisos del usuario en la ganadería actual. Solo sirve para mostrar u ocultar
 * controles: quien decide de verdad es el backend (require_editor / require_admin).
 */
export function usePermisos() {
  const rol = useGanaderiaStore((s) => s.ganaderiaActual?.mi_rol);
  return {
    esAdmin: rol === "admin",
    esLector: rol === "lector",
    /** Puede registrar, editar y eliminar datos */
    puedeEditar: rol === "admin" || rol === "colaborador",
  };
}
