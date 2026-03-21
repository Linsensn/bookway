/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (Bookway)
 * @File    : frontend\js\request.js
 * @Author  : 刘欣然
 * @Date    : 2026-03-22 01:16:41
 * @Desc    : 
 */

const BASE_URL = "http://127.0.0.1:8000/api/v1";

export class http {
    /**
     * 底层核心请求方法
     * @param {string} endpoint - 接口路径 (如 '/health')
     * @param {Object} options - fetch 的配置项
     */
    static async request(endpoint, options = {}) {
        const url = `${BASE_URL}${endpoint}`;

        // 组装默认请求头
        const config = {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers,
            },
        };

        try {
            // 发起物理网络请求
            const response = await fetch(url, config);
            let result;

            // 解析 JSON
            try {
                result = await response.json();
            } catch (e) {
                this.showToast("服务器返回格式异常，请联系管理员");
                return Promise.reject(new Error("JSON Parse Error"));
            }

            // HTTP 状态码异常拦截
            if (!response.ok) {
                // 如果后端即使 500 也返回了标准咱们的标准外壳，就用后端的 message
                const errorMsg =
                    result.message || `网络请求失败 (${response.status})`;
                this.showToast(errorMsg);
                console.error(
                    `[API 异常] 状态码: ${response.status}, 业务码: ${result.code}`,
                );
                return Promise.reject(result);
            }

            // 业务逻辑拦截
            if (result.success === false) {
                // 触发后端特定的 1xxxx - 3xxxx 业务错误
                this.showToast(result.message); // 直接把后端的脱敏提示抛给用户

                if (result.code === 10002) {
                    console.warn("触发弱特征警告，提示用户靠近拍摄...");
                    // ...
                }

                // 阻断 Promise 链，防止错误的 data 往下传
                return Promise.reject(result);
            }

            return result.data;
        } catch (error) {
            // 兜底：处理断网或跨域等浏览器层面的严重报错
            console.error("[Fetch 请求崩溃]", error);
            this.showToast("网络连接异常，请检查网络设置");
            return Promise.reject(error);
        }
    }

    // 语法糖：GET 和 POST 快捷方法
    static async get(endpoint, params = {}) {
        // 将对象转换为 ?a=1&b=2 的 Query 字符串
        const queryString = new URLSearchParams(params).toString();
        const finalUrl = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request(finalUrl, { method: "GET" });
    }

    static async post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: "POST",
            body: JSON.stringify(data),
        });
    }

    /**
     * 全局简易提示弹窗 (Toast)
     */
    static showToast(message) {
        // 建议前端后续把 alert 换成一个漂亮的居中悬浮提示框
        alert(message);
    }
}
