import importlib.util
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Union

from jose import jwt
from passlib.context import CryptContext

from src.core.config import settings

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def ensure_python_packages(
    packages: list[str] | dict[str, str],
    installer: Callable[[list[str]], None] | None = None,
) -> list[str]:
    package_map = packages if isinstance(packages, dict) else {name: name for name in packages}
    missing_packages = [
        package_name
        for import_name, package_name in package_map.items()
        if importlib.util.find_spec(import_name) is None
    ]
    if not missing_packages:
        return []

    install = installer or (lambda command: subprocess.check_call(command))
    install([sys.executable, "-m", "pip", "install", *missing_packages])
    return missing_packages

def create_access_token(subject: Union[str, Any]) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)
