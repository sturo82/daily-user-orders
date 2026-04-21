from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"name": "Scarpe da running Nike Air", "price": "129.99", "stock": 45}
    })

    name: str
    price: Decimal = Field(ge=0)
    stock: int = Field(ge=0)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    price: Decimal
    stock: int


class ProductUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"price": "139.99", "stock": 30}
    })

    name: str | None = None
    price: Decimal | None = Field(default=None, ge=0)
    stock: int | None = Field(default=None, ge=0)
