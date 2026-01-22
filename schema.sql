-- ============================================================================
-- 气温服务系统数据库 Schema 参考文档
-- ============================================================================
-- 注意：此文件仅作为数据库结构参考文档
-- 实际数据库初始化由 Django Migrations 自动完成
-- 
-- Django 迁移文件位置：
--   - backend/apps/users/migrations/
--   - backend/apps/weather/migrations/
--
-- 运行迁移命令：python manage.py migrate
-- ============================================================================

-- Database: weather_service

CREATE DATABASE IF NOT EXISTS weather_service DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE weather_service;

-- 用户表
CREATE TABLE IF NOT EXISTS users_user (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(150) NOT NULL UNIQUE,
    password VARCHAR(128) NOT NULL,
    email VARCHAR(254),
    is_admin BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    last_login DATETIME(6),
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
    INDEX idx_username (username),
    INDEX idx_is_admin (is_admin)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 城市表
CREATE TABLE IF NOT EXISTS weather_city (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    code VARCHAR(20) NOT NULL UNIQUE COMMENT '城市编码，用于爬虫',
    province VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_name (name),
    INDEX idx_code (code),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 天气数据表
CREATE TABLE IF NOT EXISTS weather_weatherdata (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    city_id BIGINT NOT NULL,
    forecast_date DATE NOT NULL,
    temp_high DECIMAL(5,2) COMMENT '最高温度',
    temp_low DECIMAL(5,2) COMMENT '最低温度',
    weather_desc VARCHAR(50) COMMENT '天气描述，如晴、多云',
    wind_direction VARCHAR(20) COMMENT '风向',
    wind_level VARCHAR(20) COMMENT '风力等级',
    humidity INT COMMENT '湿度百分比',
    crawled_at DATETIME(6) COMMENT '爬取时间',
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    FOREIGN KEY (city_id) REFERENCES weather_city(id) ON DELETE CASCADE,
    UNIQUE KEY uk_city_date (city_id, forecast_date),
    INDEX idx_forecast_date (forecast_date),
    INDEX idx_crawled_at (crawled_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 查询日志表
CREATE TABLE IF NOT EXISTS weather_querylog (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT,
    city_id BIGINT NOT NULL,
    query_date DATE NOT NULL,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    FOREIGN KEY (user_id) REFERENCES users_user(id) ON DELETE SET NULL,
    FOREIGN KEY (city_id) REFERENCES weather_city(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_city_id (city_id),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 爬虫日志表
CREATE TABLE IF NOT EXISTS weather_crawllog (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    status VARCHAR(20) NOT NULL COMMENT 'running/success/failed',
    success_count INT DEFAULT 0,
    fail_count INT DEFAULT 0,
    error_message TEXT,
    started_at DATETIME(6),
    finished_at DATETIME(6),
    created_at DATETIME(6) DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_status (status),
    INDEX idx_started_at (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 初始化管理员账号会由 Django 自动创建，这里不再插入
-- 使用 docker-compose 启动时会自动创建 admin/admin123 账号

-- 初始化常用城市
INSERT INTO weather_city (name, code, province, is_active) VALUES
('北京', '101010100', '北京', TRUE),
('上海', '101020100', '上海', TRUE),
('广州', '101280101', '广东', TRUE),
('深圳', '101280601', '广东', TRUE),
('杭州', '101210101', '浙江', TRUE),
('成都', '101270101', '四川', TRUE),
('武汉', '101200101', '湖北', TRUE),
('西安', '101110101', '陕西', TRUE),
('南京', '101190101', '江苏', TRUE),
('重庆', '101040100', '重庆', TRUE)
ON DUPLICATE KEY UPDATE name=name;
