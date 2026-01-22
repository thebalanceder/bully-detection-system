import React, { useState, useEffect, useRef } from 'react';
import { Card, Button, Slider, List, Tag, Space, message, Row, Col, Typography, Input, Radio, Progress, Divider } from 'antd';
import { PlayCircleOutlined, PauseCircleOutlined, WarningOutlined, SettingOutlined, VideoCameraOutlined, FileOutlined } from '@ant-design/icons';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import './RealtimeDetection.css';

const { Title, Text } = Typography;

const RealtimeDetection = () => {
  const { token } = useAuth();
  const [isDetecting, setIsDetecting] = useState(false);
  const [confidence, setConfidence] = useState(0.5);
  const [alerts, setAlerts] = useState([]);
  const [currentFrame, setCurrentFrame] = useState(null);
  const [detectionResult, setDetectionResult] = useState(null);
  const [frameIdx, setFrameIdx] = useState(0);
  const [videoSource, setVideoSource] = useState('0'); // Default camera
  const [useVideoFile, setUseVideoFile] = useState(false); // Whether to use video file
  const [latestRisk, setLatestRisk] = useState(null); // Risk update from main WS
  const canvasRef = useRef(null);
  const wsRef = useRef(null);
  const mainWsRef = useRef(null);
  const frameUpdateIntervalRef = useRef(null);
  const replayVideoRef = useRef(null);
  const isDetectingRef = useRef(false);

  // Initialize detection status
  useEffect(() => {
    checkDetectionStatus();
    return () => {
      // Cleanup
      if (wsRef.current) {
        wsRef.current.close();
      }
      if (mainWsRef.current) {
        mainWsRef.current.close();
      }
      if (frameUpdateIntervalRef.current) {
        clearInterval(frameUpdateIntervalRef.current);
      }
    };
  }, []);

  // Connect to main WebSocket after token is ready
  useEffect(() => {
    if (!token) return;
    connectMainWebSocket();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    isDetectingRef.current = isDetecting;
  }, [isDetecting]);

  // Redraw when frame or result updates, avoid drawing only the first frame
  useEffect(() => {
    if (!currentFrame) return;
    drawDetections(detectionResult, currentFrame);
  }, [currentFrame, detectionResult, confidence, frameIdx]);

  // Check detection status
  const checkDetectionStatus = async () => {
    try {
      const response = await axios.get('/api/realtime/status', {
        headers: { Authorization: `Bearer ${token}` }
      });
      setIsDetecting(response.data.is_active);
      setConfidence(response.data.confidence_threshold || 0.5);
    } catch (error) {
      console.error('Failed to get detection status:', error);
    }
  };

  // Start detection
  const startDetection = async () => {
    try {
      const source = useVideoFile ? videoSource : '0';
      await axios.post('/api/realtime/start', { source: source }, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setIsDetecting(true);
      message.success(useVideoFile ? 'Video detection started' : 'Camera detection started');
      
      // Connect to WebSocket
      connectWebSocket();
      
      // Start polling for frames (as fallback)
      startFramePolling();
    } catch (error) {
      message.error('Failed to start detection: ' + (error.response?.data?.detail || error.message));
    }
  };

  // Stop detection
  const stopDetection = async () => {
    try {
      await axios.post('/api/realtime/stop', {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setIsDetecting(false);
      message.success('Detection stopped');
      
      // Disconnect WebSocket
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      
      // Stop polling
      if (frameUpdateIntervalRef.current) {
        clearInterval(frameUpdateIntervalRef.current);
        frameUpdateIntervalRef.current = null;
      }
    } catch (error) {
      message.error('Failed to stop detection: ' + (error.response?.data?.detail || error.message));
    }
  };

  // Connect to WebSocket
  const connectWebSocket = () => {
    if (wsRef.current) return;
    
    const wsUrl = `ws://localhost:8000/api/realtime/ws/detection`;
    const ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
      console.log('WebSocket connection established');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'detection_result') {
        setCurrentFrame(data.frame);
        setDetectionResult(data.result);
        setFrameIdx(data.frame_idx ?? Date.now());
        
        // If there are alerts, add to alert list
        if (data.result.alerts && data.result.alerts.length > 0) {
          addAlerts(data.result.alerts);
        }
      } else if (data.type === 'alert') {
        addAlerts([data.alert]);
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
      console.log('WebSocket connection closed');
      wsRef.current = null;
    };
    
    wsRef.current = ws;
  };

  // Connect to main WebSocket (receive risk_update/new_alert etc.)
  const connectMainWebSocket = () => {
    if (mainWsRef.current || !token) return;
    const wsUrl = `ws://localhost:8000/ws?token=${token}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('Main WebSocket connection established');
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'risk_update') {
          // For now, simply keep the latest one; later can cache/trend by device_id
          setLatestRisk(data);
        }
      } catch (e) {
        // ignore
      }
    };

    ws.onerror = (error) => {
      console.error('Main WebSocket error:', error);
    };

    ws.onclose = () => {
      console.log('Main WebSocket connection closed');
      mainWsRef.current = null;
    };

    mainWsRef.current = ws;
  };

  // Start polling for frames (as backup)
  const startFramePolling = () => {
    if (frameUpdateIntervalRef.current) {
      clearInterval(frameUpdateIntervalRef.current);
    }
    
    frameUpdateIntervalRef.current = setInterval(async () => {
      if (!isDetectingRef.current) return;
      
      try {
        const response = await axios.get('/api/realtime/frame', {
          headers: { Authorization: `Bearer ${token}` }
        });
        
        if (response.data.frame) {
          setCurrentFrame(response.data.frame);
          setDetectionResult(response.data.result);
          setFrameIdx(response.data.frame_idx ?? Date.now());
          
          // 如果有警报，添加到警报列表
          if (response.data.result?.alerts) {
            addAlerts(response.data.result.alerts);
          }
        }
      } catch (error) {
        // 忽略错误（可能是检测未启动）
      }
    }, 100); // 每100ms轮询一次
  };

  // 绘制检测框
  const drawDetections = (result, frame) => {
    const canvas = canvasRef.current;
    const frameSrc = frame || currentFrame;
    if (!canvas || !frameSrc) return;
    
    const ctx = canvas.getContext('2d');
    const img = new Image();
    
    img.onload = () => {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.drawImage(img, 0, 0);
      
      // 绘制检测框
      if (result && result.boxes && result.boxes.length > 0) {
        result.boxes.forEach((box, index) => {
          const [x1, y1, x2, y2] = box;
          const label = result.labels?.[index] || 'unknown';
          const score = result.scores?.[index] || 0;
          
          // 绘制边界框
          ctx.strokeStyle = score >= confidence ? '#ff4d4f' : '#1890ff';
          ctx.lineWidth = 2;
          ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
          
          // 绘制标签和置信度
          const text = `${label}: ${(score * 100).toFixed(1)}%`;
          ctx.fillStyle = score >= confidence ? '#ff4d4f' : '#1890ff';
          ctx.font = '16px Arial';
          ctx.fillRect(x1, y1 - 25, ctx.measureText(text).width + 10, 25);
          ctx.fillStyle = 'white';
          ctx.fillText(text, x1 + 5, y1 - 5);
        });
      }
    };
    
    img.src = frameSrc;
  };

  // 添加警报
  const addAlerts = (newAlerts) => {
    setAlerts(prev => {
      const combined = [...newAlerts, ...prev];
      // 限制最多显示50条警报
      return combined.slice(0, 50);
    });
    
    // 如果有警报，自动上传
    newAlerts.forEach(alert => {
      uploadAlert(alert);
    });
  };

  // 上传警报到系统
  const uploadAlert = async (alert) => {
    try {
      await axios.post('/api/realtime/upload-alert', alert, {
        headers: { Authorization: `Bearer ${token}` }
      });
    } catch (error) {
      console.error('上传警报失败:', error);
    }
  };

  // 更新置信度阈值
  const handleConfidenceChange = async (value) => {
    setConfidence(value);
    try {
      await axios.post('/api/realtime/threshold', { threshold: value }, {
        headers: { 
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });
    } catch (error) {
      message.error('更新置信度阈值失败');
    }
  };

  // 模拟警报
  const simulateAlert = async () => {
    try {
      const response = await axios.post('/api/realtime/simulate-alert', {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      const alert = {
        id: response.data.alert.id,
        timestamp: response.data.alert.timestamp,
        event_type: response.data.alert.event_type,
        behavior_type: response.data.alert.behavior_type,
        confidence: response.data.alert.confidence,
        simulated: true
      };
      
      addAlerts([alert]);
      message.success('模拟警报已创建');
    } catch (error) {
      message.error('创建模拟警报失败: ' + (error.response?.data?.detail || error.message));
    }
  };

  // 回放警报前5秒
  const replayAlert = (alert) => {
    // TODO: 实现视频回放功能
    message.info(`回放警报 ${alert.id} 触发前5秒的视频`);
  };

  // 格式化时间
  const formatTime = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleString('zh-CN');
  };

  return (
    <div className="realtime-detection">
      <Row gutter={16}>
        {/* 左侧：视频面板和控制台 */}
        <Col span={16}>
          <Card title="实时视频检测面板" className="video-panel">
            <div className="video-container">
              <canvas ref={canvasRef} className="video-canvas" />
              {!currentFrame && (
                <div className="video-placeholder">
                  <Text type="secondary">等待视频流...</Text>
                </div>
              )}
            </div>
          </Card>

          {/* 核心控制台 */}
          <Card title="核心控制台" className="control-panel" style={{ marginTop: 16 }}>
            <Space direction="vertical" style={{ width: '100%' }} size="large">
              {/* 多模态风险面板（来自 /api/multimodal/report 的 risk_update 推送） */}
              <div>
                <Text strong style={{ display: 'block', marginBottom: 8 }}>多模态风险（实时）</Text>
                {latestRisk ? (
                  <>
                    <Space direction="vertical" style={{ width: '100%' }}>
                      <Text type="secondary">
                        设备: {latestRisk.device_id} ｜ 位置: {latestRisk.location}
                      </Text>
                      {Array.isArray(latestRisk.fusion) && latestRisk.fusion.length > 0 && (
                        <Space size="small" wrap>
                          {latestRisk.fusion.map((f, idx) => (
                            <Tag
                              key={`${f.event_type || 'unknown'}_${idx}`}
                              color={f.decision === 'confirmed' ? 'red' : (f.decision === 'suspected' ? 'orange' : 'blue')}
                            >
                              {f.event_type}：{Math.round((f.confidence || 0) * 100)}%（{f.decision}）
                            </Tag>
                          ))}
                        </Space>
                      )}
                      <Space size="large" wrap>
                        <div style={{ width: 180 }}>
                          <Text>物品风险分</Text>
                          <Progress percent={Math.round((latestRisk.scores?.video_object || 0) * 100)} status="active" />
                        </div>
                        <div style={{ width: 180 }}>
                          <Text>行为风险分</Text>
                          <Progress percent={Math.round((latestRisk.scores?.video_behavior || 0) * 100)} status="active" />
                        </div>
                        <div style={{ width: 180 }}>
                          <Text>音频风险分</Text>
                          <Progress percent={Math.round((latestRisk.scores?.audio || 0) * 100)} status="active" />
                        </div>
                      </Space>
                      {Array.isArray(latestRisk.created_event_ids) && latestRisk.created_event_ids.length > 0 && (
                        <Text type="secondary">
                          已创建事件: {latestRisk.created_event_ids.join(', ')}
                        </Text>
                      )}
                    </Space>
                    <Divider style={{ margin: '12px 0' }} />
                  </>
                ) : (
                  <Text type="secondary">暂无多模态风险推送（等待模型上报）</Text>
                )}
              </div>

              {/* 视频源选择 */}
              <div>
                <Text strong style={{ display: 'block', marginBottom: 8 }}>视频源:</Text>
                <Radio.Group 
                  value={useVideoFile ? 'file' : 'camera'} 
                  onChange={(e) => {
                    setUseVideoFile(e.target.value === 'file');
                    if (!isDetecting) {
                      // 设置默认视频路径
                      if (e.target.value === 'file') {
                        setVideoSource('D:\\data\\test.mp4');
                      } else {
                        setVideoSource('0');
                      }
                    }
                  }}
                  disabled={isDetecting}
                >
                  <Radio.Button value="camera">
                    <VideoCameraOutlined /> 摄像头
                  </Radio.Button>
                  <Radio.Button value="file">
                    <FileOutlined /> 视频文件
                  </Radio.Button>
                </Radio.Group>
                {useVideoFile && (
                  <Input
                    placeholder="输入视频文件路径，例如：D:\data\test.mp4"
                    value={videoSource}
                    onChange={(e) => setVideoSource(e.target.value)}
                    disabled={isDetecting}
                    style={{ marginTop: 8 }}
                    allowClear
                  />
                )}
              </div>

              {/* 启动/停止按钮 */}
              <div>
                <Button
                  type={isDetecting ? 'default' : 'primary'}
                  icon={isDetecting ? <PauseCircleOutlined /> : <PlayCircleOutlined />}
                  size="large"
                  onClick={isDetecting ? stopDetection : startDetection}
                  style={{ width: 200 }}
                >
                  {isDetecting ? '停止检测' : '启动检测'}
                </Button>
              </div>

              {/* 置信度调节滑块 */}
              <div>
                <Text>置信度阈值: {(confidence * 100).toFixed(0)}%</Text>
                <Slider
                  min={0}
                  max={1}
                  step={0.05}
                  value={confidence}
                  onChange={handleConfidenceChange}
                  marks={{
                    0: '0%',
                    0.5: '50%',
                    1: '100%'
                  }}
                />
              </div>

              {/* 一键模拟警报 */}
              <div>
                <Button
                  type="dashed"
                  icon={<WarningOutlined />}
                  onClick={simulateAlert}
                  size="large"
                  style={{ width: 200 }}
                >
                  一键模拟警报
                </Button>
              </div>
            </Space>
          </Card>
        </Col>

        {/* 右侧：警报日志 */}
        <Col span={8}>
          <Card
            title={
              <Space>
                <WarningOutlined />
                <span>实时警报日志</span>
                <Tag color="red">{alerts.length}</Tag>
              </Space>
            }
            className="alert-panel"
          >
            <List
              dataSource={alerts}
              renderItem={(alert) => (
                <List.Item
                  className="alert-item"
                  onClick={() => replayAlert(alert)}
                  style={{ cursor: 'pointer' }}
                >
                  <List.Item.Meta
                    title={
                      <Space>
                        <Tag color="red">{alert.behavior_type || 'fighting'}</Tag>
                        {alert.simulated && <Tag color="orange">模拟</Tag>}
                      </Space>
                    }
                    description={
                      <div>
                        <div>{formatTime(alert.timestamp)}</div>
                        <div>置信度: {(alert.confidence * 100).toFixed(1)}%</div>
                      </div>
                    }
                  />
                </List.Item>
              )}
              locale={{ emptyText: '暂无警报' }}
              style={{ maxHeight: 600, overflowY: 'auto' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 隐藏的视频元素用于回放 */}
      <video ref={replayVideoRef} style={{ display: 'none' }} />
    </div>
  );
};

export default RealtimeDetection;

