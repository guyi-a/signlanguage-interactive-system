// MediaPipe 图像捕获和绘制模块（简化版 - 后端处理MediaPipe）
class MediaPipeHands {
    constructor(videoElement, canvasElement) {
        this.video = videoElement;
        this.canvas = canvasElement;
        this.ctx = canvasElement ? canvasElement.getContext('2d') : null;
        this.isRunning = false;
        this.onResultsCallback = null;
        this.animationFrameId = null;
        this.lastDisplayWidth = 0;
        this.lastDisplayHeight = 0;
        this._lastDetectTime = 0;  // 用于节流控制
        this._lastResults = null;  // 用于预测性绘制
        this._lastDrawnResults = null;  // 用于优化绘制
        
        // 确保canvas有正确的样式
        if (this.canvas) {
            this.canvas.style.position = 'absolute';
            this.canvas.style.top = '0';
            this.canvas.style.left = '0';
            this.canvas.style.pointerEvents = 'none';
            this.canvas.style.zIndex = '10';
        }
        
        // 监听video尺寸变化，确保canvas始终与video显示尺寸一致
        if (this.video && window.ResizeObserver) {
            const resizeObserver = new ResizeObserver(() => {
                if (this.canvas && this.video && this.video.videoWidth > 0) {
                    const displayWidth = this.video.clientWidth || this.video.offsetWidth;
                    const displayHeight = this.video.clientHeight || this.video.offsetHeight;
                    if (displayWidth > 0 && displayHeight > 0) {
                        this.canvas.style.width = displayWidth + 'px';
                        this.canvas.style.height = displayHeight + 'px';
                    }
                }
            });
            resizeObserver.observe(this.video);
        }
        
        console.log('MediaPipeHands初始化（简化版 - 后端处理）:', {
            hasVideo: !!this.video,
            hasCanvas: !!this.canvas,
            hasCtx: !!this.ctx
        });
    }
    
    /**
     * 初始化（简化版，无需前端MediaPipe）
     */
    async init() {
        console.log('✓ 使用后端MediaPipe，无需前端初始化');
            return;
    }
    
    /**
     * 开始检测循环（调用后端MediaPipe）
     */
    async start() {
        if (this.isRunning) {
            this.stop();
        }
        
        if (!this.video) {
            throw new Error('视频元素不存在');
        }
        
        // 等待视频准备好
        await new Promise((resolve, reject) => {
            if (this.video.readyState >= this.video.HAVE_CURRENT_DATA) {
                resolve();
                return;
            }
            
            const timeout = setTimeout(() => {
                reject(new Error('视频加载超时'));
            }, 5000);
            
            this.video.addEventListener('loadeddata', () => {
                clearTimeout(timeout);
                resolve();
            }, { once: true });
            
            this.video.addEventListener('error', () => {
                clearTimeout(timeout);
                reject(new Error('视频加载失败'));
            }, { once: true });
        });
        
        this.isRunning = true;
        this.animationFrameId = null;
        this.detect();
    }
    
    /**
     * 检测循环（调用后端MediaPipe API）
     * 使用固定延迟控制帧率，避免requestAnimationFrame导致的过高频率
     */
    async detect() {
        if (!this.isRunning) return;
        
        try {
            if (this.video && this.video.readyState >= this.video.HAVE_CURRENT_DATA) {
                    await this.detectWithBackend();
            }
        } catch (error) {
            console.error('MediaPipe检测错误:', error);
        }
        
        // 使用setTimeout控制帧率（约15fps，66ms间隔），而不是requestAnimationFrame的60fps
        // 这样可以减少不必要的循环，降低CPU占用
        this.animationFrameId = setTimeout(() => this.detect(), 66);
    }
    
    /**
     * 使用后端MediaPipe检测（通过API调用）
     * 添加节流控制，减少API调用频率
     */
    async detectWithBackend() {
        // 节流控制：限制API调用频率（约15fps）
        if (!this._lastDetectTime) {
            this._lastDetectTime = 0;
        }
        const now = Date.now();
        const throttleInterval = 66; // 66ms间隔，约15fps
        
        if (now - this._lastDetectTime < throttleInterval) {
            // 使用上一帧结果进行预测性绘制（减少视觉延迟）
            if (this._lastResults && this.isRunning) {
                this.onResults(this._lastResults);
            }
            return; // 跳过本次检测
        }
        this._lastDetectTime = now;
        
        try {
            if (!this.isRunning) return;
            
            const canvas = document.createElement('canvas');
            canvas.width = this.video.videoWidth;
            canvas.height = this.video.videoHeight;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(this.video, 0, 0);
            
            const imageData = canvas.toDataURL('image/jpeg', 0.8);
            const base64Data = imageData.split(',')[1];
            
            const response = await fetch('/api/detection/detect', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image_data: base64Data,
                    format: 'jpeg'
                })
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const results = await response.json();
            
            if (!this.isRunning) return;
            
            const formattedResults = {
                multiHandLandmarks: results.multiHandLandmarks || [],
                multiHandedness: results.multiHandedness || []
            };
            
            this._lastResults = formattedResults;
            this.onResults(formattedResults);
            
        } catch (error) {
            console.error('后端MediaPipe检测错误:', error);
        }
    }
    
    /**
     * 处理检测结果
     * @param {Object} results MediaPipe检测结果
     */
    onResults(results) {
        // 如果已停止，不再处理结果
        if (!this.isRunning) {
            return;
        }
        
        // 调用用户回调
        if (this.onResultsCallback) {
            this.onResultsCallback(results);
        }
        
        // 绘制结果到Canvas
        if (this.ctx && this.canvas) {
            this.drawResults(results);
        }
    }
    
    /**
     * 绘制检测结果
     * @param {Object} results 
     */
    drawResults(results) {
        if (!this.ctx || !this.canvas || !this.video) {
            return;
        }
        
        // 优化：只在结果有变化时才重绘（减少不必要的绘制）
        if (this._lastDrawnResults && this._resultsEqual(this._lastDrawnResults, results)) {
            return; // 结果相同，跳过绘制
        }
        this._lastDrawnResults = JSON.parse(JSON.stringify(results)); // 深拷贝保存
        
        // 获取video的实际像素尺寸
        const videoWidth = this.video.videoWidth;
        const videoHeight = this.video.videoHeight;
        
        if (videoWidth <= 0 || videoHeight <= 0) {
            return;
        }
        
        // 获取video的显示尺寸
        const videoDisplayWidth = this.video.clientWidth || this.video.offsetWidth;
        const videoDisplayHeight = this.video.clientHeight || this.video.offsetHeight;
        
        if (videoDisplayWidth <= 0 || videoDisplayHeight <= 0) {
            return;
        }
        
        // 计算实际显示区域（考虑object-fit: contain）
        // video的实际宽高比
        const videoAspectRatio = videoWidth / videoHeight;
        // video元素的宽高比
        const displayAspectRatio = videoDisplayWidth / videoDisplayHeight;
        
        let actualDisplayWidth = videoDisplayWidth;
        let actualDisplayHeight = videoDisplayHeight;
        let offsetX = 0;
        let offsetY = 0;
        
        // 如果video使用了object-fit: contain，需要计算实际显示区域
        if (videoAspectRatio > displayAspectRatio) {
            // 视频更宽，上下会有黑边
            actualDisplayHeight = videoDisplayWidth / videoAspectRatio;
            offsetY = (videoDisplayHeight - actualDisplayHeight) / 2;
        } else {
            // 视频更高，左右会有黑边
            actualDisplayWidth = videoDisplayHeight * videoAspectRatio;
            offsetX = (videoDisplayWidth - actualDisplayWidth) / 2;
        }
        
        // 关键修复：Canvas的实际像素尺寸 = video的实际分辨率
        // MediaPipe返回的坐标是归一化的（0-1），相对于输入图像的尺寸（即video实际分辨率）
        // 所以Canvas的实际像素尺寸必须等于video实际分辨率，坐标映射才是准确的
        if (this.canvas.width !== videoWidth || this.canvas.height !== videoHeight) {
            this.canvas.width = videoWidth;
            this.canvas.height = videoHeight;
        }
        
        // Canvas的CSS显示尺寸 = 实际显示区域（浏览器会自动缩放，但坐标映射准确）
        this.canvas.style.width = actualDisplayWidth + 'px';
        this.canvas.style.height = actualDisplayHeight + 'px';
        this.canvas.style.position = 'absolute';
        
        // 关键修复：Canvas需要相对于video元素定位
        // 计算video在container中的实际位置（考虑h3标题等元素）
        const videoRect = this.video.getBoundingClientRect();
        const containerRect = this.video.parentElement?.getBoundingClientRect();
        if (containerRect) {
            // video在container中的相对位置
            const videoOffsetX = videoRect.left - containerRect.left;
            const videoOffsetY = videoRect.top - containerRect.top;
            // offsetX和offsetY是video内容在video元素中的偏移（object-fit: contain导致的黑边）
            this.canvas.style.top = (videoOffsetY + offsetY) + 'px';
            this.canvas.style.left = (videoOffsetX + offsetX) + 'px';
        } else {
            // 如果没有container，直接使用offset
            this.canvas.style.top = offsetY + 'px';
            this.canvas.style.left = offsetX + 'px';
        }
        this.canvas.style.pointerEvents = 'none'; // 允许点击穿透到video
        
        // 清空画布
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
            // 为不同的手使用不同的颜色
            const colors = [
                { line: '#00FF00', point: '#FF0000' },  // 第一只手：绿色线条，红色关键点
                { line: '#0000FF', point: '#FFFF00' }   // 第二只手：蓝色线条，黄色关键点
            ];
            
            results.multiHandLandmarks.forEach((landmarks, idx) => {
                const color = colors[idx % colors.length];
                this.drawLandmarks(landmarks, color);
            });
        }
    }
    
    /**
     * 比较两个结果是否相同（用于优化绘制）
     */
    _resultsEqual(result1, result2) {
        if (!result1 || !result2) return false;
        if (result1.multiHandLandmarks?.length !== result2.multiHandLandmarks?.length) return false;
        
        // 简单比较：检查第一只手的关键点数量
        const hand1 = result1.multiHandLandmarks?.[0];
        const hand2 = result2.multiHandLandmarks?.[0];
        if (!hand1 || !hand2 || hand1.length !== hand2.length) return false;
        
        // 检查前几个关键点是否有显著变化（避免过于频繁的比较）
        const threshold = 0.01; // 1%的变化阈值
        for (let i = 0; i < Math.min(5, hand1.length); i++) {
            const dx = Math.abs(hand1[i].x - hand2[i].x);
            const dy = Math.abs(hand1[i].y - hand2[i].y);
            if (dx > threshold || dy > threshold) {
                return false; // 有显著变化
            }
        }
        return true; // 结果基本相同
    }
    
    /**
     * 绘制手部关键点及连接线
     * @param {Array} landmarks 21个关键点
     * @param {Object} color 颜色配置 {line, point}
     */
    drawLandmarks(landmarks, color = { line: 'rgb(0, 255, 0)', point: 'rgb(255, 0, 0)' }) {
        if (!landmarks || landmarks.length !== 21 || !this.ctx || !this.canvas) return;
        
        // 手部关键点连接关系（MediaPipe Hands标准连接）
        const connections = [
            // 拇指
            [0, 1], [1, 2], [2, 3], [3, 4],
            // 食指
            [0, 5], [5, 6], [6, 7], [7, 8],
            // 中指
            [0, 9], [9, 10], [10, 11], [11, 12],
            // 无名指
            [0, 13], [13, 14], [14, 15], [15, 16],
            // 小指
            [0, 17], [17, 18], [18, 19], [19, 20],
            // 手掌连接
            [5, 9], [9, 13], [13, 17]
        ];
        
        // 绘制连接线
        this.ctx.strokeStyle = color.line;
        this.ctx.lineWidth = 2;
        this.ctx.lineCap = 'round';
        this.ctx.lineJoin = 'round';
        this.ctx.globalAlpha = 1.0;
        
        // 获取Canvas的实际像素尺寸（等于video的实际分辨率）
        const canvasWidth = this.canvas.width;
        const canvasHeight = this.canvas.height;
        
        connections.forEach(([start, end]) => {
            if (landmarks[start] && landmarks[end]) {
                // MediaPipe坐标是归一化的（0-1），相对于输入图像的尺寸（即video实际分辨率）
                // Canvas的实际像素尺寸 = video实际分辨率，所以直接乘以Canvas尺寸即可
                // 浏览器会自动将Canvas缩放到CSS显示尺寸，但坐标映射是准确的
                const startX = landmarks[start].x * canvasWidth;
                const startY = landmarks[start].y * canvasHeight;
                const endX = landmarks[end].x * canvasWidth;
                const endY = landmarks[end].y * canvasHeight;
                
                this.ctx.beginPath();
                this.ctx.moveTo(startX, startY);
                this.ctx.lineTo(endX, endY);
                this.ctx.stroke();
            }
        });
        
        // 绘制关键点
        this.ctx.globalAlpha = 1.0;
        this.ctx.fillStyle = color.point;
        
        landmarks.forEach((point) => {
            // MediaPipe坐标是归一化的（0-1），相对于输入图像的尺寸（即video实际分辨率）
            // Canvas的实际像素尺寸 = video实际分辨率，所以直接乘以Canvas尺寸即可
            const x = point.x * canvasWidth;
            const y = point.y * canvasHeight;
            
            this.ctx.beginPath();
            this.ctx.arc(x, y, 3, 0, 2 * Math.PI);
            this.ctx.fill();
        });
    }
    
    /**
     * 提取关键点向量（42维：21个点 × 2坐标，兼容ASL预训练模型格式）
     * 注意：参考项目使用相对坐标（x - min(x_), y - min(y_)），需要保持一致
     * @param {Array} landmarks 21个关键点
     * @returns {Array} 42维向量 [x0-min_x, y0-min_y, x1-min_x, y1-min_y, ..., x20-min_x, y20-min_y]
     */
    extractVector(landmarks) {
        if (!landmarks || landmarks.length !== 21) {
            return null;
        }
        
        // 先收集所有x和y坐标
        const x_coords = [];
        const y_coords = [];
        landmarks.forEach(point => {
            x_coords.push(point.x);
            y_coords.push(point.y);
        });
        
        // 计算最小x和最小y（用于相对坐标转换）
        const min_x = Math.min(...x_coords);
        const min_y = Math.min(...y_coords);
        
        // 提取相对坐标向量（与参考项目保持一致）
        const vector = [];
        landmarks.forEach(point => {
            vector.push(point.x - min_x);  // 相对于最小x的偏移
            vector.push(point.y - min_y);  // 相对于最小y的偏移
            // 不包含z坐标，与ASL预训练模型保持一致（42维）
        });
        
        return vector;  // 42维向量
    }
    
    /**
     * 捕获当前帧图像（base64，不含前缀）
     * @returns {string|null} base64图像数据
     */
    captureImage() {
        if (!this.video || this.video.readyState < this.video.HAVE_CURRENT_DATA) {
            return null;
        }
        
        const canvas = document.createElement('canvas');
        canvas.width = this.video.videoWidth;
        canvas.height = this.video.videoHeight;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(this.video, 0, 0);
        
        const imageData = canvas.toDataURL('image/jpeg', 0.8);
        return imageData.split(',')[1];  // 移除前缀
    }
    
    /**
     * 停止检测
     */
    stop() {
        this.isRunning = false;
        
        if (this.animationFrameId !== null) {
            clearTimeout(this.animationFrameId);  // 使用clearTimeout而不是cancelAnimationFrame（因为现在用setTimeout）
            this.animationFrameId = null;
        }
        
        // 立即清空画布，清除残留的手部识别
        if (this.ctx && this.canvas) {
            this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        }
        
        // 清空回调，避免继续处理结果
        this.onResultsCallback = null;
        
        // 清空缓存的结果
        this._lastResults = null;
        this._lastDrawnResults = null;
    }
    
    /**
     * 设置结果回调
     * @param {Function} callback 
     */
    setOnResults(callback) {
        this.onResultsCallback = callback;
    }
}

// 导出
if (typeof module !== 'undefined' && module.exports) {
    module.exports = MediaPipeHands;
}
