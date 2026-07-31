from rest_framework import serializers
from .models import Driver, Rider, RideRequest

class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = ['id', 'name', 'x_coordinate', 'y_coordinate', 'is_available', 'total_earning', 'updated_at']
        read_only_fields = ['id', 'is_available', 'total_earning', 'updated_at']

class DriverCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = ['id', 'name', 'x_coordinate', 'y_coordinate']

class RiderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rider
        fields = ['id', 'rider_id', 'name', 'created_at']

class RideRequestSerializer(serializers.ModelSerializer):
    rider_id = serializers.CharField(source='rider.rider_id', read_only=True)
    assigned_driver = DriverSerializer(read_only=True)

    class Meta:
        model = RideRequest
        fields = [
            'id',
            'rider_id',
            'x_coordinate',
            'y_coordinate',
            'ride_amount',
            'assigned_driver',
            'status',
            'created_at',
            'updated_at',
        ]

class CreateRideRequestSerializer(serializers.Serializer):
    riderID = serializers.CharField(max_length=50)
    x_coordinate = serializers.FloatField()
    y_coordinate = serializers.FloatField()
    rideAmount = serializers.DecimalField(max_digits=10, decimal_places=2)
