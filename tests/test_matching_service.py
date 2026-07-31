import pytest
from rides.models import Driver, RideRequest
from rides.services import (
    calculate_euclidean_distance,
    find_closest_available_driver,
    create_and_assign_ride_request,
    complete_ride_request,
    cancel_ride_request,
)

def test_calculate_euclidean_distance():
    # 3-4-5 right triangle
    dist = calculate_euclidean_distance(0.0, 0.0, 3.0, 4.0)
    assert dist == 5.0

    # Same point
    assert calculate_euclidean_distance(10.0, 10.0, 10.0, 10.0) == 0.0

@pytest.mark.django_db
def test_find_closest_available_driver_basic():
    # Pickup point at (0, 0)
    # Driver 1 at (10, 0) -> dist = 10
    # Driver 2 at (3, 4)   -> dist = 5 (closest)
    # Driver 3 at (100, 100) -> dist = ~141
    d1 = Driver.objects.create(name="Driver 1", x_coordinate=10.0, y_coordinate=0.0, is_available=True)
    d2 = Driver.objects.create(name="Driver 2", x_coordinate=3.0, y_coordinate=4.0, is_available=True)
    d3 = Driver.objects.create(name="Driver 3", x_coordinate=100.0, y_coordinate=100.0, is_available=True)

    closest_driver, dist = find_closest_available_driver(0.0, 0.0)
    assert closest_driver == d2
    assert dist == 5.0

@pytest.mark.django_db
def test_find_closest_available_driver_ignores_unavailable():
    # Pickup at (0,0)
    # d1 at (1,1) but is_available = False
    # d2 at (5,5) and is_available = True
    Driver.objects.create(name="Busy Driver", x_coordinate=1.0, y_coordinate=1.0, is_available=False)
    d2 = Driver.objects.create(name="Free Driver", x_coordinate=5.0, y_coordinate=5.0, is_available=True)

    closest_driver, _ = find_closest_available_driver(0.0, 0.0)
    assert closest_driver == d2

@pytest.mark.django_db
def test_tie_breaker_lower_total_earnings():
    # Pickup at (0,0)
    # Both drivers at (3, 4) -> same distance = 5
    # d1 earnings = 100.00, d2 earnings = 25.00
    # Expected: d2 selected due to lower total earnings
    d1 = Driver.objects.create(
        name="Driver High Earnings", x_coordinate=3.0, y_coordinate=4.0, is_available=True, total_earning=100.00
    )
    d2 = Driver.objects.create(
        name="Driver Low Earnings", x_coordinate=3.0, y_coordinate=4.0, is_available=True, total_earning=25.00
    )

    closest_driver, _ = find_closest_available_driver(0.0, 0.0)
    assert closest_driver == d2

@pytest.mark.django_db
def test_create_and_assign_ride_request_success():
    d1 = Driver.objects.create(name="Driver Alpha", x_coordinate=10.0, y_coordinate=10.0, is_available=True)

    ride = create_and_assign_ride_request(
        rider_id="RIDER_123",
        pickup_x=12.0,
        pickup_y=10.0,
        ride_amount=250.00
    )

    assert ride.status == RideRequest.Status.ACCEPTED
    assert ride.assigned_driver == d1
    assert float(ride.ride_amount) == 250.00

    # Check driver state: should now be unavailable
    d1.refresh_from_db()
    assert d1.is_available is False
    # Earnings not credited until ride is completed!
    assert float(d1.total_earning) == 0.0

@pytest.mark.django_db
def test_create_and_assign_ride_request_no_drivers():
    # No drivers in database
    ride = create_and_assign_ride_request(
        rider_id="RIDER_NO_DRIVER",
        pickup_x=0.0,
        pickup_y=0.0,
        ride_amount=50.00
    )

    assert ride.status == RideRequest.Status.REJECTED
    assert ride.assigned_driver is None

@pytest.mark.django_db
def test_complete_ride_request_credits_earnings():
    d1 = Driver.objects.create(name="Driver Complete", x_coordinate=0.0, y_coordinate=0.0, is_available=True)

    ride = create_and_assign_ride_request(
        rider_id="RIDER_COMP",
        pickup_x=1.0,
        pickup_y=1.0,
        ride_amount=175.50
    )
    assert ride.status == RideRequest.Status.ACCEPTED
    
    # Complete ride
    completed_ride = complete_ride_request(ride.id)
    assert completed_ride.status == RideRequest.Status.COMPLETED

    d1.refresh_from_db()
    assert d1.is_available is True
    assert float(d1.total_earning) == 175.50

@pytest.mark.django_db
def test_cancel_ride_request_frees_driver():
    d1 = Driver.objects.create(name="Driver Cancel", x_coordinate=0.0, y_coordinate=0.0, is_available=True)

    ride = create_and_assign_ride_request(
        rider_id="RIDER_CANCEL",
        pickup_x=1.0,
        pickup_y=1.0,
        ride_amount=90.00
    )
    assert ride.status == RideRequest.Status.ACCEPTED
    assert d1.assigned_rides.count() == 1
    
    d1.refresh_from_db()
    assert d1.is_available is False

    # Cancel ride
    cancelled_ride = cancel_ride_request(ride.id)
    assert cancelled_ride.status == RideRequest.Status.CANCELLED

    # Driver should be freed, but total_earning stays 0 (no payment on cancellation)
    d1.refresh_from_db()
    assert d1.is_available is True
    assert float(d1.total_earning) == 0.0

