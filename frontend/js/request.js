/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\js\request.js
 * @Author  : 刘欣然
 * @Date    : 2026-03-22 01:16:41
 * @Desc    : 封装 Fetch API，提供统一的请求拦截、响应处理及业务异常分发。
 */

import { getDeviceId } from "./utils/device.js";
const BASE_URL = "/api/v1";

export class Http {
    /**
     * 底层核心请求方法
     *
     * @param {string} endpoint - 接口路由路径 (如 '/cv/detect')
     * @param {Object} options - Fetch API 的原生配置项 (headers, body 等)
     * @return {Promise<any>} 返回脱壳后的核心业务数据 (即 result.data)
     * @throws {Object|Error} 抛出包含完整后端错误信息的对象，供业务侧 catch 处理
     */

    static async request(endpoint, options = {}) {
        const url = `${BASE_URL}${endpoint}`;

        // 超时控制，默认 15 秒熔断
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 15000);

        // 动态处理 Headers 与 Content-Type
        const isFormData = options.body instanceof FormData;
        const headers = {
            "X-Device-ID": getDeviceId(), // 将设备指纹注入请求头
            ...options.headers,
        };

        // 判断请求路径，如果不是登录接口，才去获取并携带 Token
        if (!endpoint.includes("/login")) {
            const token = localStorage.getItem("token");
            if (token) {
                headers["Authorization"] = `Bearer ${token}`;
            }
        }

        if (!isFormData && !headers["Content-Type"]) {
            headers["Content-Type"] = "application/json";
        }

        const config = {
            ...options,
            headers,
            signal: controller.signal,
        };

        try {
            const response = await fetch(url, config);
            clearTimeout(timeoutId);

            let result;
            try {
                result = await response.json();
            } catch (e) {
                this.showToast("服务器响应异常，请重试");
                return Promise.reject(new Error("JSON Parse Error"));
            }

            // HTTP 状态码层面的严重异常 (4xx, 5xx)
            if (!response.ok) {
                // 如果是 401，可以直接在这里清空非法 Token 并跳回登录页
                if (response.status === 401) {
                    this.showToast("登录已过期，请重新登录");
                    localStorage.removeItem("token");
                    window.location.href = "/login.html";
                } else if (response.status === 403) {
                    this.showToast("权限不足或账号已被禁用");
                } else {
                    const errorMsg =
                        result.message || `网络开小差了 (${response.status})`;
                    this.showToast(errorMsg);
                }
                return Promise.reject(result);
            }

            // 业务状态码精确拦截 (1xxxx - 3xxxx)
            if (result.success === false) {
                const code = result.code;

                // 仅针对特定的静默重试码不弹窗，由业务层自己接管
                const silentCodes = [30004, 30005];
                if (!silentCodes.includes(code)) {
                    this.showToast(result.message);
                }

                // 针对特定异常的全局预处理
                if (code === 10002) {
                    console.warn("[视觉异常] 提示用户靠近书脊...");
                } else if (code === 30006) {
                    console.error("[算力熔断] 服务器物理资源耗尽");
                }

                return Promise.reject(result);
            }

            return result.data;
        } catch (error) {
            clearTimeout(timeoutId);
            if (error.name === "AbortError") {
                this.showToast("网络请求超时，请检查网络或稍后重试");
            } else if (!error.code) {
                this.showToast("网络连接断开，请检查设置");
            }
            return Promise.reject(error);
        }
    }

    /**
     * 发起 GET 请求
     *
     * @param {string} endpoint - 接口路由路径
     * @param {Object} params - URL 查询参数对象 (会自动转为 ?a=1&b=2)
     * @return {Promise<any>}
     */
    static async get(endpoint, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const finalUrl = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request(finalUrl, { method: "GET" });
    }

    /**
     * 发起 POST 请求
     *
     * @param {string} endpoint - 接口路由路径
     * @param {Object|FormData} data - 请求体数据。支持 JSON 对象或二进制 FormData
     * @return {Promise<any>}
     */
    static async post(endpoint, data = {}) {
        // 如果是 FormData，直接发送；否则转为 JSON 字符串
        const isFormData = data instanceof FormData;
        return this.request(endpoint, {
            method: "POST",
            body: isFormData ? data : JSON.stringify(data),
        });
    }

    /**
     * 发起 PUT 请求
     *
     * @param {string} endpoint - 接口路由路径
     * @param {Object|FormData} data - 请求体数据
     * @return {Promise<any>}
     */
    static async put(endpoint, data = {}) {
        const isFormData = data instanceof FormData;
        return this.request(endpoint, {
            method: "PUT",
            body: isFormData ? data : JSON.stringify(data),
        });
    }

    /**
     * 发起 DELETE 请求
     *
     * @param {string} endpoint - 接口路由路径
     * @param {Object} params - URL 查询参数对象 (如需通过 URL 传参)
     * @return {Promise<any>}
     */
    static async delete(endpoint, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const finalUrl = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request(finalUrl, { method: "DELETE" });
    }

    /**
     * 全局简易提示弹窗
     * @param {string} message - 需要展示给用户的提示文本
     */
    static showToast(message) {
        let toastWrap = document.querySelector(".bw-toast-wrap");
        if (!toastWrap) {
            toastWrap = document.createElement("div");
            toastWrap.className = "bw-toast-wrap";
            document.body.appendChild(toastWrap);
        }

        const toast = document.createElement("div");
        toast.className = "bw-toast bw-toast--danger";
        toast.textContent = message;
        toastWrap.appendChild(toast);

        window.setTimeout(() => {
            toast.remove();
            if (!toastWrap.children.length) {
                toastWrap.remove();
            }
        }, 3000);
    }
}

// 统一导出实例，业务代码中使用 import request from './request.js'
export const request = Http;
