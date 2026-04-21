from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr


class CustomerCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "first_name": "Mario",
            "last_name": "Rossi",
            "email": "mario.rossi@example.com",
            "phone": "+39 02 1234567",
        }
    })

    first_name: str
    last_name: str
    email: EmailStr
    phone: str | None = None


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None


class CustomerUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"first_name": "Giuseppe", "email": "giuseppe.rossi@example.com"}
    })

    first_name: str | None = None
    last_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
