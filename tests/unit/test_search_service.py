import uuid
from unittest.mock import MagicMock, patch

import pytest

from app.services.search_service import SearchService


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture
def service_unavailable():
    svc = SearchService.__new__(SearchService)
    svc._index = "orders"
    svc._client = MagicMock()
    svc._client.ping.return_value = False
    return svc


@pytest.fixture
def service_available():
    svc = SearchService.__new__(SearchService)
    svc._index = "orders"
    svc._client = MagicMock()
    svc._client.ping.return_value = True
    return svc


class TestIsAvailable:
    def test_returns_false_when_ping_fails(self, service_unavailable):
        assert service_unavailable.is_available() is False

    def test_returns_true_when_ping_succeeds(self, service_available):
        assert service_available.is_available() is True

    def test_returns_false_when_client_is_none(self):
        svc = SearchService.__new__(SearchService)
        svc._index = "orders"
        svc._client = None
        assert svc.is_available() is False

    def test_returns_false_on_exception(self):
        svc = SearchService.__new__(SearchService)
        svc._index = "orders"
        svc._client = MagicMock()
        svc._client.ping.side_effect = Exception("connection refused")
        assert svc.is_available() is False


class TestSearchOrdersFallback:
    def test_uses_ilike_when_unavailable(self, service_unavailable, db):
        fake_orders = [MagicMock(), MagicMock()]
        with patch("app.repositories.order_repository.get_all", return_value=fake_orders) as mock_get_all:
            result = service_unavailable.search_orders(db, "test query")

        mock_get_all.assert_called_once_with(db, None, None, None, search="test query")
        assert result == fake_orders

    def test_ilike_passes_filters(self, service_unavailable, db):
        import uuid as _uuid
        from datetime import date
        from app.models.enums import OrderStatus

        cid = _uuid.uuid4()
        d = date.today()
        with patch("app.repositories.order_repository.get_all", return_value=[]) as mock_get_all:
            service_unavailable.search_orders(db, "ref", filter_date=d, customer_id=cid, status=OrderStatus.PENDING)

        mock_get_all.assert_called_once_with(db, d, cid, OrderStatus.PENDING, search="ref")


class TestSearchOrdersElasticsearch:
    def test_uses_es_when_available(self, service_available, db):
        order_id = str(uuid.uuid4())
        service_available._client.search.return_value = {
            "hits": {"hits": [{"_id": order_id}]}
        }
        fake_order = MagicMock()
        fake_order.id = uuid.UUID(order_id)

        with patch("app.repositories.order_repository.get_all", return_value=[fake_order]):
            result = service_available.search_orders(db, "shoes")

        service_available._client.search.assert_called_once()
        assert fake_order in result

    def test_es_empty_hits_returns_empty(self, service_available, db):
        service_available._client.search.return_value = {"hits": {"hits": []}}

        with patch("app.repositories.order_repository.get_all", return_value=[]):
            result = service_available.search_orders(db, "nothing")

        assert result == []

    def test_falls_back_to_ilike_on_es_exception(self, service_available, db):
        service_available._client.search.side_effect = Exception("ES down")
        fake_orders = [MagicMock()]

        with patch("app.repositories.order_repository.get_all", return_value=fake_orders) as mock_get_all:
            result = service_available.search_orders(db, "query")

        mock_get_all.assert_called_once_with(db, None, None, None, search="query")
        assert result == fake_orders

    def test_es_filters_by_returned_ids(self, service_available, db):
        id_a = str(uuid.uuid4())
        id_b = str(uuid.uuid4())
        service_available._client.search.return_value = {
            "hits": {"hits": [{"_id": id_a}]}
        }
        order_a = MagicMock()
        order_a.id = uuid.UUID(id_a)
        order_b = MagicMock()
        order_b.id = uuid.UUID(id_b)

        with patch("app.repositories.order_repository.get_all", return_value=[order_a, order_b]):
            result = service_available.search_orders(db, "test")

        assert order_a in result
        assert order_b not in result
