from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr = Field(description="Adres e-mail (login). Wielkość liter nie ma znaczenia.")
    password: str = Field(min_length=8, max_length=128, description="Hasło, minimum 8 znaków")
    display_name: str | None = Field(default=None, max_length=80, description="Wyświetlana nazwa")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"email": "anna@example.com", "password": "mocneHaslo123", "display_name": "Anna"}
            ]
        }
    }


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)

    model_config = {
        "json_schema_extra": {
            "examples": [{"email": "anna@example.com", "password": "mocneHaslo123"}]
        }
    }


class RefreshIn(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str = Field(description="Wysyłany w nagłówku `Authorization: Bearer ...`")
    refresh_token: str = Field(description="Służy tylko do `POST /auth/refresh`")
    token_type: str = "bearer"
    expires_in: int = Field(description="Ważność access tokenu w sekundach")
