r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\migrations\versions\20260408_seed_data.py
@Author  : 封旭清
@Date    : 2026-04-08 00:00:00
@Desc    : 全表种子数据迁移脚本，包含 devices、books、pending_books、admins、search_logs。

Revision ID: 20260408_seed_data
Revises: 20260407_123456_add_seed_users
Create Date: 2026-04-08 00:00:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
import os

revision: str = '20260408_seed_data'
down_revision: Union[str, Sequence[str], None] = '20260407_123456_add_seed_users'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ============================================================
# 种子数据定义
# ============================================================

SEED_DEVICES = [
    {"device_id": "uuid-device-001", "os_type": "Android 12", "browser_type": "Chrome 120"},
    {"device_id": "uuid-device-002", "os_type": "Android 13", "browser_type": "Chrome 121"},
    {"device_id": "uuid-device-003", "os_type": "Android 11", "browser_type": "Chrome 119"},
]

SEED_BOOKS = [
    {
        "isbn": "9787115545381",
        "title": "深度学习",
        "author": "Ian Goodfellow",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s33984888.jpg",
        "category": "计算机/深度学习",
        "location": "A区-3层-05架",
        "publisher": "人民邮电出版社",
        "publish_date": "2021-08-01",
    },
    {
        "isbn": "9787111699872",
        "title": "Python编程：从入门到实践",
        "author": "Eric Matthes",
        "cover_url": "https://img9.doubanio.com/view/subject/l/public/s29851605.jpg",
        "category": "计算机/Python",
        "location": "A区-2层-03架",
        "publisher": "人民邮电出版社",
        "publish_date": "2020-11-01",
    },
    {
        "isbn": "9787302525187",
        "title": "机器学习",
        "author": "周志华",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s29342096.jpg",
        "category": "计算机/机器学习",
        "location": "A区-3层-01架",
        "publisher": "清华大学出版社",
        "publish_date": "2016-01-01",
    },
    {
        "isbn": "9787115430785",
        "title": "算法图解",
        "author": "Aditya Bhargava",
        "cover_url": "https://img9.doubanio.com/view/subject/l/public/s29306799.jpg",
        "category": "计算机/算法",
        "location": "A区-4层-02架",
        "publisher": "人民邮电出版社",
        "publish_date": "2017-03-01",
    },
    {
        "isbn": "9787111611300",
        "title": "流畅的Python",
        "author": "Luciano Ramalho",
        "cover_url": "https://img2.doubanio.com/view/subject/l/public/s29994232.jpg",
        "category": "计算机/Python",
        "location": "A区-2层-04架",
        "publisher": "人民邮电出版社",
        "publish_date": "2019-01-01",
    },
]

SEED_PENDING_BOOKS = [
    {
        "title": "深海学习",
        "author": "未知作者",
        "isbn": None,
        "category": "未知",
        "status": "pending",
        "search_keyword": "深X学X",
    },
    {
        "title": "星际编程指南",
        "author": "AI虚拟",
        "isbn": None,
        "category": "科幻",
        "status": "pending",
        "search_keyword": "星际XX",
    },
]

SEED_ADMINS = [
    {
        "username": "admin",
        "password_hash": "$2b$12$hbVbRCstnHDXA0Cmcqi/3OckMg/RfiuQ9KVW6FyWbDSMxp2svFm02",
        "nickname": "超级管理员",
        "role": "admin",
        "is_active": True,
    },
    {
        "username": "manager_liu",
        "password_hash": "$2b$12$hbVbRCstnHDXA0Cmcqi/3OckMg/RfiuQ9KVW6FyWbDSMxp2svFm02",
        "nickname": "刘经理",
        "role": "manager",
        "is_active": True,
    },
    {
        "username": "qc_zhang",
        "password_hash": "$2b$12$hbVbRCstnHDXA0Cmcqi/3OckMg/RfiuQ9KVW6FyWbDSMxp2svFm02",
        "nickname": "张质控",
        "role": "qc",
        "is_active": True,
    },
]

SEED_SEARCH_LOGS = [
    {"device_id": "uuid-device-001", "search_keyword": "深度学习", "result_type": "exact", "is_success": True},
    {"device_id": "uuid-device-001", "search_keyword": "Python", "result_type": "exact", "is_success": True},
    {"device_id": "uuid-device-002", "search_keyword": "机器学", "result_type": "fuzzy", "is_success": True},
    {"device_id": "uuid-device-002", "search_keyword": "深X学X", "result_type": "llm", "is_success": False},
    {"device_id": "uuid-device-003", "search_keyword": "算法", "result_type": "exact", "is_success": True},
]


def upgrade() -> None:
    """插入各表种子数据"""
    app_env = os.getenv('APP_ENV', 'development').lower()
    
    if app_env == 'production':
        print("[Seed Data] Skipped: production environment")
        return
    
    print(f"[Seed Data] Starting: APP_ENV={app_env}")
    
    # devices
    for d in SEED_DEVICES:
        op.execute(sa.text(f"""
            INSERT INTO `devices` (`device_id`, `os_type`, `browser_type`)
            SELECT '{d['device_id']}', '{d['os_type']}', '{d['browser_type']}'
            WHERE NOT EXISTS (SELECT 1 FROM `devices` WHERE `device_id` = '{d['device_id']}')
        """))
    
    # books
    for b in SEED_BOOKS:
        op.execute(sa.text(f"""
            INSERT INTO `books` (`isbn`, `title`, `author`, `cover_url`, `category`, `location`, `publisher`, `publish_date`)
            SELECT '{b['isbn']}', '{b['title']}', '{b['author']}', '{b['cover_url']}', 
                   '{b['category']}', '{b['location']}', '{b['publisher']}', '{b['publish_date']}'
            WHERE NOT EXISTS (SELECT 1 FROM `books` WHERE `isbn` = '{b['isbn']}')
        """))
    
    # pending_books
    for p in SEED_PENDING_BOOKS:
        isbn_val = f"'{p['isbn']}'" if p['isbn'] else "NULL"
        op.execute(sa.text(f"""
            INSERT INTO `pending_books` (`title`, `author`, `isbn`, `category`, `status`, `search_keyword`, `device_id`)
            SELECT '{p['title']}', '{p['author']}', {isbn_val}, '{p['category']}', 
                   '{p['status']}', '{p['search_keyword']}', 'uuid-device-001'
            WHERE NOT EXISTS (SELECT 1 FROM `pending_books` WHERE `title` = '{p['title']}')
        """))
    
    # admins
    for a in SEED_ADMINS:
        is_active = 1 if a['is_active'] else 0
        op.execute(sa.text(f"""
            INSERT INTO `admins` (`username`, `password_hash`, `nickname`, `role`, `is_active`)
            SELECT '{a['username']}', '{a['password_hash']}', '{a['nickname']}', '{a['role']}', {is_active}
            WHERE NOT EXISTS (SELECT 1 FROM `admins` WHERE `username` = '{a['username']}')
        """))
    
    # search_logs
    for s in SEED_SEARCH_LOGS:
        is_success = 1 if s['is_success'] else 0
        op.execute(sa.text(f"""
            INSERT INTO `search_logs` (`device_id`, `search_keyword`, `result_type`, `is_success`)
            SELECT '{s['device_id']}', '{s['search_keyword']}', '{s['result_type']}', {is_success}
            WHERE NOT EXISTS (
                SELECT 1 FROM `search_logs` 
                WHERE `device_id` = '{s['device_id']}' 
                  AND `search_keyword` = '{s['search_keyword']}'
                  AND `id` IN (SELECT MAX(id) FROM search_logs GROUP BY device_id, search_keyword HAVING COUNT(*) = 1)
            )
        """))
    
    print("[Seed Data] All seed data inserted")


def downgrade() -> None:
    """删除种子数据"""
    for d in SEED_DEVICES:
        op.execute(sa.text(f"DELETE FROM `devices` WHERE `device_id` = '{d['device_id']}'"))
    
    for b in SEED_BOOKS:
        op.execute(sa.text(f"DELETE FROM `books` WHERE `isbn` = '{b['isbn']}'"))
    
    for p in SEED_PENDING_BOOKS:
        op.execute(sa.text(f"DELETE FROM `pending_books` WHERE `title` = '{p['title']}'"))
    
    for a in SEED_ADMINS:
        op.execute(sa.text(f"DELETE FROM `admins` WHERE `username` = '{a['username']}'"))
    
    for s in SEED_SEARCH_LOGS:
        op.execute(sa.text(f"DELETE FROM `search_logs` WHERE `device_id` = '{s['device_id']}' AND `search_keyword` = '{s['search_keyword']}'"))
    
    print("[Seed Data] All seed data removed")
