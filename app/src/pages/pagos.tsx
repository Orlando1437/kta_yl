import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router'
import { ChevronRight, Loader2 } from 'lucide-react'
import { cn } from 'cn'
import { Campo } from '@/components/comun/campo'
import { Confirmar } from '@/components/comun/confirmar'
import { EstadoBadge } from '@/components/comun/estado'
import { Cargando, ErrorCarga, Fila, Filtro, MasResultados, Vacio } from '@/components/comun/lista'
import { PorTrabajador } from '@/components/pagos/por-trabajador'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { formatoDecimal, formatoFecha, formatoFechaCorta, formatoSoles, hoyIso, sumarDias } from '@/lib/formato'
import type { CalculoPago, Pagina, Pago, PagoDetalle, Resumen } from '@/lib/tipos'

// --- Nuevo pago ------------------------------------------------------------------------------

function NuevoPago({ desdeSugerido }: { desdeSugerido: string }) {
  const navigate = useNavigate()
  const hoy = hoyIso()
  const [desde, setDesde] = useState(desdeSugerido)
  const [hasta, setHasta] = useState(hoy)
  const [excluidos, setExcluidos] = useState<number[]>([])
  const [confirmar, setConfirmar] = useState(false)
  const rangoValido = desde && hasta && desde <= hasta

  const calculo = useConsulta<CalculoPago>(
    '/api/pagos/vista-previa',
    { fecha_inicio: desde, fecha_fin: hasta, excluir_trabajos: excluidos },
    { enabled: Boolean(rangoValido) },
  )
  const confirmarPago = useCambio<void, PagoDetalle>({
    metodo: 'POST',
    ruta: () => '/api/pagos',
    cuerpo: () => ({ fecha_inicio: desde, fecha_fin: hasta, excluir_trabajos: excluidos }),
    refrescar: ['/api/pagos', '/api/jornadas', '/api/trabajos', '/api/inicio'],
  })

  const alternar = (idTrabajo: number) =>
    setExcluidos((ex) => (ex.includes(idTrabajo) ? ex.filter((i) => i !== idTrabajo) : [...ex, idTrabajo]))

  const datos = calculo.data
  const total = Number(datos?.monto_total ?? 0)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <Campo id="desde" etiqueta="Desde">
          <Input id="desde" type="date" className="h-11" value={desde} max={hasta} onChange={(e) => setDesde(e.target.value)} />
        </Campo>
        <Campo id="hasta" etiqueta="Hasta">
          <Input id="hasta" type="date" className="h-11" value={hasta} min={desde} onChange={(e) => setHasta(e.target.value)} />
        </Campo>
      </div>

      {!rangoValido ? (
        <Alert>
          <AlertDescription>La fecha final no puede ser anterior a la inicial.</AlertDescription>
        </Alert>
      ) : calculo.isPending ? (
        <Cargando filas={3} />
      ) : calculo.isError ? (
        <ErrorCarga error={calculo.error} reintentar={() => void calculo.refetch()} />
      ) : datos && datos.trabajos.length === 0 ? (
        <Vacio
          titulo="No hay nada por pagar en esas fechas"
          detalle="Aquí aparecen las jornadas anotadas que todavía no se pagaron."
        />
      ) : (
        datos && (
          <>
            <section className="rounded-xl border bg-background p-4">
              <p className="text-sm text-muted-foreground">
                Total a pagar del {formatoFechaCorta(desde)} al {formatoFechaCorta(hasta)}
              </p>
              <p className="text-3xl font-semibold tracking-tight tabular-nums">{formatoSoles(datos.monto_total)}</p>
              <p className="text-sm text-muted-foreground">
                {datos.trabajadores.length} trabajador(es) · {datos.jornadas} jornada(s)
              </p>
            </section>

            <section className="space-y-2">
              <h2 className="font-semibold">Trabajos</h2>
              <p className="text-sm text-muted-foreground">Quita los trabajos que no quieras pagar ahora; quedan pendientes.</p>
              <ul className="space-y-2">
                {datos.trabajos.map((t) => (
                  <li key={t.id_trabajo}>
                    <label
                      className={cn(
                        'flex cursor-pointer items-center gap-3 rounded-xl border bg-background p-4 transition-colors duration-150 active:bg-muted',
                        !t.incluido && 'opacity-60',
                      )}
                    >
                      <Checkbox checked={t.incluido} onCheckedChange={() => alternar(t.id_trabajo)} className="size-5" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-medium">{t.trabajo}</span>
                        <span className="block truncate text-sm text-muted-foreground">
                          {t.cliente} · {formatoDecimal(t.piezas / t.equivalencia)} {t.unidad.toLowerCase()} ·{' '}
                          {t.trabajadores.length} trabajador(es)
                        </span>
                      </span>
                      <span className={cn('shrink-0 font-medium tabular-nums', !t.incluido && 'line-through')}>
                        {formatoSoles(t.monto)}
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            </section>

            {datos.trabajadores.length > 0 && (
              <section className="space-y-2">
                <h2 className="font-semibold">Por trabajador</h2>
                <PorTrabajador trabajadores={datos.trabajadores} />
              </section>
            )}

            {confirmarPago.error && (
              <Alert variant="destructive">
                <AlertDescription>{mensajeError(confirmarPago.error)}</AlertDescription>
              </Alert>
            )}

            <Button
              className="h-12 w-full text-base"
              disabled={total <= 0 || confirmarPago.isPending || calculo.isFetching}
              onClick={() => setConfirmar(true)}
            >
              {confirmarPago.isPending && <Loader2 className="animate-spin" />}
              Registrar pago de {formatoSoles(datos.monto_total)}
            </Button>
          </>
        )
      )}

      <Confirmar
        abierto={confirmar}
        alCambiar={setConfirmar}
        titulo={`¿Registrar el pago de ${formatoSoles(total)}?`}
        descripcion={
          <>
            Del {formatoFecha(desde)} al {formatoFecha(hasta)}, a {datos?.trabajadores.length ?? 0} trabajador(es).
            Esas jornadas quedarán como pagadas y ya no se podrán cambiar. Si te equivocas, puedes anular el pago.
          </>
        }
        textoConfirmar="Registrar pago"
        alConfirmar={() => confirmarPago.mutate(undefined, { onSuccess: ({ data }) => navigate(`/pagos/${data.id}`) })}
      />
    </div>
  )
}

// --- Historial ------------------------------------------------------------------------------

function HistorialPagos() {
  const navigate = useNavigate()
  const consulta = useConsulta<Pagina<Pago>>('/api/pagos', { limit: 100 })
  const pagos = consulta.data?.items ?? []

  if (consulta.isPending) return <Cargando />
  if (consulta.isError) return <ErrorCarga error={consulta.error} reintentar={() => void consulta.refetch()} />
  if (pagos.length === 0) return <Vacio titulo="Todavía no hay pagos" detalle="Los pagos que registres aparecerán aquí." />

  return (
    <>
      <ul className="space-y-2">
        {pagos.map((p) => (
          <li key={p.id}>
            <Fila onClick={() => navigate(`/pagos/${p.id}`)}>
              <div className="min-w-0 flex-1">
                <p className="font-medium">
                  {formatoFechaCorta(p.fecha_inicio)} – {formatoFechaCorta(p.fecha_fin)}
                </p>
                <p className="truncate text-sm text-muted-foreground">
                  {p.trabajadores} trabajador(es)
                  {p.registrado_por && ` · ${p.registrado_por}`}
                </p>
              </div>
              <div className="shrink-0 text-right">
                <p className={cn('font-medium tabular-nums', p.estado === 'ANULADO' && 'line-through opacity-60')}>
                  {formatoSoles(p.monto_total)}
                </p>
                {p.estado === 'ANULADO' && <EstadoBadge estado="ANULADO" className="mt-1" />}
              </div>
              <ChevronRight className="size-5 shrink-0 text-muted-foreground" aria-hidden />
            </Fila>
          </li>
        ))}
      </ul>
      {consulta.data && <MasResultados mostrados={pagos.length} total={consulta.data.total} sugerencia="" />}
    </>
  )
}

// --- Pagina ---------------------------------------------------------------------------------

export function PaginaPagos() {
  const [params, setParams] = useSearchParams()
  const vista = params.get('ver') === 'historial' ? 'historial' : 'nuevo'
  // Por defecto el pago empieza en la jornada pendiente mas antigua.
  const resumen = useConsulta<Resumen>('/api/inicio')

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Filtro
        opciones={[
          { valor: 'nuevo', texto: 'Nuevo pago' },
          { valor: 'historial', texto: 'Historial' },
        ]}
        valor={vista}
        alCambiar={(v) => setParams(v === 'historial' ? { ver: 'historial' } : {}, { replace: true })}
      />
      {vista === 'historial' ? (
        <HistorialPagos />
      ) : resumen.isPending ? (
        <Cargando filas={2} />
      ) : (
        <NuevoPago key={resumen.data?.por_pagar.desde ?? 'sin'} desdeSugerido={resumen.data?.por_pagar.desde ?? sumarDias(hoyIso(), -14)} />
      )}
    </div>
  )
}

// --- Detalle de un pago ---------------------------------------------------------------------

export function PaginaPagoDetalle() {
  const { id } = useParams()
  const [confirmar, setConfirmar] = useState(false)
  const pago = useConsulta<PagoDetalle>(`/api/pagos/${id}`)
  const anular = useCambio<void>({
    metodo: 'PATCH',
    ruta: () => `/api/pagos/${id}/estado`,
    cuerpo: () => ({ estado: 'ANULADO' }),
    refrescar: ['/api/pagos', '/api/jornadas', '/api/trabajos', '/api/inicio'],
  })

  if (pago.isPending) return <Cargando filas={3} />
  if (pago.isError) return <ErrorCarga error={pago.error} reintentar={() => void pago.refetch()} />
  const p = pago.data

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <Button asChild variant="ghost" className="-ml-2 h-11">
        <Link to="/pagos?ver=historial">← Pagos</Link>
      </Button>

      <section className="rounded-xl border bg-background p-4">
        <div className="flex items-start justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            Pago del {formatoFecha(p.fecha_inicio)} al {formatoFecha(p.fecha_fin)}
          </p>
          <EstadoBadge estado={p.estado} />
        </div>
        <p className={cn('text-3xl font-semibold tracking-tight tabular-nums', p.estado === 'ANULADO' && 'line-through opacity-60')}>
          {formatoSoles(p.monto_total)}
        </p>
        <p className="text-sm text-muted-foreground">
          {p.trabajadores} trabajador(es)
          {p.registrado_por && ` · registrado por ${p.registrado_por}`}
        </p>
      </section>

      <section className="space-y-2">
        <h2 className="font-semibold">Por trabajador</h2>
        <PorTrabajador trabajadores={p.detalle} />
      </section>

      {anular.error && (
        <Alert variant="destructive">
          <AlertDescription>{mensajeError(anular.error)}</AlertDescription>
        </Alert>
      )}
      {p.estado === 'CONFIRMADO' && (
        <Button variant="destructive" className="h-11 w-full" disabled={anular.isPending} onClick={() => setConfirmar(true)}>
          {anular.isPending && <Loader2 className="animate-spin" />}
          Anular pago
        </Button>
      )}

      <Confirmar
        abierto={confirmar}
        alCambiar={setConfirmar}
        titulo="¿Anular este pago?"
        descripcion="Sus jornadas vuelven a quedar pendientes para pagarlas de nuevo. El pago queda en el historial como anulado."
        textoConfirmar="Anular pago"
        peligroso
        alConfirmar={() => anular.mutate()}
      />
    </div>
  )
}
