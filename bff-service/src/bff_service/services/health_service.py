from bff_service.clients.base_client import ServiceClient


class ServicesHealthService:
    def __init__(self, clients: list[ServiceClient]):
        self.clients = clients

    def check(self) -> dict[str, str]:
        return {client.service_name: "ok" if client.health() else "unavailable" for client in self.clients}
