import type { ReactNode } from 'react'
import { Label } from '@/components/ui/label'

interface Props {
  id: string
  etiqueta: string
  error?: string
  ayuda?: string
  opcional?: boolean
  children: ReactNode
}

/** Etiqueta + control + mensaje de error o ayuda. */
export function Campo({ id, etiqueta, error, ayuda, opcional, children }: Props) {
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>
        {etiqueta}
        {opcional && <span className="font-normal text-muted-foreground">(opcional)</span>}
      </Label>
      {children}
      {error ? (
        <p className="text-sm text-destructive">{error}</p>
      ) : (
        ayuda && <p className="text-sm text-muted-foreground">{ayuda}</p>
      )}
    </div>
  )
}
