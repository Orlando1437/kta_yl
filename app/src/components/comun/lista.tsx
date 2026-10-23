import { useEffect, useState, type ReactNode } from 'react'
import { AlertTriangle, Inbox, Search, X } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import { mensajeError } from '@/lib/consultas'

/** Buscador que espera a que dejen de escribir (300 ms) antes de avisar. */
export function Buscador({
  valor,
  alCambiar,
  placeholder = 'Buscar',
}: {
  valor: string
  alCambiar: (texto: string) => void
  placeholder?: string
}) {
  const [texto, setTexto] = useState(valor)
  useEffect(() => {
    const t = window.setTimeout(() => alCambiar(texto.trim()), 300)
    return () => window.clearTimeout(t)
  }, [texto, alCambiar])

  return (
    <div className="relative">
      <Search className="pointer-events-none absolute top-1/2 left-3 size-5 -translate-y-1/2 text-muted-foreground" />
      <Input
        type="search"
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder={placeholder}
        className="h-11 pr-11 pl-10"
        enterKeyHint="search"
        aria-label={placeholder}
      />
      {texto && (
        <button
          type="button"
          onClick={() => setTexto('')}
          className="absolute inset-y-0 right-0 grid w-11 place-items-center text-muted-foreground active:text-foreground"
          aria-label="Borrar búsqueda"
        >
          <X className="size-5" />
        </button>
      )}
    </div>
  )
}

/** Botones tipo pestaña para filtrar (ej. Activos / Inactivos / Todos). */
export function Filtro<T extends string>({
  opciones,
  valor,
  alCambiar,
}: {
  opciones: { valor: T; texto: string }[]
  valor: T
  alCambiar: (valor: T) => void
}) {
  return (
    <div role="radiogroup" className="flex gap-1 rounded-lg bg-muted p-1">
      {opciones.map((o) => (
        <button
          key={o.valor}
          type="button"
          role="radio"
          aria-checked={valor === o.valor}
          onClick={() => alCambiar(o.valor)}
          className={cn(
            'h-9 flex-1 rounded-md px-3 text-sm font-medium transition-colors duration-150',
            valor === o.valor ? 'bg-background text-foreground shadow-sm' : 'text-muted-foreground',
          )}
        >
          {o.texto}
        </button>
      ))}
    </div>
  )
}

/** Fila de titulo de la pagina con un boton de accion a la derecha. */
export function EncabezadoLista({ resumen, accion }: { resumen?: ReactNode; accion?: ReactNode }) {
  return (
    <div className="flex min-h-11 items-center justify-between gap-3">
      <p className="text-sm text-muted-foreground">{resumen}</p>
      {accion}
    </div>
  )
}

export function Vacio({ titulo, detalle, accion }: { titulo: string; detalle?: string; accion?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-xl border border-dashed bg-background px-6 py-10 text-center">
      <Inbox className="size-8 text-muted-foreground" aria-hidden />
      <p className="font-medium">{titulo}</p>
      {detalle && <p className="max-w-sm text-sm text-muted-foreground">{detalle}</p>}
      {accion && <div className="mt-2">{accion}</div>}
    </div>
  )
}

export function Cargando({ filas = 4 }: { filas?: number }) {
  return (
    <div className="space-y-2" aria-busy="true" aria-label="Cargando">
      {Array.from({ length: filas }, (_, i) => (
        <Skeleton key={i} className="h-20 w-full rounded-xl" />
      ))}
    </div>
  )
}

export function ErrorCarga({ error, reintentar }: { error: unknown; reintentar: () => void }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border bg-background px-6 py-10 text-center">
      <AlertTriangle className="size-8 text-destructive" aria-hidden />
      <p className="text-sm">{mensajeError(error)}</p>
      <Button variant="outline" className="h-11" onClick={reintentar}>
        Reintentar
      </Button>
    </div>
  )
}

/** Tarjeta tocable de una lista. */
export function Fila({
  onClick,
  children,
  className,
}: {
  onClick?: () => void
  children: ReactNode
  className?: string
}) {
  const Comp = onClick ? 'button' : 'div'
  return (
    <Comp
      type={onClick ? 'button' : undefined}
      onClick={onClick}
      className={cn(
        'flex w-full items-center gap-3 rounded-xl border bg-background p-4 text-left transition-[background-color,transform] duration-150',
        onClick && 'hover:bg-muted/60 active:scale-[0.99] active:bg-muted',
        className,
      )}
    >
      {children}
    </Comp>
  )
}

/** Aviso cuando hay mas resultados que los mostrados. */
export function MasResultados({
  mostrados,
  total,
  sugerencia = 'Usa el buscador para encontrar el resto.',
}: {
  mostrados: number
  total: number
  sugerencia?: string
}) {
  if (total <= mostrados) return null
  return (
    <p className="py-2 text-center text-sm text-muted-foreground">
      Se muestran {mostrados} de {total}. {sugerencia}
    </p>
  )
}
