import hashlib
import secrets

import bcrypt

# bcrypt solo usa los primeros 72 bytes: las contrasenas mas largas se rechazan en los schemas.
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verificar_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def generar_token() -> str:
    """Token de sesión aleatorio (256 bits). Solo lo recibe el cliente."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Huella SHA-256 del token: es lo único que se guarda en la base."""
    return hashlib.sha256(token.encode()).hexdigest()
