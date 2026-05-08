from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    appHost: str = "0.0.0.0"
    appPort: int = 8000
    appDebug: bool = False

    secretKey: str = "changeMe"
    jwtExpireMinutes: int = 120

    databaseUrl: str = "sqlite:///./data/market.db"
    encryptionKey: str = ""

    smtpHost: str = ""
    smtpPort: int = 587
    smtpUsername: str = ""
    smtpPassword: str = ""
    smtpFrom: str = ""

    captchaTtlSeconds: int = 600
    codeTtlSeconds: int = 600


settings = Settings()
