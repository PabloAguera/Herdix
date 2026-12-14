import apiClient from "./client";
import type {
  Animal,
  AnimalCreate,
  AnimalUpdate,
  AnimalHistorial,
  AnimalSalidaRequest,
  VentaLoteRequest,
  Nacimiento,
  NacimientoCreate,
  Venta,
  LiquidacionRequest,
  Compra,
  CompraCreate,
  Prenez,
  PrenezCreate,
  PrenezUpdate,
} from "@/types";

const base = (gid: number) => `/ganaderias/${gid}/animales`;

export const animalesApi = {
  // ── Animales activos ──────────────────────────────────────────────────
  listar: (ganaderiaId: number) =>
    apiClient.get<Animal[]>(`${base(ganaderiaId)}/`).then((r) => r.data),

  obtener: (ganaderiaId: number, crotal: string) =>
    apiClient.get<Animal>(`${base(ganaderiaId)}/${crotal}`).then((r) => r.data),

  crear: (ganaderiaId: number, data: AnimalCreate) =>
    apiClient.post<Animal>(`${base(ganaderiaId)}/`, data).then((r) => r.data),

  actualizar: (ganaderiaId: number, crotal: string, data: AnimalUpdate) =>
    apiClient.patch<Animal>(`${base(ganaderiaId)}/${crotal}`, data).then((r) => r.data),

  /** Crotal aleatorio con el formato de la especie que no se ha usado nunca en la app */
  generarCrotal: (ganaderiaId: number, prefijo?: string) =>
    apiClient
      .get<{ crotal: string }>(`${base(ganaderiaId)}/crotal-aleatorio`, { params: { prefijo } })
      .then((r) => r.data.crotal),

  /** Sustituye el crotal (p. ej. provisional → oficial) dentro del plazo permitido */
  cambiarCrotal: (ganaderiaId: number, crotal: string, nuevoCrotal: string) =>
    apiClient
      .patch<Animal>(`${base(ganaderiaId)}/${crotal}/crotal`, { nuevo_crotal: nuevoCrotal })
      .then((r) => r.data),

  eliminar: (ganaderiaId: number, crotal: string) =>
    apiClient.delete(`${base(ganaderiaId)}/${crotal}`),

  registrarSalida: (ganaderiaId: number, crotal: string, data: AnimalSalidaRequest) =>
    apiClient.post<AnimalHistorial>(`${base(ganaderiaId)}/${crotal}/salida`, data).then((r) => r.data),

  /** Vende uno o varios animales a la vez. Todo o nada. */
  venderLote: (ganaderiaId: number, data: VentaLoteRequest) =>
    apiClient.post<AnimalHistorial[]>(`${base(ganaderiaId)}/ventas-lote`, data).then((r) => r.data),

  // ── Historial ─────────────────────────────────────────────────────────
  listarHistorial: (ganaderiaId: number) =>
    apiClient.get<AnimalHistorial[]>(`${base(ganaderiaId)}/historial/`).then((r) => r.data),

  /** Deshace una baja concreta (por su id: un animal recomprado puede tener varias) */
  eliminarHistorial: (ganaderiaId: number, historialId: number) =>
    apiClient
      .delete<{ devuelto_al_censo: boolean }>(`${base(ganaderiaId)}/historial/${historialId}`)
      .then((r) => r.data),

  // ── Nacimientos ───────────────────────────────────────────────────────
  listarNacimientos: (ganaderiaId: number, anio?: number) =>
    apiClient
      .get<Nacimiento[]>(`${base(ganaderiaId)}/nacimientos/`, { params: anio ? { anio } : {} })
      .then((r) => r.data),

  registrarNacimiento: (ganaderiaId: number, data: NacimientoCreate) =>
    apiClient.post<Nacimiento>(`${base(ganaderiaId)}/nacimientos/`, data).then((r) => r.data),

  eliminarNacimiento: (ganaderiaId: number, nacimientoId: number, eliminarAnimal = false) =>
    apiClient.delete(`${base(ganaderiaId)}/nacimientos/${nacimientoId}`, { params: { eliminar_animal: eliminarAnimal } }),

  // ── Ventas ────────────────────────────────────────────────────────────
  listarVentas: (ganaderiaId: number, anio?: number) =>
    apiClient
      .get<Venta[]>(`/ganaderias/${ganaderiaId}/ventas/`, { params: anio ? { anio } : {} })
      .then((r) => r.data),

  /** Completa o corrige el importe de una venta a carne pendiente de liquidar */
  liquidarVenta: (ganaderiaId: number, ventaId: number, data: LiquidacionRequest) =>
    apiClient
      .put<Venta>(`/ganaderias/${ganaderiaId}/ventas/${ventaId}/liquidacion`, data)
      .then((r) => r.data),

  eliminarVenta: (ganaderiaId: number, ventaId: number) =>
    apiClient.delete(`/ganaderias/${ganaderiaId}/ventas/${ventaId}`),

  // ── Compras ───────────────────────────────────────────────────────────────
  listarCompras: (ganaderiaId: number, anio?: number) =>
    apiClient
      .get<Compra[]>(`/ganaderias/${ganaderiaId}/compras/`, { params: anio ? { anio } : {} })
      .then((r) => r.data),

  registrarCompra: (ganaderiaId: number, data: CompraCreate) =>
    apiClient.post<Compra>(`/ganaderias/${ganaderiaId}/compras/`, data).then((r) => r.data),

  eliminarCompra: (ganaderiaId: number, compraId: number, eliminarAnimal = true) =>
    apiClient.delete(`/ganaderias/${ganaderiaId}/compras/${compraId}`, { params: { eliminar_animal: eliminarAnimal } }),

  // ── Reproducción ──────────────────────────────────────────────────────────
  listarPrenyeces: (ganaderiaId: number, todas = false) =>
    apiClient
      .get<Prenez[]>(`/ganaderias/${ganaderiaId}/reproduccion/`, { params: todas ? { todas: true } : {} })
      .then((r) => r.data),

  registrarPrenez: (ganaderiaId: number, data: PrenezCreate) =>
    apiClient.post<Prenez>(`/ganaderias/${ganaderiaId}/reproduccion/`, data).then((r) => r.data),

  actualizarPrenez: (ganaderiaId: number, prenezId: number, data: PrenezUpdate) =>
    apiClient.patch<Prenez>(`/ganaderias/${ganaderiaId}/reproduccion/${prenezId}`, data).then((r) => r.data),

  confirmarPrenez: (ganaderiaId: number, prenezId: number) =>
    apiClient.patch<Prenez>(`/ganaderias/${ganaderiaId}/reproduccion/${prenezId}/confirmar`).then((r) => r.data),

  eliminarPrenez: (ganaderiaId: number, prenezId: number) =>
    apiClient.delete(`/ganaderias/${ganaderiaId}/reproduccion/${prenezId}`),
};
