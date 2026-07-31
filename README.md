# Ride Sharing & Driver Assignment Server (Django + SQLite)

A Django backend server powered by SQLite that processes incoming ride requests from riders, matches them to the nearest available driver using 2D Cartesian Euclidean distance, manages driver earnings (`total_earning`), and exposes a clean REST API.

---

## Architecture & Features

1. **2D Euclidean Distance Calculation**:
   $$\text{Distance} = \sqrt{(x_{\text{driver}} - x_{\text{pickup}})^2 + (y_{\text{driver}} - y_{\text{pickup}})^2}$$
2. **Tie-Breaker Strategy**:
   If two or more available drivers are at the exact same distance from a pickup location, the system automatically assigns the ride to the driver with the **lowest `total_earning`** for fair earnings distribution.
3. **Immediate Rejection for Unmatched Requests**:
   If no drivers are available (`is_available=True`) at the time of a ride request, the request is marked `REJECTED` immediately.
4. **Earnings & Availability Lifecycle**:
   - On **Ride Acceptance**: Assigned driver's `is_available` becomes `False`.
   - On **Ride Completion**: `ride.status` changes to `COMPLETED`, driver's `total_earning` is credited with `ride_amount`, and `is_available` resets to `True`.
5. **Atomic Transactions**:
   All assignment and state update operations are wrapped in `@transaction.atomic` with row locking (`select_for_update`) to prevent race conditions and double-booking.

---

## Database Schemas

### 1. `Driver`
| Field Name | Type | Description |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-incrementing Driver ID |
| `name` | String(100) | Full name of the driver |
| `x_coordinate` | Float | Current X coordinate |
| `y_coordinate` | Float | Current Y coordinate |
| `is_available` | Boolean | Availability status (Default: `True`) |
| `total_earning` | Decimal | Cumulative earnings (Initialized at `0.00`) |

### 2. `RideRequest`
| Field Name | Type | Description |
| :--- | :--- | :--- |
| `id` | Integer (PK) | Auto-incrementing Request ID |
| `rider_id` | String | Foreign key / ID reference for Rider |
| `x_coordinate` | Float | Pickup location X coordinate |
| `y_coordinate` | Float | Pickup location Y coordinate |
| `ride_amount` | Decimal | Fare amount for the ride |
| `assigned_driver_id` | Integer (FK) | Assigned driver ID (Null if rejected) |
| `status` | String | Enum: `PENDING` (Default), `ACCEPTED`, `REJECTED`, `COMPLETED`, `CANCELLED` |

---

## Prerequisites & Installation

### 1. Clone & Setup Project
Navigate to the root directory of the project:
```bash
cd razorpay
```

### 2. Install Dependencies
Ensure Python 3.10+ is installed, then install requirements:
```bash
pip install -r requirements.txt
```

### 3. Run Database Migrations
Create and apply database schema in SQLite (`db.sqlite3`):
```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Running the Server & Viewing in Browser

### 1. Run the Development Server
```bash
python manage.py runserver
```

### 2. View Endpoints in Browser (Django REST Framework Browsable API)
Open your browser and navigate to any of the following URLs:
- **Available Drivers**: [http://127.0.0.1:8000/api/drivers/available/](http://127.0.0.1:8000/api/drivers/available/)
- **All Drivers List & Creation**: [http://127.0.0.1:8000/api/drivers/](http://127.0.0.1:8000/api/drivers/)
- **Ride Requests List**: [http://127.0.0.1:8000/api/rides/](http://127.0.0.1:8000/api/rides/)
- **Submit Ride Request Form**: [http://127.0.0.1:8000/api/rides/request/](http://127.0.0.1:8000/api/rides/request/)

---

## Dummy Data Populator & Test Execution Script

You can populate dummy drivers, simulate ride requests, test driver assignment, ride completion, and cancellations directly using the provided `populate_dummy_data.py` script:

```bash
python populate_dummy_data.py
```

This script will populate the SQLite database with initial drivers and log step-by-step nearest driver matching, driver availability updates, total earnings calculation, and ride cancellations.

---

## How to Test via REST API

### 1. Register Drivers
Create drivers with initial positions:

**Request**: `POST /api/drivers/`
```json
{
  "name": "Driver Bob",
  "x_coordinate": 0.0,
  "y_coordinate": 0.0
}
```
*Curl Command*:
```bash
curl -X POST http://127.0.0.1:8000/api/drivers/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Driver Bob", "x_coordinate": 0.0, "y_coordinate": 0.0}'
```

---

### 2. View Available Drivers
List all drivers currently available for assignment (`is_available=True`):

**Request**: `GET /api/drivers/available/`

*Curl Command*:
```bash
curl -X GET http://127.0.0.1:8000/api/drivers/available/
```

---

### 3. Request a Ride (Nearest Driver Auto-Assignment)
Submit a ride request. The system calculates Euclidean distance across all available drivers, assigns the closest one, sets ride status to `ACCEPTED`, and marks driver `is_available = false`.

**Request**: `POST /api/rides/request/`
```json
{
  "riderID": "RIDER_101",
  "x_coordinate": 3.0,
  "y_coordinate": 4.0,
  "rideAmount": 150.00
}
```

*Curl Command*:
```bash
curl -X POST http://127.0.0.1:8000/api/rides/request/ \
  -H "Content-Type: application/json" \
  -d '{"riderID": "RIDER_101", "x_coordinate": 3.0, "y_coordinate": 4.0, "rideAmount": 150.00}'
```

**Sample Response**:
```json
{
  "id": 1,
  "rider_id": "RIDER_101",
  "x_coordinate": 3.0,
  "y_coordinate": 4.0,
  "ride_amount": "150.00",
  "assigned_driver": {
    "id": 1,
    "name": "Driver Bob",
    "x_coordinate": 0.0,
    "y_coordinate": 0.0,
    "is_available": false,
    "total_earning": "0.00"
  },
  "status": "ACCEPTED"
}
```

---

### 4. Complete a Ride Request
Complete an accepted ride request to credit `total_earning` to the assigned driver and free the driver (`is_available = true`).

**Request**: `POST /api/rides/1/complete/`

*Curl Command*:
```bash
curl -X POST http://127.0.0.1:8000/api/rides/1/complete/
```

---

### 5. Cancel a Ride Request
Cancel an active or accepted ride request. If the ride was previously `ACCEPTED` and assigned to a driver, the assigned driver is freed (`is_available = true`). No earnings are credited to the driver.

**Request**: `POST /api/rides/1/cancel/`

*Curl Command*:
```bash
curl -X POST http://127.0.0.1:8000/api/rides/1/cancel/
```

---

### 6. List All Ride Requests
View all ride requests and their current status:

**Request**: `GET /api/rides/`

*Curl Command*:
```bash
curl -X GET http://127.0.0.1:8000/api/rides/
```

---

## Running Automated Tests (PyTest)

The test suite covers unit math calculation, service layer matching, tie-breakers, atomic updates, and end-to-end REST API flows using an isolated in-memory SQLite database (`:memory:`).

To execute the test suite:
```bash
pytest -v
```

**Expected Test Output**:
```text
tests/test_api_views.py::test_create_and_list_drivers PASSED
tests/test_api_views.py::test_ride_request_api_flow PASSED
tests/test_api_views.py::test_ride_request_api_no_driver_rejection PASSED
tests/test_matching_service.py::test_find_closest_available_driver_basic PASSED
tests/test_matching_service.py::test_find_closest_available_driver_ignores_unavailable PASSED
tests/test_matching_service.py::test_tie_breaker_lower_total_earnings PASSED
tests/test_matching_service.py::test_create_and_assign_ride_request_success PASSED
tests/test_matching_service.py::test_create_and_assign_ride_request_no_drivers PASSED
tests/test_matching_service.py::test_complete_ride_request_credits_earnings PASSED
tests/test_models.py::test_create_driver PASSED
tests/test_models.py::test_create_rider_and_ride_request PASSED
tests/test_matching_service.py::test_calculate_euclidean_distance PASSED

============================= 12 passed in 0.80s ==============================
```
