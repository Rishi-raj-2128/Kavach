from typing import Literal
from pydantic import BaseModel, Field, field_validator
from . import config


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=72)


class UrlIn(BaseModel):
    url: str = Field(min_length=3, max_length=config.MAX_URL_LEN)

    @field_validator("url")
    @classmethod
    def no_ctrl(cls, v):
        if any(ord(c) < 32 for c in v) or " " in v.strip():
            raise ValueError("URL must not contain spaces or control characters")
        return v.strip()


class TextIn(BaseModel):
    text: str = Field(min_length=2, max_length=config.MAX_TEXT_LEN)


class QrIn(BaseModel):
    payload: str = Field(min_length=1, max_length=config.MAX_URL_LEN)


class ReportIn(BaseModel):
    kind: Literal["url", "upi", "sms"]
    content: str = Field(min_length=3, max_length=500)
    category: Literal["phishing_url", "typosquatting", "kyc_scam", "courier_scam", "electricity_scam", "otp_refund_trap",
                      "impersonation", "prize_lottery", "job_investment", "authority_threat", "upi_fraud", "other"]
    description: str = Field(default="", max_length=1000)
