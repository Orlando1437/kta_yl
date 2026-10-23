import { useSyncExternalStore } from 'react'

/** true si la consulta CSS se cumple (ej. "(min-width: 768px)"), y se actualiza al cambiar. */
export function useMedia(consulta: string) {
  return useSyncExternalStore(
    (avisar) => {
      const mql = window.matchMedia(consulta)
      mql.addEventListener('change', avisar)
      return () => mql.removeEventListener('change', avisar)
    },
    () => window.matchMedia(consulta).matches,
  )
}

export const useEsEscritorio = () => useMedia('(min-width: 768px)')
