import httpx
from src.core.config import settings

class EToroService:
    def __init__(self):
        self.api_key = settings.ETORO_API_KEY
        self.base_url = "https://api.etoro.com/v1" if settings.ETORO_ENVIRONMENT == "production" else "https://api.sandbox.etoro.com/v1"
        self.headers = {
            "Ocp-Apim-Subscription-Key": self.api_key,
            "Content-Type": "application/json"
        }

    async def get_instruments(self):
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/instruments", headers=self.headers)
            response.raise_for_status()
            return response.json()

    async def get_account_balance(self):
        # Mocking for now as it requires full OAuth2 flow to be implemented
        return {"equity": 10000.0, "currency": "USD"}

etoro_service = EToroService()
