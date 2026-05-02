"""
共享记忆层 — Agent 间上下文同步
支持两种模式：
  - Redis 模式（生产推荐，配置 REDIS_URL 后自动启用）
  - 内存模式（开发/测试，进程内共享）
"""

import json
import time
from typing import Any, Optional
from config.settings import settings
from utils.logger import logger


class SharedMemory:
    def __init__(self):
        self._store: dict = {}
        self._redis = None
        self._use_redis = False
        self._init_backend()

    def _init_backend(self):
        if settings.REDIS_URL:
            try:
                import redis
                self._redis = redis.from_url(settings.REDIS_URL, decode_responses=True)
                self._redis.ping()
                self._use_redis = True
                logger.info("共享记忆层：Redis 模式启动")
            except Exception as e:
                logger.warning(f"Redis 连接失败，降级为内存模式: {e}")
        else:
            logger.info("共享记忆层：内存模式启动")

    def set(self, key: str, value: Any, ttl: int = 3600):
        """写入数据，ttl 单位秒"""
        serialized = json.dumps(value, ensure_ascii=False)
        if self._use_redis:
            self._redis.setex(key, ttl, serialized)
        else:
            self._store[key] = {
                "value": serialized,
                "expires_at": time.time() + ttl,
            }
        logger.debug(f"[Memory] SET {key}")

    def get(self, key: str) -> Optional[Any]:
        """读取数据"""
        if self._use_redis:
            raw = self._redis.get(key)
            if raw is None:
                return None
            return json.loads(raw)
        else:
            entry = self._store.get(key)
            if entry is None:
                return None
            if time.time() > entry["expires_at"]:
                del self._store[key]
                return None
            return json.loads(entry["value"])

    def append(self, key: str, item: Any, max_len: int = 50, ttl: int = 86400):
        """向列表追加条目，保持最大长度"""
        existing = self.get(key) or []
        existing.append(item)
        if len(existing) > max_len:
            existing = existing[-max_len:]
        self.set(key, existing, ttl=ttl)

    def get_latest_analysis(self) -> Optional[dict]:
        return self.get("analysis:latest")

    def set_latest_analysis(self, data: dict):
        self.set("analysis:latest", data, ttl=7200)
        self.append("analysis:history", data, max_len=20)

    def get_latest_campaign(self) -> Optional[dict]:
        return self.get("campaign:latest")

    def set_latest_campaign(self, data: dict):
        self.set("campaign:latest", data, ttl=86400)

    def get_published_content(self) -> list:
        return self.get("content:published") or []

    def add_published_content(self, content: dict):
        self.append("content:published", content, max_len=100)

    def get_pending_interactions(self) -> list:
        return self.get("interactions:pending") or []

    def set_pending_interactions(self, interactions: list):
        self.set("interactions:pending", interactions, ttl=3600)

    def add_vip_alert(self, alert: dict):
        self.append("interactions:vip_alerts", alert, max_len=50)

    def get_vip_alerts(self) -> list:
        return self.get("interactions:vip_alerts") or []

    def summary(self) -> dict:
        """返回当前记忆层状态摘要"""
        return {
            "backend": "redis" if self._use_redis else "memory",
            "analysis_available": self.get_latest_analysis() is not None,
            "campaign_available": self.get_latest_campaign() is not None,
            "published_count": len(self.get_published_content()),
            "pending_interactions": len(self.get_pending_interactions()),
            "vip_alerts": len(self.get_vip_alerts()),
        }


# 全局单例
memory = SharedMemory()
