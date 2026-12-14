
import os
import random

from locust import HttpUser, between, task

SHORT_CODES = [
    code.strip()
    for code in os.getenv("SHORT_CODES", "FIGaCv").split(",")
    if code.strip()
]

class RedirectUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task
    def follow_short_url(self):
        code = random.choice(SHORT_CODES)

        with self.client.get(
            f"/{code}",
            name="/{code}",
            allow_redirects=False,
            catch_response=True,
        ) as response:
            if response.status_code in (301, 302, 303, 307, 308):
                response.success()
            else:
                response.failure(
                    f"Unexpected status: {response.status_code}"
                )
