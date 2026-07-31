from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import Driver, RideRequest
from .serializers import (
    DriverSerializer,
    DriverCreateSerializer,
    RideRequestSerializer,
    CreateRideRequestSerializer,
)
from .services import create_and_assign_ride_request, complete_ride_request, cancel_ride_request

@api_view(['GET', 'POST'])
def driver_list_create_view(request):
    """
    GET /api/drivers/ -> List all drivers.
    POST /api/drivers/ -> Register a new driver.
    """
    if request.method == 'GET':
        drivers = Driver.objects.all().order_by('id')
        serializer = DriverSerializer(drivers, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    elif request.method == 'POST':
        serializer = DriverCreateSerializer(data=request.data)
        if serializer.is_valid():
            driver = serializer.save()
            return Response(DriverSerializer(driver).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def available_drivers_view(request):
    """
    GET /api/drivers/available/ -> List all drivers currently available for assignment.
    """
    available_drivers = Driver.objects.filter(is_available=True).order_by('id')
    serializer = DriverSerializer(available_drivers, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['GET'])
def ride_request_list_view(request):
    """
    GET /api/rides/ -> List all ride requests.
    Supports optional status filter via query param: `?status=ACCEPTED`.
    """
    ride_requests = RideRequest.objects.all().order_by('-created_at')
    status_filter = request.query_params.get('status')
    if status_filter:
        ride_requests = ride_requests.filter(status=status_filter.upper())
    
    serializer = RideRequestSerializer(ride_requests, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(['POST'])
def create_ride_request_view(request):
    """
    POST /api/rides/request/ -> Create a ride request and assign to closest available driver.
    Payload:
    {
        "riderID": "R101",
        "x_coordinate": 12.5,
        "y_coordinate": 45.0,
        "rideAmount": 150.00
    }
    """
    serializer = CreateRideRequestSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        ride_request = create_and_assign_ride_request(
            rider_id=data['riderID'],
            pickup_x=data['x_coordinate'],
            pickup_y=data['y_coordinate'],
            ride_amount=data['rideAmount']
        )
        
        response_serializer = RideRequestSerializer(ride_request)
        if ride_request.status == RideRequest.Status.ACCEPTED:
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(
                {
                    "message": "No available drivers found at this moment. Ride request rejected.",
                    "ride_request": response_serializer.data
                },
                status=status.HTTP_400_BAD_REQUEST
            )
            
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
def complete_ride_view(request, ride_id):
    """
    POST /api/rides/<ride_id>/complete/ -> Complete an accepted ride and credit driver earnings.
    """
    try:
        ride_request = RideRequest.objects.get(id=ride_id)
    except RideRequest.DoesNotExist:
        return Response({"error": "Ride request not found."}, status=status.HTTP_404_NOT_FOUND)
    
    if ride_request.status != RideRequest.Status.ACCEPTED:
        return Response(
            {"error": f"Cannot complete ride with status '{ride_request.status}'."},
            status=status.HTTP_400_BAD_REQUEST
        )

    updated_ride = complete_ride_request(ride_id)
    return Response(RideRequestSerializer(updated_ride).data, status=status.HTTP_200_OK)

@api_view(['POST'])
def cancel_ride_view(request, ride_id):
    """
    POST /api/rides/<ride_id>/cancel/ -> Cancel a ride request and free the assigned driver if accepted.
    """
    try:
        ride_request = RideRequest.objects.get(id=ride_id)
    except RideRequest.DoesNotExist:
        return Response({"error": "Ride request not found."}, status=status.HTTP_404_NOT_FOUND)
    
    if ride_request.status not in [RideRequest.Status.PENDING, RideRequest.Status.ACCEPTED]:
        return Response(
            {"error": f"Cannot cancel ride with status '{ride_request.status}'."},
            status=status.HTTP_400_BAD_REQUEST
        )

    updated_ride = cancel_ride_request(ride_id)
    return Response(RideRequestSerializer(updated_ride).data, status=status.HTTP_200_OK)

