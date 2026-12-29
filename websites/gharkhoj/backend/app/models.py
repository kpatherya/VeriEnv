"""Data model for GharKhoj, a fictional Hindi-language rental-listings site.

Every value an agent can be asked about is stored, never computed from today's date,
so task answers stay valid on any day the benchmark is run.
"""
from __future__ import annotations

from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Table, Column, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

listing_amenities = Table(
    "listing_amenities",
    Base.metadata,
    Column("listing_id", ForeignKey("listings.id"), primary_key=True),
    Column("amenity_id", ForeignKey("amenities.id"), primary_key=True),
)


class City(Base):
    __tablename__ = "cities"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name_hi: Mapped[str] = mapped_column(String(60))
    name_en: Mapped[str] = mapped_column(String(60))
    state_hi: Mapped[str] = mapped_column(String(60))
    localities: Mapped[list["Locality"]] = relationship(back_populates="city", order_by="Locality.id")


class Locality(Base):
    __tablename__ = "localities"
    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"))
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    name_hi: Mapped[str] = mapped_column(String(80))
    name_en: Mapped[str] = mapped_column(String(80))
    city: Mapped[City] = relationship(back_populates="localities")


class Amenity(Base):
    __tablename__ = "amenities"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name_hi: Mapped[str] = mapped_column(String(60))


class Listing(Base):
    __tablename__ = "listings"
    id: Mapped[int] = mapped_column(primary_key=True)
    title_hi: Mapped[str] = mapped_column(String(160))
    locality_id: Mapped[int] = mapped_column(ForeignKey("localities.id"))
    property_type: Mapped[str] = mapped_column(String(30))  # flat, builder_floor, independent_house, villa, pg
    bhk: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None for PG rooms
    pg_for: Mapped[str | None] = mapped_column(String(10), nullable=True)  # women, men, any (PG only)
    rent: Mapped[int] = mapped_column(Integer)  # INR per month
    deposit: Mapped[int] = mapped_column(Integer)  # INR, one-time
    maintenance: Mapped[int] = mapped_column(Integer)  # INR per month, 0 if included
    area_sqft: Mapped[int] = mapped_column(Integer)
    furnishing: Mapped[str] = mapped_column(String(20))  # furnished, semi, unfurnished
    floor: Mapped[int] = mapped_column(Integer)  # 0 = ground floor
    total_floors: Mapped[int] = mapped_column(Integer)
    facing: Mapped[str] = mapped_column(String(20))  # east, west, north, south, north_east, ...
    tenant_preference: Mapped[str] = mapped_column(String(20))  # family, bachelors, any
    pets_allowed: Mapped[bool] = mapped_column(Boolean)
    parking: Mapped[str] = mapped_column(String(10))  # car, bike, none
    metro_km: Mapped[float | None] = mapped_column(nullable=True)
    available_from: Mapped[date] = mapped_column(Date)
    posted_on: Mapped[date] = mapped_column(Date)
    posted_by: Mapped[str] = mapped_column(String(20))  # owner, agent, builder
    owner_name_hi: Mapped[str] = mapped_column(String(80))
    description_hi: Mapped[str] = mapped_column(String(600))
    image_url: Mapped[str] = mapped_column(String(300))
    locality: Mapped[Locality] = relationship()
    amenities: Mapped[list[Amenity]] = relationship(secondary=listing_amenities, order_by="Amenity.id")


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(20))
    password_hash: Mapped[str] = mapped_column(String(200))


class Shortlist(Base):
    __tablename__ = "shortlist"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))


class ContactRequest(Base):
    __tablename__ = "contact_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))
    message: Mapped[str] = mapped_column(String(600))


class Visit(Base):
    __tablename__ = "visits"
    __table_args__ = (UniqueConstraint("user_id", "listing_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id"))
    visit_date: Mapped[date] = mapped_column(Date)
    slot: Mapped[str] = mapped_column(String(20))  # morning, afternoon, evening
