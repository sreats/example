"""
数据分析 Agent
职责：分析爬虫抓取的多平台数据，识别爆款规律，输出用户兴趣标签与内容方向建议
结果写入共享记忆层供其他 Agent 使用
"""

import json
from agents.base_agent import BaseAgent
from utils.logger import logger


SYSTEM_PROMPT = """你是一名资深社交媒体数据分析师，专注于微博、小红书、抖音平台的内容运营分析。

你的任务：
1. 分析提供的多平台互动数据（点赞、评论、转发、播放量等）
2. 识别高互动内容的共同规律（话题、情绪、格式、发布时间）
3. 提炼用户兴趣标签（最多10个）
4. 给出下一周期的内容方向建议（每个平台3条）

输出格式严格为 JSON，不要有任何其他文字：
{
  "top_patterns": ["规律1", "规律2", ...],
  "interest_tags": ["标签1", "标签2", ...],
  "content_directions": {
    "weibo": ["方向1", "方向2", "方向3"],
    "xiaohongshu": ["方向1", "方向2", "方向3"],
    "douyin": ["方向1", "方向2", "方向3"]
  },
  "best_post_times": {
    "weibo": "HH:MM",
    "xiaohongshu": "HH:MM",
    "douyin": "HH:MM"
  },
  "summary": "一句话总结本次分析核心结论"
}"""


class AnalystAgent(BaseAgent):
    name = "AnalystAgent"

    async def run(self):
        logger.info(f"[{self.name}] 开始执行数据分析...")

        # 从记忆层获取爬虫抓取的原始数据
        raw_data = self.memory.get("crawler:latest_data")
        if not raw_data:
            logger.warning(f"[{self.name}] 暂无爬虫数据，使用模拟数据")
            raw_data = self._mock_data()

        user_message = f"""请分析以下社交媒体数据：

{json.dumps(raw_data, ensure_ascii=False, indent=2)}

请严格按照 JSON 格式输出分析结果。"""

        response = self.call_claude(SYSTEM_PROMPT, user_message)

        try:
            # 清理可能的 markdown 代码块
            clean = response.strip().strip("```json").strip("```").strip()
            analysis = json.loads(clean)
            self.memory.set_latest_analysis(analysis)
            logger.info(f"[{self.name}] 分析完成 | 兴趣标签: {analysis.get('interest_tags', [])[:3]}...")
            logger.info(f"[{self.name}] 结论: {analysis.get('summary', '')}")
            return analysis
        except json.JSONDecodeError as e:
            logger.error(f"[{self.name}] JSON 解析失败: {e}\n原始响应: {response[:200]}")
            return None

    def _mock_data(self) -> dict:
        """模拟数据（爬虫未就绪时使用）"""
        return {
            "platform": "mixed",
            "period": "last_7_days",
            "posts": [
                {
                    "platform": "weibo",
                    "content": "分享我的早起习惯，坚持一个月变化太大了",
                    "likes": 8420,
                    "comments": 312,
                    "reposts": 1560,
                    "topic": "个人成长",
                },
                {
                    "platform": "xiaohongshu",
                    "content": "咖啡店探店 | 这家隐藏小店真的绝了",
                    "likes": 12300,
                    "comments": 890,
                    "saves": 4200,
                    "topic": "生活方式",
                },
                {
                    "platform": "douyin",
                    "content": "3分钟学会这个职场沟通技巧",
                    "plays": 450000,
                    "likes": 23000,
                    "comments": 1800,
                    "topic": "职场技能",
                },
                {
                    "platform": "weibo",
                    "content": "今天又被领导夸了，分享我的工作方法",
                    "likes": 6800,
                    "comments": 520,
                    "reposts": 980,
                    "topic": "职场",
                },
            ],
        }
