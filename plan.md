# Comprehensive Implementation Plan (`plan.md`)

This document outlines the detailed architecture, data models, service layer functions, views, and testing plan for the Django Ride Request & Driver Assignment server.

---

## Confirmed Business Logic Rules (User Decisions)

1. **Tie-Breaker Strategy**: When multiple drivers are at the exact same Euclidean distance, assign the ride to the driver with the **lowest `total_earning`** to promote fair earning distribution.
2. **Unmatched Requests Handling**: If no drivers are currently available when a ride is requested, the request is **rejected immediately** with a status of `REJECTED` / "No drivers available".
3. **Earnings Timing**: `total_earning` is credited to the driver **only after the ride is marked COMPLETED** (not on initial assignment).
4. **Simple API Views**: Clean REST API / Django views in `views.py` for managing drivers and requests (no complex frontend UI needed).

---

## 1. Data Models Definition (`rides/models.py`)

```python
from django.db import models

class Driver(models.Model):
    name = models.CharField(max_length=100)
    x_coordinate = models.FloatField(help_text="Current X coordinate")
    y_coordinate = models.FloatField(help_text="Current Y coordinate")
    is_available = models.BooleanField(default=True, db_index=True)
    total_earning = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Driver #{self.id}: {self.name} at ({self.x_coordinate}, {self.y_coordinate})"

class Rider(models.Model):
    rider_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=20, blank=True, default="")

    def __str__(self):
        return f"Rider {self.rider_id} ({self.name})"

class RideRequest(models.Model):
    class Status(models.TextChoices):
        ACCEPTED = 'ACCEPTED', 'Accepted'
        REJECTED = 'REJECTED', 'Rejected'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    rider = models.ForeignKey(Rider, on_delete=models.CASCADE, related_name='ride_requests')
    x_coordinate = models.FloatField(help_text="Pickup X coordinate")
    y_coordinate = models.FloatField(help_text="Pickup Y coordinate")
    ride_amount = models.DecimalField(max_digits=10, decimal_places=2)
    assigned_driver = models.ForeignKey(
        Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_rides'
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REJECTED, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Ride #{self.id} for Rider {self.rider.rider_id} - [{self.status}]"
```

---

## 2. Service Layer Definition (`rides/services.py`)

```python
import math
from django.db import transaction
from .models import Driver, RideRequest, Rider

def calculate_euclidean_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """Calculates 2D Euclidean distance between two coordinate points."""
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def find_closest_available_driver(pickup_x: float, pickup_y: float):
    """
    Queries all available drivers (`is_available=True`) and returns the driver
    closest to (pickup_x, pickup_y). If distances are equal, breaks tie using
    lowest `total_earning`.
    Returns (closest_driver, minimum_distance) or (None, infinity).
    """
    available_drivers = Driver.objects.filter(is_available=True)
    if not available_drivers.exists():
        return None, float('inf')

    best_driver = None
    min_dist = float('inf')

    for driver in available_drivers:
        dist = calculate_euclidean_distance(pickup_x, pickup_y, driver.x_coordinate, driver.y_coordinate)
        if dist < min_dist:
            min_dist = dist
            best_driver = driver
        elif math.isclose(dist, min_dist, rel_tol=1e-9):
            # Tie-breaker: Pick driver with lower total earnings
            if driver.total_earning < best_driver.total_earning:
                best_driver = driver

    return best_driver, min_dist

@transaction.atomic
def create_and_assign_ride_request(rider_id: str, pickup_x: float, pickup_y: float, ride_amount: float):
    """
    Atomic creation of Ride Request and nearest driver assignment logic:
    1. Gets or creates the Rider profile.
    2. Finds the closest available driver.
    3. If driver found:
       - Creates RideRequest in ACCEPTED state with assigned driver.
       - Marks driver is_available = False.
    4. If NO driver found:
       - Creates RideRequest in REJECTED state.
    """
    rider, _ = Rider.objects.get_or_create(rider_id=rider_id, defaults={'name': f"Rider-{rider_id}"})
    
    closest_driver, dist = find_closest_available_driver(pickup_x, pickup_y)

    if not closest_driver:
        # Rejected immediately if no driver available
        ride_request = RideRequest.objects.create(
            rider=rider,
            x_coordinate=pickup_x,
            y_coordinate=pickup_y,
            ride_amount=ride_amount,
            status=RideRequest.Status.REJECTED
        )
        return ride_request

    # Atomic lock on chosen driver
    driver = Driver.objects.select_for_update().get(id=closest_driver.id)
    if driver.is_available:
        driver.is_available = False
        driver.save()

        ride_request = RideRequest.objects.create(
            rider=rider,
            x_coordinate=pickup_x,
            y_coordinate=pickup_y,
            ride_amount=ride_amount,
            assigned_driver=driver,
            status=RideRequest.Status.ACCEPTED
        )
        return ride_request
    else:
        # Handle rare condition where driver became unavailable right before lock
        return create_and_assign_ride_request(rider_id, pickup_x, pickup_y, ride_amount)

@transaction.atomic
def complete_ride_request(ride_id: int):
    """
    Marks ride request as COMPLETED, credits total_earning with ride_amount, and frees driver.
    """
    ride_request = RideRequest.objects.select_for_update().get(id=ride_id)
    if ride_request.status == RideRequest.Status.ACCEPTED and ride_request.assigned_driver:
        driver = ride_request.assigned_driver
        driver.total_earning += ride_request.ride_amount
        driver.is_available = True
        driver.save()

        ride_request.status = RideRequest.Status.COMPLETED
        ride_request.save()

    return ride_request
```

---

## 3. View API Endpoints (`rides/views.py`)

Simple Django / DRF views for available drivers and ride requests:

- `GET /api/drivers/available/`: List all drivers currently available (`is_available=True`).
- `GET /api/drivers/`: List all drivers.
- `POST /api/drivers/`: Create/Register a driver (`name`, `x_coordinate`, `y_coordinate`).
- `GET /api/rides/`: List ride requests.
- `POST /api/rides/request/`: Submit a ride request (`rider_id`, `x_coordinate`, `y_coordinate`, `ride_amount`). Triggers driver matching.
- `POST /api/rides/<id>/complete/`: Complete a ride, credit earnings to driver, and reset availability.

---

## 4. PyTest Test Suite Architecture (`tests/`)

- `test_models.py`: Model creation and string representation tests.
- `test_matching_service.py`:
  - Test distance calculation accuracy.
  - Test nearest driver selected among multiple drivers.
  - Test tie-breaker handling (driver with lower earnings selected).
  - Test request rejection when no driver is available (`REJECTED`).
  - Test driver total earnings credited on ride completion.
  - Test driver status reset to available on completion.
- `test_api_views.py`: Integration testing for REST API endpoints using `pytest-django`.

---

## 5. Next Steps & Execution Workflow

1. Setup Django project structure & configuration (`ride_sharing` core app).
2. Implement models, migrations, and service logic.
3. Implement `views.py` for drivers and ride requests.
4. Implement REST API serializers and URL routing.
5. Write and execute comprehensive PyTest suite.
