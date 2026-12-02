from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    token: str
    admin_id: int


settings = Settings()  # type: ignore
