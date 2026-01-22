# 气温服务 Web 系统

基于 Django 开发的气温查询服务系统，支持从中国天气网爬取天气预报数据，用户可通过浏览器查询指定城市指定日期的气温信息。

## How to Run

### 使用 Docker Compose（推荐）

```bash
# 1. 进入项目目录
cd label-00315

# 2. 启动所有服务
docker-compose up --build -d

# 3. 查看服务状态
docker-compose ps

# 4. 查看日志
docker-compose logs -f backend
```

### 本地开发环境

```bash
# 1. 创建虚拟环境
cd label-00315/backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置数据库
# 需要先启动 MySQL 并创建数据库：
# CREATE DATABASE weather_service DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# 4. 运行数据库迁移（自动创建所有表和初始数据）
python manage.py migrate

# 5. 创建管理员账号
python manage.py createsuperuser

# 6. 启动开发服务器
python manage.py runserver 0.0.0.0:8000

# 7. （可选）启动 Celery Worker 和 Beat
celery -A config worker -l info
celery -A config beat -l info
```

## Services

| 服务 | 端口 | 说明 |
|------|------|------|
| 用户端 | 8081 | 天气查询页面 |
| 管理后台 | 8081/admin/ | 管理员登录入口 |
| MySQL | 3306 | 数据库服务 |
| Redis | 6379 | Celery 消息队列 |

## 测试账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |

## 城市编码参考

添加城市时需要填写城市编码，编码来源于中国天气网。以下是常用城市编码：

| 城市 | 编码 | 省份 |
|------|------|------|
| 北京 | 101010100 | 北京 |
| 上海 | 101020100 | 上海 |
| 广州 | 101280101 | 广东 |
| 深圳 | 101280601 | 广东 |
| 杭州 | 101210101 | 浙江 |
| 成都 | 101270101 | 四川 |
| 武汉 | 101200101 | 湖北 |
| 西安 | 101110101 | 陕西 |
| 南京 | 101190101 | 江苏 |
| 重庆 | 101040100 | 重庆 |
| 天津 | 101030100 | 天津 |
| 苏州 | 101190401 | 江苏 |
| 长沙 | 101250101 | 湖南 |
| 郑州 | 101180101 | 河南 |
| 青岛 | 101120201 | 山东 |
| 大连 | 101070201 | 辽宁 |
| 厦门 | 101230201 | 福建 |
| 昆明 | 101290101 | 云南 |
| 哈尔滨 | 101050101 | 黑龙江 |
| 沈阳 | 101070101 | 辽宁 |

更多城市编码可访问 [中国天气网](http://www.weather.com.cn/) 查询。

## 题目内容

用 Django 写一个气温服务 Web 系统：
- 系统从天气预报网站爬取天气预报温度
- 用户通过浏览器查询某天的气温

## 访问地址

- 用户端首页：http://localhost:8081/
- 管理后台：http://localhost:8081/admin/login/

## 功能特性

### 用户端
- 🌡️ 查询指定城市指定日期的天气
- 📅 查看一周天气预报
- 🏙️ 支持全国主要城市

### 管理后台
- 📊 仪表盘数据统计
- 🏙️ 城市管理（增删改查）
- 🌤️ 天气数据管理
- 🔄 手动触发爬虫
- 📝 查询日志记录
- 🤖 爬虫执行日志

### 技术特性
- ⏰ 定时爬取（每6小时自动更新）
- 🔒 管理员认证
- 📝 操作日志记录
- ⚠️ 全局异常处理
- ✅ 参数校验

## 项目结构

```
label-00315/
├── backend/                    # Django 后端
│   ├── config/                 # 项目配置
│   │   ├── settings.py        # Django 设置
│   │   ├── urls.py            # URL 路由
│   │   ├── wsgi.py            # WSGI 配置
│   │   └── celery.py          # Celery 配置
│   ├── apps/
│   │   ├── common/            # 公共模块
│   │   │   ├── middleware.py  # 中间件
│   │   │   ├── response.py    # 统一响应
│   │   │   └── validators.py  # 参数校验
│   │   ├── users/             # 用户模块
│   │   │   ├── models.py      # 用户模型
│   │   │   ├── views.py       # 认证视图
│   │   │   └── urls.py        # 路由配置
│   │   └── weather/           # 天气模块
│   │       ├── models.py      # 数据模型
│   │       ├── services.py    # 业务逻辑
│   │       ├── crawler.py     # 爬虫模块
│   │       ├── views.py       # 用户端视图
│   │       ├── api_views.py   # API 视图
│   │       ├── admin_views.py # 管理端视图
│   │       └── tasks.py       # Celery 任务
│   ├── templates/             # 模板文件
│   ├── static/                # 静态文件
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile
├── docs/
│   └── project_design.md      # 项目设计文档
├── docker-compose.yml
├── schema.sql                 # 数据库结构参考文档
├── .gitignore
└── README.md
```

## 技术栈

- **后端框架**: Django 4.2
- **数据库**: MySQL 8.0
- **缓存/队列**: Redis 7
- **定时任务**: Celery + Celery Beat
- **爬虫**: requests + BeautifulSoup4
- **前端**: Bootstrap 5 + jQuery
- **容器化**: Docker + Docker Compose

## 数据来源

天气数据来源于 [中国天气网](http://www.weather.com.cn/)，通过爬虫定时获取7天天气预报。

## License

MIT License
