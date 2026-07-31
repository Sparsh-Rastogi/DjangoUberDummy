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
    rider_id = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=100, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rider #{self.rider_id} ({self.name or 'N/A'})"

class RideRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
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
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"RideRequest #{self.id} (Rider: {self.rider.rider_id}) - [{self.status}]"
