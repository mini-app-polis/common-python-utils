"""Where a named place is: its city and country, from Google's Places API.

A calendar event's location is often only a place's name ("Hyatt Regency
Dulles"): Google Calendar keeps the name of a place picked from Maps, and its
address is not part of the event. :class:`PlacesFacade` looks the name up
with the Places API (New) text search and returns the city and country of
the best match, and its time zone, as the service account (the API must be enabled, with
billing, in the service account's project).

    from mini_app_polis.google import PlacesFacade

    place = PlacesFacade.from_env().address("Hyatt Regency Dulles")
    # PlaceAddress(city="Herndon", region="VA", country="US",
    #              time_zone="America/New_York")

Only the address components and the time zone are asked for: both are in the
same billing tier (Text Search Pro), so the time zone costs nothing extra.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from ._auth import AuthConfig, load_credentials

#: The text search endpoint of the Places API (New).
PLACES_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
#: The scope the Places API takes from a service account.
CLOUD_PLATFORM_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
#: The fields asked for: a place's address, by component, and its time zone.
FIELD_MASK = "places.addressComponents,places.timeZone"
#: Seconds a lookup may take.
TIMEOUT_SECONDS = 15.0

# The component types that name a place's city, most specific first.
_CITY_TYPES = ("locality", "postal_town", "administrative_area_level_3")


@dataclass(frozen=True)
class PlaceAddress:
    """A place's city, its state or region when it has one, its country
    (ISO 3166-1 alpha-2), and its IANA time zone when Places gives one."""

    city: str
    region: str | None
    country: str
    time_zone: str | None = None


def _component(components: list[dict[str, Any]], kind: str) -> dict[str, Any] | None:
    for component in components:
        if kind in (component.get("types") or []):
            return component
    return None


def address_from_components(components: Any) -> PlaceAddress | None:
    """The city, region and country in a place's address components, or
    None when it names no city or no country."""
    if not isinstance(components, list):
        return None
    city = next(
        (
            c.get("longText")
            for kind in _CITY_TYPES
            if (c := _component(components, kind)) and c.get("longText")
        ),
        None,
    )
    country = _component(components, "country")
    if not city or not country or not country.get("shortText"):
        return None
    region = _component(components, "administrative_area_level_1")
    return PlaceAddress(
        city=str(city),
        region=str(region.get("shortText"))
        if region and region.get("shortText")
        else None,
        country=str(country["shortText"]).upper(),
    )


class PlacesFacade:
    """Looks places up by name. Build it with :meth:`from_env`."""

    def __init__(self, session: Any) -> None:
        self._session = session

    @classmethod
    def from_env(cls, *, auth: AuthConfig | None = None) -> PlacesFacade:
        """As the service account, with the cloud-platform scope only.

        ``auth`` says where the credentials come from; its scopes are
        replaced whatever they were.
        """
        from google.auth.transport.requests import AuthorizedSession

        base = auth or AuthConfig()
        creds = load_credentials(
            AuthConfig(
                scopes=(CLOUD_PLATFORM_SCOPE,),
                credentials_json_env=base.credentials_json_env,
                credentials_file=base.credentials_file,
            )
        )
        return cls(AuthorizedSession(creds))

    def address(self, query: str) -> PlaceAddress | None:
        """The address and time zone of the place that best matches
        ``query``, or None when there is no match or it names no city.
        Raises on a failed request."""
        if not query or not query.strip():
            return None
        response = self._session.post(
            PLACES_SEARCH_URL,
            json={"textQuery": query.strip(), "pageSize": 1},
            headers={"X-Goog-FieldMask": FIELD_MASK},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        places = (response.json() or {}).get("places") or []
        if not places:
            return None
        found = address_from_components(places[0].get("addressComponents"))
        if found is None:
            return None
        zone = (places[0].get("timeZone") or {}).get("id")
        return replace(found, time_zone=str(zone)) if zone else found
