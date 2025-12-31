import httpx
import os
from typing import Dict, Any


class ServiceClient:
    def __init__(self):
        self.user_service_url = os.getenv("USER_SERVICE_URL", "http://user-service:8001")
        self.catalog_service_url = os.getenv("CATALOG_SERVICE_URL", "http://catalog-service:8002")

    async def verify_user_exists(self, user_id: int) -> Dict[str, Any]:
        """Verify that a user exists by calling user-service"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{self.user_service_url}/users/{user_id}")
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    raise ValueError(f"User with ID {user_id} not found")
                raise
            except Exception as e:
                raise Exception(f"Failed to verify user: {str(e)}")

    async def verify_book_available(self, book_id: int) -> bool:
        """Verify that a book is available by calling catalog-service"""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{self.catalog_service_url}/books/available/{book_id}")
                response.raise_for_status()
                data = response.json()
                return data.get("available", False)
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 404:
                    raise ValueError(f"Book with ID {book_id} not found")
                raise
            except Exception as e:
                raise Exception(f"Failed to verify book availability: {str(e)}")

