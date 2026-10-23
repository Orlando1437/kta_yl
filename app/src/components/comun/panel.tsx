import type { ReactNode } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
} from '@/components/ui/drawer'
import { useEsEscritorio } from '@/lib/use-media'

interface Props {
  abierto: boolean
  alCambiar: (abierto: boolean) => void
  titulo: string
  descripcion?: string
  children: ReactNode
  /** Botones de abajo (guardar, cancelar...). */
  pie?: ReactNode
}

/** Formulario o detalle: en el celular sale desde abajo (se cierra deslizando); en la PC es una ventana. */
export function Panel({ abierto, alCambiar, titulo, descripcion, children, pie }: Props) {
  const escritorio = useEsEscritorio()

  if (escritorio) {
    return (
      <Dialog open={abierto} onOpenChange={alCambiar}>
        <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>{titulo}</DialogTitle>
            <DialogDescription className={descripcion ? undefined : 'sr-only'}>
              {descripcion ?? titulo}
            </DialogDescription>
          </DialogHeader>
          {children}
          {pie && <DialogFooter>{pie}</DialogFooter>}
        </DialogContent>
      </Dialog>
    )
  }

  return (
    <Drawer open={abierto} onOpenChange={alCambiar} repositionInputs={false}>
      <DrawerContent className="max-h-[92dvh]">
        <DrawerHeader className="text-left">
          <DrawerTitle>{titulo}</DrawerTitle>
          <DrawerDescription className={descripcion ? undefined : 'sr-only'}>
            {descripcion ?? titulo}
          </DrawerDescription>
        </DrawerHeader>
        <div className="overflow-y-auto overscroll-contain px-4">{children}</div>
        {pie && (
          <DrawerFooter className="pb-[calc(1rem+env(safe-area-inset-bottom))]">{pie}</DrawerFooter>
        )}
      </DrawerContent>
    </Drawer>
  )
}
