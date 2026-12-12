/**
 * Fecha de hoy en formato YYYY-MM-DD (el de los <input type="date">) según la hora
 * local del dispositivo. No usar new Date().toISOString(): da la fecha en UTC, y en
 * España entre las 00:00 y la 01:00 (02:00 en verano) devolvería la de ayer.
 * Llamarla al abrir cada formulario, no al cargar la app: si la pestaña se queda
 * abierta de un día para otro, la fecha propuesta debe ser la del día nuevo.
 */
export function hoyISO(): string {
  const d = new Date();
  const mes = String(d.getMonth() + 1).padStart(2, "0");
  const dia = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mes}-${dia}`;
}
