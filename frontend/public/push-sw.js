/* Notificaciones push de Herdix. Se carga dentro del service worker que genera
   vite-plugin-pwa (vite.config.ts → workbox.importScripts). */

self.addEventListener("push", (event) => {
  let datos = {};
  try {
    datos = event.data ? event.data.json() : {};
  } catch (e) {
    datos = { cuerpo: event.data ? event.data.text() : "" };
  }
  event.waitUntil(
    self.registration.showNotification(datos.titulo || "Herdix", {
      body: datos.cuerpo || "",
      icon: "/pwa-192x192.png",
      badge: "/favicon-32x32.png",
      lang: "es",
      // Misma etiqueta = sustituye a la anterior en vez de acumularse
      tag: datos.etiqueta || undefined,
      data: { url: datos.url || "/" },
    })
  );
});

// Al tocar la notificación: abre la app (o la trae al frente) en la página del aviso
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL((event.notification.data && event.notification.data.url) || "/", self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((ventanas) => {
      for (const ventana of ventanas) {
        if ("focus" in ventana) {
          return ventana.focus().then((v) => (v && "navigate" in v ? v.navigate(url) : null)).catch(() => null);
        }
      }
      return self.clients.openWindow(url);
    })
  );
});
