import uuid
from typing import Optional
from fastapi_user import BaseUserManager , FastAPIUSers,UUIDIMixin, models
from fastapi_users.authentication import (
    AuthenticationBackend,
    BearerTransport,
    JWTStrategy

)
from fastapi_users.db import SQLAlchemyUserDatabase
from app.db import get_user_db 