import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ride_sharing.settings')
django.setup()

from rides.models import Driver, Rider, RideRequest
from rides.services import (
    create_and_assign_ride_request,
    complete_ride_request,
    cancel_ride_request,
)

def populate_and_test():
    print("=" * 65)
    print("  SIMULATING DUMMY RIDE ASSIGNMENT & DATA POPULATION")
    print("=" * 65)

    # Clear existing data for clean execution
    RideRequest.objects.all().delete()
    Driver.objects.all().delete()
    Rider.objects.all().delete()

    print("\n1. [CREATE DRIVERS] Adding dummy drivers with initial coordinates...")
    drivers_data = [
        {"name": "Driver Alice (Downtown)", "x": 0.0, "y": 0.0},
        {"name": "Driver Bob (Uptown)", "x": 10.0, "y": 10.0},
        {"name": "Driver Charlie (Airport)", "x": 50.0, "y": 50.0},
    ]

    created_drivers = []
    for d in drivers_data:
        driver = Driver.objects.create(
            name=d["name"],
            x_coordinate=d["x"],
            y_coordinate=d["y"],
            is_available=True
        )
        created_drivers.append(driver)
        print(f"   [+] Driver #{driver.id}: {driver.name} at Position ({driver.x_coordinate}, {driver.y_coordinate})")

    print("\n2. [RIDE REQUEST 1] Rider 'R101' requests a ride at Pickup (1.0, 1.0) for $150.00...")
    # Pickup (1,1) is closest to Alice (0,0) [Distance = 1.41]
    ride1 = create_and_assign_ride_request(
        rider_id="R101",
        pickup_x=1.0,
        pickup_y=1.0,
        ride_amount=150.00
    )
    print(f"   [->] RideRequest #{ride1.id} Status: {ride1.status}")
    print(f"   [->] Matched Driver: {ride1.assigned_driver.name} (Driver #{ride1.assigned_driver.id})")

    print("\n3. [STATUS CHECK] Checking available drivers after Alice is assigned...")
    available_drivers = Driver.objects.filter(is_available=True)
    print(f"   [i] Free drivers count: {available_drivers.count()} -> {[d.name for d in available_drivers]}")

    print("\n4. [RIDE REQUEST 2] Rider 'R102' requests a ride at Pickup (2.0, 2.0) for $200.00...")
    # Pickup (2,2) - Alice is now busy/unavailable! Next closest available is Bob (10,10)
    ride2 = create_and_assign_ride_request(
        rider_id="R102",
        pickup_x=2.0,
        pickup_y=2.0,
        ride_amount=200.00
    )
    print(f"   [->] RideRequest #{ride2.id} Status: {ride2.status}")
    print(f"   [->] Matched Driver: {ride2.assigned_driver.name} (Driver #{ride2.assigned_driver.id})")

    print("\n5. [COMPLETE RIDE 1] Completing RideRequest #1...")
    completed_ride1 = complete_ride_request(ride1.id)
    driver_alice = completed_ride1.assigned_driver
    print(f"   [->] RideRequest #{completed_ride1.id} Status: {completed_ride1.status}")
    print(f"   [->] Driver {driver_alice.name} Earnings Credited: ${driver_alice.total_earning}")
    print(f"   [->] Driver {driver_alice.name} Is Available: {driver_alice.is_available}")

    print("\n6. [RIDE CANCEL SIMULATION] Rider 'R103' requests a ride at (0.5, 0.5) for $75.00...")
    # Alice is now free again at (0,0), so Alice gets assigned to Ride #3
    ride3 = create_and_assign_ride_request(
        rider_id="R103",
        pickup_x=0.5,
        pickup_y=0.5,
        ride_amount=75.00
    )
    print(f"   [->] RideRequest #{ride3.id} Status: {ride3.status} assigned to {ride3.assigned_driver.name}")
    
    print("   [CANCEL] Cancelling RideRequest #3...")
    cancelled_ride3 = cancel_ride_request(ride3.id)
    print(f"   [->] RideRequest #{cancelled_ride3.id} Status: {cancelled_ride3.status}")
    driver_alice.refresh_from_db()
    print(f"   [->] Driver {driver_alice.name} Is Available: {driver_alice.is_available}")

    print("\n" + "=" * 65)
    print("  DUMMY DATA POPULATED & SIMULATION EXECUTED CLEANLY!")
    print("=" * 65)

if __name__ == "__main__":
    populate_and_test()
