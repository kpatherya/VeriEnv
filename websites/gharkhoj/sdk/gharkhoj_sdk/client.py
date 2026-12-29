"""Python SDK for the GharKhoj backend.

Used to write and verify tasks: every task's gold answer is produced by a call here.

    from gharkhoj_sdk import GharKhojClient
    c = GharKhojClient("http://127.0.0.1:12601")
    c.search_listings(city="bengaluru", bhk=2, sort="rent_asc")["items"][0]["title_hi"]
"""
from __future__ import annotations

from typing import Any

import httpx


class GharKhojError(RuntimeError):
    def __init__(self, status: int, detail: Any):
        super().__init__(f"HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


class GharKhojClient:
    def __init__(self, base_url: str = "http://127.0.0.1:12601", token: str | None = None, timeout: float = 20.0):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._http = httpx.Client(base_url=self.base_url, timeout=timeout)

    # -- plumbing -------------------------------------------------------------
    def _req(self, method: str, path: str, **kw) -> Any:
        headers = kw.pop("headers", {})
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        r = self._http.request(method, path, headers=headers, **kw)
        if r.status_code >= 400:
            try:
                detail = r.json().get("detail")
            except Exception:
                detail = r.text
            raise GharKhojError(r.status_code, detail)
        return r.json()

    # -- public browsing ------------------------------------------------------
    def health(self) -> dict:
        return self._req("GET", "/api/health")

    def cities(self) -> list[dict]:
        """Cities with their localities and listing counts."""
        return self._req("GET", "/api/cities")

    def amenities(self) -> list[dict]:
        return self._req("GET", "/api/amenities")

    def search_listings(self, **filters) -> dict:
        """Filters: q, city, locality, property_type, bhk, min_rent, max_rent, furnishing,
        tenant, pg_for, pets, parking, amenity, available_by (YYYY-MM-DD),
        sort (newest|rent_asc|rent_desc|area_desc), page, page_size.
        Returns {"total", "page", "page_size", "items"}."""
        params = {k: v for k, v in filters.items() if v is not None}
        for k, v in list(params.items()):
            if isinstance(v, bool):
                params[k] = "true" if v else "false"
        return self._req("GET", "/api/listings", params=params)

    def get_listing(self, listing_id: int) -> dict:
        return self._req("GET", f"/api/listings/{int(listing_id)}")

    # -- account --------------------------------------------------------------
    def register(self, name: str, email: str, phone: str, password: str) -> dict:
        out = self._req("POST", "/api/auth/register", json={"name": name, "email": email, "phone": phone, "password": password})
        self.token = out["access_token"]
        return out

    def login(self, email: str, password: str) -> dict:
        out = self._req("POST", "/api/auth/login", json={"email": email, "password": password})
        self.token = out["access_token"]
        return out

    def me(self) -> dict:
        return self._req("GET", "/api/me")

    def shortlist(self) -> dict:
        return self._req("GET", "/api/shortlist")

    def add_to_shortlist(self, listing_id: int) -> dict:
        return self._req("POST", f"/api/shortlist/{int(listing_id)}")

    def remove_from_shortlist(self, listing_id: int) -> dict:
        return self._req("DELETE", f"/api/shortlist/{int(listing_id)}")

    def contact_owner(self, listing_id: int, message: str) -> dict:
        return self._req("POST", f"/api/listings/{int(listing_id)}/contact", json={"message": message})

    def contact_requests(self) -> dict:
        return self._req("GET", "/api/contact-requests")

    def book_visit(self, listing_id: int, visit_date: str, slot: str) -> dict:
        """slot: morning | afternoon | evening"""
        return self._req("POST", f"/api/listings/{int(listing_id)}/visits", json={"visit_date": visit_date, "slot": slot})

    def visits(self) -> dict:
        return self._req("GET", "/api/visits")
