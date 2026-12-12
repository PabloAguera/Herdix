import { Outlet, Navigate, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { useAuthStore } from "@/stores/authStore";
import { useGanaderiaStore } from "@/stores/ganaderiaStore";
import { authApi } from "@/api/auth";
import { useToast } from "@/hooks/use-toast";
import { mensajeError } from "@/lib/errores";
import { borrarInvitacionPendiente, leerInvitacionPendiente } from "@/lib/invitacionPendiente";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { AvisoConexion } from "./AvisoConexion";
import { useConexionStore } from "@/stores/conexionStore";
import { precargarGanaderia } from "@/lib/precarga";
import { sincronizarSuscripcion } from "@/lib/push";

export function AppLayout() {
  const { isAuthenticated, token, fetchMe } = useAuthStore();
  const { fetchGanaderias } = useGanaderiaStore();
  const gid = useGanaderiaStore((s) => s.ganaderiaActual?.id);
  const sinConexion = useConexionStore((s) => s.sinConexion);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const { toast } = useToast();

  // Si el usuario llegó por un enlace de invitación, se une a esa ganadería ahora
  const aplicarInvitacionPendiente = async () => {
    const inv = leerInvitacionPendiente();
    if (!inv) return;
    borrarInvitacionPendiente();
    try {
      await authApi.usarInvitacion(inv);
      toast({ title: "Te has unido a la ganadería", description: "Tienes acceso de solo lectura. El administrador puede darte permiso para editar." });
    } catch (err) {
      toast({ variant: "destructive", title: "No se pudo usar la invitación", description: mensajeError(err) });
    }
  };

  // Al montar, si hay token guardado, recupera el usuario y las ganaderías
  useEffect(() => {
    if (token && !isAuthenticated) {
      fetchMe().then(async () => {
        if (useAuthStore.getState().isAuthenticated) await aplicarInvitacionPendiente();
        await fetchGanaderias();
      });
    } else if (isAuthenticated) {
      aplicarInvitacionPendiente().then(() => fetchGanaderias());
    }
  }, []);

  // Al volver a la app, refresca las ganaderías: el admin puede haber cambiado el rol
  // del usuario mientras la tenía abierta (la PWA puede pasar días sin recargarse)
  useEffect(() => {
    const alVolver = () => {
      if (document.visibilityState === "visible" && useAuthStore.getState().isAuthenticated) {
        fetchGanaderias().catch(() => { /* sin conexión: se mantiene lo que había */ });
      }
    };
    document.addEventListener("visibilitychange", alVolver);
    return () => document.removeEventListener("visibilitychange", alVolver);
  }, []);

  // Notificaciones: si este dispositivo las tiene activadas, que queden a nombre de este usuario
  useEffect(() => {
    if (token) void sincronizarSuscripcion();
  }, [token]);

  // Modo sin conexión: con conexión, guarda en el dispositivo los datos de la ganadería
  useEffect(() => {
    if (gid && !sinConexion) void precargarGanaderia(gid);
  }, [gid, sinConexion]);

  // El navegador avisa al perder la conexión; al recuperarla se comprueba con una
  // petición real (la red puede volver sin que se llegue al servidor)
  useEffect(() => {
    const alPerder = () => useConexionStore.getState().marcarSinConexion();
    const alVolver = () => { authApi.me().catch(() => {}); };
    window.addEventListener("offline", alPerder);
    window.addEventListener("online", alVolver);
    return () => {
      window.removeEventListener("offline", alPerder);
      window.removeEventListener("online", alVolver);
    };
  }, []);

  // Sin conexión, prueba cada 30 s si ya se llega al servidor (con poca cobertura el
  // navegador no siempre avisa)
  useEffect(() => {
    if (!sinConexion) return;
    const id = window.setInterval(() => { authApi.me().catch(() => {}); }, 30000);
    return () => window.clearInterval(id);
  }, [sinConexion]);

  // Cierra el menú lateral (móvil) al cambiar de página
  useEffect(() => {
    setSidebarOpen(false);
  }, [location.pathname]);

  if (!token && !isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="flex h-dvh overflow-hidden">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <TopBar onMenuClick={() => setSidebarOpen(true)} />
        <main className="flex-1 overflow-auto bg-background">
          <div className="min-h-full p-4 sm:p-6 lg:p-8">
            <AvisoConexion />
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
