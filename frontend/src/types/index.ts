// ─── Usuario ───────────────────────────────────────────────────────────────

export interface Usuario {
  id: number;
  nombre: string;
  email: string;
  email_verificado: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

// ─── Ganadería ─────────────────────────────────────────────────────────────

export type TipoGanaderia = "bovino" | "equino";

export interface Ganaderia {
  id: number;
  nombre: string;
  tipo: TipoGanaderia;
  created_by: number;
  created_at: string;
  /** Rol del usuario actual en esta ganadería */
  mi_rol?: RolUsuario | null;
}

export type RolUsuario = "admin" | "colaborador" | "lector";

/** Ganadería eliminada que su admin aún puede restaurar */
export interface GanaderiaPapelera {
  id: number;
  nombre: string;
  tipo: TipoGanaderia;
  eliminada_en: string;
  /** A partir de esta fecha se borra definitivamente */
  borrado_definitivo: string;
  dias_restantes: number;
}
export type EstadoInvitacion = "activa" | "revocada";

export interface Invitacion {
  id: number;
  ganaderia_id: number;
  token: string;
  estado: EstadoInvitacion;
  creada_by: number;
  created_at: string;
}

export interface Miembro {
  usuario_id: number;
  nombre: string;
  email: string;
  rol: RolUsuario;
  joined_at: string;
}

// ─── Animal ────────────────────────────────────────────────────────────────

export type Sexo = "macho" | "hembra";
export type RolAnimal = "madre" | "padre" | "recría";
export type MotivoSalida = "venta" | "muerte natural" | "depredador" | "sacrificio" | "cesión";

export interface Animal {
  crotal: string;
  nombre: string | null;
  fecha_nacimiento: string;
  sexo: Sexo;
  rol: RolAnimal;
  composicion_racial: Record<string, number>;
  raza_texto: string | null;
  padre_crotal: string | null;
  padre_desc: string | null;
  madre_crotal: string | null;
  ganaderia_id: number;
  /** Texto libre del ganadero (vacunas, tratamientos…) */
  observaciones?: string | null;
  // Crotal provisional y cambio de crotal (solo animales en censo).
  // Cada animal admite un cambio de crotal; después solo el admin puede corregirlo.
  fecha_alta?: string | null;
  crotal_provisional?: boolean;
  crotal_cambiado?: boolean;
  crotal_editable?: boolean;
}

export interface AnimalCreate {
  /** Si se omite, el backend asigna un crotal provisional */
  crotal?: string;
  nombre?: string;
  fecha_nacimiento: string;
  sexo: Sexo;
  rol: RolAnimal;
  composicion_racial: Record<string, number>;
  padre_crotal?: string;
  padre_desc?: string;
  madre_crotal?: string;
  ganaderia_id: number;
}

export interface AnimalUpdate {
  nombre?: string;
  rol?: RolAnimal;
  composicion_racial?: Record<string, number>;
  padre_crotal?: string;
  padre_desc?: string;
  madre_crotal?: string;
  /** Cadena vacía para borrarlas */
  observaciones?: string;
}

// ─── Historial ─────────────────────────────────────────────────────────────

export interface AnimalHistorial extends Animal {
  /** Id de la baja: un mismo animal (crotal) puede tener varias si se recompra */
  id: number;
  fecha_salida: string;
  motivo_salida: MotivoSalida;
  precio: string | null;
  comprador: string | null;
  notas: string | null;
  /** Venta a carne cuyo importe llegará en la liquidación del matadero */
  pendiente_liquidar?: boolean;
}

export type DestinoVenta = "carne" | "vida";

export interface AnimalSalidaRequest {
  crotal: string;
  fecha_salida: string;
  motivo_salida: MotivoSalida;
  precio?: string;
  comprador?: string;
  destino?: DestinoVenta;
  notas?: string;
  /** Solo en ventas a carne, sin precio */
  pendiente_liquidar?: boolean;
}

/** Baja de uno o varios animales del censo con los mismos datos (precio por animal). */
export interface VentaLoteRequest {
  crotales: string[];
  motivo_salida?: MotivoSalida;
  fecha_venta: string;
  /** Precio de venta o indemnización; opcional salvo en ventas */
  precio?: string;
  comprador?: string;
  destino: DestinoVenta;
  notas?: string;
  /** Solo en ventas a carne, sin precio */
  pendiente_liquidar?: boolean;
}

// ─── Nacimientos ───────────────────────────────────────────────────────────

export interface Nacimiento {
  id: number;
  anio: number;
  fecha_exacta: string | null;
  crotal_animal: string;
  sexo: Sexo | null;
  crotal_madre: string;
  crotal_padre: string | null;
  padre_desc: string | null;
  ganaderia_id: number;
  notas: string | null;
}

export interface NacimientoCreate {
  anio: number;
  fecha_exacta?: string;
  /** Si se omite, el backend asigna un crotal provisional */
  crotal_animal?: string;
  sexo: Sexo;
  crotal_madre: string;
  crotal_padre?: string;
  padre_desc?: string;
  padre_ext_raza?: string;
  ganaderia_id: number;
  notas?: string;
}

// ─── Compras ───────────────────────────────────────────────────────────────

export interface Compra {
  id: number;
  anio: number;
  fecha_exacta: string | null;
  crotal_animal: string;
  ganaderia_id: number;
  vendedor: string | null;
  precio: string;
  notas: string | null;
}

export interface CompraCreate {
  anio: number;
  fecha_exacta?: string;
  crotal_animal: string;
  ganaderia_id: number;
  vendedor?: string;
  precio: number;
  notas?: string;
}

// ─── Reproducción ──────────────────────────────────────────────────────────

export interface Prenez {
  id: number;
  ganaderia_id: number;
  crotal_madre: string;
  fecha_cubricion: string;
  fecha_esperada_parto: string;
  crotal_padre: string | null;
  padre_desc: string | null;
  padre_ext_raza: string | null;
  confirmado: boolean;
  notas: string | null;
}

export interface PrenezCreate {
  ganaderia_id: number;
  crotal_madre: string;
  fecha_cubricion: string;
  crotal_padre?: string;
  padre_desc?: string;
  padre_ext_raza?: string;
  notas?: string;
}

export interface PrenezUpdate {
  fecha_cubricion?: string;
  crotal_padre?: string | null;
  padre_desc?: string | null;
  padre_ext_raza?: string | null;
  notas?: string | null;
}

// ─── Ventas ────────────────────────────────────────────────────────────────

export interface Venta {
  id: number;
  /** Baja de la que sale la venta */
  historial_id: number | null;
  anio: number;
  fecha_exacta: string | null;
  crotal_animal: string;
  ganaderia_id: number;
  comprador: string | null;
  /** Vacío mientras la venta a carne está pendiente de liquidar */
  precio: string | null;
  destino: DestinoVenta;
  notas: string | null;
  peso_canal_kg: string | null;
  precio_kg: string | null;
  fecha_liquidacion: string | null;
  pendiente_liquidar: boolean;
}

/** Liquidación de una venta a carne: kg de canal × €/kg, o el importe total. */
export interface LiquidacionRequest {
  peso_canal_kg?: string;
  precio_kg?: string;
  precio?: string;
  fecha_liquidacion?: string;
}

// ─── Gastos ────────────────────────────────────────────────────────────────

// ─── Vacunación ────────────────────────────────────────────────────────────

export interface Vacunacion {
  id: number;
  ganaderia_id: number;
  crotal_animal: string;
  nombre_animal: string | null;
  vacuna: string;
  fecha: string;
}

export interface VacunacionCreate {
  crotales: string[];
  vacuna: string;
  fecha: string;
}

export type CategoriaGasto = "alimentacion" | "veterinario" | "fincas" | "otros";

export interface Gasto {
  id: number;
  ganaderia_id: number;
  fecha: string;
  categoria: CategoriaGasto;
  tipo: string;
  vendedor: string | null;
  precio: string;
  notas: string | null;
}

export interface GastoCreate {
  fecha: string;
  categoria: CategoriaGasto;
  tipo: string;
  vendedor?: string | null;
  precio: number;
  notas?: string | null;
}

export interface ResumenAnioGastos {
  anio: number;
  alimentacion: string;
  veterinario: string;
  fincas: string;
  otros: string;
  total: string;
}

export interface SugerenciasGastos {
  vendedores: string[];
  tipos: string[];
}
