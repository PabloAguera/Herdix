/**
 * Copia local (IndexedDB) de las respuestas GET de la API para el modo sin conexión.
 *
 * Cada GET que responde bien se guarda; si más tarde la misma petición falla por falta
 * de conexión, se devuelve la copia. Algunas peticiones que no se hayan hecho nunca se
 * pueden sacar de otra guardada (ver `derivar`): las listas filtradas por año salen de
 * la lista completa, la ficha de un animal sale del censo, etc. Así basta con precargar
 * las listas completas (lib/precarga.ts) para que todas las páginas funcionen.
 *
 * La copia es del usuario que ha iniciado sesión: se borra al entrar y al salir.
 */
import type { InternalAxiosRequestConfig } from "axios";

const BD = "herdly-offline";
const ALMACEN = "respuestas";

export interface Guardado {
  data: unknown;
  /** Cuándo se descargó (ms) */
  fecha: number;
}

let bd: Promise<IDBDatabase> | null = null;

function abrir(): Promise<IDBDatabase> {
  if (!bd) {
    bd = new Promise((resolve, reject) => {
      const req = indexedDB.open(BD, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(ALMACEN);
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
    bd.catch(() => { bd = null; });
  }
  return bd;
}

async function operar<T>(modo: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | undefined> {
  try {
    const db = await abrir();
    return await new Promise<T>((resolve, reject) => {
      const req = fn(db.transaction(ALMACEN, modo).objectStore(ALMACEN));
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  } catch {
    return undefined; // Sin IndexedDB (p. ej. navegación privada): simplemente no hay copia
  }
}

// Peticiones GET que no se guardan: generan datos nuevos o son de inicio de sesión
const NO_GUARDAR = [/\/crotal-aleatorio$/, /^\/auth\/(?!me$)/];

/** Clave de la copia: ruta + parámetros ordenados. null si no se guarda. */
export function claveDe(config: InternalAxiosRequestConfig): string | null {
  if ((config.method ?? "get").toLowerCase() !== "get") return null;
  const ruta = (config.url ?? "").replace(/^https?:\/\/[^/]+/, "");
  if (NO_GUARDAR.some((r) => r.test(ruta))) return null;
  const params = Object.entries((config.params ?? {}) as Record<string, unknown>)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .sort(([a], [b]) => a.localeCompare(b));
  return params.length ? `${ruta}?${params.map(([k, v]) => `${k}=${v}`).join("&")}` : ruta;
}

export async function guardar(clave: string, data: unknown): Promise<void> {
  const valor: Guardado = { data, fecha: Date.now() };
  await operar("readwrite", (s) => s.put(valor, clave));
}

const leerExacto = (clave: string) => operar<Guardado | undefined>("readonly", (s) => s.get(clave));

/** Copia de esa petición, o una deducida de otra que sí está guardada */
export async function leer(clave: string): Promise<Guardado | undefined> {
  return (await leerExacto(clave)) ?? (await derivar(clave));
}

export async function vaciar(): Promise<void> {
  await operar("readwrite", (s) => s.clear());
  // Que la siguiente sesión vuelva a precargarlo todo (lib/precarga.ts)
  try {
    Object.keys(sessionStorage).filter((k) => k.startsWith("herdly-precarga-")).forEach((k) => sessionStorage.removeItem(k));
  } catch { /* sin almacenamiento */ }
}

// ─── Respuestas deducidas de otras ────────────────────────────────────────────

type Fila = Record<string, unknown>;
const anioDe = (x: Fila) =>
  x.anio != null ? String(x.anio) : String(x.fecha ?? x.fecha_exacta ?? "").slice(0, 4);

async function derivar(clave: string): Promise<Guardado | undefined> {
  const [ruta, query = ""] = clave.split("?");
  const p = new URLSearchParams(query);

  // Listas filtradas por año y/o categoría → la lista completa, filtrada aquí
  const nombres = [...p.keys()];
  if (nombres.length > 0 && nombres.every((k) => k === "anio" || k === "categoria")) {
    const completa = await leerExacto(ruta);
    if (completa && Array.isArray(completa.data)) {
      const anio = p.get("anio");
      const categoria = p.get("categoria");
      const data = (completa.data as Fila[]).filter(
        (x) => (!anio || anioDe(x) === anio) && (!categoria || x.categoria === categoria),
      );
      return { data, fecha: completa.fecha };
    }
    return undefined;
  }
  if (query) return undefined;

  // Preñeces activas → todas, quitando las ya confirmadas
  if (/^\/ganaderias\/\d+\/reproduccion\/$/.test(ruta)) {
    const todas = await leerExacto(`${ruta}?todas=true`);
    if (todas && Array.isArray(todas.data)) {
      return { data: (todas.data as Fila[]).filter((x) => !x.confirmado), fecha: todas.fecha };
    }
  }

  // Ficha de un animal del censo → la lista del censo
  const animal = ruta.match(/^\/ganaderias\/(\d+)\/animales\/([^/]+)$/);
  if (animal) {
    const censo = await leerExacto(`/ganaderias/${animal[1]}/animales/`);
    const crotal = decodeURIComponent(animal[2]);
    const encontrado = Array.isArray(censo?.data) && (censo!.data as Fila[]).find((a) => a.crotal === crotal);
    if (encontrado) return { data: encontrado, fecha: censo!.fecha };
  }

  // Una ganadería → la lista de ganaderías del usuario
  const ganaderia = ruta.match(/^\/ganaderias\/(\d+)$/);
  if (ganaderia) {
    const lista = await leerExacto("/ganaderias/");
    const encontrada = Array.isArray(lista?.data) && (lista!.data as Fila[]).find((g) => String(g.id) === ganaderia[1]);
    if (encontrada) return { data: encontrada, fecha: lista!.fecha };
  }
  return undefined;
}
