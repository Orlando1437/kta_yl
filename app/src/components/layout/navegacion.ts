import {
  BriefcaseBusiness,
  ClipboardList,
  History,
  Home,
  Ruler,
  Shield,
  UserRound,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react'

export interface ItemMenu {
  ruta: string
  titulo: string
  icono: LucideIcon
  soloAdmin?: boolean
}

/** Las 4 de la barra de abajo en el celular (las que se usan a diario). */
export const MENU_PRINCIPAL: ItemMenu[] = [
  { ruta: '/', titulo: 'Inicio', icono: Home },
  { ruta: '/jornada', titulo: 'Jornada', icono: ClipboardList },
  { ruta: '/trabajos', titulo: 'Trabajos', icono: BriefcaseBusiness },
  { ruta: '/pagos', titulo: 'Pagos', icono: Wallet },
]

/** El resto, en "Mas" (celular) o abajo en el menu lateral (PC). */
export const MENU_SECUNDARIO: ItemMenu[] = [
  { ruta: '/clientes', titulo: 'Clientes', icono: Users },
  { ruta: '/trabajadores', titulo: 'Trabajadores', icono: UserRound },
  { ruta: '/unidades', titulo: 'Unidades', icono: Ruler },
  { ruta: '/usuarios', titulo: 'Usuarios', icono: Shield, soloAdmin: true },
  { ruta: '/historial', titulo: 'Historial de cambios', icono: History, soloAdmin: true },
]

export function visibles(items: ItemMenu[], esAdmin: boolean) {
  return items.filter((item) => esAdmin || !item.soloAdmin)
}

export function tituloDe(ruta: string) {
  return [...MENU_PRINCIPAL, ...MENU_SECUNDARIO, { ruta: '/perfil', titulo: 'Mi perfil' }].find(
    (item) => item.ruta === ruta,
  )?.titulo
}
