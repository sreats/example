"""
抖音爬虫
抓取热点视频数据
注意：抖音接口有设备指纹验证，建议使用 playwright 无头浏览器方式
"""

import time
from crawler.base_crawler import BaseCrawler
from config.settings import settings
from utils.logger import logger


class DouyinCrawler(BaseCrawler):
    platform = "douyin"

    HOT_URL = "https://www.douyin.com/aweme/v1/web/hot/search/list/"
    USER_VIDEO_URL = "https://www.douyin.com/aweme/v1/web/aweme/post/"

    def _dy_headers(self) -> dict:
        return {
            "Cookie": settings.DOUYIN_COOKIE,
            "Referer": "https://www.douyin.com/",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0.0.0 Safari/537.36",
        }

    async def _fetch(self) -> list[dict]:
        results = []

        # 1. 抖音热点榜
        data = await self._get(
            self.HOT_URL,
            params={"device_platform": "webapp", "aid": "6383"},
            headers=self._dy_headers(),
        )

        if data and data.get("status_code") == 0:
            hot_list = data.get("data", {}).get("word_list", [])[:10]
            for item in hot_list:
                results.append({
                    "platform": self.platform,
                    "post_id": f"hot_{item.get('word_id', '')}",
                    "content": item.get("word", ""),
                    "likes": item.get("hot_value", 0),
                    "comments": 0,
                    "plays": item.get("video_count", 0),
                    "reposts": 0,
                    "saves": 0,
                    "author": "",
                    "author_followers": 0,
                    "created_at": "",
                    "topic": "热点",
                })
            logger.info(f"[{self.platform}] 热点抓取: {len(hot_list)} 条")
        else:
            logger.warning(f"[{self.platform}] 热点接口失败，使用模拟数据")
            results.extend(self._mock_videos())

        # 2. 目标账号视频
        for uid in settings.DOUYIN_TARGET_UIDS[:2]:
            feed = await self._get(
                self.USER_VIDEO_URL,
                params={
                    "sec_user_id": uid,
                    "count": 5,
                    "device_platform": "webapp",
                    "aid": "6383",
                },
                headers=self._dy_headers(),
            )
            if feed and feed.get("status_code") == 0:
                videos = feed.get("aweme_list", [])
                for v in videos:
                    stat = v.get("statistics", {})
                    results.append({
                        "platform": self.platform,
                        "post_id": v.get("aweme_id", ""),
                        "content": v.get("desc", ""),
                        "likes": stat.get("digg_count", 0),
                        "comments": stat.get("comment_count", 0),
                        "reposts": stat.get("share_count", 0),
                        "plays": stat.get("play_count", 0),
                        "saves": stat.get("collect_count", 0),
                        "author": v.get("author", {}).get("nickname", ""),
                        "author_followers": v.get("author", {}).get("follower_count", 0),
                        "created_at": str(v.get("create_time", "")),
                        "topic": "",
                    })

        return results

    def _mock_videos(self) -> list[dict]:
        return [
            {
                "platform": self.platform,
                "post_id": "mock_dy_1",
                "content": "3分钟学会这个职场沟通技巧，升职加薪必备",
                "likes": 23000,
                "comments": 1800,
                "plays": 450000,
                "reposts": 3200,
                "saves": 8900,
                "author": "职场达人",
                "author_followers": 120000,
                "created_at": "",
                "topic": "职场技能",
            },
            {
                "platform": self.platform,
                "post_id": "mock_dy_2",
                "content": "今天分享一个改变我生活的早起习惯",
                "likes": 15000,
                "comments": 920,
                "plays": 280000,
                "reposts": 1500,
                "saves": 6200,
                "author": "生活博主",
                "author_followers": 85000,
                "created_at": "",
                "topic": "生活方式",
            },
        ]
