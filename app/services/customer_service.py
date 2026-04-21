from uuid import UUID

from sqlalchemy.orm import Session

from app.exceptions import DuplicateEmailException, NotFoundException
from app.models.customer import Customer
from app.repositories import customer_repository as repo
from app.schemas.customer import CustomerCreate, CustomerUpdate


def list_customers(db: Session) -> list[Customer]:
    return repo.get_all(db)


def get_customer(db: Session, id: UUID) -> Customer:
    customer = repo.get_by_id(db, id)
    if customer is None:
        raise NotFoundException(f"Customer {id} not found")
    return customer


def get_customer_by_email(db: Session, email: str) -> Customer | None:  # pragma: no cover
    return repo.get_by_email(db, email)


def create_customer(db: Session, data: CustomerCreate) -> Customer:
    if repo.get_by_email(db, data.email):
        raise DuplicateEmailException(f"Email '{data.email}' is already in use")
    customer = repo.create(db, data)
    db.commit()
    db.refresh(customer)
    return customer


def update_customer(db: Session, id: UUID, data: CustomerUpdate) -> Customer:
    customer = get_customer(db, id)
    if data.email is not None:
        if data.email != customer.email:
            if repo.get_by_email(db, data.email) is not None:
                raise DuplicateEmailException(f"Email '{data.email}' is already in use")
    customer = repo.update(db, customer, data)
    db.commit()
    db.refresh(customer)
    return customer


def delete_customer(db: Session, id: UUID) -> None:
    customer = get_customer(db, id)
    repo.delete(db, customer)
    db.commit()
