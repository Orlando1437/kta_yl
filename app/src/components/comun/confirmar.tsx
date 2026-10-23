import type { ReactNode } from 'react'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'

interface Props {
  abierto: boolean
  alCambiar: (abierto: boolean) => void
  titulo: string
  descripcion: ReactNode
  textoConfirmar: string
  alConfirmar: () => void
  peligroso?: boolean
}

/** "¿Seguro?" antes de algo importante (anular, desactivar, pagar). */
export function Confirmar({ abierto, alCambiar, titulo, descripcion, textoConfirmar, alConfirmar, peligroso }: Props) {
  return (
    <AlertDialog open={abierto} onOpenChange={alCambiar}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{titulo}</AlertDialogTitle>
          <AlertDialogDescription asChild>
            <div>{descripcion}</div>
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel className="h-11">Cancelar</AlertDialogCancel>
          <AlertDialogAction
            className={peligroso ? 'h-11 bg-destructive text-white hover:bg-destructive/90' : 'h-11'}
            onClick={alConfirmar}
          >
            {textoConfirmar}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
