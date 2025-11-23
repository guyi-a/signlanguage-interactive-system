-- 智能手语学习系统数据库初始化脚本

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS signlanguage_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE signlanguage_db;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 学习进度表
CREATE TABLE IF NOT EXISTS learning_progress (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    vocabulary_count INT DEFAULT 0 COMMENT '已掌握词汇数',
    sentence_count INT DEFAULT 0 COMMENT '已掌握句子数',
    scene_count INT DEFAULT 0 COMMENT '完成场景数',
    last_learned_at TIMESTAMP NULL COMMENT '最后学习时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学习进度表';

-- 错误记录表
CREATE TABLE IF NOT EXISTS error_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    gesture_type VARCHAR(20) COMMENT '手势类型：vocabulary/sentence/scene',
    gesture_content VARCHAR(100) COMMENT '手势内容',
    error_description TEXT COMMENT '错误描述',
    practice_count INT DEFAULT 0 COMMENT '练习次数',
    last_corrected_at TIMESTAMP NULL COMMENT '最后纠正时间',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_id (user_id),
    INDEX idx_gesture_type (gesture_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='错误记录表';

-- 对话记录表（用于AI对话记忆）
CREATE TABLE IF NOT EXISTS dialogue_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL COMMENT '用户ID',
    session_id VARCHAR(50) NOT NULL COMMENT '会话ID',
    user_input TEXT COMMENT '用户输入（手语语义）',
    ai_response TEXT COMMENT 'AI回应',
    scene_type VARCHAR(20) COMMENT '场景类型',
    accuracy FLOAT COMMENT '识别准确率',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_session (session_id),
    INDEX idx_user_scene (user_id, scene_type),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话记录表';

-- 标准手势表
CREATE TABLE IF NOT EXISTS standard_gestures (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) UNIQUE NOT NULL COMMENT '手势名称',
    category VARCHAR(20) COMMENT '分类：alphabet/vocabulary/sentence',
    landmarks JSON COMMENT '21个关键点坐标',
    thresholds JSON COMMENT '每个关键点的偏差阈值',
    point_names JSON COMMENT '关键点名称',
    suggestions JSON COMMENT '矫正建议',
    description TEXT COMMENT '手势描述',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_name (name),
    INDEX idx_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='标准手势表';

