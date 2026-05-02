"""
活动策划 Agent
职责：结合热点趋势与历史数据，自动输出活动方案并拆解执行任务清单
"""

import json
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent
from utils.logger import logger


SYSTEM_PROMPT = """你是一名经验丰富的社交媒体活动策划专家，擅长结合热点设计高传播活动。

你需要：
1. 基于当前用户兴趣和平台数据，设计一个可执行的运营活动
2. 活动周期：7天
3. 拆解为每日执行任务

输出格式严格为 JSON，不要有任何其他文字：
{
  "campaign_name": "活动名称",
  "theme": "活动主题",
  "goal": "核心目标（如：涨粉500、互动率提升20%）",
  "duration_days": 7,
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "platforms": ["weibo", "xiaohongshu", "douyin"],
  "daily_tasks": [
    {
      "day": 1,
      "date": "YYYY-MM-DD",
      "tasks": [
        {
          "platform": "weibo",
          "action": "具体执行动作",
          "content_hint": "内容方向提示",
          "priority": "high|medium|low"
        }
      ]
    }
  ],
  "kpi": {
    "target_followers": 500,
    "target_engagement_rate": "5%",
    "target_impressions": 100000
  }
}"""


class CampaignAgent(BaseAgent):
    name = "CampaignAgent"

    async def run(self):
        logger.info(f"[{self.name}] 开始制定活动方案...")

        analysis = self.memory.get_latest_analysis()
        history = self.memory.get("analysis:history") or []

        today = datetime.now()
        start = today.strftime("%Y-%m-%d")
        end = (today + timedelta(days=6)).strftime("%Y-%m-%d")

        analysis_info = ""
        if analysis:
            analysis_info = f"""
最新分析结论：{analysis.get('summary', '')}
热门话题方向：{', '.join(analysis.get('interest_tags', [])[:5])}
内容方向建议：{json.dumps(analysis.get('content_directions', {}), ensure_ascii=False)}"""

        history_summary = ""
        if history:
            recent = history[-3:]
            history_summary = f"\n历史分析摘要（最近{len(recent)}次）：" + \
                " | ".join([h.get("summary", "") for h in recent if h.get("summary")])

        user_message = f"""请基于以下信息，制定一个为期7天的社交媒体运营活动方案：

活动时间：{start} 至 {end}
{analysis_info}
{history_summary}

要求：
- 活动主题要结合当前热点，有传播力
- 每日任务具体可执行
- 三个平台内容差异化，避免简单复制
- KPI 设置合理，适合个人运营者

请严格按照 JSON 格式输出。"""

        response = self.call_claude(SYSTEM_PROMPT, user_message)

        try:
            clean = response.strip().strip("```json").strip("```").strip()
            campaign = json.loads(clean)
            campaign["created_at"] = datetime.now().isoformat()
            self.memory.set_latest_campaign(campaign)
            logger.info(
                f"[{self.name}] 活动方案制定完成 | "
                f"主题: {campaign.get('campaign_name')} | "
                f"目标: {campaign.get('goal')}"
            )
            return campaign
        except json.JSONDecodeError as e:
            logger.error(f"[{self.name}] JSON 解析失败: {e}")
            return None
