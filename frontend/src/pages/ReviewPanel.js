import React, { useState, useEffect, useRef } from 'react';
import { Card, Button, Space, Tag, List, Modal, Select, Input, message, Spin, Empty } from 'antd';
import { PlayCircleOutlined, CheckCircleOutlined, CloseCircleOutlined, WarningOutlined } from '@ant-design/icons';
import ReactPlayer from 'react-player';
import { useWebSocket } from '../hooks/useWebSocket';
import { reviewEvent, getEvents } from '../services/api';
import { useAuth } from '../context/AuthContext';
import dayjs from 'dayjs';

const { TextArea } = Input;
const { Option } = Select;

const ReviewPanel = () => {
  const [events, setEvents] = useState([]);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [loading, setLoading] = useState(false);
  const [reviewModalVisible, setReviewModalVisible] = useState(false);
  const [reviewResult, setReviewResult] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');
  const { token } = useAuth();
  const playerRef = useRef(null);

  // WebSocket连接
  const { alerts } = useWebSocket(token);

  // 获取待复核事件列表
  const fetchEvents = async () => {
    setLoading(true);
    try {
      const response = await getEvents({ status: '待处理' });
      // 按优先级排序
      const sortedEvents = response.data.sort((a, b) => b.priority - a.priority);
      setEvents(sortedEvents);
    } catch (error) {
      message.error('获取事件列表失败');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  // 处理新预警
  useEffect(() => {
    if (alerts.length > 0) {
      const latestAlert = alerts[alerts.length - 1];
      message.warning(`新预警: ${latestAlert.location} - ${latestAlert.event_type}`, 5);
      fetchEvents(); // 刷新事件列表
    }
  }, [alerts]);

  // 选择事件进行复核
  const handleSelectEvent = (event) => {
    setSelectedEvent(event);
    setReviewResult('');
    setReviewNotes('');
  };

  // 打开复核模态框
  const handleReview = () => {
    if (!selectedEvent) {
      message.warning('请先选择要复核的事件');
      return;
    }
    setReviewModalVisible(true);
  };

  // 提交复核结果
  const handleSubmitReview = async () => {
    if (!reviewResult) {
      message.warning('请选择复核结果');
      return;
    }

    try {
      await reviewEvent(selectedEvent.id, {
        result: reviewResult,
        notes: reviewNotes,
        feedback_data: {
          event_id: selectedEvent.event_id,
          review_result: reviewResult,
          timestamp: new Date().toISOString()
        }
      });
      message.success('复核成功');
      setReviewModalVisible(false);
      setSelectedEvent(null);
      fetchEvents(); // 刷新列表
    } catch (error) {
      message.error('复核失败: ' + (error.response?.data?.detail || error.message));
    }
  };

  // 获取事件类型颜色
  const getEventTypeColor = (type) => {
    const colors = {
      '肢体冲突': 'red',
      '异常聚集': 'orange',
      '言语欺凌': 'volcano',
      '网络欺凌': 'purple',
      '孤立排挤': 'cyan',
      '其他': 'default'
    };
    return colors[type] || 'default';
  };

  // 获取优先级颜色
  const getPriorityColor = (priority) => {
    if (priority >= 8) return 'red';
    if (priority >= 5) return 'orange';
    return 'green';
  };

  return (
    <div style={{ padding: '24px', display: 'flex', gap: '16px', height: 'calc(100vh - 64px)' }}>
      {/* 左侧：事件列表 */}
      <Card
        title="待复核事件"
        style={{ width: '400px', overflowY: 'auto' }}
        extra={
          <Button size="small" onClick={fetchEvents}>
            刷新
          </Button>
        }
      >
        <Spin spinning={loading}>
          {events.length === 0 ? (
            <Empty description="暂无待复核事件" />
          ) : (
            <List
              dataSource={events}
              renderItem={(event) => (
                <List.Item
                  style={{
                    cursor: 'pointer',
                    backgroundColor: selectedEvent?.id === event.id ? '#e6f7ff' : 'transparent',
                    padding: '12px',
                    marginBottom: '8px',
                    borderRadius: '4px'
                  }}
                  onClick={() => handleSelectEvent(event)}
                >
                  <List.Item.Meta
                    title={
                      <Space>
                        <Tag color={getEventTypeColor(event.event_type)}>{event.event_type}</Tag>
                        <Tag color={getPriorityColor(event.priority)}>
                          优先级: {event.priority}
                        </Tag>
                      </Space>
                    }
                    description={
                      <div>
                        <div>地点: {event.location}</div>
                        <div>时间: {dayjs(event.occurred_at).format('YYYY-MM-DD HH:mm:ss')}</div>
                        <div>置信度: {(event.confidence * 100).toFixed(1)}%</div>
                      </div>
                    }
                  />
                </List.Item>
              )}
            />
          )}
        </Spin>
      </Card>

      {/* 右侧：事件详情和复核 */}
      <Card
        title={selectedEvent ? `事件详情 - ${selectedEvent.event_id}` : '请选择事件'}
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        extra={
          selectedEvent && (
            <Button type="primary" icon={<CheckCircleOutlined />} onClick={handleReview}>
              复核事件
            </Button>
          )
        }
      >
        {selectedEvent ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', height: '100%' }}>
            {/* 事件基本信息 */}
            <Card size="small" title="基本信息">
              <Space direction="vertical" style={{ width: '100%' }}>
                <div><strong>事件ID:</strong> {selectedEvent.event_id}</div>
                <div><strong>发生时间:</strong> {dayjs(selectedEvent.occurred_at).format('YYYY-MM-DD HH:mm:ss')}</div>
                <div><strong>发生地点:</strong> {selectedEvent.location}</div>
                <div><strong>预警类型:</strong> <Tag color={getEventTypeColor(selectedEvent.event_type)}>{selectedEvent.event_type}</Tag></div>
                <div><strong>AI置信度:</strong> {(selectedEvent.confidence * 100).toFixed(1)}%</div>
                <div><strong>优先级:</strong> <Tag color={getPriorityColor(selectedEvent.priority)}>{selectedEvent.priority}</Tag></div>
              </Space>
            </Card>

            {/* 视频片段播放器 */}
            {selectedEvent.video_urls && selectedEvent.video_urls.length > 0 && (
              <Card size="small" title="视频片段">
                <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
                  {selectedEvent.video_urls.map((url, index) => (
                    <div key={index} style={{ width: '100%', maxWidth: '400px' }}>
                      <div style={{ marginBottom: '8px' }}>
                        {selectedEvent.video_segments && selectedEvent.video_segments[index] 
                          ? `片段 ${index + 1}: ${selectedEvent.video_segments[index].description || '关键片段'}`
                          : `视频 ${index + 1}`
                        }
                      </div>
                      <ReactPlayer
                        ref={playerRef}
                        url={url}
                        controls
                        width="100%"
                        height="225px"
                        playing={false}
                      />
                    </div>
                  ))}
                </div>
              </Card>
            )}

            {/* 音频文件 */}
            {selectedEvent.audio_urls && selectedEvent.audio_urls.length > 0 && (
              <Card size="small" title="音频文件">
                <Space direction="vertical">
                  {selectedEvent.audio_urls.map((url, index) => (
                    <ReactPlayer
                      key={index}
                      url={url}
                      controls
                      width="100%"
                    />
                  ))}
                </Space>
              </Card>
            )}
          </div>
        ) : (
          <Empty description="请从左侧列表选择一个事件进行复核" />
        )}
      </Card>

      {/* 复核模态框 */}
      <Modal
        title="事件复核"
        open={reviewModalVisible}
        onOk={handleSubmitReview}
        onCancel={() => setReviewModalVisible(false)}
        okText="提交复核"
        cancelText="取消"
        width={600}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          <div>
            <div style={{ marginBottom: '8px' }}><strong>复核结果:</strong></div>
            <Select
              style={{ width: '100%' }}
              placeholder="请选择复核结果"
              value={reviewResult}
              onChange={setReviewResult}
            >
              <Option value="确认欺凌">
                <CheckCircleOutlined style={{ color: 'red' }} /> 确认欺凌
              </Option>
              <Option value="确认为嬉闹">
                <WarningOutlined style={{ color: 'orange' }} /> 确认为嬉闹
              </Option>
              <Option value="误报">
                <CloseCircleOutlined style={{ color: 'green' }} /> 误报
              </Option>
            </Select>
          </div>
          <div>
            <div style={{ marginBottom: '8px' }}><strong>复核备注:</strong></div>
            <TextArea
              rows={6}
              placeholder="请输入复核备注（可选）"
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
            />
          </div>
        </Space>
      </Modal>
    </div>
  );
};

export default ReviewPanel;

