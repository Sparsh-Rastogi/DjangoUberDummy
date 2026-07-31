import math
from django.db import transaction
from .models import Driver, RideRequest, Rider

def calculate_euclidean_distance(x1: float, y1: float, x2: float, y2: float) -> float:
    """
    Calculates the 2D Euclidean distance between two coordinate points (x1, y1) and (x2, y2).
    Formula: sqrt((x2 - x1)^2 + (y2 - y1)^2)
    """
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

def find_closest_available_driver(pickup_x: float, pickup_y: float):
    """
    Queries all available drivers (`is_available=True`) and returns the driver closest
    to (pickup_x, pickup_y).
    
    Tie-breaker strategy:
    If multiple available drivers are at the exact same minimum distance, the driver
    with the lowest `total_earning` is selected for fair earnings distribution.
    
    Returns:
        (closest_driver, minimum_distance) or (None, float('inf')) if no drivers are available.
    """
    available_drivers = Driver.objects.filter(is_available=True)
    if not available_drivers.exists():
        return None, float('inf')

    best_driver = None
    limit = 15
    min_dist = float('inf')
    for driver in available_drivers:
        dist = calculate_euclidean_distance(pickup_x, pickup_y, driver.x_coordinate, driver.y_coordinate)
        if(dist>limit):
            continue
        if dist < min_dist:
            min_dist = dist
            best_driver = driver
        elif math.isclose(dist, min_dist, rel_tol=1e-9):
            # Tie-breaker: prefer driver with lower total earnings
            if driver.total_earning < best_driver.total_earning:
                best_driver = driver

    return best_driver, min_dist

@transaction.atomic
def create_and_assign_ride_request(rider_id: str, pickup_x: float, pickup_y: float, ride_amount: float):
    """
    Creates a ride request and attempts to match it to the closest available driver.
    
    Behavior:
    1. Ensures Rider profile exists (or creates one).
    2. Finds the closest available driver.
    3. If an available driver is found:
       - Locks driver record (`select_for_update`) to prevent race conditions.
       - Sets `driver.is_available = False`.
       - Creates `RideRequest` with `status = ACCEPTED` and assigns the driver.
    4. If NO driver is available:
       - Creates `RideRequest` with `status = REJECTED`.
       
    Returns:
        RideRequest instance.
    """
    rider, _ = Rider.objects.get_or_create(
        rider_id=str(rider_id),
        defaults={'name': f"Rider-{rider_id}"}
    )

    closest_driver, _ = find_closest_available_driver(pickup_x, pickup_y)
    ride_multiplier = 1.1
    if not closest_driver:
        print("No drivers available within the limit of 15KM, Updated price ", ride_amount*1.1)
        # Request rejected immediately if no drivers available
        return RideRequest.objects.create(
            rider=rider,
            x_coordinate=pickup_x,
            y_coordinate=pickup_y,
            ride_amount= float(ride_amount*ride_multiplier),
            status=RideRequest.Status.REJECTED
        )

    # Atomic lock on candidate driver to ensure availability
    locked_driver = Driver.objects.select_for_update().filter(id=closest_driver.id, is_available=True).first()

    if not locked_driver:
        # Handle race condition if driver became unavailable right before lock
        return create_and_assign_ride_request(rider_id, pickup_x, pickup_y, ride_amount)

    locked_driver.is_available = False
    locked_driver.save()

    ride_request = RideRequest.objects.create(
        rider=rider,
        x_coordinate=pickup_x,
        y_coordinate=pickup_y,
        ride_amount=ride_amount,
        assigned_driver=locked_driver,
        status=RideRequest.Status.ACCEPTED
    )

    return ride_request

@transaction.atomic
def complete_ride_request(ride_id: int):
    """
    Completes an accepted ride request:
    1. Updates `ride_request.status = COMPLETED`.
    2. Credits `driver.total_earning += ride_amount`.
    3. Sets `driver.is_available = True`.
    
    Returns:
        Updated RideRequest instance.
    """
    ride_request = RideRequest.objects.select_for_update().get(id=ride_id)

    if ride_request.status == RideRequest.Status.ACCEPTED and ride_request.assigned_driver:
        driver = Driver.objects.select_for_update().get(id=ride_request.assigned_driver.id)
        driver.total_earning += ride_request.ride_amount
        driver.is_available = True
        driver.save()

        ride_request.status = RideRequest.Status.COMPLETED
        ride_request.assigned_driver = driver
        ride_request.save()

    return ride_request

@transaction.atomic
def cancel_ride_request(ride_id: int):
    """
    Cancels a ride request (if PENDING or ACCEPTED):
    1. If ride was ACCEPTED and had an assigned driver, frees the driver (is_available = True).
    2. Updates ride_request.status = CANCELLED.
    
    Returns:
        Updated RideRequest instance.
    """
    ride_request = RideRequest.objects.select_for_update().get(id=ride_id)

    if ride_request.status in [RideRequest.Status.PENDING, RideRequest.Status.ACCEPTED]:
        if ride_request.assigned_driver:
            driver = Driver.objects.select_for_update().get(id=ride_request.assigned_driver.id)
            driver.is_available = True
            driver.save()
            ride_request.assigned_driver = driver

        ride_request.status = RideRequest.Status.CANCELLED
        ride_request.save()

    return ride_request

