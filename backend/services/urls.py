from django.urls import path

from .views import (
    ServicesStatusView,
    ServiceListView,
    MasterServiceListView,
    ServiceCreateView,
    ServiceUpdateView,
    ServiceDeactivateView,
    ServiceActivateView,
)


urlpatterns = [
    path(
        "status/",
        ServicesStatusView.as_view(),
        name="services-status"
    ),

    path(
        "",
        ServiceListView.as_view(),
        name="services-list"
    ),

    path(
        "master/",
        MasterServiceListView.as_view(),
        name="services-master-list"
    ),

    path(
        "create/",
        ServiceCreateView.as_view(),
        name="services-create"
    ),

    path(
        "<uuid:service_id>/",
        ServiceUpdateView.as_view(),
        name="services-update"
    ),

    path(
        "<uuid:service_id>/deactivate/",
        ServiceDeactivateView.as_view(),
        name="services-deactivate"
    ),

    path(
        "<uuid:service_id>/activate/",
        ServiceActivateView.as_view(),
        name="services-activate"
    ),
]
