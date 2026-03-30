"""
Flight Booking API System
A lightweight mock flight booking service built with FastAPI.
"""
from __future__ import annotations

import datetime
import secrets
import uuid
from typing import Any, Dict, List, Optional

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Flight Booking API System",
    description="A lightweight mock flight booking service.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Constants
# NOTE: In production these must come from environment variables / a secrets vault.
# ---------------------------------------------------------------------------

VALID_API_KEY: str = "seclore-flight-api-key-2024"
JWT_SECRET: str = "change-me-in-production-super-secret-key"
JWT_ALGORITHM: str = "HS256"
TOKEN_EXPIRY_HOURS: int = 1

# ---------------------------------------------------------------------------
# In-Memory Storage
# ---------------------------------------------------------------------------

_bookings: Dict[str, Any] = {}

# ---------------------------------------------------------------------------
# Pydantic Request / Response Models
# ---------------------------------------------------------------------------


class AuthRequest(BaseModel):
    api_key: Optional[str] = Field(
        default=None,
        description="Pre-shared API key (can also be sent via X-API-Key header).",
    )


class AuthResponse(BaseModel):
    token: str
    token_type: str = "Bearer"
    expires_in: int = Field(description="Token lifetime in seconds.")


class FlightInfo(BaseModel):
    flight_number: str
    airline: str
    departure_time: str
    arrival_time: str
    price: float


class SearchFlightsResponse(BaseModel):
    source: str
    destination: str
    date: str
    flights: List[FlightInfo]


class PassengerDetails(BaseModel):
    name: str = Field(..., min_length=1)
    mobile_number: str = Field(..., min_length=7, max_length=15)
    government_id_number: str = Field(..., min_length=1)


class BookFlightRequest(BaseModel):
    flight_number: str = Field(..., min_length=1)
    date: str = Field(..., description="Travel date in YYYY-MM-DD format.")
    passenger_details: PassengerDetails


class BookingConfirmation(BaseModel):
    booking_id: str
    flight_number: str
    date: str
    passenger_details: PassengerDetails
    status: str
    booked_at: str


# ---------------------------------------------------------------------------
# Auth Dependency
# ---------------------------------------------------------------------------

_bearer_scheme = HTTPBearer()


def _validate_token(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> Dict[str, Any]:
    """Decode and validate the Bearer JWT token."""
    try:
        payload: Dict[str, Any] = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired. Please re-authenticate.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ---------------------------------------------------------------------------
# Dummy Flight Data
# ---------------------------------------------------------------------------

_DUMMY_FLIGHTS: List[Dict[str, Any]] = [
    {
        "flight_number": "AI-101",
        "airline": "Air India",
        "departure_offset": "08:00",
        "arrival_offset": "10:30",
        "price": 4500.0,
    },
    {
        "flight_number": "6E-202",
        "airline": "IndiGo",
        "departure_offset": "12:00",
        "arrival_offset": "14:15",
        "price": 3200.0,
    },
    {
        "flight_number": "SG-303",
        "airline": "SpiceJet",
        "departure_offset": "16:30",
        "arrival_offset": "19:00",
        "price": 2800.0,
    },
    {
        "flight_number": "UK-404",
        "airline": "Vistara",
        "departure_offset": "20:00",
        "arrival_offset": "22:45",
        "price": 5100.0,
    },
]


def _build_flight_list(date: str) -> List[FlightInfo]:
    return [
        FlightInfo(
            flight_number=f["flight_number"],
            airline=f["airline"],
            departure_time=f"{date}T{f['departure_offset']}:00",
            arrival_time=f"{date}T{f['arrival_offset']}:00",
            price=f["price"],
        )
        for f in _DUMMY_FLIGHTS
    ]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.post(
    "/authenticate",
    response_model=AuthResponse,
    tags=["Authentication"],
    summary="Obtain a JWT token using the pre-shared API key.",
)
def authenticate(
    request: AuthRequest,
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> AuthResponse:
    """
    Supply the pre-shared API key either in the **X-API-Key** header or in
    the request body as `api_key`. Returns a JWT Bearer token on success.
    """
    provided_key: Optional[str] = x_api_key or request.api_key
    if not provided_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="API key is required (header X-API-Key or body field api_key).",
        )

    # Constant-time comparison prevents timing-based side-channel attacks.
    if not secrets.compare_digest(provided_key, VALID_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )

    now = datetime.datetime.now(datetime.timezone.utc)
    payload: Dict[str, Any] = {
        "sub": "api_user",
        "iat": now,
        "exp": now + datetime.timedelta(hours=TOKEN_EXPIRY_HOURS),
        "jti": str(uuid.uuid4()),
    }
    token: str = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

    return AuthResponse(token=token, expires_in=TOKEN_EXPIRY_HOURS * 3600)


@app.get(
    "/search-flights",
    response_model=SearchFlightsResponse,
    tags=["Flights"],
    summary="Search available flights.",
)
def search_flights(
    source: str,
    destination: str,
    date: str,
    _token_payload: Dict[str, Any] = Depends(_validate_token),
) -> SearchFlightsResponse:
    """
    Returns a list of dummy flights for the requested route and date.
    Requires a valid Bearer token in the **Authorization** header.
    """
    if not source.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'source' must not be empty.",
        )
    if not destination.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="'destination' must not be empty.",
        )
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD (e.g. 2025-06-15).",
        )

    return SearchFlightsResponse(
        source=source,
        destination=destination,
        date=date,
        flights=_build_flight_list(date),
    )


@app.post(
    "/book-flight",
    response_model=BookingConfirmation,
    status_code=status.HTTP_201_CREATED,
    tags=["Flights"],
    summary="Book a flight.",
)
def book_flight(
    request: BookFlightRequest,
    _token_payload: Dict[str, Any] = Depends(_validate_token),
) -> BookingConfirmation:
    """
    Books a flight (in-memory). Returns a booking confirmation.
    Requires a valid Bearer token in the **Authorization** header.
    """
    try:
        datetime.date.fromisoformat(request.date)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD (e.g. 2025-06-15).",
        )

    booking_id = f"BK-{uuid.uuid4().hex[:8].upper()}"
    confirmation = BookingConfirmation(
        booking_id=booking_id,
        flight_number=request.flight_number,
        date=request.date,
        passenger_details=request.passenger_details,
        status="confirmed",
        booked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    )

    _bookings[booking_id] = confirmation.model_dump()
    return confirmation


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["System"], include_in_schema=False)
def health_check() -> Dict[str, str]:
    return {"status": "ok"}
