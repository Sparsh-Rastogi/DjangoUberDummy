import pytest
from rest_framework.test import APIClient
from rides.models import Driver, RideRequest

@pytest.fixture
def api_client():
    return APIClient()

@pytest.mark.django_db
def test_create_and_list_drivers(api_client):
    # Register Driver
    payload = {
        "name": "Speedy Gonzales",
        "x_coordinate": 15.0,
        "y_coordinate": 25.0
    }
    response = api_client.post('/api/drivers/', payload, format='json')
    assert response.status_code == 201
    assert response.data['name'] == "Speedy Gonzales"
    assert response.data['is_available'] is True

    # List all drivers
    response = api_client.get('/api/drivers/')
    assert response.status_code == 200
    assert len(response.data) == 1

    # List available drivers
    response = api_client.get('/api/drivers/available/')
    assert response.status_code == 200
    assert len(response.data) == 1

@pytest.mark.django_db
def test_ride_request_api_flow(api_client):
    # 1. Register driver
    driver_data = {"name": "Driver Bob", "x_coordinate": 0.0, "y_coordinate": 0.0}
    d_res = api_client.post('/api/drivers/', driver_data, format='json')
    driver_id = d_res.data['id']

    # 2. Request ride
    ride_payload = {
        "riderID": "RIDER_API_1",
        "x_coordinate": 2.0,
        "y_coordinate": 2.0,
        "rideAmount": 120.00
    }
    r_res = api_client.post('/api/rides/request/', ride_payload, format='json')
    assert r_res.status_code == 201
    assert r_res.data['status'] == 'ACCEPTED'
    assert r_res.data['assigned_driver']['id'] == driver_id
    ride_id = r_res.data['id']

    # Driver should now be busy/unavailable
    d_avail = api_client.get('/api/drivers/available/')
    assert len(d_avail.data) == 0

    # 3. Complete ride
    comp_res = api_client.post(f'/api/rides/{ride_id}/complete/')
    assert comp_res.status_code == 200
    assert comp_res.data['status'] == 'COMPLETED'
    assert float(comp_res.data['assigned_driver']['total_earning']) == 120.00

    # Driver should be available again
    d_avail_after = api_client.get('/api/drivers/available/')
    assert len(d_avail_after.data) == 1

@pytest.mark.django_db
def test_ride_request_api_no_driver_rejection(api_client):
    ride_payload = {
        "riderID": "RIDER_API_UNMATCHED",
        "x_coordinate": 50.0,
        "y_coordinate": 50.0,
        "rideAmount": 80.00
    }
    r_res = api_client.post('/api/rides/request/', ride_payload, format='json')
    assert r_res.status_code == 400
    assert r_res.data['ride_request']['status'] == 'REJECTED'

@pytest.mark.django_db
def test_cancel_ride_api(api_client):
    # Register driver and create ride
    api_client.post('/api/drivers/', {"name": "Driver Cancel", "x_coordinate": 0.0, "y_coordinate": 0.0}, format='json')
    r_res = api_client.post('/api/rides/request/', {"riderID": "R102", "x_coordinate": 1.0, "y_coordinate": 1.0, "rideAmount": 50.00}, format='json')
    ride_id = r_res.data['id']

    # Cancel ride
    cancel_res = api_client.post(f'/api/rides/{ride_id}/cancel/')
    assert cancel_res.status_code == 200
    assert cancel_res.data['status'] == 'CANCELLED'

    # Driver is available again
    d_avail = api_client.get('/api/drivers/available/')
    assert len(d_avail.data) == 1

