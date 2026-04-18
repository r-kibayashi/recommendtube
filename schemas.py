import re
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator

YOUTUBE_PATTERN = re.compile(
    r"^https?://(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[\w\-]{11}"
)


class VideoCreate(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def validate_youtube_url(cls, v: str) -> str:
        if not YOUTUBE_PATTERN.match(v):
            raise ValueError("YouTube の URL ではありません")
        return v


class VideoResponse(BaseModel):
    id: int
    url: str
    created_at: datetime

    model_config = {"from_attributes": True}


class VideoDetailResponse(VideoResponse):
    """ランダム取得レスポンス：good/bad 件数を追加"""
    good_count: int
    bad_count: int


class VoteCreate(BaseModel):
    visitor_id: str = Field(min_length=1)
    vote_type: Literal["good", "bad"]


class VoteCountResponse(BaseModel):
    good_count: int
    bad_count: int
