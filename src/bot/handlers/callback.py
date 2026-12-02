from maxapi import F, Router
from maxapi.context import MemoryContext
from maxapi.types import MessageCallback
from sqlalchemy.ext.asyncio import AsyncSession

from src.bot.repositories.user_repository import UserRepository
from src.bot.services.cache_service import cache_service

from src.bot.states.broadcast_states import BroadcastAll, BroadcastClass
from src.bot.states.review_states import ReviewReply
from src.bot.middlewares.admin import AdminMiddleware
from src.bot.utils.logger import Logger
from src.bot.utils.formatters import (
    get_admin_panel_message,
)
from src.bot.keyboards.inline import (
    create_cancel_inline_keyboard,
    create_inline_keyboard,
)
from src.bot.repositories.review_repository import ReviewRepository
import html
from src.bot.utils.constants import classes

callback_router = Router()
logger = Logger(__name__).get_logger()


@callback_router.message_callback(
    F.callback.payload.startswith("set_my_class:"), flags={"need_db_session": True}
)
async def process_class(event: MessageCallback, db_session: AsyncSession) -> None:
    callback_data = event.callback.payload

    if not callback_data or not callback_data.startswith("set_my_class:"):
        return

    grade = callback_data.split(":")[1].lower()

    user_repository = UserRepository(db_session)

    user = await user_repository.get_user_by_max_id(event.from_user.user_id)

    if not user:
        await user_repository.create_user(event.from_user.user_id, grade)
    else:
        await user_repository.update_user_grade(event.from_user.user_id, grade)

    await cache_service.set_user_class_in_cache(event.from_user.user_id, grade)

    callback_message = event.message
    if not callback_message or not hasattr(callback_message, "edit"):
        logger.warning("Получен callback без доступного сообщения для редактирования")
        return

    await callback_message.edit("✅ Ваш класс успешно обновлен!", attachments=[])


@callback_router.message_callback(F.callback.payload == "cancel")
async def cancell(event: MessageCallback, context: MemoryContext) -> None:
    await context.clear()

    callback_message = event.message
    if not callback_message or not hasattr(callback_message, "edit"):
        logger.warning("Получен callback без доступного сообщения для редактирования")
        return

    await callback_message.edit("✅ Действие отменено!", attachments=[])


@callback_router.message_callback(
    F.callback.payload == "get_admin_panel", 
    AdminMiddleware()
)
async def get_admin_panel(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    logger.info(
        f"Пользователь {event.from_user.user_id} вызвал команду /admin"
    )

    user_repository = UserRepository(db_session)
    review_repository = ReviewRepository(db_session)

    total_users = await user_repository.get_total_users()
    user_count_by_grades = await user_repository.get_user_count_by_grades()

    reviews = await review_repository.get_pending_reviews()
    reviews_count = len(reviews) if reviews else 0
    archived_reviews = await review_repository.get_archived_reviews()
    archived_reviews_count = len(archived_reviews) if archived_reviews else 0

    buttons = {
        f"🔔 Активные отзывы ({reviews_count})": "get_pending_reviews",
        f"🗄 Архивные отзывы ({archived_reviews_count})": "get_archived_reviews",
        "📢 Рассылка всем": "broadcast_all",
        "📋 Рассылка классу": "broadcast_class",
    }

    await event.message.edit(
        get_admin_panel_message(total_users, user_count_by_grades),
        attachments=[create_inline_keyboard(buttons)],
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} получил админ-панель"
    )


@callback_router.message_callback(
    F.callback.payload == "get_pending_reviews", AdminMiddleware()
)
async def get_pending_reviews(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_repository = ReviewRepository(db_session)

    pending_reviews = await review_repository.get_pending_reviews()

    if not pending_reviews:
        buttons = {"🔙 Назад": "get_admin_panel"}
        await event.message.edit(
            "✅ Нет активных отзывов для рассмотрения.",
            attachments=[create_inline_keyboard(buttons)],
        )
        logger.info(
            f"Пользователь {event.from_user.user_id} получил сообщение об отсутствии активных отзывов для рассмотрения"
        )
        return

    buttons = {
        f"• ({review.created_at.strftime('%y-%m-%d %H:%M:%S')}) {review.text[:18]}"
        + "..."
        if len(review.text) > 18
        else f"• {review.text}": f"select_review:{review.id}"
        for review in pending_reviews
    }
    buttons = {**buttons, "🔙 Назад": "get_admin_panel"}

    await event.message.edit(
        "🔔 Активные отзывы для рассмотрения:",
        attachments=[create_inline_keyboard(buttons)],
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} получил список активных отзывов для рассмотрения"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("select_review"),
    AdminMiddleware(),
)
async def select_review(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    selected_review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    review = await review_repository.get_by_id(selected_review_id)

    if not review:
        buttons = {"🔙 Назад": "get_pending_reviews"}
        await event.message.edit(
            "🚫 Отзыв не найден.", attachments=[create_inline_keyboard(buttons)]
        )
        logger.warning(
            f"Пользователь {event.from_user.user_id} попытался выбрать отзыв с id {selected_review_id}, но он не был найден"
        )
        return

    text = f"""<b>Отзыв №{review.id}</b>

От: {review.max_id}
Дата: {review.created_at.strftime("%Y-%m-%d %H:%M:%S")}

{html.escape(str(review.text))}"""

    buttons = {
        "✅ Прочитано": f"mark_reviewed:{review.id}",
        "🗑 Удалить": f"delete_review:{review.id}",
        "💬 Ответить": f"reply_review:{review.id}",
        "🔙 К списку": "get_pending_reviews",
    }

    await event.message.edit(
        text, attachments=[create_inline_keyboard(buttons, [3, 1])]
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} получил информацию об отзыве"
    )

@callback_router.message_callback(
    F.callback.payload.startswith("mark_reviewed"),
    AdminMiddleware(),
)
async def mark_reviewed(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    await review_repository.update_status(review_id, "reviewed")

    buttons = {"🔙 К списку": "get_pending_reviews"}
    await event.message.edit(
        "✅ Отзыв помечен как прочитанный.",
        attachments=[create_inline_keyboard(buttons)],
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} пометил отзыв с id {review_id} как прочитанный"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("delete_review"),
    AdminMiddleware(),
)
async def delete_review(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    await review_repository.delete_by_id(review_id)

    buttons = {"🔙 К списку": "get_pending_reviews"}
    await event.message.edit(
        "✅ Отзыв удален.", attachments=[create_inline_keyboard(buttons)]
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} удалил отзыв с id {review_id}"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("reply_review"), AdminMiddleware()
)
async def reply_review(event: MessageCallback, context: MemoryContext) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_id = int(event.callback.payload.split(":")[1])

    await context.update_data(selected_review_id=review_id)
    await context.set_state(ReviewReply.waiting_for_reply_text)

    await event.message.edit(
        "✍️ Напишите ответ на отзыв:", attachments=[create_cancel_inline_keyboard({})]
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} начал отвечать на отзыв с id {review_id}"
    )


@callback_router.message_callback(
    F.callback.payload == "get_archived_reviews",
    AdminMiddleware(),
)
async def get_archived_reviews(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_repository = ReviewRepository(db_session)

    archived_reviews = await review_repository.get_archived_reviews()

    if not archived_reviews:
        buttons = {"🔙 Назад": "get_admin_panel"}
        await event.message.edit(
            "✅ Нет архивных отзывов.", attachments=[create_inline_keyboard(buttons)]
        )
        logger.info(
            f"Пользователь {event.from_user.user_id} получил сообщение об отсутствии архивных отзывов"
        )
        return

    text = "🗄 Архивные отзывы:"

    buttons = {
        f"• ({review.created_at.strftime('%y-%m-%d %H:%M:%S')}) {review.text[:18]}"
        + "..."
        if len(review.text) > 18
        else f"• {review.text}": f"select_archived_review:{review.id}"
        for review in archived_reviews
    }
    buttons = {**buttons, "🔙 Назад": "get_admin_panel"}

    await event.message.edit(text, attachments=[create_inline_keyboard(buttons)])
    logger.info(
        f"Пользователь {event.from_user.user_id} получил список архивных отзывов"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("select_archived_review"),
    AdminMiddleware(),
)
async def select_archived_review(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    selected_review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    review = await review_repository.get_by_id(selected_review_id)

    if not review:
        buttons = {"🔙 Назад": "get_archived_reviews"}
        await event.message.edit(
            "🚫 Отзыв не найден.", attachments=[create_inline_keyboard(buttons)]
        )
        logger.warning(
            f"Пользователь {event.from_user.user_id} попытался выбрать архивный отзыв с id {selected_review_id}, но он не был найден"
        )
        return

    text = f"""<b>Отзыв №{review.id}</b>

От: {review.max_id}
Дата: {review.created_at.strftime("%Y-%m-%d %H:%M:%S")}

{html.escape(str(review.text))}"""

    buttons = {
        "↩️ Вернуть": f"restore_archived_review:{review.id}",
        "🗑 Удалить": f"delete_archived_review:{review.id}",
        "🔙 Назад": "get_archived_reviews",
    }
    await event.message.edit(
        text, attachments=[create_inline_keyboard(buttons, [2, 1])]
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} выбрал архивный отзыв с id {selected_review_id}"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("restore_archived_review"),
    AdminMiddleware(),
)
async def restore_archived_review(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    await review_repository.update_status(review_id, "pending")

    buttons = {"🔙 К списку": "get_archived_reviews"}
    await event.message.edit(
        "✅ Отзыв восстановлен в список активных.",
        attachments=[create_inline_keyboard(buttons)],
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} восстановил отзыв с id {review_id} из архива"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("delete_archived_review"),
    AdminMiddleware(),
)
async def delete_archived_review(
    event: MessageCallback, db_session: AsyncSession
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    review_id = int(event.callback.payload.split(":")[1])

    review_repository = ReviewRepository(db_session)

    await review_repository.delete_by_id(review_id)

    buttons = {"🔙 К списку": "get_archived_reviews"}
    await event.message.edit(
        "✅ Отзыв удален из архива.", attachments=[create_inline_keyboard(buttons)]
    )
    logger.info(
        f"Пользователь {event.from_user.user_id} удалил отзыв с id {review_id} из архива"
    )


@callback_router.message_callback(F.callback.payload == "broadcast_all", AdminMiddleware())
async def broadcast_all(event: MessageCallback, context: MemoryContext) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    await event.message.edit(
        "✍️ Напишите текст рассылки для всех пользователей:",
        attachments=[create_cancel_inline_keyboard({})],
    )
    await context.set_state(BroadcastAll.waiting_for_message)
    logger.info(
        f"Пользователь {event.from_user.user_id} начал создавать рассылку для всех пользователей"
    )


@callback_router.message_callback(F.callback.payload == "broadcast_class", AdminMiddleware())
async def broadcast_class(event: MessageCallback, context: MemoryContext) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    buttons = {grade: "select_broadcast_class:" + grade.lower() for grade in classes}

    await event.message.edit(
        "📃 Выберите класс:",
        attachments=[create_cancel_inline_keyboard(buttons, sizes=(2,))],
    )
    await context.set_state(BroadcastClass.waiting_for_class)
    logger.info(
        f"Пользователь {event.from_user.user_id} начал создавать рассылку для класса"
    )


@callback_router.message_callback(
    F.callback.payload.startswith("select_broadcast_class:"), AdminMiddleware()
)
async def select_broadcast_class(
    event: MessageCallback, context: MemoryContext
) -> None:
    if (
        not event.from_user
        or not event.message
        or not hasattr(event.message, "edit")
        or not event.callback.payload
    ):
        logger.warning("Получен некорректный callback")
        return

    selected_class = event.callback.payload.split(":")[1]

    await context.update_data(grade=selected_class)

    await event.message.edit(
        f"✍️ Напишите текст рассылки для класса {selected_class}:",
        attachments=[create_cancel_inline_keyboard({})],
    )
    await context.set_state(BroadcastClass.waiting_for_message)
    logger.info(
        f"Пользователь {event.from_user.user_id} выбрал класс {selected_class} для рассылки"
    )
