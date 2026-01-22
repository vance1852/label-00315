# 气温服务 Web 系统 - 项目设计文档

## 1. 系统架构

```mermaid
flowchart TD
    subgraph 用户端
        A[浏览器] --> B[Django Web Server]
    end
    
    subgraph 后端服务
        B --> C[Views 视图层]
        C --> D[Services 服务层]
        D --> E[Models 数据层]
        D --> F[Crawler 爬虫模块]
    end
    
    subgraph 外部服务
        F --> G[天气预报网站]
    end
    
    subgraph 数据存储
        E --> H[(MySQL Database)]
    end
    
    subgraph 定时任务
        I[Celery Beat] --> F
    end
```

## 2. ER 图

```mermaid
erDiagram
    USER {
        int id PK
        string username UK
        string password
        string email
        boolean is_admin
        datetime created_at
        datetime updated_at
    }
    
    CITY {
        int id PK
        string name UK
        string code
        string province
        boolean is_active
        datetime created_at
    }
    
    WEATHER_DATA {
        int id PK
        int city_id FK
        date forecast_date
        float temp_high
        float temp_low
        string weather_desc
        string wind_direction
        string wind_level
        int humidity
        datetime crawled_at
        datetime created_at
    }
    
    QUERY_LOG {
        int id PK
        int user_id FK
        int city_id FK
        date query_date
        string ip_address
        datetime created_at
    }
    
    CRAWL_LOG {
        int id PK
        string status
        int success_count
        int fail_count
        text error_message
        datetime started_at
        datetime finished_at
    }
    
    USER ||--o{ QUERY_LOG : "creates"
    CITY ||--o{ WEATHER_DATA : "has"
    CITY ||--o{ QUERY_LOG : "queried"
```

## 3. 接口清单

### 3.1 用户端 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/` | 首页，气温查询页面 |
| GET | `/api/cities/` | 获取城市列表 |
| GET | `/api/weather/` | 查询指定城市指定日期气温 |
| GET | `/api/weather/week/` | 查询指定城市一周气温 |

### 3.2 管理后台 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/admin/login/` | 管理员登录页 |
| POST | `/admin/login/` | 管理员登录 |
| GET | `/admin/dashboard/` | 仪表盘 |
| GET | `/admin/cities/` | 城市管理 |
| POST | `/admin/cities/` | 添加城市 |
| PUT | `/admin/cities/<id>/` | 更新城市 |
| DELETE | `/admin/cities/<id>/` | 删除城市 |
| GET | `/admin/weather/` | 天气数据管理 |
| POST | `/admin/crawl/` | 手动触发爬虫 |
| GET | `/admin/logs/` | 查询日志 |
| GET | `/admin/crawl-logs/` | 爬虫日志 |

## 4. UI/UX 规范

### 4.1 色彩系统

| 用途 | 色值 | 说明 |
|------|------|------|
| 主色调 | `#1890ff` | 天空蓝，契合天气主题 |
| 成功色 | `#52c41a` | 绿色 |
| 警告色 | `#faad14` | 橙色 |
| 错误色 | `#ff4d4f` | 红色 |
| 背景色 | `#f0f2f5` | 浅灰背景 |
| 卡片背景 | `#ffffff` | 白色 |
| 文字主色 | `#262626` | 深灰 |
| 文字次色 | `#8c8c8c` | 中灰 |

### 4.2 字体规范

- 主字体：`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei'`
- 标题字号：24px / 20px / 16px
- 正文字号：14px
- 辅助字号：12px

### 4.3 间距规范

- 基础单位：8px
- 卡片内边距：24px
- 元素间距：16px
- 紧凑间距：8px

### 4.4 圆角规范

- 卡片圆角：8px
- 按钮圆角：4px
- 输入框圆角：4px

## 5. 技术选型

| 层级 | 技术 | 版本 |
|------|------|------|
| Web 框架 | Django | 4.2 |
| 数据库 | MySQL | 8.0 |
| 爬虫 | requests + BeautifulSoup | - |
| 定时任务 | Celery + Redis | - |
| 前端 | Bootstrap 5 + jQuery | - |
| 容器化 | Docker + Docker Compose | - |

## 6. 目录结构

```
label-00315/
├── backend/                    # Django 后端
│   ├── config/                 # 项目配置
│   ├── apps/
│   │   ├── weather/           # 天气模块
│   │   ├── users/             # 用户模块
│   │   └── common/            # 公共模块
│   ├── templates/             # 模板文件
│   ├── static/                # 静态文件
│   ├── manage.py
│   ├── requirements.txt
│   └── Dockerfile
├── docs/                       # 文档
├── docker-compose.yml
├── schema.sql
├── .gitignore
└── README.md
```
