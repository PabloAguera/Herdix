import type { RolUsuario } from "@/types";

/** Nombre visible de cada rol dentro de una ganadería. */
export const ROL_LABEL: Record<RolUsuario, string> = {
  admin: "Administrador",
  colaborador: "Colaborador",
  lector: "Solo lectura",
};

/** Roles que el admin puede asignar a un miembro. */
export const ROLES_ASIGNABLES: { value: RolAsignable; descripcion: string }[] = [
  { value: "lector", descripcion: "ve todas las páginas y usa el asistente, sin modificar nada" },
  { value: "colaborador", descripcion: "además, registra, edita y elimina datos" },
];

export type RolAsignable = Exclude<RolUsuario, "admin">;
