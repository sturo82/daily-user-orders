from datetime import date as Date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import DeliveryType, OrderStatus
from app.schemas.customer import CustomerRead
from app.schemas.order_item import OrderItemRead


class OrderCreate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "customer_id": "00000000-0000-0000-0000-000000000001",
            "date": "2026-04-21",
            "delivery_type": "SHIPPING",
            "shipping_address": "Via Roma 12, Milano",
            "shipping_cost": "5.90",
            "notes": "Fragile",
        }
    })

    customer_id: UUID
    date: Date
    delivery_type: DeliveryType
    shipping_address: str | None = None
    shipping_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes: str | None = None

    @model_validator(mode="after")
    def require_shipping_address(self) -> "OrderCreate":
        if self.delivery_type == DeliveryType.SHIPPING and not self.shipping_address:
            raise ValueError("shipping_address is required when delivery_type is SHIPPING")
        return self


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer_id: UUID
    customer: CustomerRead
    reference: str
    date: Date
    created_at: datetime
    status: OrderStatus
    delivery_type: DeliveryType
    shipping_address: str | None
    shipping_cost: Decimal
    notes: str | None
    items: list[OrderItemRead] = []


class OrderUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"notes": "Consegna urgente", "shipping_cost": "7.50"}
    })

    customer_id: UUID | None = None
    date: Date | None = None
    delivery_type: DeliveryType | None = None
    shipping_address: str | None = None
    shipping_cost: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


class OrderStatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"status": "CONFIRMED"}
    })

    status: OrderStatus
