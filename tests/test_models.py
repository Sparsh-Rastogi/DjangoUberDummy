import pytest
from rides.models import Driver, Rider, RideRequest

@pytest.mark.django_db
def test_create_driver():
    driver = Driver.objects.create(
        name="John Doe",
        x_coordinate=10.0,
        y_coordinate=20.0
    )
    assert driver.id is not None
    assert driver.name == "John Doe"
    assert driver.x_coordinate == 10.0
    assert driver.y_coordinate == 20.0
    assert driver.is_available is True
    assert float(driver.total_earning) == 0.0
    assert "John Doe" in str(driver)

@pytest.mark.django_db
def test_create_rider_and_ride_request():
    rider = Rider.objects.create(rider_id="RIDER_001", name="Alice")
    assert rider.rider_id == "RIDER_001"
    
    ride = RideRequest.objects.create(
        rider=rider,
        x_coordinate=5.0,
        y_coordinate=12.0,
        ride_amount=100.50,
        status=RideRequest.Status.ACCEPTED
    )
    assert ride.id is not None
    assert ride.rider == rider
    assert ride.status == RideRequest.Status.ACCEPTED
    assert float(ride.ride_amount) == 100.50
