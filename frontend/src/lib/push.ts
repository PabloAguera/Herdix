import { pushApi } from "@/api/push";

/** Si este navegador puede recibir notificaciones push */
export const pushSoportado = () =>
  typeof window !== "undefined" && "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

/** iPhone/iPad: solo admiten notificaciones con la app añadida a la pantalla de inicio */
export const esIOS = () =>
  /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
export const appInstalada = () =>
  window.matchMedia("(display-mode: standalone)").matches || (navigator as unknown as { standalone?: boolean }).standalone === true;

function base64ADatos(base64: string): Uint8Array {
  const relleno = "=".repeat((4 - (base64.length % 4)) % 4);
  const binario = atob((base64 + relleno).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(binario, (c) => c.charCodeAt(0));
}

async function registro(): Promise<ServiceWorkerRegistration | undefined> {
  if (!pushSoportado()) return undefined;
  return navigator.serviceWorker.getRegistration();
}

/** Suscripción de este dispositivo, si las notificaciones están activadas */
export async function suscripcionActual(): Promise<PushSubscription | null> {
  return (await (await registro())?.pushManager.getSubscription()) ?? null;
}

/** Pide permiso y activa las notificaciones en este dispositivo */
export async function activarNotificaciones(): Promise<NotificationPermission> {
  const permiso = await Notification.requestPermission();
  if (permiso !== "granted") return permiso;
  const reg = await registro();
  if (!reg) throw new Error("sin-service-worker");
  const clave = await pushApi.clavePublica();
  const sub =
    (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: base64ADatos(clave) as BufferSource }));
  await pushApi.suscribir(sub.toJSON());
  return permiso;
}

export async function desactivarNotificaciones(): Promise<void> {
  const sub = await suscripcionActual();
  if (!sub) return;
  await pushApi.darDeBaja(sub.endpoint).catch(() => { /* el servidor la borrará al fallar el envío */ });
  await sub.unsubscribe();
}

/** Al cerrar sesión: este dispositivo deja de recibir avisos (sin llamar al servidor) */
export async function olvidarDispositivo(): Promise<void> {
  try {
    await (await suscripcionActual())?.unsubscribe();
  } catch { /* nada que hacer */ }
}

/**
 * Al abrir la app con sesión: si este dispositivo tiene las notificaciones activadas,
 * se vuelve a enviar la suscripción para que quede a nombre de quien ha iniciado sesión.
 */
export async function sincronizarSuscripcion(): Promise<void> {
  try {
    const sub = await suscripcionActual();
    if (sub && Notification.permission === "granted") await pushApi.suscribir(sub.toJSON());
  } catch { /* sin conexión o sin claves en el servidor */ }
}
