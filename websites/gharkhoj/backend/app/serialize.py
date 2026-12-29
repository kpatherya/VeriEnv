from __future__ import annotations

from . import labels as L
from .models import City, Listing, Locality


def city_ref(c: City) -> dict:
    return {"slug": c.slug, "name_hi": c.name_hi, "name_en": c.name_en, "state_hi": c.state_hi}


def locality_ref(l: Locality) -> dict:
    return {"slug": l.slug, "name_hi": l.name_hi, "name_en": l.name_en}


def listing_summary(x: Listing) -> dict:
    return {
        "id": x.id,
        "title_hi": x.title_hi,
        "city": city_ref(x.locality.city),
        "locality": locality_ref(x.locality),
        "property_type": x.property_type,
        "property_type_hi": L.PROPERTY_TYPE[x.property_type],
        "bhk": x.bhk,
        "rent": x.rent,
        "rent_display": L.inr(x.rent),
        "area_sqft": x.area_sqft,
        "furnishing": x.furnishing,
        "furnishing_hi": L.FURNISHING[x.furnishing],
        "available_from": x.available_from.isoformat(),
        "posted_on": x.posted_on.isoformat(),
        "image_url": x.image_url,
    }


def listing_detail(x: Listing) -> dict:
    d = listing_summary(x)
    d.update(
        {
            "pg_for": x.pg_for,
            "pg_for_hi": L.PG_FOR[x.pg_for] if x.pg_for else None,
            "deposit": x.deposit,
            "deposit_display": L.inr(x.deposit),
            "maintenance": x.maintenance,
            "maintenance_display": L.inr(x.maintenance) if x.maintenance else "शामिल",
            "floor": x.floor,
            "total_floors": x.total_floors,
            "floor_hi": L.floor_hi(x.floor, x.total_floors),
            "facing": x.facing,
            "facing_hi": L.FACING[x.facing],
            "tenant_preference": x.tenant_preference,
            "tenant_preference_hi": L.TENANT[x.tenant_preference],
            "pets_allowed": x.pets_allowed,
            "parking": x.parking,
            "parking_hi": L.PARKING[x.parking],
            "metro_km": x.metro_km,
            "posted_by": x.posted_by,
            "posted_by_hi": L.POSTED_BY[x.posted_by],
            "owner_name_hi": x.owner_name_hi,
            "description_hi": x.description_hi,
            "amenities": [{"code": a.code, "name_hi": a.name_hi} for a in x.amenities],
        }
    )
    return d
