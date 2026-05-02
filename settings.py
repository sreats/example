import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # Anthropic
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    CLAUDE_MODEL: str = "claude-sonnet-4-20250514"
    MAX_TOKENS: int = 2048

    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "")

    # Proxy
    PROXY_URL: str = os.getenv("PROXY_URL", "")

    # Cookies
    WEIBO_COOKIE: str = os.getenv("WEIBO_COOKIE", "")
    XHS_COOKIE: str = os.getenv("XHS_COOKIE", "")
    DOUYIN_COOKIE: str = os.getenv("DOUYIN_COOKIE", "")

    # 调度间隔（分钟）
    CRAWL_INTERVAL: int = int(os.getenv("CRAWL_INTERVAL", "30"))
    CONTENT_INTERVAL: int = int(os.getenv("CONTENT_INTERVAL", "120"))
    CAMPAIGN_INTERVAL: int = int(os.getenv("CAMPAIGN_INTERVAL", "1440"))
    SERVICE_INTERVAL: int = int(os.getenv("SERVICE_INTERVAL", "5"))

    # 平台目标账号（要监控/运营的账号 ID 列表）
    WEIBO_TARGET_UIDS: list = ["123456", "789012"]
    XHS_TARGET_UIDS: list = ["abc123"]
    DOUYIN_TARGET_UIDS: list = ["def456"]

    # 内容策略
    PLATFORMS: list = ["weibo", "xiaohongshu", "douyin"]
    CONTENT_STYLES: dict = {
        "weibo": "简洁有力，带话题标签，情绪共鸣型",
        "xiaohongshu": "种草风格，图文并茂，生活化场景",
        "douyin": "短视频脚本，前3秒强钩子，节奏感强",
    }


settings = Settings()
