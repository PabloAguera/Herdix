/** Texto del diálogo para deshacer una salida (venta, muerte…) registrada por error. */
export function textoDeshacerSalida(s: { crotal: string; nombre: string | null; motivo_salida: string; precio: string | null }) {
  const nombre = s.nombre ?? s.crotal;
  const vuelve = s.crotal.startsWith("HIST-")
    ? `${nombre} no estaba en el censo, así que solo se borrará el registro.`
    : `${nombre} volverá al censo activo con los datos que tenía.`;
  const cuenta = s.motivo_salida === "venta" ? "La venta" : "La salida";
  const sujeto = s.precio ? `${cuenta} y su importe dejarán` : `${cuenta} dejará`;
  return `${vuelve} ${sujeto} de contar en los totales.`;
}
