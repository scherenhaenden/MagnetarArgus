from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "MagnetarArgus"
    VERSION: str = "1.1.0"
    API_V1_STR: str = "/api/v1"

    SECRET_KEY: str = "development-secret-key-change-me"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    DATABASE_URL: str | None = None
    MYSQL_HOST: str | None = None
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "password"
    MYSQL_PORT: str = "3306"
    MYSQL_DATABASE: str = "etoro_assets"

    ETORO_API_KEY: str = ""
    ETORO_ENVIRONMENT: str = "sandbox"

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        if self.MYSQL_HOST:
            return (
                f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
                f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            )
        return "sqlite:///./magnetar_argus.db"


settings = Settings()
