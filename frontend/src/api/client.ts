import axios, { type AxiosResponse } from "axios";
import { claveDe, guardar, leer, vaciar } from "@/lib/cacheOffline";
import { useConexionStore } from "@/stores/conexionStore";

// En desarrollo local, "/api" pasa por el proxy de Vite hacia localhost:8000.
// En producción (Vercel), no hay proxy, así que se usa la URL completa del backend
// definida en la variable de entorno VITE_API_URL (configurada en el panel de Vercel).
const baseURL = import.meta.env.VITE_API_URL || "/api";

const apiClient = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
});

// Tiempo máximo para las consultas: con cobertura muy mala es mejor enseñar los datos
// guardados que dejar la pantalla cargando indefinidamente
const ESPERA_CONSULTAS_MS = 20000;

// Inyecta el token JWT en cada request si existe
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  if ((config.method ?? "get").toLowerCase() === "get" && !config.timeout) {
    config.timeout = ESPERA_CONSULTAS_MS;
  }
  return config;
});

// Endpoints públicos de autenticación: un 401 aquí significa "credenciales
// incorrectas", no "sesión caducada", así que no se redirige (se muestra el error).
const RUTAS_PUBLICAS = ["/auth/login", "/auth/register", "/auth/verificar-email",
  "/auth/reenviar-verificacion", "/auth/olvide-password", "/auth/restablecer-password"];

// Modo sin conexión: cada GET correcto se guarda en el dispositivo; si una petición no
// llega al servidor, los GET se responden con la copia guardada (lib/cacheOffline.ts).
// Si la API devuelve 401 (sesión caducada o cerrada), limpia el token y redirige al login.
apiClient.interceptors.response.use(
  (response) => {
    useConexionStore.getState().marcarConConexion();
    const clave = claveDe(response.config);
    if (clave && response.status === 200) void guardar(clave, response.data);
    return response;
  },
  async (error) => {
    const config = error.config;
    // Sin respuesta (y no cancelada a propósito): no hay conexión con el servidor
    if (config && !error.response && error.code !== "ERR_CANCELED") {
      const conexion = useConexionStore.getState();
      conexion.marcarSinConexion();
      const clave = claveDe(config);
      const copia = clave ? await leer(clave) : undefined;
      if (copia) {
        conexion.usandoDatosDe(copia.fecha);
        const respuesta: AxiosResponse = {
          data: copia.data, status: 200, statusText: "OK (sin conexión)",
          headers: {}, config, request: undefined,
        };
        return respuesta;
      }
      return Promise.reject(error);
    }
    if (error.response) useConexionStore.getState().marcarConConexion();

    const url: string = config?.url ?? "";
    const esPublica = RUTAS_PUBLICAS.some((r) => url.startsWith(r));
    if (error.response?.status === 401 && !esPublica) {
      localStorage.removeItem("access_token");
      await vaciar(); // los datos guardados son de esta sesión
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default apiClient;
