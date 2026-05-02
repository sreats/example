"""
内容创作 Agent
职责：根据分析结果自动生成适配各平台调性的内容，记录发布计划
"""

import json
from datetime import datetime
from agents.base_agent import BaseAgent
from config.settings import settings
from utils.logger import logger


SYSTEM_PROMPT = """你是一名顶级社交媒体内容创作者，擅长为不同平台创作高互动内容。

各平台风格要求：
- 微博：简洁有力，150字以内，带1-3个话题标签，引发情绪共鸣
- 小红书：种草风格，分段清晰，多用emoji，生活化场景，800字以内
- 抖音：短视频脚本，包含"前3秒钩子 + 主体内容 + 结尾引导"三段结构

输出格式严格为 JSON，不要有任何其他文字：
{
  "contents": [
    {
      "platform": "weibo",
      "title": "标题（小红书/抖音用）",
      "body": "正文内容",
      "tags": ["话题标签1", "话题标签2"],
      "scheduled_time": "HH:MM",
      "content_type": "text|image|video_script"
    }
  ]
}"""


class ContentAgent(BaseAgent):
    name = "ContentAgent"

    async def run(self):
        logger.info(f"[{self.name}] 开始生成内容...")

        # 从记忆层获取分析结果和活动策划
        analysis = self.memory.get_latest_analysis()
        campaign = self.memory.get_latest_campaign()

        if not analysis:
            logger.warning(f"[{self.name}] 无分析数据，使用默认方向")
            directions = {p: ["热门话题", "生活分享", "技能干货"] for p in settings.PLATFORMS}
            best_times = {"weibo": "12:00", "xiaohongshu": "19:00", "douyin": "18:30"}
            tags = ["生活", "成长", "分享"]
        else:
            directions = analysis.get("content_directions", {})
            best_times = analysis.get("best_post_times", {})
            tags = analysis.get("interest_tags", [])

        campaign_info = ""
        if campaign:
            campaign_info = f"\n\n当前活动方案：{json.dumps(campaign, ensure_ascii=False)}"

        user_message = f"""请根据以下内容方向，为每个平台各创作 1 篇高质量内容：

内容方向：
{json.dumps(directions, ensure_ascii=False, indent=2)}

用户兴趣标签：{', '.join(tags[:5])}

各平台最佳发布时间：
{json.dumps(best_times, ensure_ascii=False)}
{campaign_info}

平台风格要求：
{json.dumps(settings.CONTENT_STYLES, ensure_ascii=False, indent=2)}

请严格按照 JSON 格式输出。"""

        response = self.call_claude(SYSTEM_PROMPT, user_message)

        try:
            clean = response.strip().strip("```json").strip("```").strip()
            result = json.loads(clean)
            contents = result.get("contents", [])

            for content in contents:
                content["created_at"] = datetime.now().isoformat()
                content["status"] = "scheduled"
                self.memory.add_published_content(content)
                logger.info(
                    f"[{self.name}] 已生成 [{content['platform']}] 内容 | "
                    f"计划发布: {content.get('scheduled_time', 'N/A')}"
                )

            logger.info(f"[{self.name}] 本次共生成 {len(contents)} 条内容")
            return contents
        except json.JSONDecodeError as e:
            logger.error(f"[{self.name}] JSON 解析失败: {e}")
            return []
