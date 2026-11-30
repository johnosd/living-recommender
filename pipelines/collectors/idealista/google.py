"""Google Geocoding para o piloto; respostas mínimas e erros sem chave ou URL."""

import logging

import httpx

from pipelines.collectors.idealista.opencage import GeocodingError


class GoogleGeocodingProvider:
    def __init__(self, api_key, *, client=None):
        if not isinstance(api_key, str) or not api_key.strip():
            raise GeocodingError("credential_missing")
        self.api_key = api_key
        self.client = client

    def __call__(self, query):
        parameters = {"key": self.api_key, "address": query["text"], "components": "country:PT", "language": "pt"}

        class SecretFilter(logging.Filter):
            def filter(self, record):
                return False

        logger = logging.getLogger("httpx")
        guard = SecretFilter()
        logger.addFilter(guard)
        owned = self.client is None
        client = self.client or httpx.Client(timeout=15, follow_redirects=False)
        try:
            response = client.get("https://maps.googleapis.com/maps/api/geocode/json", params=parameters, timeout=15,
                                  headers={"User-Agent": "living-recommender/0.1 (territorial evaluation)"})
            if response.status_code != 200:
                raise GeocodingError(f"provider_http_{response.status_code}",
                                     retryable=response.status_code == 429 or response.status_code >= 500,
                                     retry_after=1)
            data = response.json()
            if not isinstance(data, dict):
                raise GeocodingError("provider_invalid_response")
            status = data.get("status")
            if status == "ZERO_RESULTS":
                return {"results": [], "provider_status": status}
            if status != "OK":
                raise GeocodingError("provider_api_error", retryable=status in {"UNKNOWN_ERROR", "OVER_QUERY_LIMIT"},
                                     retry_after=1)
            rows = data.get("results")
            if not isinstance(rows, list) or not rows:
                raise GeocodingError("provider_invalid_response")
            results = []
            for row in rows:
                components = {}
                for part in row.get("address_components", []):
                    for kind in part.get("types", []):
                        if kind == "country":
                            components["country_code"] = str(part.get("short_name", "")).lower()
                        elif kind in {"administrative_area_level_1", "administrative_area_level_2",
                                      "administrative_area_level_3", "locality", "sublocality"}:
                            components[kind] = part.get("long_name")
                geometry = row.get("geometry", {})
                # viewport orienta a exibição do mapa; não comprova extensão/precisão territorial.
                bounds = geometry.get("bounds") if not row.get("partial_match", False) else None
                results.append({"components": components, "bounds": bounds, "geometry": geometry.get("location"),
                                "location_type": geometry.get("location_type"),
                                "partial_match": bool(row.get("partial_match", False)), "place_id": row.get("place_id")})
            return {"results": results, "provider_status": status, "attribution": "Google Maps"}
        except httpx.RequestError:
            raise GeocodingError("provider_transport_error", retryable=True) from None
        except (AttributeError, UnicodeError, KeyError, TypeError, ValueError) as exc:
            if isinstance(exc, GeocodingError):
                raise
            raise GeocodingError("provider_invalid_response") from None
        finally:
            if owned:
                client.close()
            logger.removeFilter(guard)
