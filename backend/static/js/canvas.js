// Canvas绘制模块
class GestureCanvas {
    constructor(canvasElement) {
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.userLandmarks = null;
        this.standardLandmarks = null;
        this.deviations = [];
        
        // 设置Canvas尺寸
        this.resize();
        window.addEventListener('resize', () => this.resize());
    }
    
    /**
     * 调整Canvas尺寸
     */
    resize() {
        if (this.canvas.parentElement) {
            const rect = this.canvas.parentElement.getBoundingClientRect();
            this.canvas.width = rect.width;
            this.canvas.height = rect.height;
        }
    }
    
    /**
     * 绘制用户手势（红色）
     * @param {Array} landmarks 21个关键点
     */
    drawUserGesture(landmarks) {
        this.userLandmarks = landmarks;
        this.ctx.strokeStyle = 'red';
        this.ctx.lineWidth = 2;
        this.drawLandmarks(landmarks);
    }
    
    /**
     * 绘制标准手势（绿色）
     * @param {Array} landmarks 21个关键点
     */
    drawStandardGesture(landmarks) {
        this.standardLandmarks = landmarks;
        this.ctx.strokeStyle = 'green';
        this.ctx.lineWidth = 2;
        this.drawLandmarks(landmarks);
    }
    
    /**
     * 标注偏差点（黄色圆圈）
     * @param {Array} deviations 偏差信息数组
     */
    drawDeviations(deviations) {
        if (!this.userLandmarks || !deviations) return;
        
        this.deviations = deviations;
        this.ctx.fillStyle = 'yellow';
        this.ctx.strokeStyle = 'orange';
        this.ctx.lineWidth = 2;
        
        deviations.forEach(dev => {
            if (dev.point_index < this.userLandmarks.length) {
                const point = this.userLandmarks[dev.point_index];
                const x = point.x * this.canvas.width;
                const y = point.y * this.canvas.height;
                
                this.ctx.beginPath();
                this.ctx.arc(x, y, 8, 0, 2 * Math.PI);
                this.ctx.fill();
                this.ctx.stroke();
            }
        });
    }
    
    /**
     * 绘制手部关键点及连接线
     * @param {Array} landmarks 21个关键点
     */
    drawLandmarks(landmarks) {
        if (!landmarks || landmarks.length !== 21) return;
        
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
                const startX = landmarks[start].x * this.canvas.width;
                const startY = landmarks[start].y * this.canvas.height;
                const endX = landmarks[end].x * this.canvas.width;
                const endY = landmarks[end].y * this.canvas.height;
                
                this.ctx.moveTo(startX, startY);
                this.ctx.lineTo(endX, endY);
            }
        });
        this.ctx.stroke();
        
        // 绘制关键点
        landmarks.forEach((point, index) => {
            const x = point.x * this.canvas.width;
            const y = point.y * this.canvas.height;
            
            this.ctx.fillStyle = this.ctx.strokeStyle;
            this.ctx.beginPath();
            this.ctx.arc(x, y, 3, 0, 2 * Math.PI);
            this.ctx.fill();
        });
    }
    
    /**
     * 更新画布（绘制用户手势、标准手势、偏差点）
     * @param {Object} analysisResult 分析结果
     */
    update(analysisResult) {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // 绘制标准手势（绿色）
        if (analysisResult.standard_landmarks) {
            this.drawStandardGesture(analysisResult.standard_landmarks);
        }
        
        // 绘制用户手势（红色）
        if (this.userLandmarks) {
            this.drawUserGesture(this.userLandmarks);
        }
        
        // 标注偏差点（黄色）
        if (analysisResult.deviations && analysisResult.deviations.length > 0) {
            this.drawDeviations(analysisResult.deviations);
        }
    }
    
    /**
     * 清空画布
     */
    clear() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.userLandmarks = null;
        this.standardLandmarks = null;
        this.deviations = [];
    }
}

// 导出
if (typeof module !== 'undefined' && module.exports) {
    module.exports = GestureCanvas;
}

