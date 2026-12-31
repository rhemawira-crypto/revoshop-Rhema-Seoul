# Jalankan dengan: locust -f locustfile.py --host=http://localhost:5000
# Lalu buka http://localhost:8089 di browser, set jumlah user mulai 50 naik bertahap ke 200, spawn rate sesuai kebutuhan, klik Start.

import logging
import random
import uuid

from locust import HttpUser, between, task
from locust.exception import StopUser

logger = logging.getLogger(__name__)


class RevoShopUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        self.user_id = None
        self.token = None
        unique_id = uuid.uuid4().hex[:8]
        payload = {
            "username": f"locust_{unique_id}",
            "name": "Locust Test User",
            "email": f"locust_{unique_id}@example.com",
            "password": "LocustTest123",
        }

        with self.client.post(
            "/users",
            json=payload,
            catch_response=True,
        ) as response:
            if response.status_code != 201:
                message = (
                    "User registration failed with "
                    f"HTTP {response.status_code}."
                )
                response.failure(message)
                logger.error(message)
                raise StopUser()

            try:
                body = response.json()
            except ValueError:
                body = None

            user = body.get("user") if isinstance(body, dict) else None
            if not isinstance(user, dict) or not user.get("id"):
                message = "User registration returned no valid user ID."
                response.failure(message)
                logger.error(message)
                raise StopUser()

            self.user_id = user["id"]
            response.success()

        login_payload = {
            "email": payload["email"],
            "password": payload["password"],
        }
        with self.client.post(
            "/auth/login",
            json=login_payload,
            catch_response=True,
        ) as response:
            if response.status_code != 200:
                message = (
                    "User login failed with "
                    f"HTTP {response.status_code}."
                )
                response.failure(message)
                logger.error(message)
                raise StopUser()

            try:
                body = response.json()
            except ValueError:
                body = None

            token = body.get("token") if isinstance(body, dict) else None
            if not isinstance(token, str) or not token:
                message = "User login returned no valid token."
                response.failure(message)
                logger.error(message)
                raise StopUser()

            self.token = token
            self.client.headers.update({
                "Authorization": f"Bearer {token}"
            })
            response.success()

    @task
    def run_order_journey(self):
        # One task keeps the requests sequential and makes skip conditions explicit.
        with self.client.get("/products", catch_response=True) as response:
            if response.status_code != 200:
                message = f"GET /products failed with HTTP {response.status_code}."
                response.failure(message)
                logger.error(message)
                return

            try:
                body = response.json()
            except ValueError:
                body = None

            products = body.get("products") if isinstance(body, dict) else None
            product_ids = [
                product["id"]
                for product in products
                if isinstance(product, dict) and product.get("id")
            ] if isinstance(products, list) else []

            if not product_ids:
                message = "GET /products returned no products with valid IDs."
                response.failure(message)
                logger.error(message)
                return

            response.success()

        product_id = random.choice(product_ids)
        with self.client.get(
            f"/products/{product_id}",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                message = (
                    "GET product detail failed with "
                    f"HTTP {response.status_code}."
                )
                response.failure(message)
                logger.error(message)

        order_id = None
        if self.token is not None:
            payload = {
                "items": [{"product_id": product_id, "quantity": 1}],
            }
            with self.client.post(
                "/orders",
                json=payload,
                catch_response=True,
            ) as response:
                if response.status_code == 201:
                    try:
                        body = response.json()
                    except ValueError:
                        body = None

                    order = body.get("order") if isinstance(body, dict) else None
                    if isinstance(order, dict) and order.get("id"):
                        order_id = order["id"]
                        response.success()
                    else:
                        message = "POST /orders returned no valid order ID."
                        response.failure(message)
                        logger.error(message)
                elif response.status_code == 409:
                    response.success()
                    logger.info(
                        "POST /orders returned 409; treating this expected "
                        "stock/business-rule conflict as a successful response."
                    )
                else:
                    message = (
                        "POST /orders failed with "
                        f"HTTP {response.status_code}."
                    )
                    response.failure(message)
                    logger.error(message)

        if order_id is not None:
            with self.client.get(
                f"/orders/{order_id}",
                catch_response=True,
            ) as response:
                if response.status_code == 200:
                    response.success()
                else:
                    message = (
                        "GET created order failed with "
                        f"HTTP {response.status_code}."
                    )
                    response.failure(message)
                    logger.error(message)
