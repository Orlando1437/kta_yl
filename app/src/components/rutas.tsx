import { Navigate, Outlet, useLocation } from 'react-router'
import { useSesion } from '@/lib/sesion'

/** Sin sesion, al login (y luego de vuelta a donde iba). */
export function RutaProtegida() {
  const { usuario } = useSesion()
  const location = useLocation()
  if (!usuario) return <Navigate to="/login" replace state={{ desde: location.pathname }} />
  return <Outlet />
}

/** Solo el administrador; el resto vuelve al inicio. */
export function SoloAdmin() {
  const { esAdmin } = useSesion()
  if (!esAdmin) return <Navigate to="/" replace />
  return <Outlet />
}
