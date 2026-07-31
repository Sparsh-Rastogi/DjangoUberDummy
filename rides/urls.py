from django.urls import path
from .views import (
    driver_list_create_view,
    available_drivers_view,
    ride_request_list_view,
    create_ride_request_view,
    complete_ride_view,
    cancel_ride_view,
)

urlpatterns = [
    path('drivers/', driver_list_create_view, name='driver-list-create'),
    path('drivers/available/', available_drivers_view, name='available-drivers-list'),
    path('rides/', ride_request_list_view, name='ride-request-list'),
    path('rides/request/', create_ride_request_view, name='create-ride-request'),
    path('rides/<int:ride_id>/complete/', complete_ride_view, name='complete-ride'),
    path('rides/<int:ride_id>/cancel/', cancel_ride_view, name='cancel-ride'),
]
