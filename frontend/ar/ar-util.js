/**
 * Copyright (C) 2026 书途视界 All Rights Reserved.
 *
 * @Project : 书途 (BookWay)
 * @File    : frontend\ar\ar-util.js
 * @Author  : 孔令哲
 * @Date    : 2026-04-17 17:59:05
 * @Desc    : AR 定位与渲染工具库
 *            具体实现坐标转换、3D箭头管理、后端数据对接
 */


// 全局变量
let arrowEntity = null;
let isSceneReady = false;

// API配置
export const API_CONFIG = {
    url: "https://m1.apifoxmock.com/m1/7939774-7698375-default/cv/recognize",
    interval: 3000,
};

// 创建箭头模型
export function createArrowModel() {
    const arrowGroup = document.createElement('a-entity');
    arrowGroup.setAttribute('id', 'ar-3d-arrow');
    
    // 箭头头部（圆锥）
    const cone = document.createElement('a-entity');
    cone.setAttribute('geometry', { 
        primitive: 'cone', 
        radiusBottom: 0.12, 
        height: 0.4 
    });
    cone.setAttribute('material', { 
        color: '#ff3366', 
        emissive: '#ff0000',
        emissiveIntensity: 0.5
    });
    cone.setAttribute('position', '0 0.2 0');
    arrowGroup.appendChild(cone);
    
    // 箭头杆（圆柱）
    const shaft = document.createElement('a-entity');
    shaft.setAttribute('geometry', { 
        primitive: 'cylinder', 
        radius: 0.04, 
        height: 0.4 
    });
    shaft.setAttribute('material', { color: '#dd5555' });
    shaft.setAttribute('position', '0 -0.2 0');
    arrowGroup.appendChild(shaft);
    
    return arrowGroup;
}

// 初始化箭头
export function initArrow() {
    const container = document.querySelector("#arrow-container");
    if (!container) {
        console.error("❌ 找不到 arrow-container");
        return false;
    }
    
    if (arrowEntity) {
        container.removeChild(arrowEntity);
    }
    
    arrowEntity = createArrowModel();
    container.appendChild(arrowEntity);
    isSceneReady = true;
    console.log("✅ 箭头已初始化");
    return true;
}

export function screenTo3D(screenX, screenY) {
    // 固定手机画布
    const W = 1280;
    const H = 720
    // 转为 NDC 标准化坐标
    const nx = (screenX / W) * 2 - 1;
    const ny = 1 - (screenY / H) * 2;
    // 深度估计
    const h = 0.5;     // 书脊高度比例
    const k = 0.8;     // 经验系数
    const depth = k / h;

    // 反投影到 3D 坐标
    const X = nx * depth - 0.5;
    const Y = ny * depth + 1.7;  // 保持垂直居中不偏移
    const Z = -depth;

    return { x: X, y: Y, z: Z };
}

// 更新箭头位置
export function updateArrow(screenX, screenY) {
    const debug = document.getElementById("debug");
    const arrowStatus = document.getElementById("arrowStatus");

    if (!arrowEntity || !isSceneReady) {
        if (debug) debug.innerText = "⏳ 等待箭头初始化...";
        return false;
    }

    try {
        const pos = screenTo3D(screenX, screenY);
        arrowEntity.setAttribute('position', `${pos.x} ${pos.y} ${pos.z}`);
        
        const camera = document.querySelector('#main-camera');
        if (camera && camera.object3D) {
            arrowEntity.object3D.lookAt(camera.object3D.position);
            arrowEntity.object3D.rotateX(Math.PI / 8);
        }
        
        const scale = 1 + Math.sin(Date.now() * 0.01) * 0.1;
        arrowEntity.setAttribute('scale', `${scale} ${scale} ${scale}`);
        
        if (debug) {
            debug.innerHTML = 
                `📱 屏幕坐标: (${Math.round(screenX)}, ${Math.round(screenY)})\n` +
                `🌍 3D坐标: (${pos.x.toFixed(2)}, ${pos.y.toFixed(2)}, ${pos.z.toFixed(2)})\n` +
                `📏 2D→3D 视觉追踪模型`;
        }
        
        if (arrowStatus) {
            arrowStatus.innerHTML = `🏹 3D: (${pos.x.toFixed(1)}, ${pos.y.toFixed(1)}, ${pos.z.toFixed(1)})`;
        }
        
        return true;
    } catch (e) {
        console.error("更新失败:", e);
        if (debug) debug.innerText = `❌ 错误: ${e.message}`;
        return false;
    }
}

// 获取后端数据
export async function fetchData() {
    const statusDiv = document.getElementById('status');
    
    try {
        const res = await fetch(API_CONFIG.url, { 
            method: "POST",
            headers: { 'Content-Type': 'application/json' },
            signal: AbortSignal.timeout(5000)
        });
        
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        
        const data = await res.json();
        console.log("📦 后端数据:", data);
        
        let screenX = null, screenY = null;
        
        if (data.x !== undefined && data.y !== undefined) {
            screenX = data.x;
            screenY = data.y;
        } else if (data.data && data.data.x !== undefined) {
            screenX = data.data.x;
            screenY = data.data.y;
        } else if (data.coordinates && data.coordinates.x !== undefined) {
            screenX = data.coordinates.x;
            screenY = data.coordinates.y;
        } else if (Array.isArray(data) && data.length >= 2) {
            screenX = data[0];
            screenY = data[1];
        }
        
        if (screenX !== null && screenY !== null && 
            !isNaN(screenX) && !isNaN(screenY) &&
            screenX >= 0 && screenX <= 1280 &&
            screenY >= 0 && screenY <= 720) {
            
            updateArrow(screenX, screenY);
            statusDiv.innerHTML = `✅ API: (${Math.round(screenX)}, ${Math.round(screenY)})`;
            setTimeout(() => {
                statusDiv.innerHTML = '✅ 系统运行中';
            }, 2000);
        }
    } catch (e) {
        console.log("API:", e.message);
        statusDiv.innerHTML = `⚠️ API: 连接中`;
    }
}

// 启动API轮询
export function startApiPolling() {
    fetchData();
    setInterval(fetchData, API_CONFIG.interval);
    console.log(`🔄 API轮询启动，间隔${API_CONFIG.interval}ms`);
}

// 显示屏幕指示器
export function showScreenIndicator(x, y) {
    const indicator = document.getElementById('arrowIndicator');
    if (!indicator) return;
    
    indicator.style.display = 'block';
    indicator.style.left = x + 'px';
    indicator.style.top = y + 'px';
    setTimeout(() => {
        indicator.style.display = 'none';
    }, 500);
}