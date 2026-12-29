"""GharKhoj backend: a fictional Hindi rental-listings site for the multilingual VeriEnv benchmark."""
from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from .auth import current_user, hash_password, make_token, verify_password
from .db import get_db
from .labels import SLOT
from .models import Amenity, City, ContactRequest, Listing, Locality, Shortlist, User, Visit
from .serialize import city_ref, listing_detail, listing_summary, locality_ref
from .text import norm

app = FastAPI(title="GharKhoj API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

SORTS = {
    "newest": (Listing.posted_on.desc(), Listing.id.desc()),
    "rent_asc": (Listing.rent.asc(), Listing.id.asc()),
    "rent_desc": (Listing.rent.desc(), Listing.id.asc()),
    "area_desc": (Listing.area_sqft.desc(), Listing.id.asc()),
}


def _load(db: Session):
    return select(Listing).options(
        selectinload(Listing.locality).selectinload(Locality.city), selectinload(Listing.amenities)
    )


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/cities")
def cities(db: Session = Depends(get_db)):
    counts = dict(db.execute(select(Listing.locality_id, func.count()).group_by(Listing.locality_id)).all())
    out = []
    for c in db.scalars(select(City).order_by(City.id).options(selectinload(City.localities))):
        d = city_ref(c)
        d["localities"] = [dict(locality_ref(l), listing_count=counts.get(l.id, 0)) for l in c.localities]
        d["listing_count"] = sum(x["listing_count"] for x in d["localities"])
        out.append(d)
    return out


@app.get("/api/listings")
def search(
    q: str = Query(default="", max_length=100),
    city: str | None = None,
    locality: str | None = None,
    property_type: str | None = None,
    bhk: int | None = Query(default=None, ge=1, le=4),
    min_rent: int | None = Query(default=None, ge=0),
    max_rent: int | None = Query(default=None, ge=0),
    furnishing: str | None = None,
    tenant: str | None = None,
    pg_for: str | None = None,
    pets: bool | None = None,
    parking: str | None = None,
    amenity: str | None = None,
    available_by: date | None = None,
    sort: str = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    if sort not in SORTS:
        raise HTTPException(422, f"unknown sort: {sort}")
    rows = db.scalars(_load(db).order_by(*SORTS[sort])).all()
    nq = norm(q)

    def keep(x: Listing) -> bool:
        loc, c = x.locality, x.locality.city
        if nq and not any(nq in norm(s) for s in (loc.name_hi, loc.name_en, c.name_hi, c.name_en, x.title_hi)):
            return False
        if city and c.slug != city:
            return False
        if locality and loc.slug != locality:
            return False
        if property_type and x.property_type != property_type:
            return False
        if bhk is not None and x.bhk != bhk:
            return False
        if min_rent is not None and x.rent < min_rent:
            return False
        if max_rent is not None and x.rent > max_rent:
            return False
        if furnishing and x.furnishing != furnishing:
            return False
        if tenant and x.tenant_preference not in (tenant, "any"):
            return False
        if pg_for and x.pg_for != pg_for:
            return False
        if pets is not None and x.pets_allowed != pets:
            return False
        if parking and x.parking != parking:
            return False
        if amenity and amenity not in {a.code for a in x.amenities}:
            return False
        if available_by and x.available_from > available_by:
            return False
        return True

    hits = [x for x in rows if keep(x)]
    start = (page - 1) * page_size
    return {
        "total": len(hits),
        "page": page,
        "page_size": page_size,
        "items": [listing_summary(x) for x in hits[start : start + page_size]],
    }


@app.get("/api/listings/{listing_id}")
def detail(listing_id: int, db: Session = Depends(get_db)):
    x = db.scalars(_load(db).where(Listing.id == listing_id)).first()
    if not x:
        raise HTTPException(404, "लिस्टिंग नहीं मिली")
    return listing_detail(x)


@app.get("/api/amenities")
def amenities(db: Session = Depends(get_db)):
    return [{"code": a.code, "name_hi": a.name_hi} for a in db.scalars(select(Amenity).order_by(Amenity.id))]


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=120)
    phone: str = Field(min_length=10, max_length=15)
    password: str = Field(min_length=8, max_length=100)


class LoginIn(BaseModel):
    email: str
    password: str


def _user_out(u: User) -> dict:
    return {"id": u.id, "name": u.name, "email": u.email, "phone": u.phone}


@app.post("/api/auth/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "यह ईमेल पहले से पंजीकृत है")
    u = User(email=email, name=body.name.strip(), phone=body.phone.strip(), password_hash=hash_password(body.password))
    db.add(u)
    db.commit()
    return {"access_token": make_token(u.id), "user": _user_out(u)}


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "ईमेल या पासवर्ड गलत है")
    return {"access_token": make_token(u.id), "user": _user_out(u)}


@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return _user_out(user)


def _get_listing(db: Session, listing_id: int) -> Listing:
    x = db.scalars(_load(db).where(Listing.id == listing_id)).first()
    if not x:
        raise HTTPException(404, "लिस्टिंग नहीं मिली")
    return x


@app.get("/api/shortlist")
def shortlist(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ids = db.scalars(select(Shortlist.listing_id).where(Shortlist.user_id == user.id).order_by(Shortlist.id)).all()
    return {"total": len(ids), "items": [listing_summary(_get_listing(db, i)) for i in ids]}


@app.post("/api/shortlist/{listing_id}", status_code=201)
def add_shortlist(listing_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _get_listing(db, listing_id)
    if not db.scalar(select(Shortlist).where(Shortlist.user_id == user.id, Shortlist.listing_id == listing_id)):
        db.add(Shortlist(user_id=user.id, listing_id=listing_id))
        db.commit()
    return {"listing_id": listing_id, "shortlisted": True}


@app.delete("/api/shortlist/{listing_id}")
def remove_shortlist(listing_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(Shortlist).where(Shortlist.user_id == user.id, Shortlist.listing_id == listing_id))
    if row:
        db.delete(row)
        db.commit()
    return {"listing_id": listing_id, "shortlisted": False}


class ContactIn(BaseModel):
    message: str = Field(min_length=1, max_length=600)


@app.post("/api/listings/{listing_id}/contact", status_code=201)
def contact(listing_id: int, body: ContactIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _get_listing(db, listing_id)
    r = ContactRequest(user_id=user.id, listing_id=listing_id, message=body.message.strip())
    db.add(r)
    db.commit()
    return {"id": r.id, "listing_id": listing_id, "message": r.message}


@app.get("/api/contact-requests")
def my_contacts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ContactRequest).where(ContactRequest.user_id == user.id).order_by(ContactRequest.id)).all()
    return {"total": len(rows), "items": [{"id": r.id, "listing_id": r.listing_id, "message": r.message} for r in rows]}


class VisitIn(BaseModel):
    visit_date: date
    slot: Literal["morning", "afternoon", "evening"]


def _visit_out(v: Visit) -> dict:
    return {"id": v.id, "listing_id": v.listing_id, "visit_date": v.visit_date.isoformat(), "slot": v.slot, "slot_hi": SLOT[v.slot]}


@app.post("/api/listings/{listing_id}/visits", status_code=201)
def book_visit(listing_id: int, body: VisitIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _get_listing(db, listing_id)
    v = db.scalar(select(Visit).where(Visit.user_id == user.id, Visit.listing_id == listing_id))
    if v:
        v.visit_date, v.slot = body.visit_date, body.slot
    else:
        v = Visit(user_id=user.id, listing_id=listing_id, visit_date=body.visit_date, slot=body.slot)
        db.add(v)
    db.commit()
    return _visit_out(v)


@app.get("/api/visits")
def my_visits(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Visit).where(Visit.user_id == user.id).order_by(Visit.id)).all()
    return {"total": len(rows), "items": [_visit_out(v) for v in rows]}
