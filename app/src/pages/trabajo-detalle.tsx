import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { ArrowLeft, ChevronRight, Loader2, Pencil, UserPlus } from 'lucide-react'
import { Campo } from '@/components/comun/campo'
import { Confirmar } from '@/components/comun/confirmar'
import { EstadoBadge } from '@/components/comun/estado'
import { Cargando, ErrorCarga, Fila, Vacio } from '@/components/comun/lista'
import { campoMonto } from '@/components/comun/montos'
import { Panel } from '@/components/comun/panel'
import { Avance } from '@/components/trabajos/avance'
import { FormularioTrabajo } from '@/components/trabajos/formulario-trabajo'
import { FotosTrabajo } from '@/components/trabajos/fotos'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { enUnidad, formatoDecimal, formatoSoles } from '@/lib/formato'
import type { Asignacion, Pagina, Trabajador, Trabajo } from '@/lib/tipos'

const REFRESCAR = ['/api/trabajos', '/api/jornadas', '/api/inicio', '/api/pagos']

// --- Agregar trabajador ---------------------------------------------------------------------

const esquemaAsignar = z.object({
  id_trabajador: z.string().min(1, 'Elige al trabajador'),
  precio_trabajador: campoMonto('el precio'),
})

function FormularioAsignar({
  trabajo,
  asignaciones,
  alTerminar,
}: {
  trabajo: Trabajo
  asignaciones: Asignacion[]
  alTerminar: () => void
}) {
  const trabajadores = useConsulta<Pagina<Trabajador>>('/api/trabajadores', { estado: 'ACTIVO', limit: 200 })
  const ocupados = new Set(asignaciones.filter((a) => a.estado !== 'ANULADO').map((a) => a.id_trabajador))
  const disponibles = (trabajadores.data?.items ?? []).filter((t) => !ocupados.has(t.id))

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors },
  } = useForm<z.input<typeof esquemaAsignar>, unknown, z.output<typeof esquemaAsignar>>({
    resolver: zodResolver(esquemaAsignar),
    defaultValues: { id_trabajador: '', precio_trabajador: '' },
  })
  const asignar = useCambio<z.output<typeof esquemaAsignar>>({
    metodo: 'POST',
    ruta: () => `/api/trabajos/${trabajo.id}/trabajadores`,
    cuerpo: (d) => ({ ...d, id_trabajador: Number(d.id_trabajador) }),
    refrescar: REFRESCAR,
  })
  const unidad = trabajo.unidad.toLowerCase()

  return (
    <form onSubmit={handleSubmit((d) => asignar.mutate(d, { onSuccess: alTerminar }))} noValidate className="space-y-4 pb-2">
      {asignar.error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(asignar.error)}</AlertDescription>
        </Alert>
      )}
      <Campo id="id_trabajador" etiqueta="Trabajador" error={errors.id_trabajador?.message}>
        <Select value={watch('id_trabajador')} onValueChange={(v) => setValue('id_trabajador', v, { shouldValidate: true })}>
          <SelectTrigger id="id_trabajador" className="h-11 w-full">
            <SelectValue placeholder={trabajadores.isPending ? 'Cargando…' : 'Elige al trabajador'} />
          </SelectTrigger>
          <SelectContent>
            {disponibles.map((t) => (
              <SelectItem key={t.id} value={String(t.id)}>
                {t.nombre} {t.apellido}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {trabajadores.data && disponibles.length === 0 && (
          <p className="text-sm text-muted-foreground">
            Todos los trabajadores activos ya están en este trabajo. Crea más en Más → Trabajadores.
          </p>
        )}
      </Campo>
      <Campo
        id="precio_trabajador"
        etiqueta={`Se le paga por ${unidad}`}
        error={errors.precio_trabajador?.message}
        ayuda={`El cliente paga ${formatoSoles(trabajo.precio)} por ${unidad}.`}
      >
        <Input id="precio_trabajador" className="h-11" inputMode="decimal" placeholder="200" {...register('precio_trabajador')} />
      </Campo>
      <Button type="submit" className="h-11 w-full" disabled={asignar.isPending}>
        {asignar.isPending && <Loader2 className="animate-spin" />}
        Agregar al trabajo
      </Button>
    </form>
  )
}

// --- Editar una asignacion ------------------------------------------------------------------

const esquemaPrecio = z.object({ precio_trabajador: campoMonto('el precio') })

function DetalleAsignacion({
  trabajo,
  asignacion,
  alTerminar,
}: {
  trabajo: Trabajo
  asignacion: Asignacion
  alTerminar: () => void
}) {
  const [confirmar, setConfirmar] = useState(false)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.input<typeof esquemaPrecio>, unknown, z.output<typeof esquemaPrecio>>({
    resolver: zodResolver(esquemaPrecio),
    defaultValues: { precio_trabajador: String(Number(asignacion.precio_trabajador)) },
  })
  const cambiarPrecio = useCambio<z.output<typeof esquemaPrecio>>({
    metodo: 'PUT',
    ruta: () => `/api/asignaciones/${asignacion.id}`,
    refrescar: REFRESCAR,
  })
  const cambiarEstado = useCambio<'PENDIENTE' | 'ANULADO'>({
    metodo: 'PATCH',
    ruta: () => `/api/asignaciones/${asignacion.id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: REFRESCAR,
  })
  const error = cambiarPrecio.error ?? cambiarEstado.error
  const unidad = trabajo.unidad.toLowerCase()

  return (
    <div className="space-y-4 pb-2">
      {error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(error)}</AlertDescription>
        </Alert>
      )}
      <dl className="grid grid-cols-2 gap-3 rounded-xl bg-muted/60 p-4 text-sm">
        <div>
          <dt className="text-muted-foreground">Hecho en total</dt>
          <dd className="font-medium">{enUnidad(asignacion.piezas_total, trabajo.equivalencia, trabajo.unidad)}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Se le debe</dt>
          <dd className="font-medium">{formatoSoles(asignacion.monto_pendiente)}</dd>
        </div>
      </dl>

      {asignacion.estado === 'PENDIENTE' && (
        <form onSubmit={handleSubmit((d) => cambiarPrecio.mutate(d, { onSuccess: alTerminar }))} noValidate className="space-y-3">
          <Campo
            id="precio_trabajador"
            etiqueta={`Se le paga por ${unidad}`}
            error={errors.precio_trabajador?.message}
            ayuda="El precio nuevo vale para lo que falta pagar. Los pagos ya hechos no cambian."
          >
            <Input id="precio_trabajador" className="h-11" inputMode="decimal" {...register('precio_trabajador')} />
          </Campo>
          <Button type="submit" className="h-11 w-full" disabled={cambiarPrecio.isPending}>
            {cambiarPrecio.isPending && <Loader2 className="animate-spin" />}
            Guardar precio
          </Button>
        </form>
      )}

      {asignacion.estado === 'PAGADO' && (
        <p className="text-sm text-muted-foreground">
          Ya se le pagó todo en este trabajo. Si se reactiva el trabajo, vuelve a quedar pendiente.
        </p>
      )}

      {asignacion.estado !== 'PAGADO' && (
        <Button
          type="button"
          variant={asignacion.estado === 'PENDIENTE' ? 'destructive' : 'outline'}
          className="h-11 w-full"
          disabled={cambiarEstado.isPending}
          onClick={() => setConfirmar(true)}
        >
          {asignacion.estado === 'PENDIENTE' ? 'Sacar del trabajo' : 'Volver a agregar al trabajo'}
        </Button>
      )}

      <Confirmar
        abierto={confirmar}
        alCambiar={setConfirmar}
        titulo={asignacion.estado === 'PENDIENTE' ? `¿Sacar a ${asignacion.trabajador}?` : `¿Volver a agregar a ${asignacion.trabajador}?`}
        descripcion={
          asignacion.estado === 'PENDIENTE'
            ? 'Ya no aparecerá en la jornada del día de este trabajo. Solo se puede si no tiene jornadas sin pagar.'
            : 'Volverá a aparecer en la jornada del día de este trabajo.'
        }
        textoConfirmar={asignacion.estado === 'PENDIENTE' ? 'Sacar' : 'Agregar'}
        peligroso={asignacion.estado === 'PENDIENTE'}
        alConfirmar={() =>
          cambiarEstado.mutate(asignacion.estado === 'PENDIENTE' ? 'ANULADO' : 'PENDIENTE', { onSuccess: alTerminar })
        }
      />
    </div>
  )
}

// --- Pagina ----------------------------------------------------------------------------------

export function PaginaTrabajoDetalle() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [editando, setEditando] = useState(false)
  const [asignando, setAsignando] = useState(false)
  const [asignacionAbierta, setAsignacionAbierta] = useState<Asignacion | null>(null)
  const [confirmarEstado, setConfirmarEstado] = useState(false)

  const trabajo = useConsulta<Trabajo>(`/api/trabajos/${id}`)
  const asignaciones = useConsulta<Asignacion[]>(`/api/trabajos/${id}/trabajadores`)
  const cambiarEstado = useCambio<'ACTIVO' | 'INACTIVO'>({
    metodo: 'PATCH',
    ruta: () => `/api/trabajos/${id}/estado`,
    cuerpo: (estado) => ({ estado }),
    refrescar: REFRESCAR,
  })

  if (trabajo.isPending) return <Cargando filas={3} />
  if (trabajo.isError) return <ErrorCarga error={trabajo.error} reintentar={() => void trabajo.refetch()} />

  const t = trabajo.data
  const unidad = t.unidad.toLowerCase()
  const lista = asignaciones.data ?? []
  const visibles = lista.filter((a) => a.estado !== 'ANULADO')
  const anuladas = lista.filter((a) => a.estado === 'ANULADO')

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Button variant="ghost" className="-ml-2 h-11" onClick={() => navigate('/trabajos')}>
        <ArrowLeft /> Trabajos
      </Button>

      <section className="space-y-4 rounded-xl border bg-background p-4">
        <div className="flex items-start gap-3">
          <div className="min-w-0 flex-1">
            <h2 className="text-lg font-semibold">{t.nombre}</h2>
            <p className="text-sm text-muted-foreground">{t.cliente}</p>
          </div>
          {t.estado !== 'ACTIVO' && <EstadoBadge estado="INACTIVO" />}
        </div>

        <dl className="grid grid-cols-3 gap-3 text-sm">
          <div>
            <dt className="text-muted-foreground">Cantidad</dt>
            <dd className="font-medium">
              {formatoDecimal(t.cantidad)} {unidad}
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Precio</dt>
            <dd className="font-medium">
              {formatoSoles(t.precio)} <span className="font-normal text-muted-foreground">/ {unidad}</span>
            </dd>
          </div>
          <div>
            <dt className="text-muted-foreground">Total</dt>
            <dd className="font-medium">{formatoSoles(t.total)}</dd>
          </div>
        </dl>

        <Avance trabajo={t} />
        {t.descripcion && <p className="text-sm whitespace-pre-line">{t.descripcion}</p>}

        <div className="grid grid-cols-2 gap-2">
          <Button variant="outline" className="h-11" onClick={() => setEditando(true)}>
            <Pencil /> Editar
          </Button>
          <Button
            variant={t.estado === 'ACTIVO' ? 'outline' : 'default'}
            className="h-11"
            disabled={cambiarEstado.isPending}
            onClick={() => setConfirmarEstado(true)}
          >
            {t.estado === 'ACTIVO' ? 'Marcar terminado' : 'Reactivar'}
          </Button>
        </div>
        {cambiarEstado.error && (
          <Alert variant="destructive">
            <AlertDescription>{mensajeError(cambiarEstado.error)}</AlertDescription>
          </Alert>
        )}
      </section>

      <section className="space-y-3">
        <div className="flex min-h-11 items-center justify-between gap-3">
          <h3 className="font-semibold">Trabajadores</h3>
          {t.estado === 'ACTIVO' && (
            <Button className="h-11" onClick={() => setAsignando(true)}>
              <UserPlus /> Agregar
            </Button>
          )}
        </div>

        {asignaciones.isPending ? (
          <Cargando filas={2} />
        ) : asignaciones.isError ? (
          <ErrorCarga error={asignaciones.error} reintentar={() => void asignaciones.refetch()} />
        ) : visibles.length === 0 ? (
          <Vacio
            titulo="Nadie trabaja en esto todavía"
            detalle="Agrega a los trabajadores con lo que se le paga a cada uno por unidad."
          />
        ) : (
          <ul className="space-y-2">
            {visibles.map((a) => (
              <li key={a.id}>
                <Fila onClick={() => setAsignacionAbierta(a)}>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{a.trabajador}</p>
                    <p className="text-sm text-muted-foreground">
                      {formatoSoles(a.precio_trabajador)} / {unidad} · hecho {enUnidad(a.piezas_total, t.equivalencia, t.unidad)}
                    </p>
                  </div>
                  <div className="shrink-0 text-right">
                    {a.estado === 'PAGADO' ? (
                      <EstadoBadge estado="PAGADO" />
                    ) : (
                      <>
                        <p className="text-sm font-medium tabular-nums">{formatoSoles(a.monto_pendiente)}</p>
                        <p className="text-xs text-muted-foreground">por pagar</p>
                      </>
                    )}
                  </div>
                  <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
                </Fila>
              </li>
            ))}
          </ul>
        )}

        {anuladas.length > 0 && (
          <details className="rounded-xl border bg-background p-4 text-sm">
            <summary className="cursor-pointer text-muted-foreground">Sacados del trabajo ({anuladas.length})</summary>
            <ul className="mt-3 space-y-2">
              {anuladas.map((a) => (
                <li key={a.id}>
                  <Fila onClick={() => setAsignacionAbierta(a)}>
                    <span className="flex-1">{a.trabajador}</span>
                    <EstadoBadge estado="ANULADO" />
                  </Fila>
                </li>
              ))}
            </ul>
          </details>
        )}
        <p className="text-sm text-muted-foreground">
          Las piezas se anotan cada día en <Link to="/jornada" className="text-primary underline-offset-4 hover:underline">Jornada</Link>.
        </p>
      </section>

      <FotosTrabajo idTrabajo={t.id} />

      <Panel abierto={editando} alCambiar={setEditando} titulo="Editar trabajo">
        {editando && <FormularioTrabajo trabajo={t} alTerminar={() => setEditando(false)} />}
      </Panel>

      <Panel abierto={asignando} alCambiar={setAsignando} titulo="Agregar trabajador" descripcion={t.nombre}>
        {asignando && <FormularioAsignar trabajo={t} asignaciones={lista} alTerminar={() => setAsignando(false)} />}
      </Panel>

      <Panel
        abierto={asignacionAbierta !== null}
        alCambiar={(abierto) => !abierto && setAsignacionAbierta(null)}
        titulo={asignacionAbierta?.trabajador ?? ''}
        descripcion={t.nombre}
      >
        {asignacionAbierta && (
          <DetalleAsignacion
            key={asignacionAbierta.id}
            trabajo={t}
            asignacion={asignacionAbierta}
            alTerminar={() => setAsignacionAbierta(null)}
          />
        )}
      </Panel>

      <Confirmar
        abierto={confirmarEstado}
        alCambiar={setConfirmarEstado}
        titulo={t.estado === 'ACTIVO' ? '¿Marcar el trabajo como terminado?' : '¿Reactivar el trabajo?'}
        descripcion={
          t.estado === 'ACTIVO'
            ? 'Ya no aparecerá en la jornada del día. Lo que se debe a los trabajadores se sigue pagando; cuando no quede nada pendiente, quedan como pagados.'
            : 'Volverá a aparecer en la jornada del día con sus trabajadores.'
        }
        textoConfirmar={t.estado === 'ACTIVO' ? 'Marcar terminado' : 'Reactivar'}
        alConfirmar={() => cambiarEstado.mutate(t.estado === 'ACTIVO' ? 'INACTIVO' : 'ACTIVO')}
      />
    </div>
  )
}
