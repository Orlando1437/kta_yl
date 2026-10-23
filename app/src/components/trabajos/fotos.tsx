import { useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ChevronLeft, ChevronRight, ExternalLink, ImagePlus, Loader2, Trash2 } from 'lucide-react'
import { Confirmar } from '@/components/comun/confirmar'
import { Cargando, ErrorCarga } from '@/components/comun/lista'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { api, urlArchivo } from '@/lib/api'
import { mensajeError, useCambio, useConsulta } from '@/lib/consultas'
import { formatoFechaHora } from '@/lib/formato'
import { achicarImagen } from '@/lib/imagen'
import type { Foto } from '@/lib/tipos'

function Visor({
  fotos,
  indice,
  alCambiar,
  alCerrar,
}: {
  fotos: Foto[]
  indice: number
  alCambiar: (indice: number) => void
  alCerrar: () => void
}) {
  const [confirmar, setConfirmar] = useState(false)
  const foto = fotos[indice]
  const quitar = useCambio<void>({
    metodo: 'PATCH',
    ruta: () => `/api/fotos/${foto.id}/estado`,
    cuerpo: () => ({ estado: 'ANULADO' }),
    refrescar: [`/api/trabajos/${foto.id_trabajo}/fotos`],
  })

  return (
    <Dialog open onOpenChange={(abierto) => !abierto && alCerrar()}>
      <DialogContent className="max-h-[96dvh] w-[calc(100vw-1.5rem)] gap-3 overflow-hidden p-3 sm:max-w-3xl">
        <DialogTitle className="sr-only">Foto {indice + 1} de {fotos.length}</DialogTitle>
        <DialogDescription className="sr-only">{foto.nombre_archivo}</DialogDescription>
        <div className="relative grid place-items-center overflow-hidden rounded-lg bg-black">
          <img
            src={urlArchivo(foto.url)}
            alt={foto.nombre_archivo}
            className="max-h-[min(70dvh,calc(96dvh-7rem))] max-w-full object-contain"
          />
          {fotos.length > 1 && (
            <>
              <Button
                variant="secondary"
                size="icon-lg"
                className="absolute top-1/2 left-2 size-11 -translate-y-1/2 rounded-full opacity-90"
                onClick={() => alCambiar((indice - 1 + fotos.length) % fotos.length)}
                aria-label="Foto anterior"
              >
                <ChevronLeft />
              </Button>
              <Button
                variant="secondary"
                size="icon-lg"
                className="absolute top-1/2 right-2 size-11 -translate-y-1/2 rounded-full opacity-90"
                onClick={() => alCambiar((indice + 1) % fotos.length)}
                aria-label="Foto siguiente"
              >
                <ChevronRight />
              </Button>
            </>
          )}
        </div>
        <div className="flex items-center gap-2">
          <p className="min-w-0 flex-1 truncate text-sm text-muted-foreground">
            {indice + 1} de {fotos.length} · {formatoFechaHora(foto.fecha_registro)}
          </p>
          <Button asChild variant="ghost" size="icon-lg" className="size-11" aria-label="Abrir en otra pestaña">
            <a href={urlArchivo(foto.url)} target="_blank" rel="noreferrer">
              <ExternalLink />
            </a>
          </Button>
          <Button
            variant="destructive"
            className="h-11"
            disabled={quitar.isPending}
            onClick={() => setConfirmar(true)}
          >
            <Trash2 /> Quitar
          </Button>
        </div>
        <Confirmar
          abierto={confirmar}
          alCambiar={setConfirmar}
          titulo="¿Quitar esta foto?"
          descripcion="Ya no se verá en el trabajo."
          textoConfirmar="Quitar foto"
          peligroso
          alConfirmar={() =>
            quitar.mutate(undefined, {
              onSuccess: () => (fotos.length > 1 ? alCambiar(indice === fotos.length - 1 ? indice - 1 : indice) : alCerrar()),
              onError: (e) => toast.error(mensajeError(e)),
            })
          }
        />
      </DialogContent>
    </Dialog>
  )
}

/** Fotos del trabajo: cuadricula, subir varias (camara o galeria) y visor. */
export function FotosTrabajo({ idTrabajo }: { idTrabajo: number }) {
  const ruta = `/api/trabajos/${idTrabajo}/fotos`
  const fotos = useConsulta<Foto[]>(ruta)
  const queryClient = useQueryClient()
  const entrada = useRef<HTMLInputElement>(null)
  const [subiendo, setSubiendo] = useState<{ actual: number; total: number } | null>(null)
  const [abierta, setAbierta] = useState<number | null>(null)

  const subir = async (archivos: File[]) => {
    let subidas = 0
    for (const [i, archivo] of archivos.entries()) {
      setSubiendo({ actual: i + 1, total: archivos.length })
      try {
        const { blob, nombre } = await achicarImagen(archivo)
        const formulario = new FormData()
        formulario.append('archivo', blob, nombre)
        await api(ruta, { method: 'POST', formulario })
        subidas++
      } catch (e) {
        toast.error(`${archivo.name}: ${mensajeError(e)}`)
      }
    }
    setSubiendo(null)
    if (subidas > 0) {
      toast.success(subidas === 1 ? 'Foto subida correctamente' : `${subidas} fotos subidas correctamente`)
      void queryClient.invalidateQueries({ queryKey: [ruta] })
    }
  }

  const lista = fotos.data ?? []

  return (
    <section className="space-y-3">
      <div className="flex min-h-11 items-center justify-between gap-3">
        <h3 className="font-semibold">Fotos{lista.length > 0 && ` (${lista.length})`}</h3>
        <Button variant="outline" className="h-11" disabled={subiendo !== null} onClick={() => entrada.current?.click()}>
          {subiendo ? <Loader2 className="animate-spin" /> : <ImagePlus />}
          {subiendo ? `Subiendo ${subiendo.actual} de ${subiendo.total}…` : 'Agregar fotos'}
        </Button>
        {/* Sin "capture": el celular ofrece camara o galeria */}
        <input
          ref={entrada}
          type="file"
          accept="image/*"
          multiple
          className="hidden"
          onChange={(e) => {
            const elegidos = Array.from(e.target.files ?? [])
            e.target.value = ''
            if (elegidos.length > 0) void subir(elegidos)
          }}
        />
      </div>

      {fotos.isPending ? (
        <Cargando filas={1} />
      ) : fotos.isError ? (
        <ErrorCarga error={fotos.error} reintentar={() => void fotos.refetch()} />
      ) : lista.length === 0 ? (
        <button
          type="button"
          onClick={() => entrada.current?.click()}
          disabled={subiendo !== null}
          className="flex w-full flex-col items-center gap-2 rounded-xl border border-dashed bg-background px-6 py-8 text-center text-sm text-muted-foreground transition-colors duration-150 active:bg-muted"
        >
          <ImagePlus className="size-7" aria-hidden />
          Sin fotos. Toca para agregar la muestra, el avance o el trabajo terminado.
        </button>
      ) : (
        <ul className="grid grid-cols-3 gap-2 sm:grid-cols-4">
          {lista.map((f, i) => (
            <li key={f.id}>
              <button
                type="button"
                onClick={() => setAbierta(i)}
                className="block aspect-square w-full overflow-hidden rounded-lg border bg-muted transition-transform duration-150 active:scale-[0.97]"
                aria-label={`Ver foto ${i + 1}`}
              >
                <img src={urlArchivo(f.url)} alt="" loading="lazy" className="size-full object-cover" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {abierta !== null && lista[abierta] && (
        <Visor fotos={lista} indice={abierta} alCambiar={setAbierta} alCerrar={() => setAbierta(null)} />
      )}
    </section>
  )
}
