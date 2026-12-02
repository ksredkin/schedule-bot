from typing import Any, Awaitable, Callable, Dict

from maxapi.filters.middleware import BaseMiddleware
from maxapi.types import UpdateUnion, MessageCreated

from src.bot.services.throttling_service import ThrottlingService


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self, throttling_service: ThrottlingService):
        self.service = throttling_service
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[UpdateUnion, Dict[str, Any]], Awaitable[Any]],
        event_object: UpdateUnion,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event_object, MessageCreated):
            return await handler(event_object, data)
        
        if not event_object.from_user:
            return

        if await self.service.is_spaming(event_object.from_user.user_id):
            await event_object.message.reply(
                "⌛ Пожалуйста, не спамьте командами. Подождите немного перед повторной попыткой."
            )
            return

        return await handler(event_object, data)
