// 摄像头管理模块
class CameraManager {
    constructor(videoElement) {
        this.video = videoElement;
        this.stream = null;
    }
    
    /**
     * 启动摄像头
     * @returns {Promise<void>}
     */
    async start() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: 640,
                    height: 480,
                    facingMode: 'user'
                }
            });
            this.video.srcObject = this.stream;
            console.log('摄像头启动成功');
        } catch (error) {
            console.error('摄像头启动失败:', error);
            throw error;
        }
    }
    
    /**
     * 停止摄像头
     */
    stop() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => {
                track.stop();
                track.enabled = false;
            });
            this.stream = null;
        }
        
        if (this.video) {
            this.video.srcObject = null;
            this.video.pause();
            this.video.load(); // 重置视频元素
        }
        
        console.log('摄像头已停止');
    }
    
    /**
     * 检查摄像头是否正在运行
     */
    isActive() {
        return this.stream !== null && 
               this.stream.getTracks().some(track => track.readyState === 'live');
    }
    
    /**
     * 检查浏览器是否支持摄像头
     * @returns {boolean}
     */
    static isSupported() {
        return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    }
}

// 导出（如果使用模块系统）
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CameraManager;
}

