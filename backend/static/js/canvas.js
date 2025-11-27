// Canvas绘制模块
class GestureCanvas {
    constructor(canvasElement) {
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.userLandmarks = null;
        
        // 设置Canvas尺寸
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }
    
    /**
     * 调整Canvas尺寸
     * 对于覆盖在video上的canvas，需要与video的实际分辨率匹配
     */
    resize() {
        if (this.canvas.parentElement) {
            const rect = this.canvas.parentElement.getBoundingClientRect();
            // 使用显示尺寸作为Canvas的实际像素尺寸（避免缩放问题）
            // 注意：如果Canvas覆盖在video上，应该使用video的实际分辨率
            this.canvas.width = rect.width;
            this.canvas.height = rect.height;
        }
    }
    
    /**
     * 设置Canvas尺寸以匹配视频
     * @param {number} width 视频实际宽度
     * @param {number} height 视频实际高度
     * @param {number} displayWidth 视频显示宽度（可选）
     * @param {number} displayHeight 视频显示高度（可选）
     */
    resizeToMatchVideo(width, height, displayWidth = null, displayHeight = null) {
        // 设置Canvas的实际像素尺寸为视频的实际分辨率
        this.canvas.width = width;
        this.canvas.height = height;
        
        // 如果提供了显示尺寸，设置CSS尺寸以匹配显示
        if (displayWidth && displayHeight) {
            this.canvas.style.width = displayWidth + 'px';
            this.canvas.style.height = displayHeight + 'px';
        }
    }
    
    /**
     * 绘制用户手势（支持多手）
     * @param {Array|Array<Array>} landmarks 21个关键点，或关键点数组（多手）
     */
    drawUserGesture(landmarks) {
        // 先清空画布，避免重影
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 支持多手绘制
        if (Array.isArray(landmarks) && landmarks.length > 0) {
            // 检查是否是嵌套数组（多手）
            if (Array.isArray(landmarks[0]) && landmarks[0].length === 21) {
                // 多手：为每只手使用不同颜色
                const colors = ['red', 'blue'];
                landmarks.forEach((handLandmarks, idx) => {
                    this.userLandmarks = handLandmarks;
                    this.ctx.strokeStyle = colors[idx % colors.length];
                    this.ctx.lineWidth = 2;
                    this.drawLandmarks(handLandmarks);
                });
            } else if (landmarks.length === 21) {
                // 单手
                this.userLandmarks = landmarks;
                this.ctx.strokeStyle = 'red';
                this.ctx.lineWidth = 2;
                this.drawLandmarks(landmarks);
            }
        }
    }
    
    /**
     * 绘制手部关键点及连接线
     * @param {Array} landmarks 21个关键点
     */
    drawLandmarks(landmarks) {
        if (!landmarks || landmarks.length !== 21) return;
        
        // 在绘制前保存线条颜色，用于决定关键点颜色
        const lineColor = this.ctx.strokeStyle;
        const pointColor = lineColor === 'red' ? 'yellow' : (lineColor === 'green' ? 'cyan' : 'white');
        
        // 手部关键点连接关系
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
            // 手掌
            [5, 9], [9, 13], [13, 17]
        ];
        
        // 绘制连接线（先绘制线条）
        this.ctx.beginPath();
        connections.forEach(([start, end]) => {
            if (landmarks[start] && landmarks[end]) {
                const startX = landmarks[start].x * this.canvas.width;
                const startY = landmarks[start].y * this.canvas.height;
                const endX = landmarks[end].x * this.canvas.width;
                const endY = landmarks[end].y * this.canvas.height;
                
                this.ctx.moveTo(startX, startY);
                this.ctx.lineTo(endX, endY);
            }
        });
        this.ctx.stroke();
        
        // 绘制关键点（后绘制点，使用不同颜色以便区分）
        landmarks.forEach((point, index) => {
            const x = point.x * this.canvas.width;
            const y = point.y * this.canvas.height;
            
            this.ctx.fillStyle = pointColor;
            this.ctx.beginPath();
            this.ctx.arc(x, y, 3, 0, 2 * Math.PI);
            this.ctx.fill();
        });
    }
    
    /**
     * 绘制标准手势（绿色，用于学习页面）
     * @param {Array} landmarks 21个关键点（归一化坐标0-1）
     */
    drawStandardGesture(landmarks) {
        if (!landmarks || landmarks.length !== 21) return;
        
        // 确保Canvas尺寸正确
        this.resize();
        
        // 先清空画布
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 使用绿色绘制标准手势
        this.ctx.strokeStyle = 'green';
        this.ctx.lineWidth = 2;
        
        // 保存线条颜色，用于决定关键点颜色
        const lineColor = this.ctx.strokeStyle;
        const pointColor = 'cyan'; // 标准手势使用青色关键点
        
        // 手部关键点连接关系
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
            // 手掌
            [5, 9], [9, 13], [13, 17]
        ];
        
        // 绘制连接线
        this.ctx.beginPath();
        connections.forEach(([start, end]) => {
            if (landmarks[start] && landmarks[end]) {
                // 归一化坐标（0-1）转换为Canvas像素坐标
                const startX = landmarks[start].x * this.canvas.width;
                const startY = landmarks[start].y * this.canvas.height;
                const endX = landmarks[end].x * this.canvas.width;
                const endY = landmarks[end].y * this.canvas.height;
                
                this.ctx.moveTo(startX, startY);
                this.ctx.lineTo(endX, endY);
            }
        });
        this.ctx.stroke();
        
        // 绘制关键点（使用青色，与用户手势的黄色区分）
        landmarks.forEach((point, index) => {
            const x = point.x * this.canvas.width;
            const y = point.y * this.canvas.height;
            
            this.ctx.fillStyle = pointColor;
            this.ctx.beginPath();
            this.ctx.arc(x, y, 3, 0, 2 * Math.PI);
            this.ctx.fill();
        });
    }
    
    /**
     * 从42维向量转换为21个关键点（兼容ASL预训练模型格式）
     * @param {Array} vector 42维向量 [x0, y0, x1, y1, ..., x20, y20]
     * @returns {Array} 21个关键点 [{x, y, z}, ...]（z坐标设为0）
     */
    static vectorToLandmarks(vector) {
        if (!vector || vector.length !== 42) return null;
        
        const landmarks = [];
        for (let i = 0; i < 21; i++) {
            landmarks.push({
                x: vector[i * 2],
                y: vector[i * 2 + 1],
                z: 0.0  // z坐标设为0（2D绘制不需要深度信息）
            });
        }
        return landmarks;
    }
    
    /**
     * 清空画布
     */
    clear() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.userLandmarks = null;
    }
}

// 导出
if (typeof module !== 'undefined' && module.exports) {
    module.exports = GestureCanvas;
}

