interface ImportMetaEnv {
  /** URL del backend en produccion (Render). Vacio en desarrollo: se usa el proxy de Vite. */
  readonly VITE_API_URL?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
