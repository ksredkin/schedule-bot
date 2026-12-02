import os
from unittest.mock import AsyncMock, Mock, patch

os.environ["REDIS_PORT"] = "6379"
os.environ["REDIS_HOST"] = "localhost"
os.environ["ADMIN_ID"] = "123"
os.environ["TOKEN"] = "123-456-789"

import pytest

from src.bot.middlewares.admin import AdminMiddleware


@pytest.mark.asyncio
async def test_admin_middleware_allows_admin_user():
    middleware = AdminMiddleware()

    handler = AsyncMock(return_value="success")
    message = AsyncMock()
    message.from_user.user_id = 123

    data = {}

    result = await middleware(handler, message, data)

    handler.assert_called_once()
    assert result == "success"


@pytest.mark.asyncio
async def test_admin_middleware_blocks_non_admin_user():
    middleware = AdminMiddleware()

    handler = AsyncMock()
    message = AsyncMock()
    message.from_user.user_id = 456

    data = {}

    result = await middleware(handler, message, data)

    handler.assert_not_called()
    assert result is None


@pytest.mark.asyncio
async def test_admin_middleware_no_admin_id_env():
    middleware = AdminMiddleware()

    handler = AsyncMock()
    message = AsyncMock()
    message.from_user.user_id = 123

    settings = Mock()
    settings.admin_id = None

    data = {}

    with patch("src.bot.middlewares.admin.settings", settings):
        result = await middleware(handler, message, data)

    handler.assert_not_called()
    assert result is None
