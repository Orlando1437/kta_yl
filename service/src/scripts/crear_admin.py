"""Crea un usuario ADMINISTRADOR. Pide los datos en la terminal; la contrasena no se muestra.

Uso (desde service/src):  ..\\.venv\\Scripts\\python -m scripts.crear_admin
Para produccion, antes en la misma terminal: $env:DATABASE_URL='<enlace de Supabase>'
"""

import getpass

from pydantic import ValidationError
from sqlalchemy import func, select

from app.core.database import SessionLocal, engine
from app.core.security import hash_password
from app.models.usuario import Usuario
from app.schemas.auth import validar_password_nueva


def _pedir(etiqueta: str) -> str:
    while True:
        valor = input(f"{etiqueta}: ").strip()
        if valor:
            return valor


def _pedir_password() -> str:
    while True:
        password = getpass.getpass("Contrasena: ")
        try:
            validar_password_nueva(password)
        except (ValueError, ValidationError) as e:
            print(e)
            continue
        if password != getpass.getpass("Repite la contrasena: "):
            print("No coinciden.")
        else:
            return password


def main() -> None:
    # Muestra a que base se conecta (sin la contrasena) para no crear el usuario en la equivocada.
    print(f"Base de datos: {engine.url.host}:{engine.url.port}/{engine.url.database}")
    if input("¿Es la base correcta? (s/n): ").strip().lower() != "s":
        print("Cancelado. No se hizo nada.")
        return
    print("Nuevo usuario ADMINISTRADOR")
    with SessionLocal() as sesion:
        usuario = _pedir("Usuario").lower()
        if sesion.scalar(select(Usuario).where(func.lower(Usuario.usuario) == usuario)):
            print(f"El usuario '{usuario}' ya existe. No se hizo nada.")
            return
        nombre = _pedir("Nombre")
        apellido = _pedir("Apellido")
        password = _pedir_password()

        sesion.add(
            Usuario(
                usuario=usuario,
                password_hash=hash_password(password),
                nombre=nombre,
                apellido=apellido,
                rol="ADMINISTRADOR",
            )
        )
        sesion.commit()
    print(f"Listo: '{usuario}' creado como ADMINISTRADOR.")


if __name__ == "__main__":
    main()
