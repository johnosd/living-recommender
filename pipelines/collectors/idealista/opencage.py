"""Adaptador de geocodificação mínimo; nunca expõe URL autenticada nas exceções."""

import logging

import httpx


class GeocodingError(ValueError):
    def __init__(self, code, *, retryable=False, retry_after=0):
        super().__init__(code)
        self.code = code
        self.retryable = retryable
        self.retry_after = retry_after


class OpenCageProvider:
    def __init__(self, api_key, *, client=None):
        if not isinstance(api_key, str) or not api_key.strip():
            raise GeocodingError("credential_missing")
        self.api_key = api_key
        self.client = client

    def __call__(self, query):
        parameters = {"key": self.api_key, "q": query["text"], "countrycode": "pt", "language": "pt", "limit": 5,
                      "no_annotations": 1, "no_record": 1}
        # httpx informa URL completa em INFO. Filtrar antes do transporte inclusive em hosts com logging ativo.
        class SecretFilter(logging.Filter):
            def filter(self, record):
                return False

        logger = logging.getLogger("httpx")
        guard = SecretFilter()
        logger.addFilter(guard)
        owned = self.client is None
        client = self.client or httpx.Client(timeout=15, follow_redirects=False,
                                            headers={"User-Agent": "living-recommender/0.1 (territorial evaluation)"})
        try:
            response = client.get("https://api.opencagedata.com/geocode/v1/json", params=parameters, timeout=15)
            if response.status_code != 200:
                code = f"provider_http_{response.status_code}"
                try:
                    retry_after = min(60, max(0, float(response.headers.get("Retry-After", "1"))))
                except ValueError:
                    retry_after = 1
                raise GeocodingError(code, retryable=response.status_code == 429 or response.status_code >= 500,
                                     retry_after=retry_after)
            data = response.json()
            if not isinstance(data, dict) or not isinstance(data.get("results"), list):
                raise GeocodingError("provider_invalid_response")
            if data.get("status", {}).get("code", 200) != 200:
                raise GeocodingError("provider_api_error")
            return {"results": [{key: row.get(key) for key in ("bounds", "geometry", "components", "confidence")}
                                for row in data["results"]], "licenses": data.get("licenses", []),
                    "timestamp": data.get("timestamp"), "status": "ok"}
        except httpx.RequestError:
            raise GeocodingError("provider_transport_error", retryable=True) from None
        except (UnicodeError, KeyError, TypeError, ValueError) as exc:
            if isinstance(exc, GeocodingError):
                raise
            raise GeocodingError("provider_invalid_response") from None
        finally:
            if owned:
                client.close()
            logger.removeFilter(guard)
