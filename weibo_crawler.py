"""
微博爬虫
抓取热搜榜 + 目标账号近期内容互动数据
"""

import re
from crawler.base_crawler import BaseCrawler
from config.settings import settings
from utils.logger import logger


class WeiboCrawler(BaseCrawler):
    platform = "weibo"

    BASE_URL = "https://weibo.com/ajax"
    HOT_URL = "https://weibo.com/ajax/side/hotSearch"
    USER_FEED_URL = "https://weibo.com/ajax/statuses/mymblog"

    def _cookie_header(self) -> dict:
        return {"Cookie": settings.WEIBO_COOKIE} if settings.WEIBO_COOKIE else {}

    async def _fetch(self) -> list[dict]:
        results = []

        # 1. 抓取热搜榜
        hot_data = await self._get(self.HOT_URL, headers=self._cookie_header())
        if hot_data:
            hot_list = hot_data.get("data", {}).get("realtime", [])[:10]
            for item in hot_list:
                results.append({
                    "platform": self.platform,
                    "post_id": f"hot_{item.get('mid', '')}",
                    "content": item.get("word", ""),
                    "likes": item.get("num", 0),
                    "comments": 0,
                    "reposts": 0,
                    "topic": "热搜",
                    "created_at": "",
                })
            logger.info(f"[{self.platform}] 热搜抓取: {len(hot_list)} 条")

        # 2. 抓取目标账号内容
        for uid in settings.WEIBO_TARGET_UIDS[:2]:
            feed = await self._get(
                self.USER_FEED_URL,
                params={"uid": uid, "page": 1, "feature": 0},
                headers=self._cookie_header(),
            )
            if feed:
                statuses = feed.get("data", {}).get("list", [])[:5]
                for s in statuses:
                    results.append(self._normalize_weibo(s))
                logger.info(f"[{self.platform}] 账号 {uid} 抓取: {len(statuses)} 条")

        return results

    def _normalize_weibo(self, raw: dict) -> dict:
        text = raw.get("text", "")
        # 去除 HTML 标签
        text = re.sub(r"<[^>]+>", "", text)
        return {
            "platform": self.platform,
            "post_id": raw.get("id", ""),
            "content": text[:200],
            "likes": raw.get("attitudes_count", 0),
            "comments": raw.get("comments_count", 0),
            "reposts": raw.get("reposts_count", 0),
            "plays": 0,
            "saves": 0,
            "author": raw.get("user", {}).get("screen_name", ""),
            "author_followers": raw.get("user", {}).get("followers_count", 0),
            "created_at": raw.get("created_at", ""),
            "topic": "",
        }
