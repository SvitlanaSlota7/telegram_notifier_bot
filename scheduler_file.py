from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore
from pytz import timezone

# Встановлюємо часовий пояс
ua_timezone = timezone("Europe/Kyiv")

# Створюємо асинхронний планувальник
scheduler = AsyncIOScheduler(timezone=ua_timezone)