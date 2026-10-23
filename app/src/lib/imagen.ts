/**
 * Achica una foto en el celular antes de subirla (mas rapido con poca senal).
 * El backend la vuelve a procesar y le quita los metadatos, asi que esto es solo para pesar menos.
 */

const LADO_MAXIMO = 1600
const CALIDAD = 0.85

export async function achicarImagen(archivo: File): Promise<{ blob: Blob; nombre: string }> {
  try {
    // "from-image" respeta la rotacion de la camara.
    const bitmap = await createImageBitmap(archivo, { imageOrientation: 'from-image' })
    const escala = Math.min(1, LADO_MAXIMO / Math.max(bitmap.width, bitmap.height))
    const ancho = Math.round(bitmap.width * escala)
    const alto = Math.round(bitmap.height * escala)

    const canvas = document.createElement('canvas')
    canvas.width = ancho
    canvas.height = alto
    canvas.getContext('2d')?.drawImage(bitmap, 0, 0, ancho, alto)
    bitmap.close()

    const blob = await new Promise<Blob | null>((resolver) => canvas.toBlob(resolver, 'image/jpeg', CALIDAD))
    if (blob && blob.size < archivo.size) {
      return { blob, nombre: archivo.name.replace(/\.[^.]+$/, '') + '.jpg' }
    }
  } catch {
    // Formato que el navegador no sabe abrir (ej. HEIC fuera de Safari): se sube tal cual.
  }
  return { blob: archivo, nombre: archivo.name }
}
