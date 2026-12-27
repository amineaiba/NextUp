import hashlib
import hmac
import secrets

# OWASP scrypt setting that needs only 16 MiB of memory per hash.
_N, _R, _P = 2**14, 8, 5


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = _scrypt(password, salt, _N, _R, _P)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${key.hex()}"


def check_password(password: str, password_hash: str) -> bool:
    _, n, r, p, salt, key = password_hash.split("$")
    candidate = _scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p))
    return hmac.compare_digest(candidate, bytes.fromhex(key))


def create_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    # A token is long and random, so a fast hash is enough.
    return hashlib.sha256(token.encode()).hexdigest()
