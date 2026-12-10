from bff_service.clients.auth_service_client import AuthServiceClient


class AuthProxyService:
    def __init__(self, auth_client: AuthServiceClient):
        self.auth_client = auth_client

    def login(self, login: str, password: str) -> dict:
        return self.auth_client.login(login, password)

    def refresh(self, refresh_token: str) -> dict:
        return self.auth_client.refresh(refresh_token)

    def logout(self, refresh_token: str) -> None:
        self.auth_client.logout(refresh_token)

    def me(self, access_token: str) -> dict:
        return self.auth_client.me(access_token)
