from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.product import ProductRead


class OrderItemCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"product_id": "00000000-0000-0000-0000-000000000001", "quantity": 2}
    })

    product_id: UUID
    quantity: int = Field(gt=0)


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    quantity: int
    product: ProductRead
