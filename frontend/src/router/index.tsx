import { createBrowserRouter, Navigate } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { LoginPage } from "@/pages/LoginPage";
import { RegisterPage } from "@/pages/RegisterPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { AnimalesPage } from "@/pages/AnimalesPage";
import { AnimalDetallePage } from "@/pages/AnimalDetallePage";
import { NacimientosPage } from "@/pages/NacimientosPage";
import { BajasPage } from "@/pages/BajasPage";
import { AjustesPage } from "@/pages/AjustesPage";
import { ComprasPage } from "@/pages/ComprasPage";
import { ReproduccionPage } from "@/pages/ReproduccionPage";
import { AgentePage } from "@/pages/AgentePage";
import { GastosPage } from "@/pages/GastosPage";
import { VacunacionPage } from "@/pages/VacunacionPage";
import { CalendarioPage } from "@/pages/CalendarioPage";
import { OlvidePasswordPage } from "@/pages/OlvidePasswordPage";
import { RestablecerPasswordPage } from "@/pages/RestablecerPasswordPage";
import { VerificarEmailPage } from "@/pages/VerificarEmailPage";
import { InvitacionPage } from "@/pages/InvitacionPage";

export const router = createBrowserRouter([
  // Rutas públicas
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/olvide-password", element: <OlvidePasswordPage /> },
  { path: "/restablecer-password", element: <RestablecerPasswordPage /> },
  { path: "/verificar-email", element: <VerificarEmailPage /> },
  { path: "/invitacion/:token", element: <InvitacionPage /> },

  // Rutas protegidas
  {
    path: "/",
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      { path: "dashboard", element: <DashboardPage /> },
      { path: "calendario", element: <CalendarioPage /> },
      { path: "animales", element: <AnimalesPage /> },
      { path: "animales/:crotal", element: <AnimalDetallePage /> },
      { path: "nacimientos", element: <NacimientosPage /> },
      { path: "reproduccion", element: <ReproduccionPage /> },
      { path: "vacunacion", element: <VacunacionPage /> },
      { path: "bajas", element: <BajasPage /> },
      // Enlaces antiguos a la página Ventas
      { path: "ventas", element: <Navigate to="/bajas" replace /> },
      { path: "compras", element: <ComprasPage /> },
      { path: "gastos", element: <GastosPage /> },
      { path: "ajustes", element: <AjustesPage /> },
      { path: "agente", element: <AgentePage /> },
    ],
  },

  { path: "*", element: <Navigate to="/" replace /> },
]);
