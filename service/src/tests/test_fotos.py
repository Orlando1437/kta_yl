import io
from pathlib import Path

from PIL import Image

from app.core.config import FOTOS_DIR_LOCAL
from app.services import foto_service

MARCA_PRIVADA = "CASA-DE-MAMA-GPS"


def _jpeg(ancho=3000, alto=1000, girada=True) -> bytes:
    """JPEG como los del celular: metadatos con texto privado y rotacion por EXIF."""
    imagen = Image.new("RGB", (ancho, alto), (200, 30, 30))
    exif = Image.Exif()
    exif[0x010E] = MARCA_PRIVADA  # ImageDescription
    exif[0x010F] = "Telefono de prueba"  # Make
    if girada:
        exif[0x0112] = 6  # Orientation: girar 90 grados
    salida = io.BytesIO()
    imagen.save(salida, "JPEG", exif=exif)
    return salida.getvalue()


def _subir(api, id_trabajo, contenido, nombre="foto.jpg", tipo="image/jpeg", esperado=201):
    return api.post(f"/api/trabajos/{id_trabajo}/fotos", esperado=esperado,
                    files={"archivo": (nombre, contenido, tipo)})


def test_subir_foto_la_achica_endereza_y_limpia(admin, client, crear_trabajo):
    trabajo = crear_trabajo()
    r = _subir(admin, trabajo["id"], _jpeg(), nombre="IMG_2041.jpg")
    assert r["message"] == "Foto subida correctamente"
    foto = r["data"]
    assert foto["nombre_archivo"] == "IMG_2041.jpg"
    assert foto["url"].startswith(f"/uploads/trabajos/{trabajo['id']}/") and foto["url"].endswith(".webp")

    archivo = Path(FOTOS_DIR_LOCAL) / foto["url"].removeprefix("/uploads/")
    contenido = archivo.read_bytes()
    assert MARCA_PRIVADA.encode() not in contenido  # sin metadatos
    with Image.open(archivo) as guardada:
        assert guardada.format == "WEBP"
        assert guardada.size == (533, 1600)  # 3000x1000 girada = 1000x3000, achicada a 1600 de alto
        assert not guardada.getexif()

    # La API la sirve en /uploads
    servida = client.get(foto["url"])
    assert servida.status_code == 200 and servida.headers["content-type"] == "image/webp"


def test_listar_y_quitar_fotos(admin, crear_trabajo):
    trabajo = crear_trabajo()
    primera = _subir(admin, trabajo["id"], _jpeg(girada=False))["data"]
    segunda = _subir(admin, trabajo["id"], _jpeg(400, 300, girada=False))["data"]

    fotos = admin.get(f"/api/trabajos/{trabajo['id']}/fotos")["data"]
    assert [f["id"] for f in fotos] == [segunda["id"], primera["id"]]  # la mas reciente primero

    r = admin.patch(f"/api/fotos/{primera['id']}/estado", json={"estado": "ANULADO"})
    assert r["message"] == "Foto quitada correctamente"
    assert [f["id"] for f in admin.get(f"/api/trabajos/{trabajo['id']}/fotos")["data"]] == [segunda["id"]]
    r = admin.patch(f"/api/fotos/{primera['id']}/estado", json={"estado": "ANULADO"}, esperado=404)
    assert r["message"] == "La foto no existe."


def test_rechaza_lo_que_no_es_foto(admin, crear_trabajo):
    trabajo = crear_trabajo()
    r = _subir(admin, trabajo["id"], b"esto no es una imagen", nombre="virus.jpg", esperado=400)
    assert r["message"] == "El archivo no es una imagen válida. Sube una foto JPG, PNG o WEBP."

    gif = io.BytesIO()
    Image.new("RGB", (10, 10)).save(gif, "GIF")
    _subir(admin, trabajo["id"], gif.getvalue(), nombre="a.gif", tipo="image/gif", esperado=400)


def test_rechaza_fotos_muy_pesadas(admin, crear_trabajo, monkeypatch):
    monkeypatch.setattr(foto_service, "FOTOS_MAX_MB", 1)
    trabajo = crear_trabajo()
    r = _subir(admin, trabajo["id"], b"\xff" * (1024 * 1024 + 10), esperado=413)
    assert r["message"] == "La foto pesa más de 1 MB."


def test_trabajo_inexistente_y_sin_token(admin, client):
    _subir(admin, 999, _jpeg(10, 10), esperado=404)
    assert client.get("/api/trabajos/1/fotos").status_code == 401


def test_la_foto_queda_en_el_historial(admin, crear_trabajo):
    trabajo = crear_trabajo()
    foto = _subir(admin, trabajo["id"], _jpeg(10, 10))["data"]
    log = admin.get("/api/log-cambios", params={"tabla": "trabajo_fotos"})["data"]["items"][0]
    assert log["accion"] == "CREACION" and log["id_registro"] == foto["id"]
