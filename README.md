# Flight Booking API System

A lightweight mock flight booking service built with **Python FastAPI**.

---

## Prerequisites

- Python 3.10+

---

## Installation

```bash
# 1. (Recommended) Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt
```

---

## Running the Server

```bash
uvicorn main:app --reload --port 8000
```

The server starts at **http://localhost:8000**.

Interactive API docs (Swagger UI): **http://localhost:8000/docs**

---

## Pre-Shared API Key

```
seclore-flight-api-key-2024
```

---

## API Reference

---

### 1. Authenticate

**`POST /authenticate`**

Accepts the API key via the `X-API-Key` header **or** as a JSON body field.
Returns a JWT Bearer token valid for **1 hour**.

#### Via request body

```bash
curl -X POST http://localhost:8000/authenticate \
  -H "Content-Type: application/json" \
  -d '{"api_key": "seclore-flight-api-key-2024"}'
```

#### Via `X-API-Key` header

```bash
curl -X POST http://localhost:8000/authenticate \
  -H "X-API-Key: seclore-flight-api-key-2024"
```

#### Sample Response `200 OK`

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhcGlfdXNlciIsImlhdCI6...",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

#### Error Responses

| Status | Detail                      |
|--------|-----------------------------|
| 400    | API key is required         |
| 401    | Invalid API key             |

---

### 2. Search Flights

**`GET /search-flights`**

Returns dummy flight results for the requested route and date.

**Query Parameters**

| Parameter     | Type   | Required | Description              |
|---------------|--------|----------|--------------------------|
| `source`      | string | Yes      | Origin airport/city code |
| `destination` | string | Yes      | Dest. airport/city code  |
| `date`        | string | Yes      | Travel date (YYYY-MM-DD) |

**Headers**

| Header          | Value                   |
|-----------------|-------------------------|
| `Authorization` | `Bearer <token>`        |

```bash
curl -X GET "http://localhost:8000/search-flights?source=DEL&destination=BOM&date=2025-06-15" \
  -H "Authorization: Bearer <token>"
```

#### Sample Response `200 OK`

```json
{
  "source": "DEL",
  "destination": "BOM",
  "date": "2025-06-15",
  "flights": [
    {
      "flight_number": "AI-101",
      "airline": "Air India",
      "departure_time": "2025-06-15T08:00:00",
      "arrival_time": "2025-06-15T10:30:00",
      "price": 4500.0
    },
    {
      "flight_number": "6E-202",
      "airline": "IndiGo",
      "departure_time": "2025-06-15T12:00:00",
      "arrival_time": "2025-06-15T14:15:00",
      "price": 3200.0
    },
    {
      "flight_number": "SG-303",
      "airline": "SpiceJet",
      "departure_time": "2025-06-15T16:30:00",
      "arrival_time": "2025-06-15T19:00:00",
      "price": 2800.0
    },
    {
      "flight_number": "UK-404",
      "airline": "Vistara",
      "departure_time": "2025-06-15T20:00:00",
      "arrival_time": "2025-06-15T22:45:00",
      "price": 5100.0
    }
  ]
}
```

#### Error Responses

| Status | Detail                               |
|--------|--------------------------------------|
| 400    | Missing / empty source or destination |
| 400    | Invalid date format                  |
| 401    | Missing, invalid, or expired token   |

---

### 3. Book Flight

**`POST /book-flight`**

Books a flight for a passenger (in-memory; data is not persisted across restarts).

**Headers**

| Header          | Value                   |
|-----------------|-------------------------|
| `Authorization` | `Bearer <token>`        |
| `Content-Type`  | `application/json`      |

**Request Body**

```json
{
  "flight_number": "AI-101",
  "date": "2025-06-15",
  "passenger_details": {
    "name": "John Doe",
    "mobile_number": "9876543210",
    "government_id_number": "ABCDE1234F"
  }
}
```

```bash
curl -X POST http://localhost:8000/book-flight \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "flight_number": "AI-101",
    "date": "2025-06-15",
    "passenger_details": {
      "name": "John Doe",
      "mobile_number": "9876543210",
      "government_id_number": "ABCDE1234F"
    }
  }'
```

#### Sample Response `201 Created`

```json
{
  "booking_id": "BK-A1B2C3D4",
  "flight_number": "AI-101",
  "date": "2025-06-15",
  "passenger_details": {
    "name": "John Doe",
    "mobile_number": "9876543210",
    "government_id_number": "ABCDE1234F"
  },
  "status": "confirmed",
  "booked_at": "2025-06-01T10:30:00+00:00"
}
```

#### Error Responses

| Status | Detail                             |
|--------|------------------------------------|
| 400    | Invalid date format                |
| 401    | Missing, invalid, or expired token |
| 422    | Request body validation failure    |

---

## Notes

- **In-memory storage** — bookings are lost when the server restarts.
- **Token expiry** — JWT tokens expire after 1 hour; call `/authenticate` again to get a new one.
- The API key and JWT secret are hardcoded for demo purposes. In production, load them from environment variables or a secrets manager.
