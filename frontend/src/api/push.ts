import apiClient from "./client";

export interface Aviso {
  clave: string;
  tipo: "parto" | "celo" | "celo_potro" | "fin_ciclo";
  crotal: string;
  nombre: string;
  dias: number;
  titulo: string;
  mensaje: string;
  url: string;
}

export const pushApi = {
  clavePublica: () => apiClient.get<{ clave: string }>("/push/clave-publica").then((r) => r.data.clave),
  suscribir: (sub: PushSubscriptionJSON) => apiClient.post("/push/suscripciones", sub).then((r) => r.data),
  darDeBaja: (endpoint: string) => apiClient.post("/push/suscripciones/baja", { endpoint }).then((r) => r.data),
  prueba: () => apiClient.post<{ enviadas: number }>("/push/prueba").then((r) => r.data),
  /** Avisos activos hoy en la ganadería (los mismos que se notifican) */
  avisos: (gid: number) => apiClient.get<Aviso[]>(`/ganaderias/${gid}/avisos/`).then((r) => r.data),
};
