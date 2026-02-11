import uuid
from fastapi_users import schemas

# fastapi-users v13 expects schemas that inherit from its Base classes.
# They include required helper methods (e.g., create_update_dict) and Pydantic v2 ORM support.

class UserRead(schemas.BaseUser[uuid.UUID]):
    pass

class UserCreate(schemas.BaseUserCreate):
    pass

class UserUpdate(schemas.BaseUserUpdate):
    pass
