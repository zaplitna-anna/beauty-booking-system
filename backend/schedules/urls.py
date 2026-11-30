from django.urls import path

from .views import (
    DayOffView,
    MasterScheduleView,
    ResetDayView,
    ScheduleStatusView,
    WeeklyScheduleDayView,
    WeeklyScheduleView,
    WorkingHoursView,
)

urlpatterns = [
    path("status/", ScheduleStatusView.as_view(), name="schedule-status"),
    path("", MasterScheduleView.as_view(), name="master-schedule"),
    path("weekly/", WeeklyScheduleView.as_view(), name="weekly-schedule"),
    path(
        "weekly/<int:weekday>/",
        WeeklyScheduleDayView.as_view(),
        name="weekly-schedule-day",
    ),
    path("working-hours/", WorkingHoursView.as_view(), name="working-hours"),
    path("days-off/", DayOffView.as_view(), name="days-off"),
    path(
        "dates/<str:selected_date>/",
        ResetDayView.as_view(),
        name="reset-day-schedule",
    ),
]
