r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\migrations\versions\20260407_123456_add_seed_users.py
@Author  : 封旭清
@Date    : 2026-04-07 12:34:56
@Desc    : 种子用户数据迁移脚本，包含幂等性检查和环境控制。

Revision ID: 20260407_123456_add_seed_users
Revises: 45675663a15c
Create Date: 2026-04-07 12:34:56.000000

使用方法:
    # 执行迁移（含种子数据插入，APP_ENV=development 时生效）
    alembic upgrade head
    
    # 强制指定环境执行
    APP_ENV=testing alembic upgrade head
    
    # 回滚迁移（删除种子数据）
    alembic downgrade -1
    
    # 重复执行不会报错，也不会插入重复数据
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
import os

# ============================================================
# Migration 版本标识
# ============================================================
# 当前迁移的版本 ID（唯一标识）
revision: str = '20260407_123456_add_seed_users'
# 依赖的上一个迁移版本（基于最新的 init_tables 迁移）
down_revision: Union[str, Sequence[str], None] = '45675663a15c'
# 分支标签（用于多分支场景，此处为 None）
branch_labels: Union[str, Sequence[str], None] = None
# 依赖的特殊迁移（此处为 None）
depends_on: Union[str, Sequence[str], None] = None


# ============================================================
# 种子数据定义
# ============================================================
# 预定义的测试用户数据，硬编码在迁移脚本中
SEED_USERS = [
    {
        "username": "admin",
        "email": "admin@example.com",
        "hashed_password": "fakehash_admin",
        "is_active": True
    },
    {
        "username": "alice",
        "email": "alice@example.com",
        "hashed_password": "fakehash_alice",
        "is_active": True
    },
    {
        "username": "bob",
        "email": "bob@example.com",
        "hashed_password": "fakehash_bob",
        "is_active": False
    },
]


def upgrade() -> None:
    """
    升级函数：创建 users 表并插入种子用户数据
    
    幂等性实现：
        1. 使用 CREATE TABLE IF NOT EXISTS 确保表不存在时不报错
        2. 插入前通过 SELECT 检查 username 是否已存在
        3. 只有当记录不存在时才执行 INSERT
        
    环境控制：
        - APP_ENV=production 时跳过所有数据插入操作
        - 仅在 development 或 testing 环境下执行种子数据插入
        - 默认为 development 环境
    """
    
    # ============================================================
    # 步骤 1：创建 users 表（使用 IF NOT EXISTS 实现幂等）
    # ============================================================
    # 注意：MySQL 的 CREATE TABLE IF NOT EXISTS 需要使用特定语法
    # 这里我们使用 op.execute() 执行原生 SQL
    op.execute("""
        CREATE TABLE IF NOT EXISTS `users` (
            `id` BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
            `username` VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名，用于登录',
            `email` VARCHAR(255) NOT NULL COMMENT '邮箱地址',
            `hashed_password` VARCHAR(255) NOT NULL COMMENT '密码哈希值',
            `is_active` TINYINT(1) DEFAULT 1 COMMENT '账号是否启用',
            `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
            `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
            INDEX `idx_username` (`username`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    
    # ============================================================
    # 步骤 2：环境检查
    # ============================================================
    # 获取当前运行环境，默认为 development
    # 生产环境（production）跳过所有种子数据插入
    app_env = os.getenv('APP_ENV', 'development').lower()
    
    if app_env == 'production':
        print(f"[Seed Data] Skipped: APP_ENV={app_env} (production environment)")
        return
    
    print(f"[Seed Data] Starting seed insertion: APP_ENV={app_env}")
    
    # ============================================================
    # 步骤 3：批量插入种子数据（幂等操作）
    # ============================================================
    # 对每一条种子数据执行插入前检查，确保幂等性
    # 使用 MySQL 的 INSERT ... WHERE NOT EXISTS 模式
    # 注意：数据硬编码在脚本中，使用 f-string 安全拼接
    for user in SEED_USERS:
        username = user["username"]
        email = user["email"]
        hashed_password = user["hashed_password"]
        is_active = 1 if user["is_active"] else 0
        
        op.execute(sa.text(f"""
            INSERT INTO `users` (`username`, `email`, `hashed_password`, `is_active`)
            SELECT 
                '{username}',
                '{email}',
                '{hashed_password}',
                {is_active}
            WHERE NOT EXISTS (
                SELECT 1 FROM `users` WHERE `username` = '{username}'
            )
        """))
    
    print(f"[Seed Data] Seed insertion completed: {len(SEED_USERS)} user(s) processed")


def downgrade() -> None:
    """
    回滚函数：删除种子用户数据
    
    幂等性实现：
        1. 使用 DELETE FROM ... WHERE IN (...) 一次性删除
        2. 如果记录不存在，DELETE 操作不会报错（0 rows affected）
        
    注意：
        - 仅删除我们插入的种子数据，不影响其他用户
        - 使用 username 列表进行精确匹配
    """
    
    # ============================================================
    # 步骤 1：获取所有需要删除的 username
    # ============================================================
    usernames = [user["username"] for user in SEED_USERS]
    
    # ============================================================
    # 步骤 2：构建 IN 子句的参数化查询
    # ============================================================
    # 将 username 列表转换为 MySQL 格式的字符串
    # 例如: "'admin', 'alice', 'bob'"
    username_values = ", ".join([f"'{name}'" for name in usernames])
    
    # ============================================================
    # 步骤 3：执行删除操作
    # ============================================================
    # 使用原生 SQL 一次性删除所有匹配的种子数据
    op.execute(sa.text(f"""
        DELETE FROM `users` WHERE `username` IN ({username_values})
    """))
    
    print(f"[Seed Data] Seed data removed: {len(usernames)} user(s)")
