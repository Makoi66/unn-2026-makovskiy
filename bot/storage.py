from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Order:
    pizza: str | None = None
    size: str | None = None


class Storage(ABC):
    @abstractmethod
    async def get_order(self, user_id: int) -> Order | None:
        pass

    @abstractmethod
    async def save_order(self, user_id: int, order: Order) -> None:
        pass

    @abstractmethod
    async def delete_order(self, user_id: int) -> None:
        pass
