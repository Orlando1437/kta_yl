import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  api,
  EVENTO_SESION_VENCIDA,
  guardarSesion,
  leerSesion,
  type Sesion,
  type UsuarioSesion,
} from '@/lib/api'

interface ContextoSesion {
  usuario: UsuarioSesion | null
  esAdmin: boolean
  /** true si la ultima sesion se cerro sola (vencio o la desactivaron) */
  vencida: boolean
  entrar: (usuario: string, password: string) => Promise<void>
  salir: () => Promise<void>
}

const Contexto = createContext<ContextoSesion | null>(null)

export function ProveedorSesion({ children }: { children: ReactNode }) {
  const [sesion, setSesion] = useState<Sesion | null>(() => leerSesion())
  const [vencida, setVencida] = useState(false)

  // El backend respondio 401: la sesion ya no sirve.
  useEffect(() => {
    const alVencer = () => {
      setSesion(null)
      setVencida(true)
    }
    window.addEventListener(EVENTO_SESION_VENCIDA, alVencer)
    return () => window.removeEventListener(EVENTO_SESION_VENCIDA, alVencer)
  }, [])

  // Al abrir la app, confirmar con el backend que la sesion guardada sigue viva.
  useEffect(() => {
    if (leerSesion()) api('/api/auth/me').catch(() => {})
  }, [])

  // Cerrar sola al llegar la hora de vencimiento, aunque no se haga ninguna peticion.
  useEffect(() => {
    if (!sesion) return
    const falta = new Date(sesion.expires_at).getTime() - Date.now()
    const temporizador = window.setTimeout(() => {
      guardarSesion(null)
      setSesion(null)
      setVencida(true)
    }, Math.max(falta, 0))
    return () => window.clearTimeout(temporizador)
  }, [sesion])

  const entrar = useCallback(async (usuario: string, password: string) => {
    const { data } = await api<Sesion>('/api/auth/login', {
      method: 'POST',
      body: { usuario, password },
    })
    guardarSesion(data)
    setSesion(data)
    setVencida(false)
  }, [])

  const salir = useCallback(async () => {
    try {
      await api('/api/auth/logout', { method: 'POST' })
    } catch {
      // Si el token ya no servia, igual se cierra en el navegador.
    }
    guardarSesion(null)
    setSesion(null)
    setVencida(false)
  }, [])

  const valor = useMemo<ContextoSesion>(
    () => ({
      usuario: sesion?.usuario ?? null,
      esAdmin: sesion?.usuario.rol === 'ADMINISTRADOR',
      vencida,
      entrar,
      salir,
    }),
    [sesion, vencida, entrar, salir],
  )

  return <Contexto.Provider value={valor}>{children}</Contexto.Provider>
}

export function useSesion() {
  const contexto = useContext(Contexto)
  if (!contexto) throw new Error('useSesion debe usarse dentro de ProveedorSesion')
  return contexto
}
