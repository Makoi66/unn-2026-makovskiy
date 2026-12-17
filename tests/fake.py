from typing import Any

from bot.messenger import Messenger


class Fake:
    def __init__(self, attributes: dict) -> None:
        for name, value in attributes.items():
            setattr(self, name, value)


class RecordingMessenger(Messenger):
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def get_updates(self, **params: object) -> list[dict[str, Any]]:
        self.calls.append(("getUpdates", params))
        return []

    async def send_message(self, **params: object) -> dict[str, Any]:
        self.calls.append(("sendMessage", params))
        return {"ok": True}

    async def delete_message(self, **params: object) -> dict[str, Any]:
        self.calls.append(("deleteMessage", params))
        return {"ok": True}

    async def answer_callback_query(self, **params: object) -> dict[str, Any]:
        self.calls.append(("answerCallbackQuery", params))
        return {"ok": True}

    def methods(self) -> list[str]:
        return [method for method, _ in self.calls]

    def params(self, method: str) -> dict[str, Any]:
        found = [params for name, params in self.calls if name == method]
        assert len(found) == 1, f"{method} called {len(found)} times"
        return found[0]
