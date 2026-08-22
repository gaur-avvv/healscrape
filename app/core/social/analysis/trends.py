from collections import Counter
from typing import Iterable
from app.core.social.models import SocialPost, TrendingTopic, Engagement


def detect_trends(posts: Iterable[SocialPost], top_n: int = 10) -> list[TrendingTopic]:
    hashtag_stats: dict[str, dict] = {}

    for post in posts:
        engagement_total = (
            post.engagement.likes
            + post.engagement.comments
            + post.engagement.shares
            + post.engagement.views
        )

        for tag in post.hashtags:
            tag_lower = tag.lower().strip("#")
            if tag_lower not in hashtag_stats:
                hashtag_stats[tag_lower] = {
                    "count": 0,
                    "engagement": 0,
                    "sentiments": Counter(),
                }
            hashtag_stats[tag_lower]["count"] += 1
            hashtag_stats[tag_lower]["engagement"] += engagement_total

        sentiment = post.sentiment or "unknown"
        for tag in post.hashtags:
            tag_lower = tag.lower().strip("#")
            if tag_lower in hashtag_stats:
                hashtag_stats[tag_lower]["sentiments"][sentiment] += 1

    trends = []
    for tag, stats in sorted(hashtag_stats.items(), key=lambda x: x[1]["engagement"], reverse=True)[:top_n]:
        trends.append(TrendingTopic(
            hashtag=f"#{tag}",
            post_count=stats["count"],
            total_engagement=stats["engagement"],
            sentiment_breakdown=dict(stats["sentiments"]),
        ))

    return trends


def aggregate_engagement(posts: Iterable[SocialPost]) -> dict:
    totals = {"likes": 0, "comments": 0, "shares": 0, "views": 0}
    for post in posts:
        totals["likes"] += post.engagement.likes
        totals["comments"] += post.engagement.comments
        totals["shares"] += post.engagement.shares
        totals["views"] += post.engagement.views
    return totals
