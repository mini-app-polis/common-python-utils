"""The Places client: one text search, address components in, a city out."""

from __future__ import annotations

from typing import Any

import pytest

from mini_app_polis.google import places as places_mod
from mini_app_polis.google.places import (
    CLOUD_PLATFORM_SCOPE,
    FIELD_MASK,
    PLACES_SEARCH_URL,
    PlaceAddress,
    PlacesFacade,
    address_from_components,
)

DULLES = [
    {"longText": "2300", "shortText": "2300", "types": ["street_number"]},
    {"longText": "Herndon", "shortText": "Herndon", "types": ["locality", "political"]},
    {
        "longText": "Virginia",
        "shortText": "VA",
        "types": ["administrative_area_level_1", "political"],
    },
    {"longText": "United States", "shortText": "US", "types": ["country", "political"]},
]


class _Response:
    def __init__(self, body: Any, status: int = 200) -> None:
        self._body = body
        self.status = status

    def raise_for_status(self) -> None:
        if self.status >= 400:
            raise RuntimeError(f"HTTP {self.status}")

    def json(self) -> Any:
        return self._body


class _Session:
    def __init__(self, response: _Response) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def post(self, url: str, **kwargs: Any) -> _Response:
        self.calls.append({"url": url, **kwargs})
        return self.response


def test_the_best_match_gives_city_region_and_country() -> None:
    session = _Session(_Response({"places": [{"addressComponents": DULLES}]}))
    assert PlacesFacade(session).address(" Hyatt Regency Dulles ") == PlaceAddress(
        "Herndon", "VA", "US"
    )
    (call,) = session.calls
    assert call["url"] == PLACES_SEARCH_URL
    assert call["json"] == {"textQuery": "Hyatt Regency Dulles", "pageSize": 1}
    assert call["headers"] == {"X-Goog-FieldMask": FIELD_MASK}


def test_the_time_zone_comes_with_the_address() -> None:
    body = {
        "places": [
            {"addressComponents": DULLES, "timeZone": {"id": "America/New_York"}}
        ]
    }
    assert PlacesFacade(_Session(_Response(body))).address("Hyatt") == PlaceAddress(
        "Herndon", "VA", "US", "America/New_York"
    )


def test_the_field_mask_asks_for_the_time_zone() -> None:
    assert FIELD_MASK.split(",") == ["places.addressComponents", "places.timeZone"]


def test_no_match_is_none() -> None:
    assert PlacesFacade(_Session(_Response({}))).address("Nowhere") is None


def test_an_empty_query_asks_nothing() -> None:
    session = _Session(_Response({}))
    assert PlacesFacade(session).address("  ") is None
    assert session.calls == []


def test_a_failed_request_raises() -> None:
    with pytest.raises(RuntimeError):
        PlacesFacade(_Session(_Response({}, status=403))).address("x")


def test_a_place_outside_the_us_keeps_its_country() -> None:
    components = [
        {"longText": "London", "shortText": "London", "types": ["postal_town"]},
        {"longText": "United Kingdom", "shortText": "GB", "types": ["country"]},
    ]
    assert address_from_components(components) == PlaceAddress("London", None, "GB")


@pytest.mark.parametrize(
    "components",
    [
        None,
        [],
        [{"longText": "United States", "shortText": "US", "types": ["country"]}],
        [{"longText": "Herndon", "types": ["locality"]}],
    ],
)
def test_an_address_without_a_city_or_country_is_none(components) -> None:
    assert address_from_components(components) is None


def test_from_env_asks_for_the_cloud_platform_scope_only(monkeypatch) -> None:
    seen: list[tuple[str, ...]] = []
    monkeypatch.setattr(
        places_mod,
        "load_credentials",
        lambda config: seen.append(config.scopes) or object(),
    )
    sessions: list[Any] = []

    class _Authorized:
        def __init__(self, creds: Any) -> None:
            sessions.append(creds)

    import google.auth.transport.requests as transport

    monkeypatch.setattr(transport, "AuthorizedSession", _Authorized)
    facade = PlacesFacade.from_env()
    assert seen == [(CLOUD_PLATFORM_SCOPE,)]
    assert isinstance(facade._session, _Authorized)
