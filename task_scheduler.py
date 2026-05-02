"""
任务调度系统
使用 APScheduler 管理四个 Agent 的执行时机
调度逻辑：
  - 爬虫 + 分析 Agent：每 30 分钟
  - 内容 Agent：每 2 小时
  - 活动 Agent：每天一次（凌晨2点）
  - 客服 Agent：每 5 分钟
"""

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from agents.analyst_agent import AnalystAgent
from agents.content_agent import ContentAgent
from agents.campaign_agent import CampaignAgent
from agents.service_agent import ServiceAgent
from crawler.weibo_crawler import WeiboCrawler
from crawler.xiaohongshu_crawler import XiaohongshuCrawler
from crawler.douyin_crawler import DouyinCrawler
from memory.shared_memory import memory
from config.settings import settings
from utils.logger import logger


class TaskScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
        self.analyst = AnalystAgent()
        self.content = ContentAgent()
        self.campaign = CampaignAgent()
        self.service = ServiceAgent()

    async def crawl_and_analyze(self):
        """爬虫 + 分析流水线"""
        logger.info("=" * 50)
        logger.info("【调度】启动爬虫 + 分析流水线")

        # 并发抓取三个平台
        crawlers = [WeiboCrawler(), XiaohongshuCrawler(), DouyinCrawler()]
        tasks = [c.fetch() for c in crawlers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_data = []
        for r in results:
            if isinstance(r, list):
                all_data.extend(r)
            elif isinstance(r, Exception):
                logger.error(f"爬虫异常: {r}")

        if all_data:
            memory.set("crawler:latest_data", {
                "platform": "mixed",
                "period": "latest",
                "posts": all_data[:50],  # 限制数量避免超出 token
            })
            logger.info(f"【爬虫】共抓取 {len(all_data)} 条数据")

        # 数据分析
        await self.analyst.run()

    async def generate_content(self):
        """内容创作流水线"""
        logger.info("=" * 50)
        logger.info("【调度】启动内容创作流水线")
        await self.content.run()

    async def plan_campaign(self):
        """活动策划流水线"""
        logger.info("=" * 50)
        logger.info("【调度】启动活动策划流水线")
        await self.campaign.run()

    async def handle_service(self):
        """客服互动流水线"""
        logger.info("【调度】启动客服互动流水线")
        await self.service.run()

    def start(self):
        # 爬虫 + 分析：每 N 分钟
        self.scheduler.add_job(
            self.crawl_and_analyze,
            trigger=IntervalTrigger(minutes=settings.CRAWL_INTERVAL),
            id="crawl_analyze",
            name="爬虫+分析",
            max_instances=1,
            replace_existing=True,
        )

        # 内容创作：每 N 分钟
        self.scheduler.add_job(
            self.generate_content,
            trigger=IntervalTrigger(minutes=settings.CONTENT_INTERVAL),
            id="content_gen",
            name="内容创作",
            max_instances=1,
            replace_existing=True,
        )

        # 活动策划：每天凌晨 2 点
        self.scheduler.add_job(
            self.plan_campaign,
            trigger=CronTrigger(hour=2, minute=0),
            id="campaign_plan",
            name="活动策划",
            max_instances=1,
            replace_existing=True,
        )

        # 客服互动：每 N 分钟
        self.scheduler.add_job(
            self.handle_service,
            trigger=IntervalTrigger(minutes=settings.SERVICE_INTERVAL),
            id="service_handle",
            name="客服互动",
            max_instances=1,
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info("【调度系统】已启动，任务列表：")
        for job in self.scheduler.get_jobs():
            logger.info(f"  - {job.name} | 下次执行: {job.next_run_time}")

    def stop(self):
        self.scheduler.shutdown()
        logger.info("【调度系统】已停止")
