import asyncio
import logging
import httpx
from typing import Optional
from app.config import get_settings

logger = logging.getLogger("healscrape.webhook")


class WebhookNotifier:
    def __init__(self):
        settings = get_settings()
        self.slack_url = settings.slack_webhook_url
        self.discord_url = settings.discord_webhook_url

    async def notify_repair(
        self,
        site_id: str,
        field_name: str,
        failure_type: str,
        drift_score: float,
        old_strategy: str,
        new_strategy: str,
        quality_before: float,
        quality_after: float,
    ):
        if not self.slack_url and not self.discord_url:
            return

        tasks = []
        if self.slack_url:
            tasks.append(self._send_slack(site_id, field_name, failure_type, drift_score, old_strategy, new_strategy, quality_before, quality_after))
        if self.discord_url:
            tasks.append(self._send_discord(site_id, field_name, failure_type, drift_score, old_strategy, new_strategy, quality_before, quality_after))

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _send_slack(self, site_id, field_name, failure_type, drift_score, old_strategy, new_strategy, quality_before, quality_after):
        payload = {
            "blocks": [
                {"type": "header", "text": {"type": "plain_text", "text": "HealScrape Auto-Repair Triggered"}},
                {"type": "section", "text": {"type": "mrkdwn", "text": f"Site *{site_id}* field *{field_name}* healed from *{old_strategy}* to *{new_strategy}*"}},
                {"type": "section", "fields": [
                    {"type": "mrkdwn", "text": f"*Drift:*\n{drift_score:.2f}"},
                    {"type": "mrkdwn", "text": f"*Quality:*\n{quality_before:.2f} -> {quality_after:.2f}"},
                ]},
            ]
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(self.slack_url, json=payload)
        except Exception as e:
            logger.warning(f"Slack webhook failed: {e}")

    async def _send_discord(self, site_id, field_name, failure_type, drift_score, old_strategy, new_strategy, quality_before, quality_after):
        payload = {
            "embeds": [{
                "title": "HealScrape Auto-Repair",
                "description": f"Site {site_id} field {field_name} healed",
                "color": 15105570,
                "fields": [
                    {"name": "Old Strategy", "value": old_strategy, "inline": True},
                    {"name": "New Strategy", "value": new_strategy, "inline": True},
                    {"name": "Drift Score", "value": f"{drift_score:.2f}", "inline": True},
                    {"name": "Quality", "value": f"{quality_before:.2f} -> {quality_after:.2f}", "inline": True},
                ],
            }]
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(self.discord_url, json=payload)
        except Exception as e:
            logger.warning(f"Discord webhook failed: {e}")


_notifier: Optional[WebhookNotifier] = None


def get_notifier() -> WebhookNotifier:
    global _notifier
    if _notifier is None:
        _notifier = WebhookNotifier()
    return _notifier
