"""Las pruebas usan la base kta_yl_test (nunca la de trabajo) y deshacen todo al terminar cada una."""

import os
import tempfile
from pathlib import Path

from dotenv import dotenv_values

_SRC = Path(__file__).resolve().parents[1]

# Antes de importar la app: apuntar DATABASE_URL a la base de pruebas.
_url = os.environ.get("TEST_DATABASE_URL") or (
    dotenv_values(_SRC / ".env")["DATABASE_URL"].rsplit("/", 1)[0] + "/kta_yl_test"
)
if not _url.rsplit("/", 1)[-1].endswith("_test"):
    raise RuntimeError("Las pruebas solo corren contra una base cuyo nombre termine en _test")
os.environ["DATABASE_URL"] = _url
# Fotos de las pruebas en una carpeta temporal (nunca en src/uploads ni en R2).
os.environ["FOTOS_ALMACEN"] = "local"
os.environ["FOTOS_DIR_LOCAL"] = tempfile.mkdtemp(prefix="kta_yl_fotos_")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.dependencies.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.usuario import Usuario  # noqa: E402

PASSWORD = "clave-de-prueba-1"


@pytest.fixture(scope="session", autouse=True)
def _base_de_pruebas():
    """Recrea las tablas con las migraciones (asi también se prueban)."""
    cfg = Config(str(_SRC / "alembic.ini"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest.fixture
def db():
    conexion = engine.connect()
    transaccion = conexion.begin()
    sesion = Session(
        bind=conexion,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    yield sesion
    sesion.close()
    transaccion.rollback()
    conexion.close()


@pytest.fixture
def client(db):
    def _get_db():
        db.info.clear()  # como en produccion: cada peticion empieza sin usuario
        yield db

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def crear_usuario(db):
    def _crear(usuario="admin", rol="ADMINISTRADOR", estado="ACTIVO", password=PASSWORD):
        u = Usuario(
            usuario=usuario,
            password_hash=hash_password(password),
            nombre="Nombre",
            apellido="Apellido",
            rol=rol,
            estado=estado,
        )
        db.add(u)
        db.commit()
        return u

    return _crear


@pytest.fixture
def login(client):
    def _login(usuario="admin", password=PASSWORD):
        r = client.post("/api/auth/login", json={"usuario": usuario, "password": password})
        assert r.status_code == 200, r.text
        return r.json()["data"]["token"]

    return _login


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


class Api:
    """Cliente con token: api.post("/api/clientes", json=...) y verifica el codigo esperado."""

    def __init__(self, client, token):
        self.client = client
        self.headers = bearer(token)

    def _llamar(self, metodo, url, esperado, **kw):
        r = self.client.request(metodo, url, headers=self.headers, **kw)
        assert r.status_code == esperado, f"{metodo} {url} -> {r.status_code}: {r.text}"
        return r.json()

    def get(self, url, esperado=200, **kw):
        return self._llamar("GET", url, esperado, **kw)

    def post(self, url, esperado=201, **kw):
        return self._llamar("POST", url, esperado, **kw)

    def put(self, url, esperado=200, **kw):
        return self._llamar("PUT", url, esperado, **kw)

    def patch(self, url, esperado=200, **kw):
        return self._llamar("PATCH", url, esperado, **kw)


@pytest.fixture
def admin(client, crear_usuario, login):
    crear_usuario("admin")
    return Api(client, login("admin"))


@pytest.fixture
def encargado(client, crear_usuario, login):
    crear_usuario("mama", rol="ENCARGADO")
    return Api(client, login("mama"))


@pytest.fixture
def datos(admin):
    """Cliente, unidades y dos trabajadores listos para usar."""
    unidades = {u["nombre"]: u["id"] for u in admin.get("/api/unidades")["data"]["items"]}
    cliente = admin.post("/api/clientes", json={
        "razon_social": "Confecciones Lima SAC", "tipo_documento": "RUC",
        "numero_documento": "20123456789",
    })["data"]
    rosa = admin.post("/api/trabajadores", json={
        "nombre": "Rosa", "apellido": "Quispe", "dni": "45678912"})["data"]
    luis = admin.post("/api/trabajadores", json={
        "nombre": "Luis", "apellido": "Rojas", "dni": "41234567"})["data"]
    return {"cliente": cliente["id"], "unidades": unidades, "rosa": rosa["id"], "luis": luis["id"]}


@pytest.fixture
def crear_trabajo(admin, datos):
    def _crear(nombre="Armado de cajas", unidad="MILLAR", cantidad="50", precio="250", **extra):
        return admin.post("/api/trabajos", json={
            "id_cliente": datos["cliente"], "nombre": nombre,
            "id_unidad": datos["unidades"][unidad], "cantidad": cantidad, "precio": precio, **extra,
        })["data"]

    return _crear


@pytest.fixture
def asignar(admin):
    def _asignar(id_trabajo, id_trabajador, precio):
        return admin.post(f"/api/trabajos/{id_trabajo}/trabajadores", json={
            "id_trabajador": id_trabajador, "precio_trabajador": precio})["data"]

    return _asignar
