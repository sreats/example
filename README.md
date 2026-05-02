# SocialMind — 社交媒体多 Agent 协同运营系统

## 项目结构

```
socialmind/
├── main.py                  # 主入口，启动调度系统
├── config/
│   └── settings.py          # 全局配置（API Key、平台参数等）
├── memory/
│   └── shared_memory.py     # 共享记忆层，Agent 间上下文同步
├── agents/
│   ├── base_agent.py        # Agent 基类
│   ├── analyst_agent.py     # 数据分析 Agent
│   ├── content_agent.py     # 内容创作 Agent
│   ├── campaign_agent.py    # 活动策划 Agent
│   └── service_agent.py     # 客服互动 Agent
├── crawler/
│   ├── base_crawler.py      # 爬虫基类
│   ├── weibo_crawler.py     # 微博爬虫
│   ├── xiaohongshu_crawler.py # 小红书爬虫
│   └── douyin_crawler.py    # 抖音爬虫
├── scheduler/
│   └── task_scheduler.py    # 定时调度系统
└── utils/
    └── logger.py            # 日志工具
```

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 填入你的 ANTHROPIC_API_KEY
```

### 3. 启动系统
```bash
python main.py
```

## 核心流程
数据采集 → 兴趣分析 → 内容生成 → 定时发布 → 互动监听 → 自动回复 → 再分析（闭环）
