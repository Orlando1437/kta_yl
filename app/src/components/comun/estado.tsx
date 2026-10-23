import { cn } from 'cn'

const ESTILOS = {
  bien: 'bg-primary/10 text-primary',
  pendiente: 'bg-amber-500/15 text-amber-800 dark:text-amber-300',
  apagado: 'bg-muted text-muted-foreground',
} as const

const ESTADOS: Record<string, { texto: string; estilo: keyof typeof ESTILOS }> = {
  ACTIVO: { texto: 'Activo', estilo: 'bien' },
  INACTIVO: { texto: 'Inactivo', estilo: 'apagado' },
  PENDIENTE: { texto: 'Pendiente', estilo: 'pendiente' },
  PAGADO: { texto: 'Pagado', estilo: 'bien' },
  PAGADA: { texto: 'Pagada', estilo: 'bien' },
  ANULADO: { texto: 'Anulado', estilo: 'apagado' },
  ANULADA: { texto: 'Anulada', estilo: 'apagado' },
  CONFIRMADO: { texto: 'Confirmado', estilo: 'bien' },
}

/** Etiqueta de color para un estado (Activo, Pendiente, Pagado...). */
export function EstadoBadge({ estado, className }: { estado: string; className?: string }) {
  const info = ESTADOS[estado] ?? { texto: estado, estilo: 'apagado' as const }
  return (
    <span
      className={cn(
        'inline-flex h-6 shrink-0 items-center rounded-full px-2.5 text-xs font-medium',
        ESTILOS[info.estilo],
        className,
      )}
    >
      {info.texto}
    </span>
  )
}
