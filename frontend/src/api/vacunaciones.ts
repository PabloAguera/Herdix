import apiClient from "./client";
import type { Vacunacion, VacunacionCreate } from "@/types";

const base = (gid: number) => `/ganaderias/${gid}/vacunaciones`;

export const vacunacionesApi = {
  listar: (gid: number, anio?: number) =>
    apiClient.get<Vacunacion[]>(`${base(gid)}/`, { params: anio ? { anio } : {} }).then((r) => r.data),

  /** Misma vacuna y fecha para uno o varios animales: una fila por animal */
  crear: (gid: number, data: VacunacionCreate) =>
    apiClient.post<Vacunacion[]>(`${base(gid)}/`, data).then((r) => r.data),

  eliminar: (gid: number, id: number) => apiClient.delete(`${base(gid)}/${id}`),

  sugerencias: (gid: number) => apiClient.get<string[]>(`${base(gid)}/sugerencias`).then((r) => r.data),
};
