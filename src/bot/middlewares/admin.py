import os
from typing import Any, Awaitable, Callable, Dict

from maxapi.filters.middleware import BaseMiddleware
from maxapi.types import UpdateUnion
from src.bot.core.settings import settings

from src.bot.utils.logger import Logger

logger = Logger(__name__).get_logger()


class AdminMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[UpdateUnion, Dict[str, Any]], Awaitable[Any]],
        event_object: UpdateUnion,
        data: dict[str, Any],
    ) -> Any:
        user = event_object.from_user
        if not user:
            return

        admin_id = settings.admin_id
        if not admin_id:
            logger.warning("ADMIN_ID не установлен в переменных окружения")
            return

        if user.user_id != int(admin_id):
            logger.warning(
                f"Пользователь {user.user_id} не имеет доступа к админ-панели"
            )
            return

        return await handler(event_object, data)
