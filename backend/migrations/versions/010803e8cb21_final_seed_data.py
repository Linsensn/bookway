"""final_seed_data

Revision ID: 010803e8cb21
Revises: b0cd81e22112
Create Date: 2026-05-05 02:41:39.131400

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
import os

# revision identifiers, used by Alembic.
revision: str = '010803e8cb21'
down_revision: Union[str, Sequence[str], None] = 'b0cd81e22112'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# 定义种子数据

# 123456 哈希值
HASH_123456 = "$2b$12$4vSMxnftmVaWStp22n/XLOhc/0FX3/09VJ4hCgRG6PqERLG3cG8oO"

SEED_CATEGORIES = [
    {"id": 1, "name": "计算机/深度学习"},
    {"id": 2, "name": "计算机/Python"},
    {"id": 3, "name": "计算机/机器学习"},
    {"id": 4, "name": "计算机/算法"},
    {"id": 5, "name": "科幻"},
    {"id": 6, "name": "未知"}
]

SEED_DEVICES = [
    {"id": 1, "device_id": "uuid-device-001", "os_type": "Android 12", "browser_type": "Chrome 120"},
    {"id": 2, "device_id": "uuid-device-002", "os_type": "iOS 16", "browser_type": "Safari 16"},
]

SEED_BOOKS = [
    {
        "isbn": "9787115545381", "title": "深度学习", "author": "Ian Goodfellow",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s33984888.jpg",
        "category_id": 1, "publisher": "人民邮电出版社", "publish_date": "2021-08-01",
    },
    {
        "isbn": "9787111699872", "title": "Python编程：从入门到实践", "author": "Eric Matthes",
        "cover_url": "https://img9.doubanio.com/view/subject/l/public/s29851605.jpg",
        "category_id": 2, "publisher": "人民邮电出版社", "publish_date": "2020-11-01",
    },
    
    {
        "isbn": "9787302423287", "title": "机器学习（西瓜书）", "author": "周志华",
        "cover_url": "https://img3.doubanio.com/view/subject/l/public/s28565261.jpg",
        "category_id": 3, "publisher": "清华大学出版社", "publish_date": "2016-01-01",
    },
    {
        "isbn": "9787111358045", "title": "算法导论（原书第3版）", "author": "Thomas H.Cormen",
        "cover_url": "https://img2.doubanio.com/view/subject/l/public/s25595933.jpg",
        "category_id": 4, "publisher": "机械工业出版社", "publish_date": "2012-12-01",
    },
    
    {
        "isbn": "9787115546081", "title": "动手学深度学习", "author": "阿斯顿·张 / 李沐",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s33800049.jpg",
        "category_id": 1, "publisher": "人民邮电出版社", "publish_date": "2021-02-01",
    },
    {
        "isbn": "9787115474261", "title": "Python核心编程（第3版）", "author": "Wesley Chun",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s29792088.jpg",
        "category_id": 2, "publisher": "人民邮电出版社", "publish_date": "2018-05-01",
    },

    {
        "isbn": "9787536692930", "title": "三体", "author": "刘慈欣",
        "cover_url": "https://img9.doubanio.com/view/subject/l/public/s2768378.jpg",
        "category_id": 5, "publisher": "重庆出版社", "publish_date": "2008-01-01",
    },
    {
        "isbn": "9787532790456", "title": "沙丘", "author": "弗兰克·赫伯特",
        "cover_url": "https://img1.doubanio.com/view/subject/l/public/s33842828.jpg",
        "category_id": 5, "publisher": "上海译文出版社", "publish_date": "2021-11-01",
    }
]

SEED_PENDING_BOOKS = [
    # 场景1: 只有书名，其他识别失败 (待处理)
    {
        "title": "深海学习", "author": "未知作者", "isbn": None,
        "category_id": 6, "status": "PENDING", "search_keyword": "深X学X",
        "device_id": "uuid-device-001", "publisher": None, "publish_date": None
    },
    # 场景2: 信息基本齐全，等待管理员审批入库
    {
        "title": "C++ Primer Plus", "author": "Stephen Prata", "isbn": "9787115535559",
        "category_id": 6, "status": "PENDING", "search_keyword": "C++ Primer",
        "device_id": "uuid-device-002", "publisher": "人民邮电出版社", "publish_date": "2020-07-01"
    },
    # 场景3: OCR识别出了乱码/无关书籍，已被管理员驳回
    {
        "title": "修仙狂徒在都市", "author": "网友A", "isbn": None,
        "category_id": 6, "status": "REJECTED", "search_keyword": "狂徒",
        "device_id": "uuid-device-001", "publisher": None, "publish_date": None
    },
    # 场景4: 已经审核通过的书籍 (历史记录)
    {
        "title": "银河帝国1：基地", "author": "艾萨克·阿西莫夫", "isbn": "9787539949422",
        "category_id": 5, "status": "APPROVED", "search_keyword": "银河帝国",
        "device_id": "uuid-device-002", "publisher": "江苏文艺出版社", "publish_date": "2012-03-01"
    },
    # 场景5: 用户通过拍照YOLO识别到的残缺信息
    {
        "title": "深入理解计算机...", "author": "Randal", "isbn": None,
        "category_id": 6, "status": "PENDING", "search_keyword": "深入理解",
        "device_id": "uuid-device-001", "publisher": None, "publish_date": None
    }
]

SEED_SEARCH_LOGS = [
    {"device_id": "uuid-device-001", "search_keyword": "深度学习", "result_type": "EXACT", "is_success": True},
    {"device_id": "uuid-device-002", "search_keyword": "深X学X", "result_type": "LLM", "is_success": False},
]

SEED_ADMINS = [
    {
        "username": "admin",
        "password_hash": HASH_123456,
        "nickname": "超级管理员",
        "role": "admin",
        "is_active": True,
    },
    {
        "username": "manager_liu",
        "password_hash": HASH_123456,
        "nickname": "刘经理",
        "role": "manager",
        "is_active": True,
    }
]

def upgrade() -> None:
    """Upgrade schema - 插入所有种子数据"""
    app_env = os.getenv('APP_ENV', 'development').lower()
    if app_env == 'production':
        print("[Seed Data] Skipped: production environment")
        return

    print(f"[Seed Data] Starting full seed insertion: APP_ENV={app_env}")

    # 插入分类 (Categories) - 最先插入，保证外键
    for c in SEED_CATEGORIES:
        op.execute(sa.text(f"""
            INSERT INTO `categories` (`id`, `name`)
            SELECT {c['id']}, '{c['name']}'
            WHERE NOT EXISTS (SELECT 1 FROM `categories` WHERE `id` = {c['id']})
        """))

    # 插入设备 (Devices)
    for d in SEED_DEVICES:
        op.execute(sa.text(f"""
            INSERT INTO `devices` (`id`, `device_id`, `os_type`, `browser_type`)
            SELECT {d['id']}, '{d['device_id']}', '{d['os_type']}', '{d['browser_type']}'
            WHERE NOT EXISTS (SELECT 1 FROM `devices` WHERE `device_id` = '{d['device_id']}')
        """))

    # 插入书籍 (Books)
    for b in SEED_BOOKS:
        op.execute(sa.text(f"""
            INSERT INTO `books` (`isbn`, `title`, `author`, `cover_url`, `category_id`, `publisher`, `publish_date`)
            SELECT '{b['isbn']}', '{b['title']}', '{b['author']}', '{b['cover_url']}', 
                   {b['category_id']}, '{b['publisher']}', '{b['publish_date']}'
            WHERE NOT EXISTS (SELECT 1 FROM `books` WHERE `isbn` = '{b['isbn']}')
        """))

    # 插入待审核书籍 (Pending Books)
    for p in SEED_PENDING_BOOKS:
        isbn_val = f"'{p['isbn']}'" if p['isbn'] else "NULL"
        publisher_val = f"'{p['publisher']}'" if p['publisher'] else "NULL"
        date_val = f"'{p['publish_date']}'" if p['publish_date'] else "NULL"
        
        op.execute(sa.text(f"""
            INSERT INTO `pending_books` (`title`, `author`, `isbn`, `category_id`, `status`, `search_keyword`, `device_id`, `publisher`, `publish_date`)
            SELECT '{p['title']}', '{p['author']}', {isbn_val}, {p['category_id']}, 
                   '{p['status']}', '{p['search_keyword']}', '{p['device_id']}', {publisher_val}, {date_val}
            WHERE NOT EXISTS (SELECT 1 FROM `pending_books` WHERE `title` = '{p['title']}')
        """))

    # 插入搜索日志 (Search Logs)
    for s in SEED_SEARCH_LOGS:
        is_success = 1 if s['is_success'] else 0
        op.execute(sa.text(f"""
            INSERT INTO `search_logs` (`device_id`, `search_keyword`, `result_type`, `is_success`)
            SELECT '{s['device_id']}', '{s['search_keyword']}', '{s['result_type']}', {is_success}
            WHERE NOT EXISTS (
                SELECT 1 FROM `search_logs` 
                WHERE `device_id` = '{s['device_id']}' AND `search_keyword` = '{s['search_keyword']}'
            )
        """))

    # 插入管理员 (Admins)
    for a in SEED_ADMINS:
        is_active = 1 if a['is_active'] else 0
        op.execute(sa.text(f"""
            INSERT INTO `admins` (`username`, `password_hash`, `nickname`, `role`, `is_active`)
            SELECT '{a['username']}', '{a['password_hash']}', '{a['nickname']}', '{a['role']}', {is_active}
            WHERE NOT EXISTS (SELECT 1 FROM `admins` WHERE `username` = '{a['username']}')
        """))

    print("[Seed Data] All seed data successfully inserted!")


def downgrade() -> None:
    """Downgrade schema - 回滚时清空种子数据"""
    op.execute(sa.text("DELETE FROM `admins`"))
    op.execute(sa.text("DELETE FROM `search_logs`"))
    op.execute(sa.text("DELETE FROM `pending_books`"))
    op.execute(sa.text("DELETE FROM `books`"))
    op.execute(sa.text("DELETE FROM `categories`"))
    op.execute(sa.text("DELETE FROM `devices`"))
    print("[Seed Data] All seed data removed.")