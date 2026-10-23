import { useState } from 'react'
import { Cargando, ErrorCarga, Fila, Filtro, MasResultados, Vacio } from '@/components/comun/lista'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useConsulta } from '@/lib/consultas'
import { formatoFechaHora } from '@/lib/formato'
import type { LogCambio, Pagina } from '@/lib/tipos'

type Accion = LogCambio['accion']
type FiltroAccion = Accion | 'TODAS'

const TABLAS: Record<string, string> = {
  usuarios: 'Usuarios',
  unidades: 'Unidades',
  clientes: 'Clientes',
  trabajos: 'Trabajos',
  trabajo_fotos: 'Fotos',
  trabajadores: 'Trabajadores',
  trabajo_trabajador: 'Asignaciones',
  jornadas: 'Jornadas',
  pagos: 'Pagos',
  pago_detalle: 'Detalle de pagos',
}

const FILTROS_ACCION: { valor: FiltroAccion; texto: string }[] = [
  { valor: 'TODAS', texto: 'Todas' },
  { valor: 'CREACION', texto: 'Creación' },
  { valor: 'EDICION', texto: 'Edición' },
  { valor: 'CAMBIO_ESTADO', texto: 'Estado' },
]

const VERBOS: Record<Accion, string> = {
  CREACION: 'creó',
  EDICION: 'editó',
  CAMBIO_ESTADO: 'cambió el estado de',
}

const CAMPOS: Record<string, string> = {
  id_cliente: 'cliente',
  id_unidad: 'unidad',
  id_trabajo: 'trabajo',
  id_trabajador: 'trabajador',
  id_trabajo_trabajador: 'asignación',
  id_pago: 'pago',
  precio_trabajador: 'precio trabajador',
  razon_social: 'razón social',
  numero_documento: 'número de documento',
  tipo_documento: 'tipo de documento',
  telefono: 'teléfono',
  descripcion: 'descripción',
  password_hash: 'contraseña',
  piezas_total: 'piezas total',
  monto_total: 'monto total',
  fecha_inicio: 'fecha inicio',
  fecha_fin: 'fecha fin',
}

const TODO = 'TODO'

function nombreCampo(campo: string) {
  return CAMPOS[campo] ?? campo.replaceAll('_', ' ')
}

function nombreTabla(tabla: string) {
  return TABLAS[tabla] ?? tabla.replaceAll('_', ' ')
}

function valor(v: unknown) {
  if (v === null || v === undefined || v === '') return '—'
  if (typeof v === 'object') return JSON.stringify(v)
  return String(v)
}

function Cambios({ entrada }: { entrada: LogCambio }) {
  const campos = Object.entries(entrada.cambios ?? {})
  if (campos.length === 0) return null
  return (
    <ul className="space-y-1 text-sm">
      {campos.map(([campo, { antes, despues }]) => (
        <li key={campo} className="break-words">
          <span className="text-muted-foreground">{nombreCampo(campo)}:</span>{' '}
          {entrada.accion === 'CREACION' ? (
            valor(despues)
          ) : (
            <>
              {valor(antes)} <span className="text-muted-foreground">→</span> {valor(despues)}
            </>
          )}
        </li>
      ))}
    </ul>
  )
}

export function PaginaHistorial() {
  const [tabla, setTabla] = useState(TODO)
  const [accion, setAccion] = useState<FiltroAccion>('TODAS')
  const [desde, setDesde] = useState('')
  const [hasta, setHasta] = useState('')

  const consulta = useConsulta<Pagina<LogCambio>>('/api/log-cambios', {
    tabla: tabla === TODO ? undefined : tabla,
    accion: accion === 'TODAS' ? undefined : accion,
    fecha_desde: desde || undefined,
    fecha_hasta: hasta || undefined,
    limit: 100,
  })
  const entradas = consulta.data?.items ?? []

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <div className="space-y-2">
        <Label htmlFor="tabla">Qué</Label>
        <Select value={tabla} onValueChange={setTabla}>
          <SelectTrigger id="tabla" className="h-11 w-full data-[size=default]:h-11">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={TODO} className="h-11">
              Todo
            </SelectItem>
            {Object.entries(TABLAS).map(([clave, texto]) => (
              <SelectItem key={clave} value={clave} className="h-11">
                {texto}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Filtro opciones={FILTROS_ACCION} valor={accion} alCambiar={setAccion} />

      <div className="grid grid-cols-2 gap-2">
        <div className="space-y-2">
          <Label htmlFor="desde">Desde</Label>
          <Input
            id="desde"
            type="date"
            className="h-11"
            value={desde}
            max={hasta || undefined}
            onChange={(e) => setDesde(e.target.value)}
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="hasta">Hasta</Label>
          <Input
            id="hasta"
            type="date"
            className="h-11"
            value={hasta}
            min={desde || undefined}
            onChange={(e) => setHasta(e.target.value)}
          />
        </div>
      </div>

      {consulta.isPending ? (
        <Cargando />
      ) : consulta.isError ? (
        <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
      ) : entradas.length === 0 ? (
        <Vacio titulo="No hay cambios con esos filtros" />
      ) : (
        <ul className="space-y-2">
          {entradas.map((e) => (
            <li key={e.id}>
              <Fila className="flex-col items-stretch gap-2">
                <div className="min-w-0">
                  <p className="font-medium">
                    {e.usuario} <span className="font-normal text-muted-foreground">· {VERBOS[e.accion]}</span>{' '}
                    {nombreTabla(e.tabla)} #{e.id_registro}
                  </p>
                  <p className="text-sm text-muted-foreground">{formatoFechaHora(e.fecha)}</p>
                </div>
                <Cambios entrada={e} />
              </Fila>
            </li>
          ))}
        </ul>
      )}
      {consulta.data && <MasResultados mostrados={entradas.length} total={consulta.data.total} sugerencia="Usa los filtros para acotar." />}
    </div>
  )
}
