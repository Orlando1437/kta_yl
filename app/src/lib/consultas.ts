import { useMutation, useQuery, useQueryClient, type QueryKey } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api, ApiError, type Parametros } from '@/lib/api'

/** GET al backend con cache. La clave es la ruta + parametros. */
export function useConsulta<T>(ruta: string | null, params?: Parametros, opciones?: { enabled?: boolean }) {
  return useQuery({
    queryKey: [ruta, params ?? {}],
    queryFn: async () => (await api<T>(ruta as string, { params })).data,
    enabled: ruta !== null && (opciones?.enabled ?? true),
  })
}

interface OpcionesCambio<V> {
  metodo: 'POST' | 'PUT' | 'PATCH'
  ruta: (variables: V) => string
  cuerpo?: (variables: V) => unknown
  /** Rutas cuyas listas hay que refrescar despues (prefijo de la clave, ej. "/api/clientes"). */
  refrescar: string[]
  /** Mostrar el mensaje del backend al terminar bien (por defecto si). */
  avisar?: boolean
}

/** POST/PUT/PATCH: muestra el mensaje del backend y refresca las listas indicadas. */
export function useCambio<V = void, T = unknown>({ metodo, ruta, cuerpo, refrescar, avisar = true }: OpcionesCambio<V>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (variables: V) =>
      api<T>(ruta(variables), { method: metodo, body: cuerpo ? cuerpo(variables) : variables }),
    onSuccess: ({ message }) => {
      if (avisar) toast.success(message)
      for (const prefijo of refrescar) {
        void queryClient.invalidateQueries({
          predicate: ({ queryKey }: { queryKey: QueryKey }) =>
            typeof queryKey[0] === 'string' && queryKey[0].startsWith(prefijo),
        })
      }
    },
  })
}

/** Mensaje legible de cualquier error. */
export function mensajeError(error: unknown) {
  return error instanceof ApiError ? error.message : 'Ocurrió un error inesperado. Intenta de nuevo.'
}
