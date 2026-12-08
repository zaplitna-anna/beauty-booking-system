from locust import HttpUser, task, between


class BeautyBookingUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def get_services(self):
        self.client.get("/api/services/")

    @task(2)
    def get_available_slots(self):
        self.client.get(
            "/api/bookings/available-slots/",
            params={
                "service": "ba6b104c-33a4-4c8e-9630-b5661cb281bc",
                "date": "2026-12-09"
            }
        )

    @task(1)
    def get_booking_window(self):
        self.client.get("/api/bookings/window/")