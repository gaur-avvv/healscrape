from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SocialPost(BaseModel):
    id: str
    platform: str
    author: str
    content: str
    url: str
    created_at: datetime
    engagement: "Engagement"
    hashtags: list[str] = []
    mentions: list[str] = []
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None


class Engagement(BaseModel):
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0


class Comment(BaseModel):
    id: str
    post_id: str
    author: str
    content: str
    created_at: datetime
    likes: int = 0
    sentiment: Optional[str] = None


class TrendingTopic(BaseModel):
    hashtag: str
    post_count: int
    total_engagement: int
    sentiment_breakdown: dict[str, int] = {}


class SentimentResult(BaseModel):
    label: str
    score: float
    explanation: str = ""
