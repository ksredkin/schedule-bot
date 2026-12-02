import asyncio
import html

from maxapi import Router
from maxapi.context import MemoryContext
from maxapi.types import Attachment, AttachmentPayload, MessageCreated
from sqlalchemy.ext.asyncio import AsyncSession

from src.bot.core.config import MAX_REVIEWS_PER_USER_PER_DAY
from src.bot.core.settings import settings
from src.bot.messages.common import after_review_message, too_many_reviews_message
from src.bot.middlewares.admin import AdminMiddleware
from src.bot.repositories.review_repository import ReviewRepository
from src.bot.repositories.user_repository import UserRepository
from src.bot.states.broadcast_states import BroadcastAll, BroadcastClass
from src.bot.states.review_states import ReviewCreate, ReviewReply
from src.bot.utils.logger import Logger

message_router = Router()
logger = Logger(__name__).get_logger()


@message_router.message_created(ReviewCreate.waiting_for_review, AdminMiddleware())
async def handle_message(
    event: MessageCreated, context: MemoryContext, db_session: AsyncSession
) -> None:
    if not event.from_user:
        logger.warning("Получено сообщение без информации о пользователе")
        return

    review_repository = ReviewRepository(db_session)

    count = await review_repository.get_count_by_user_today(event.from_user.user_id)
    if count >= MAX_REVIEWS_PER_USER_PER_DAY:
        await event.message.answer(too_many_reviews_message)
        await context.clear()
        return

    review = await review_repository.create(
        max_id=event.from_user.user_id, text=str(event.message.body.text)
    )

    if not review:
        logger.error("Не удалось создать отзыв")
        await event.message.answer(
            "Извините, произошла ошибка при создании отзыва. Пожалуйста, попробуйте позже."
        )
        await context.clear()
        return

    logger.info(
        f"Пользователь {event.from_user.user_id} оставил отзыв с id {review.id}"
    )

    await event.message.answer(after_review_message)
    await context.clear()


@message_router.message_created(
    ReviewReply.waiting_for_reply_text,
    AdminMiddleware(),
)
async def handle_reply_message(
    event: MessageCreated, context: MemoryContext, db_session: AsyncSession
) -> None:
    if not event.from_user:
        logger.warning("Получено сообщение без информации о пользователе")
        return

    data = await context.get_data()
    review_id = data.get("selected_review_id")

    if not review_id:
        logger.error("Не удалось получить ID отзыва")
        await event.message.answer(
            "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
        )
        await context.clear()
        return

    review_repository = ReviewRepository(db_session)
    review = await review_repository.get_by_id(review_id)

    if not review:
        logger.error(f"Отзыв с id {review_id} не найден")
        await event.message.answer(
            "Извините, отзыв не найден. Пожалуйста, попробуйте позже."
        )
        await context.clear()
        return

    bot = event.bot

    if not bot:
        logger.error("Не удалось получить экземпляр бота")
        await event.message.answer(
            "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
        )
        await context.clear()
        return

    await bot.send_message(
        user_id=int(review.max_id),
        text=f"""<b>📩 Ответ от администратора на ваш отзыв:</b>

<b>Текст отзыва:</b> {html.escape(str(review.text))}

<b>Ответ администратора:</b> {html.escape(str(event.message.body.text))}""",
    )

    logger.info(
        f"Пользователь {event.from_user.user_id} оставил ответ на отзыв с id {review_id}"
    )

    await event.message.answer("✅ Ответ на отзыв отправлен.")
    await context.clear()


@message_router.message_created(
    BroadcastAll.waiting_for_message,
    AdminMiddleware(),
)
async def handle_broadcast_all_message(
    event: MessageCreated,
    context: MemoryContext,
    db_session: AsyncSession,
) -> None:
    if not event.from_user:
        logger.warning("Получено сообщение без информации о пользователе")
        return

    await context.clear()

    text = event.message.body.text or ""
    raw_attachments = event.message.body.attachments or []

    attachments_to_send: list[Attachment] = []

    for att in raw_attachments:
        if att.type in ("image", "video", "audio", "file") and getattr(
            att, "payload", None
        ):
            token = getattr(att.payload, "token", None)
            if token:
                if att.type == "image":
                    attachments_to_send.append(
                        Attachment(type="image", payload=AttachmentPayload(token=token))
                    )
                else:
                    attachments_to_send.append(
                        Attachment(
                            type=att.type, payload=AttachmentPayload(token=token)
                        )
                    )

    if not text and not attachments_to_send:
        await event.message.answer(
            "⚠️ Сообщение пустое или содержит неподдерживаемый тип вложений."
        )
        return

    user_repository = UserRepository(db_session)
    users = await user_repository.get_users()
    admin_id = settings.admin_id

    bot = event.bot
    if not bot:
        logger.error("Не удалось получить экземпляр бота")
        await event.message.answer(
            "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
        )
        return
    elif not users or (len(users) == 1 and users[0].max_id == admin_id):
        await event.message.answer("⚠️ Нет пользователей для рассылки.")
        return

    await event.message.answer("✅ Сообщение для рассылки принято. Начинаю отправку...")

    for user in users:
        try:
            max_id = int(user.max_id) if user.max_id else None
            if not max_id:
                logger.warning(
                    f"Пользователь с id {user.id} не имеет max_id, пропускаю"
                )
                continue
            elif isinstance(admin_id, int) and max_id == admin_id:
                continue

            await bot.send_message(
                user_id=max_id,
                text=text,
                attachments=attachments_to_send if attachments_to_send else None,
            )

            await asyncio.sleep(0.05)
        except Exception as e:
            logger.error(
                f"Ошибка при отправке сообщения пользователю {user.max_id}: {e}"
            )

    logger.info(
        f"Пользователь {event.from_user.user_id} отправил рассылку "
        f"c {len(attachments_to_send)} медиа: {text[:100]}{'...' if len(text) > 100 else ''}"
    )


@message_router.message_created(
    BroadcastClass.waiting_for_message,
    AdminMiddleware(),
)
async def handle_broadcast_class_message(
    event: MessageCreated,
    context: MemoryContext,
    db_session: AsyncSession,
) -> None:
    if not event.from_user:
        logger.warning("Получено сообщение без информации о пользователе")
        return

    data = await context.get_data()
    grade = data.get("grade")
    await context.clear()

    if not grade:
        logger.error("Не удалось получить класс для рассылки")
        await event.message.answer(
            "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
        )
        return

    text = event.message.body.text or ""
    raw_attachments = event.message.body.attachments or []
    attachments_to_send: list[Attachment] = []

    for att in raw_attachments:
        if att.type in ("image", "video", "audio", "file") and getattr(
            att, "payload", None
        ):
            token = getattr(att.payload, "token", None)
            if token:
                attachments_to_send.append(
                    Attachment(
                        type=att.type,
                        payload=AttachmentPayload(token=token),
                    )
                )

    if not text and not attachments_to_send:
        await event.message.answer(
            "⚠️ Сообщение пустое или содержит неподдерживаемый тип вложений."
        )
        return

    user_repository = UserRepository(db_session)
    users = await user_repository.get_users_by_class(grade)
    admin_id = settings.admin_id

    bot = event.bot
    if not bot:
        logger.error("Не удалось получить экземпляр бота")
        await event.message.answer(
            "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
        )
        return
    elif not users or (len(users) == 1 and int(users[0].max_id or 0) == admin_id):
        await event.message.answer("⚠️ Нет пользователей для рассылки.")
        return

    await event.message.answer("✅ Сообщение для рассылки принято. Начинаю отправку...")

    for user in users:
        try:
            max_id = int(user.max_id) if user.max_id else None
            if not max_id:
                logger.warning(
                    f"Пользователь с id {user.id} не имеет max_id, пропускаю"
                )
                continue
            elif isinstance(admin_id, int) and max_id == admin_id:
                continue

            await bot.send_message(
                user_id=max_id,
                text=text,
                attachments=attachments_to_send if attachments_to_send else None,
            )

            await asyncio.sleep(0.05)
        except Exception as e:
            logger.error(
                f"Ошибка при отправке сообщения пользователю {user.max_id}: {e}"
            )

    logger.info(
        f"Пользователь {event.from_user.user_id} отправил рассылку "
        f"для класса {grade} c {len(attachments_to_send)} медиа: {text[:100]}{'...' if len(text) > 100 else ''}"
    )
