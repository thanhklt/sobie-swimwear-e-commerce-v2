"""Password hashing shared by the identity flows."""

from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,
    bcrypt__truncate_error=True,
)


def generate_hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, hash: str) -> bool:
    try:
        return pwd_context.verify(password, hash)
    except ValueError:
        # bcrypt 5 rejects oversized inputs. Invalid hashes also fail closed.
        return False
