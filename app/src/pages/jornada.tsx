import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router'
import { toast } from 'sonner'
import { ChevronLeft, ChevronRight, Loader2 } from 'lucide-react'
import { cn } from 'cn'
import { Confirmar } from '@/components/comun/confirmar'
import { EstadoBadge } from '@/components/comun/estado'
import { Cargando, ErrorCarga, Vacio } from '@/components/comun/lista'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import {
  enUnidad,
  formatoDiaRelativo,
  formatoFecha,
  formatoSoles,
  hoyIso,
  montoPiezas,
  sumarDias,
} from '@/lib/formato'
import type { GuardadoDia, Planilla, PlanillaTrabajo } from '@/lib/tipos'

/** Lo que esta escrito en cada casilla: id de asignacion -> texto. */
type Valores = Record<number, string>

function valoresIniciales(planilla: Planilla | undefined): Valores {
  const valores: Valores = {}
  for (const t of planilla?.trabajos ?? []) {
    for (const p of t.trabajadores) valores[p.id_trabajo_trabajador] = p.jornada ? String(p.jornada.piezas) : ''
  }
  return valores
}

const aPiezas = (texto: string) => (texto.trim() === '' ? 0 : Number(texto))
const esValido = (texto: string) => texto.trim() === '' || /^\d{1,7}$/.test(texto.trim())

function SelectorFecha({ fecha, alCambiar }: { fecha: string; alCambiar: (fecha: string) => void }) {
  const hoy = hoyIso()
  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        size="icon-lg"
        className="size-11"
        onClick={() => alCambiar(sumarDias(fecha, -1))}
        aria-label="Día anterior"
      >
        <ChevronLeft />
      </Button>
      <label className="relative flex h-11 flex-1 cursor-pointer flex-col items-center justify-center rounded-lg border bg-background">
        <span className="text-sm leading-tight font-semibold">{formatoDiaRelativo(fecha)}</span>
        <span className="text-xs leading-tight text-muted-foreground">{formatoFecha(fecha)}</span>
        {/* El selector nativo del celular, invisible encima */}
        <input
          type="date"
          value={fecha}
          max={hoy}
          onChange={(e) => e.target.value && alCambiar(e.target.value)}
          className="absolute inset-0 opacity-0"
          aria-label="Elegir fecha"
        />
      </label>
      <Button
        variant="outline"
        size="icon-lg"
        className="size-11"
        onClick={() => alCambiar(sumarDias(fecha, 1))}
        disabled={fecha >= hoy}
        aria-label="Día siguiente"
      >
        <ChevronRight />
      </Button>
    </div>
  )
}

function TarjetaTrabajo({
  trabajo,
  valores,
  originales,
  alCambiar,
  registrarCasilla,
  alEnter,
}: {
  trabajo: PlanillaTrabajo
  valores: Valores
  originales: Valores
  alCambiar: (id: number, texto: string) => void
  registrarCasilla: (id: number, el: HTMLInputElement | null) => void
  alEnter: (id: number) => void
}) {
  const unidad = trabajo.unidad.toLowerCase()
  const totalDia = trabajo.trabajadores.reduce((suma, p) => {
    const texto = valores[p.id_trabajo_trabajador] ?? ''
    return esValido(texto) ? suma + montoPiezas(aPiezas(texto), p.precio_trabajador, trabajo.equivalencia) : suma
  }, 0)

  return (
    <section className="overflow-hidden rounded-xl border bg-background">
      <header className="border-b bg-muted/40 px-4 py-3">
        <h2 className="font-semibold">{trabajo.trabajo}</h2>
        <p className="text-sm text-muted-foreground">
          {trabajo.cliente} · se paga por {unidad}
          {trabajo.equivalencia > 1 && ` (${trabajo.equivalencia} piezas)`}
        </p>
      </header>
      <ul className="divide-y">
        {trabajo.trabajadores.map((p) => {
          const id = p.id_trabajo_trabajador
          const texto = valores[id] ?? ''
          const pagada = p.jornada?.estado === 'PAGADA'
          const valido = esValido(texto)
          const piezas = valido ? aPiezas(texto) : 0
          const cambiado = texto.trim() !== (originales[id] ?? '')
          return (
            <li key={id} className="flex items-center gap-3 px-4 py-3">
              <div className="min-w-0 flex-1">
                <p className="truncate font-medium">{p.trabajador}</p>
                <p className="truncate text-sm text-muted-foreground">
                  {piezas > 0
                    ? `${enUnidad(piezas, trabajo.equivalencia, trabajo.unidad)} · ${formatoSoles(montoPiezas(piezas, p.precio_trabajador, trabajo.equivalencia))}`
                    : `${formatoSoles(p.precio_trabajador)} / ${unidad}`}
                </p>
              </div>
              {pagada && <EstadoBadge estado="PAGADA" />}
              <div className="relative">
                <Input
                  ref={(el) => registrarCasilla(id, el)}
                  value={texto}
                  onChange={(e) => alCambiar(id, e.target.value.replace(/\D/g, ''))}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault()
                      alEnter(id)
                    }
                  }}
                  onFocus={(e) => e.target.select()}
                  disabled={pagada}
                  inputMode="numeric"
                  enterKeyHint="next"
                  placeholder="0"
                  aria-label={`Piezas de ${p.trabajador}`}
                  aria-invalid={!valido}
                  className={cn(
                    'h-11 w-24 text-right tabular-nums',
                    cambiado && 'border-primary ring-2 ring-primary/20',
                  )}
                />
              </div>
            </li>
          )
        })}
      </ul>
      <footer className="flex justify-between border-t px-4 py-2 text-sm text-muted-foreground">
        <span>Total del día</span>
        <span className="font-medium text-foreground tabular-nums">{formatoSoles(totalDia)}</span>
      </footer>
    </section>
  )
}

export function PaginaJornada() {
  const [fecha, setFecha] = useState(hoyIso())
  const [fechaPendiente, setFechaPendiente] = useState<string | null>(null)
  const planilla = useConsulta<Planilla>('/api/jornadas/dia', { fecha })
  const originales = useMemo(() => valoresIniciales(planilla.data), [planilla.data])
  // Solo lo que se escribio a mano; lo demas sale de lo guardado.
  const [ediciones, setEdiciones] = useState<Valores>({})
  const valores = useMemo(() => ({ ...originales, ...ediciones }), [originales, ediciones])
  const casillas = useRef(new Map<number, HTMLInputElement>())

  const cambios = Object.keys(originales)
    .map(Number)
    .filter((id) => (valores[id] ?? '').trim() !== (originales[id] ?? ''))
  const hayErrores = cambios.some((id) => !esValido(valores[id] ?? ''))

  // Aviso del navegador si se intenta salir con cambios sin guardar.
  useEffect(() => {
    if (cambios.length === 0) return
    const avisar = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', avisar)
    return () => window.removeEventListener('beforeunload', avisar)
  }, [cambios.length])

  const guardar = useCambio<void, GuardadoDia>({
    metodo: 'PUT',
    ruta: () => '/api/jornadas/dia',
    cuerpo: () => ({
      fecha,
      registros: cambios.map((id) => ({ id_trabajo_trabajador: id, piezas: aPiezas(valores[id] ?? '') })),
    }),
    refrescar: ['/api/jornadas', '/api/trabajos', '/api/inicio', '/api/pagos'],
    avisar: false,
  })

  const alGuardar = () =>
    guardar.mutate(undefined, {
      onSuccess: ({ data, message }) => {
        const partes = [
          data.creadas && `${data.creadas} nueva(s)`,
          data.actualizadas && `${data.actualizadas} corregida(s)`,
          data.anuladas && `${data.anuladas} borrada(s)`,
        ].filter(Boolean)
        toast.success(message, { description: partes.join(' · ') || undefined })
        setEdiciones({})
      },
    })

  const irAFecha = (nueva: string) => {
    setEdiciones({})
    setFecha(nueva)
  }

  const cambiarFecha = (nueva: string) => {
    if (nueva === fecha) return
    if (cambios.length > 0) setFechaPendiente(nueva)
    else irAFecha(nueva)
  }

  // Enter pasa a la siguiente casilla habilitada (y la ultima cierra el teclado).
  const ordenCasillas = (planilla.data?.trabajos ?? []).flatMap((t) => t.trabajadores.map((p) => p.id_trabajo_trabajador))
  const alEnter = (id: number) => {
    const siguientes = ordenCasillas.slice(ordenCasillas.indexOf(id) + 1)
    const siguiente = siguientes.map((s) => casillas.current.get(s)).find((el) => el && !el.disabled)
    if (siguiente) siguiente.focus()
    else casillas.current.get(id)?.blur()
  }

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <SelectorFecha fecha={fecha} alCambiar={cambiarFecha} />

      {planilla.isPending ? (
        <Cargando filas={3} />
      ) : planilla.isError ? (
        <ErrorCarga error={planilla.error} reintentar={() => void planilla.refetch()} />
      ) : planilla.data.trabajos.length === 0 ? (
        <Vacio
          titulo="No hay a quién anotarle piezas"
          detalle="Aparecen los trabajos activos que tienen trabajadores asignados."
          accion={
            <Button asChild className="h-11">
              <Link to="/trabajos">Ir a Trabajos</Link>
            </Button>
          }
        />
      ) : (
        <>
          <p className="text-sm text-muted-foreground">
            Escribe las piezas que hizo cada uno. Si alguien no vino, déjalo vacío.
          </p>
          {planilla.data.trabajos.map((t) => (
            <TarjetaTrabajo
              key={t.id_trabajo}
              trabajo={t}
              valores={valores}
              originales={originales}
              alCambiar={(id, texto) => setEdiciones((v) => ({ ...v, [id]: texto }))}
              registrarCasilla={(id, el) => {
                if (el) casillas.current.set(id, el)
                else casillas.current.delete(id)
              }}
              alEnter={alEnter}
            />
          ))}
          {guardar.error && (
            <Alert variant="destructive">
              <AlertDescription>{mensajeError(guardar.error)}</AlertDescription>
            </Alert>
          )}
        </>
      )}

      {/* Barra de guardar: fija abajo, encima del menu en el celular */}
      {cambios.length > 0 && (
        <div className="fixed inset-x-0 bottom-[calc(4rem+env(safe-area-inset-bottom))] z-20 border-t bg-background/95 px-4 py-3 backdrop-blur md:bottom-0 md:left-60">
          <div className="mx-auto flex max-w-3xl items-center gap-3">
            <p className="flex-1 text-sm">
              <span className="font-medium">{cambios.length}</span> cambio(s) sin guardar
            </p>
            <Button variant="ghost" className="h-11" onClick={() => setEdiciones({})} disabled={guardar.isPending}>
              Deshacer
            </Button>
            <Button className="h-11 px-6" onClick={alGuardar} disabled={guardar.isPending || hayErrores}>
              {guardar.isPending && <Loader2 className="animate-spin" />}
              Guardar
            </Button>
          </div>
        </div>
      )}
      {cambios.length > 0 && <div className="h-16" aria-hidden />}

      <Confirmar
        abierto={fechaPendiente !== null}
        alCambiar={(abierto) => !abierto && setFechaPendiente(null)}
        titulo="Tienes cambios sin guardar"
        descripcion={`Si cambias de día se pierden los ${cambios.length} cambio(s) de ${formatoDiaRelativo(fecha).toLowerCase()}.`}
        textoConfirmar="Cambiar de día"
        peligroso
        alConfirmar={() => {
          if (fechaPendiente) irAFecha(fechaPendiente)
          setFechaPendiente(null)
        }}
      />
    </div>
  )
}
