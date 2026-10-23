import { lazy } from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { Toaster } from '@/components/ui/sonner'
import { AppShell } from '@/components/layout/app-shell'
import { RutaProtegida, SoloAdmin } from '@/components/rutas'
import { ProveedorTema } from '@/components/tema'
import { ApiError } from '@/lib/api'
import { ProveedorSesion } from '@/lib/sesion'
import { PaginaInicio } from '@/pages/inicio'
import { PaginaLogin } from '@/pages/login'

// El resto de pantallas se descarga recien al abrirlas (carga inicial mas liviana en el celular).
const PaginaClientes = lazy(() => import('@/pages/clientes').then((m) => ({ default: m.PaginaClientes })))
const PaginaHistorial = lazy(() => import('@/pages/historial').then((m) => ({ default: m.PaginaHistorial })))
const PaginaJornada = lazy(() => import('@/pages/jornada').then((m) => ({ default: m.PaginaJornada })))
const PaginaPagos = lazy(() => import('@/pages/pagos').then((m) => ({ default: m.PaginaPagos })))
const PaginaPagoDetalle = lazy(() => import('@/pages/pagos').then((m) => ({ default: m.PaginaPagoDetalle })))
const PaginaPerfil = lazy(() => import('@/pages/perfil').then((m) => ({ default: m.PaginaPerfil })))
const PaginaTrabajadores = lazy(() => import('@/pages/trabajadores').then((m) => ({ default: m.PaginaTrabajadores })))
const PaginaTrabajoDetalle = lazy(() =>
  import('@/pages/trabajo-detalle').then((m) => ({ default: m.PaginaTrabajoDetalle })),
)
const PaginaTrabajos = lazy(() => import('@/pages/trabajos').then((m) => ({ default: m.PaginaTrabajos })))
const PaginaUnidades = lazy(() => import('@/pages/unidades').then((m) => ({ default: m.PaginaUnidades })))
const PaginaUsuarios = lazy(() => import('@/pages/usuarios').then((m) => ({ default: m.PaginaUsuarios })))

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      // Un 401/403/404 no se arregla reintentando.
      retry: (intentos, error) =>
        !(error instanceof ApiError && [401, 403, 404].includes(error.status)) && intentos < 2,
    },
  },
})

export default function App() {
  return (
    <ProveedorTema>
      <QueryClientProvider client={queryClient}>
        <ProveedorSesion>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<PaginaLogin />} />
              <Route element={<RutaProtegida />}>
                <Route element={<AppShell />}>
                  <Route path="/" element={<PaginaInicio />} />
                  <Route path="/jornada" element={<PaginaJornada />} />
                  <Route path="/trabajos" element={<PaginaTrabajos />} />
                  <Route path="/trabajos/:id" element={<PaginaTrabajoDetalle />} />
                  <Route path="/pagos" element={<PaginaPagos />} />
                  <Route path="/pagos/:id" element={<PaginaPagoDetalle />} />
                  <Route path="/clientes" element={<PaginaClientes />} />
                  <Route path="/trabajadores" element={<PaginaTrabajadores />} />
                  <Route path="/unidades" element={<PaginaUnidades />} />
                  {/* Usuarios e Historial de cambios: solo el administrador */}
                  <Route element={<SoloAdmin />}>
                    <Route path="/usuarios" element={<PaginaUsuarios />} />
                    <Route path="/historial" element={<PaginaHistorial />} />
                  </Route>
                  <Route path="/perfil" element={<PaginaPerfil />} />
                </Route>
              </Route>
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
          <Toaster position="top-center" richColors />
        </ProveedorSesion>
      </QueryClientProvider>
    </ProveedorTema>
  )
}
