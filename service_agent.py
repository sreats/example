"""
客服互动 Agent
职责：监听评论与私信，自动回复常见问题，对高价值用户触发人工介入提醒
"""

import json
from datetime import datetime
from agents.base_agent import BaseAgent
from utils.logger import logger


SYSTEM_PROMPT = """你是一名专业的社交媒体客服运营，风格亲切自然、回复简洁有温度。

你的任务：
1. 判断每条互动的类型（问题咨询/正面评价/负面反馈/垃圾信息/高价值用户）
2. 对可自动回复的内容生成回复（100字以内）
3. 识别高价值用户（粉丝数>1万、蓝V认证、KOL/媒体）并标记需人工介入

输出格式严格为 JSON，不要有任何其他文字：
{
  "processed": [
    {
      "interaction_id": "原始ID",
      "type": "question|praise|complaint|spam|vip",
      "auto_reply": "回复内容（spam/vip类型填null）",
      "need_human": true/false,
      "reason": "需要人工介入的原因（仅 need_human=true 时填写）",
      "priority": "high|medium|low"
    }
  ],
  "stats": {
    "total": 0,
    "auto_replied": 0,
    "need_human": 0,
    "spam_filtered": 0
  }
}"""


class ServiceAgent(BaseAgent):
    name = "ServiceAgent"

    async def run(self):
        logger.info(f"[{self.name}] 开始处理互动消息...")

        interactions = self.memory.get_pending_interactions()
        if not interactions:
            logger.info(f"[{self.name}] 暂无待处理互动，使用模拟数据")
            interactions = self._mock_interactions()

        if not interactions:
            logger.info(f"[{self.name}] 无互动消息，跳过")
            return

        user_message = f"""请处理以下社交媒体互动消息：

{json.dumps(interactions, ensure_ascii=False, indent=2)}

注意：
- 回复语气自然、亲切，不要像机器人
- 对投诉类消息要表示理解和歉意
- 对高价值用户（粉丝>1万、认证账号）标记 need_human=true
- 明显垃圾信息直接标记 spam，不回复

请严格按照 JSON 格式输出。"""

        response = self.call_claude(SYSTEM_PROMPT, user_message)

        try:
            clean = response.strip().strip("```json").strip("```").strip()
            result = json.loads(clean)
            processed = result.get("processed", [])
            stats = result.get("stats", {})

            # 处理需要人工介入的消息
            vip_alerts = [p for p in processed if p.get("need_human")]
            for alert in vip_alerts:
                alert["alerted_at"] = datetime.now().isoformat()
                self.memory.add_vip_alert(alert)

            # 清空已处理的互动队列
            self.memory.set_pending_interactions([])

            logger.info(
                f"[{self.name}] 处理完成 | "
                f"总计: {stats.get('total', len(processed))} | "
                f"自动回复: {stats.get('auto_replied', 0)} | "
                f"人工介入: {stats.get('need_human', len(vip_alerts))} | "
                f"过滤垃圾: {stats.get('spam_filtered', 0)}"
            )

            if vip_alerts:
                logger.warning(
                    f"[{self.name}] ⚠️  {len(vip_alerts)} 条消息需要人工处理！"
                    f"请检查 VIP 提醒队列。"
                )

            return result
        except json.JSONDecodeError as e:
            logger.error(f"[{self.name}] JSON 解析失败: {e}")
            return None

    def _mock_interactions(self) -> list:
        """模拟互动数据"""
        return [
            {
                "id": "wb_001",
                "platform": "weibo",
                "user": "普通用户A",
                "user_followers": 230,
                "content": "这个方法真的有用吗？我试了没啥效果",
                "type": "comment",
            },
            {
                "id": "xhs_001",
                "platform": "xiaohongshu",
                "user": "生活博主_小美",
                "user_followers": 45000,
                "verified": True,
                "content": "内容太棒了！想合作一下，怎么联系？",
                "type": "comment",
            },
            {
                "id": "wb_002",
                "platform": "weibo",
                "user": "路人乙",
                "user_followers": 88,
                "content": "广告！取关了",
                "type": "comment",
            },
            {
                "id": "dy_001",
                "platform": "douyin",
                "user": "粉丝用户C",
                "user_followers": 150,
                "content": "太有帮助了，一直都在看你的视频",
                "type": "comment",
            },
        ]
