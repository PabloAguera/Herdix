import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { useConexionStore } from "@/stores/conexionStore";

/**
 * Permisos del usuario en la ganadería actual. Solo sirve para mostrar u ocultar
 * controles: quien decide de verdad es el backend (require_editor / require_admin).
 */
export function usePermisos() {
  const rol = useGanaderiaStore((s) => s.ganaderiaActual?.mi_rol);
  // Sin conexión todo el mundo es de solo lectura: solo se pueden consultar los datos guardados
  const sinConexion = useConexionStore((s) => s.sinConexion);
  return {
    esAdmin: rol === "admin" && !sinConexion,
    esLector: rol === "lector",
    /** Puede registrar, editar y eliminar datos */
    puedeEditar: (rol === "admin" || rol === "colaborador") && !sinConexion,
    sinConexion,
  };
}
