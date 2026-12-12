import apiClient from "@/api/client";

/**
 * Descarga en segundo plano las listas completas de la ganadería para que queden
 * guardadas en el dispositivo (lib/cacheOffline.ts) y se puedan consultar sin conexión,
 * aunque no se haya entrado antes en esas páginas. Como mucho una vez cada 10 minutos.
 */
const CADA_MS = 10 * 60 * 1000;
export const CLAVE_PRECARGA = "herdly-precarga-";

export async function precargarGanaderia(gid: number): Promise<void> {
  if (!navigator.onLine) return;
  const clave = `${CLAVE_PRECARGA}${gid}`;
  try {
    if (Date.now() - Number(sessionStorage.getItem(clave) ?? 0) < CADA_MS) return;
    sessionStorage.setItem(clave, String(Date.now()));
  } catch { /* sin almacenamiento: se precarga igual */ }

  const g = `/ganaderias/${gid}`;
  const rutas: [string, Record<string, unknown>?][] = [
    ["/auth/me"],
    ["/ganaderias/"],
    [`${g}/animales/`],
    [`${g}/animales/historial/`],
    [`${g}/animales/nacimientos/`],
    [`${g}/ventas/`],
    [`${g}/compras/`],
    [`${g}/reproduccion/`],
    [`${g}/reproduccion/`, { todas: true }],
    [`${g}/vacunaciones/`],
    [`${g}/gastos/`],
    [`${g}/gastos/resumen`],
    [`${g}/usuarios`],
    [`${g}/avisos/`],
  ];
  // Cada respuesta la guarda el interceptor de api/client.ts; los fallos no importan
  await Promise.allSettled(rutas.map(([url, params]) => apiClient.get(url, { params })));
}
