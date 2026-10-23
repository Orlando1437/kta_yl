import { toast } from 'sonner'

const ID_AVISO_LENTO = 'servidor-lento'

/**
 * Cliente del backend. Todas las respuestas tienen la forma {success, message, data}
 * (igual que las APIs de Deltron). Si success es false se lanza ApiError con el message.
 */

// Vacio en desarrollo: se llama al mismo origen y el proxy de Vite lo pasa al backend.
// En produccion: la URL del backend en Render.
const API_URL = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

/** URL de una foto: en local el backend devuelve "/uploads/..."; con R2 ya viene completa. */
export function urlArchivo(url: string) {
  return url.startsWith('/') ? API_URL + url : url
}

const CLAVE_SESION = 'kta_yl.sesion'

export type Rol = 'ADMINISTRADOR' | 'ENCARGADO'

export interface UsuarioSesion {
  id: number
  usuario: string
  nombre: string
  apellido: string
  rol: Rol
}

export interface Sesion {
  token: string
  expires_at: string
  usuario: UsuarioSesion
}

interface Respuesta<T> {
  success: boolean
  message: string
  data: T
}

export class ApiError extends Error {
  readonly status: number
  readonly data: unknown

  constructor(status: number, message: string, data: unknown) {
    super(message)
    this.status = status
    this.data = data
  }
}

// --- Sesion guardada en el navegador -------------------------------------------------------

export function leerSesion(): Sesion | null {
  try {
    const guardada = localStorage.getItem(CLAVE_SESION)
    if (!guardada) return null
    const sesion = JSON.parse(guardada) as Sesion
    if (new Date(sesion.expires_at).getTime() <= Date.now()) {
      localStorage.removeItem(CLAVE_SESION)
      return null
    }
    return sesion
  } catch {
    return null
  }
}

export function guardarSesion(sesion: Sesion | null) {
  try {
    if (sesion) localStorage.setItem(CLAVE_SESION, JSON.stringify(sesion))
    else localStorage.removeItem(CLAVE_SESION)
  } catch {
    // Navegacion privada sin almacenamiento: la sesion dura mientras la pestana este abierta.
  }
}

/** Se dispara cuando el backend responde 401 (token vencido, revocado o usuario desactivado). */
export const EVENTO_SESION_VENCIDA = 'kta_yl:sesion-vencida'

// --- Peticiones ----------------------------------------------------------------------------

export type Parametros = Record<string, string | number | boolean | null | undefined | Array<string | number>>

interface Opciones {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH'
  /** Se envia como JSON. */
  body?: unknown
  /** Se envia tal cual (multipart), para subir archivos. */
  formulario?: FormData
  params?: Parametros
}

function armarUrl(ruta: string, params?: Parametros) {
  const url = new URL(API_URL + ruta, window.location.origin)
  for (const [clave, valor] of Object.entries(params ?? {})) {
    if (valor === null || valor === undefined || valor === '') continue
    if (Array.isArray(valor)) valor.forEach((v) => url.searchParams.append(clave, String(v)))
    else url.searchParams.set(clave, String(valor))
  }
  return url
}

/** Llama al backend y devuelve {data, message}. */
export async function api<T>(ruta: string, { method = 'GET', body, formulario, params }: Opciones = {}) {
  const sesion = leerSesion()
  const headers: Record<string, string> = { Accept: 'application/json' }
  // Con FormData el navegador pone el Content-Type (con su "boundary").
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (sesion) headers.Authorization = `Bearer ${sesion.token}`

  // El servidor gratis de Render se duerme sin uso y tarda ~30-50 s en despertar: se avisa.
  const avisoLento = window.setTimeout(
    () => toast.loading('Despertando el servidor… puede tardar unos segundos.', { id: ID_AVISO_LENTO }),
    4000,
  )
  let respuesta: Response
  try {
    respuesta = await fetch(armarUrl(ruta, params), {
      method,
      headers,
      body: formulario ?? (body === undefined ? undefined : JSON.stringify(body)),
    })
  } catch {
    throw new ApiError(0, 'No hay conexión con el servidor. Revisa tu internet.', null)
  } finally {
    window.clearTimeout(avisoLento)
    toast.dismiss(ID_AVISO_LENTO)
  }

  let cuerpo: Respuesta<T> | null = null
  try {
    cuerpo = (await respuesta.json()) as Respuesta<T>
  } catch {
    // Respuesta sin JSON (ej. el servidor se cayo)
  }

  if (!respuesta.ok || !cuerpo?.success) {
    if (respuesta.status === 401 && sesion) {
      guardarSesion(null)
      window.dispatchEvent(new Event(EVENTO_SESION_VENCIDA))
    }
    throw new ApiError(
      respuesta.status,
      cuerpo?.message ?? 'Ocurrió un error inesperado. Intenta de nuevo.',
      cuerpo?.data ?? null,
    )
  }
  return { data: cuerpo.data, message: cuerpo.message }
}
