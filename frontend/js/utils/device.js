/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (Bookway)
 * @File    : frontend\js\utils\device.js
 * @Author  : 刘欣然
 * @Date    : 2026-03-22 22:59:03
 * @Desc    : 设备指纹与本地存储工具类
 */

const DEVICE_KEY = "bookway_device_id";

/**
 * 获取或生成设备唯一标识 (UUID)，用于免登录状态下的并发限流与链路追踪
 * @returns {string} 设备的 UUID
 */
export function getDeviceId() {
    let deviceId = localStorage.getItem(DEVICE_KEY);
    if (!deviceId) {
        // 生成规则：前缀 dev_ + 随机字符串 + 时间戳
        deviceId =
            "dev_" +
            Math.random().toString(36).substring(2, 11) +
            "_" +
            Date.now();
        localStorage.setItem(DEVICE_KEY, deviceId);
    }
    return deviceId;
}
