from typing import Any

import aiohttp

from bot.messenger import Messenger

REQUEST_TIMEOUT = 40


class TelegramMessenger(Messenger):
    def __init__(
        self, token: str, base_url: str, session: aiohttp.ClientSession
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/bot{token}"
        self._session = session

    async def get_updates(self, **params: object) -> list[dict[str, Any]]:
        updates: list[dict[str, Any]] = (await self._request("getUpdates", params))[
            "result"
        ]
        return updates

    async def send_message(self, **params: object) -> dict[str, Any]:
        return await self._request("sendMessage", params)

    async def delete_message(self, **params: object) -> dict[str, Any]:
        return await self._request("deleteMessage", params)

    async def answer_callback_query(self, **params: object) -> dict[str, Any]:
        return await self._request("answerCallbackQuery", params)

    async def _request(self, method: str, params: dict[str, object]) -> dict[str, Any]:
        timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
        async with self._session.post(
            f"{self._url}/{method}",
            json=params,
            timeout=timeout,
        ) as response:
            payload: dict[str, Any] = await response.json()

        if not payload["ok"]:
            raise RuntimeError(payload.get("description"))
        return payload
