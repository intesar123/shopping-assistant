from urllib.parse import quote_plus

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # what does below code do? It configures Pydantic to load settings from a .env file and ignore extra fields.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    sql_server: str
    sql_port: int
    sql_database: str
    sql_username: str
    sql_password: SecretStr
    sql_driver: str

    openai_api_key: SecretStr
    openai_base_url: str
    openai_embedding_model: str
    openai_timeout: float
    openai_embedding_dimensions: int

    openai_chat_key: SecretStr
    openai_chat_base_url: str
    openai_chat_model: str

    @property
    def sqlalchemy_database_url(self) -> str:
        odbc_str = (
            f"DRIVER={{{self.sql_driver}}};"
            f"SERVER={self.sql_server},{self.sql_port};"
            f"DATABASE={self.sql_database};"
            f"UID={self.sql_username};"
            f"PWD={self.sql_password.get_secret_value()};"
            "Encrypt=yes;"
            "TrustServerCertificate=yes;"
        )
        return f"mssql+aioodbc:///?odbc_connect={quote_plus(odbc_str)}"

# what does below code do? It creates a Settings instance, loading configuration from environment variables and .env.
settings = Settings()
# database_url = URL.create(
#     "mssql+pyodbc",
#     username=settings.sql_username,
#     password=settings.sql_password.get_secret_value(),
#     host=settings.sql_server,
#     database=settings.sql_database,
#     query={"driver": "ODBC Driver 18 for SQL Server", "Encrypt": "yes"},
# )
# engine = create_engine(database_url)