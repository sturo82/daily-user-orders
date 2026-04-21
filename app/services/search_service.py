import logging
from datetime import date
from uuid import UUID

from elasticsearch import Elasticsearch
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import OrderStatus
from app.models.order import Order

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self) -> None:  # pragma: no cover
        self._index = settings.ELASTICSEARCH_INDEX
        try:
            self._client = Elasticsearch(
                f"http://{settings.ELASTICSEARCH_HOST}:{settings.ELASTICSEARCH_PORT}"
            )
        except Exception as e:
            logger.warning("ES client init failed: %s", e)
            self._client = None

    def is_available(self) -> bool:
        if self._client is None:
            return False
        try:
            return self._client.ping()
        except Exception:
            return False

    def index_order(self, order: Order) -> None:  # pragma: no cover
        if not self.is_available():
            return
        try:
            self._client.index(
                index=self._index,
                id=str(order.id),
                document={
                    "id": str(order.id),
                    "reference": order.reference,
                    "notes": order.notes,
                    "date": order.date.isoformat(),
                },
            )
        except Exception as e:
            logger.warning("ES index_order failed for %s: %s", order.id, e)

    def delete_order(self, order_id: UUID) -> None:  # pragma: no cover
        if not self.is_available():
            return
        try:
            self._client.delete(index=self._index, id=str(order_id), ignore=[404])
        except Exception as e:
            logger.warning("ES delete_order failed for %s: %s", order_id, e)

    def search_orders(
        self,
        db: Session,
        query: str,
        filter_date: date | None = None,
        customer_id: UUID | None = None,
        status: OrderStatus | None = None,
    ) -> list[Order]:
        from app.repositories import order_repository as repo

        if self.is_available():
            try:
                return self._es_search(db, query, filter_date, customer_id, status)
            except Exception as e:
                logger.warning("ES search failed, falling back to ILIKE: %s", e)

        return repo.get_all(db, filter_date, customer_id, status, search=query)

    def _es_search(
        self,
        db: Session,
        query: str,
        filter_date: date | None,
        customer_id: UUID | None,
        status: OrderStatus | None,
    ) -> list[Order]:
        from app.repositories import order_repository as repo

        es_query: dict = {
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["reference", "notes"],
                }
            }
        }
        resp = self._client.search(index=self._index, body=es_query, size=1000)
        hits = resp["hits"]["hits"]
        if not hits:
            return []

        ids = [hit["_id"] for hit in hits]
        orders = repo.get_all(db, filter_date, customer_id, status)
        id_set = set(ids)
        return [o for o in orders if str(o.id) in id_set]


search_service = SearchService()
