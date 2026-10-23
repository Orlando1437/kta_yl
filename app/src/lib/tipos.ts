/** Lo que devuelve el backend (ver service/src/app/schemas). Montos y cantidades llegan como texto "12.50". */

export type EstadoActivo = 'ACTIVO' | 'INACTIVO'
export type EstadoAsignacion = 'PENDIENTE' | 'PAGADO' | 'ANULADO'
export type EstadoJornada = 'PENDIENTE' | 'PAGADA' | 'ANULADA'
export type EstadoPago = 'CONFIRMADO' | 'ANULADO'

export interface Pagina<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface Usuario {
  id: number
  usuario: string
  nombre: string
  apellido: string
  telefono: string | null
  email: string | null
  rol: 'ADMINISTRADOR' | 'ENCARGADO'
  estado: EstadoActivo
  ultimo_acceso: string | null
  bloqueado_hasta: string | null
  fecha_registro: string
}

export interface Unidad {
  id: number
  nombre: string
  equivalencia: number
  estado: EstadoActivo
}

export interface Cliente {
  id: number
  razon_social: string
  tipo_documento: 'RUC' | 'DNI'
  numero_documento: string
  telefono: string | null
  email: string | null
  descripcion: string | null
  estado: EstadoActivo
  fecha_registro: string
}

export interface Trabajador {
  id: number
  nombre: string
  apellido: string
  dni: string
  telefono: string | null
  email: string | null
  estado: EstadoActivo
  fecha_registro: string
}

export interface Trabajo {
  id: number
  id_cliente: number
  cliente: string
  nombre: string
  id_unidad: number
  unidad: string
  equivalencia: number
  cantidad: string
  precio: string
  total: string
  piezas_registradas: number
  avance: string
  porcentaje_avance: string
  descripcion: string | null
  estado: EstadoActivo
  fecha_registro: string
}

export interface Foto {
  id: number
  id_trabajo: number
  /** "/uploads/..." en local o la URL completa de R2: usar urlArchivo() de lib/api. */
  url: string
  nombre_archivo: string
  fecha_registro: string
}

export interface Asignacion {
  id: number
  id_trabajo: number
  id_trabajador: number
  trabajador: string
  dni: string
  precio_trabajador: string
  estado: EstadoAsignacion
  piezas_total: number
  piezas_pendientes: number
  monto_pendiente: string
}

export interface PlanillaTrabajador {
  id_trabajo_trabajador: number
  id_trabajador: number
  trabajador: string
  precio_trabajador: string
  jornada: { id: number; piezas: number; estado: EstadoJornada } | null
}

export interface PlanillaTrabajo {
  id_trabajo: number
  trabajo: string
  cliente: string
  unidad: string
  equivalencia: number
  trabajadores: PlanillaTrabajador[]
}

export interface Planilla {
  fecha: string
  trabajos: PlanillaTrabajo[]
}

export interface GuardadoDia {
  fecha: string
  creadas: number
  actualizadas: number
  anuladas: number
  sin_cambios: number
}

export interface LineaTrabajo {
  id_trabajo_trabajador: number
  id_trabajador: number
  trabajador: string
  piezas: number
  cantidad_en_unidad: string
  precio: string
  monto: string
  jornadas: number
}

export interface TrabajoPago {
  id_trabajo: number
  trabajo: string
  cliente: string
  unidad: string
  equivalencia: number
  incluido: boolean
  piezas: number
  monto: string
  trabajadores: LineaTrabajo[]
}

export interface LineaTrabajador {
  id_trabajo_trabajador: number
  id_trabajo: number
  trabajo: string
  unidad: string
  piezas: number
  cantidad_en_unidad: string
  precio: string
  monto: string
}

export interface TrabajadorPago {
  id_trabajador: number
  trabajador: string
  monto: string
  trabajos: LineaTrabajador[]
}

export interface CalculoPago {
  fecha_inicio: string
  fecha_fin: string
  trabajos: TrabajoPago[]
  trabajadores: TrabajadorPago[]
  jornadas: number
  monto_total: string
}

export interface Pago {
  id: number
  fecha_inicio: string
  fecha_fin: string
  monto_total: string
  estado: EstadoPago
  trabajadores: number
  registrado_por: string | null
  fecha_registro: string
}

export interface PagoDetalle extends Pago {
  detalle: TrabajadorPago[]
}

export interface Resumen {
  fecha: string
  trabajos_activos: number
  hoy: { piezas: number; trabajadores: number }
  por_pagar: { monto: string; jornadas: number; desde: string | null }
  trabajos: Trabajo[]
}

export interface LogCambio {
  id: number
  fecha: string
  id_usuario: number
  usuario: string
  tabla: string
  id_registro: number
  accion: 'CREACION' | 'EDICION' | 'CAMBIO_ESTADO'
  cambios: Record<string, { antes: unknown; despues: unknown }>
}
