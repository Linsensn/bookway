r"""
Copyright (C) 2026 书途视界 All Rights Reserved.

@Project : 书途 (BookWay)
@File    : backend\models\device.py
@Author  : 刘欣然
@Date    : 2026-03-28 00:00:00
@Desc    : 设备标识表模型，用于追踪用户搜索意图和使用频率。
"""

from sqlalchemy import Column, String, DateTime, func
from config.database import Base


class Device(Base):
    """
    设备标识表。

    由于系统采用免登录设计以降低用户安装门槛并锁定 Android Chrome 环境，
    我们利用前端生成的 UUID（或浏览器 Fingerprint）来追踪用户的搜索意图和使用频率。
    这不仅保护了隐私，也为大模型后续生成个性化推荐提供了基础画像。

    Attributes:
        device_id (str): 前端生成的唯一设备标识，作为主键
        os_type (str): 操作系统(如 Android 12)
        browser_type (str): 浏览器环境(如 Chrome)
        last_active_at (datetime): 最后活跃时间
        created_at (datetime): 记录创建时间
    """

    __tablename__ = "devices"

    device_id = Column(String(64), primary_key=True, comment="前端生成的唯一设备标识")
    os_type = Column(String(50), nullable=True, comment="操作系统(如 Android 12)")
    browser_type = Column(String(50), nullable=True, comment="浏览器环境(如 Chrome)")
    last_active_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        comment="最后活跃时间"
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
