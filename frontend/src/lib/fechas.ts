/**
 * Fecha de hoy en formato YYYY-MM-DD (el de los <input type="date">) según la hora
 * local del dispositivo. No usar new Date().toISOString(): da la fecha en UTC, y en
 * España entre las 00:00 y la 01:00 (02:00 en verano) devolvería la de ayer.
 * Llamarla al abrir cada formulario, no al cargar la app: si la pestaña se queda
 * abierta de un día para otro, la fecha propuesta debe ser la del día nuevo.
 */
export function hoyISO(): string {
  return fechaISO(new Date());
}

/** Date → YYYY-MM-DD con la fecha local (no UTC) */
export function fechaISO(d: Date): string {
  const mes = String(d.getMonth() + 1).padStart(2, "0");
  const dia = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mes}-${dia}`;
}

/** YYYY-MM-DD → Date a las 00:00 locales (new Date("YYYY-MM-DD") la interpreta en UTC) */
export function desdeISO(iso: string): Date {
  const [a, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(a, m - 1, d);
}

export function sumarDias(iso: string, dias: number): string {
  const d = desdeISO(iso);
  d.setDate(d.getDate() + dias);
  return fechaISO(d);
}

/** Lunes de la semana de esa fecha */
export function inicioSemana(iso: string): string {
  const d = desdeISO(iso);
  return sumarDias(iso, -((d.getDay() + 6) % 7));
}
