"""
SocialMind — 社交媒体多 Agent 协同运营系统
主入口：启动调度系统，支持立即执行（--run-now）或持续调度模式
"""

import asyncio
import argparse
import signal
from scheduler.task_scheduler import TaskScheduler
from memory.shared_memory import memory
from config.settings import settings
from utils.logger import logger


def print_banner():
    print("""
╔═══════════════════════════════════════════╗
║       SocialMind  v1.0                   ║
║  社交媒体多 Agent 协同运营自动化系统      ║
║  微博 · 小红书 · 抖音                    ║
╚═══════════════════════════════════════════╝
""")


async def run_once(scheduler: TaskScheduler):
    """立即执行一轮完整流程（用于测试）"""
    logger.info("【单次运行模式】开始执行完整流程...")
    await scheduler.crawl_and_analyze()
    await scheduler.plan_campaign()
    await scheduler.generate_content()
    await scheduler.handle_service()

    logger.info("\n【运行完成】记忆层状态摘要：")
    summary = memory.summary()
    for k, v in summary.items():
        logger.info(f"  {k}: {v}")


async def run_scheduler():
    """持续调度模式"""
    scheduler = TaskScheduler()

    # 处理退出信号
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(_shutdown(scheduler)))

    # 先立即执行一次，再进入调度
    logger.info("首次启动，立即执行一轮初始化流程...")
    await scheduler.crawl_and_analyze()
    await scheduler.plan_campaign()
    await scheduler.generate_content()

    scheduler.start()

    try:
        while True:
            await asyncio.sleep(60)
    except asyncio.CancelledError:
        pass


async def _shutdown(scheduler: TaskScheduler):
    scheduler.stop()
    tasks = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    for task in tasks:
        task.cancel()


def main():
    print_banner()

    if not settings.ANTHROPIC_API_KEY:
        logger.error("未配置 ANTHROPIC_API_KEY！请在 .env 文件中填入 API Key")
        return

    parser = argparse.ArgumentParser(description="SocialMind 运营系统")
    parser.add_argument(
        "--run-now",
        action="store_true",
        help="立即执行一轮完整流程后退出（测试用）",
    )
    args = parser.parse_args()

    if args.run_now:
        scheduler = TaskScheduler()
        asyncio.run(run_once(scheduler))
    else:
        asyncio.run(run_scheduler())


if __name__ == "__main__":
    main()
