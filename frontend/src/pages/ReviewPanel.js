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

  // WebSocket connection
  const { alerts } = useWebSocket(token);

  // Get pending review events list
  const fetchEvents = async () => {
    setLoading(true);
    try {
      const response = await getEvents({ status: 'pending' });
      // Sort by priority
      const sortedEvents = response.data.sort((a, b) => b.priority - a.priority);
      setEvents(sortedEvents);
    } catch (error) {
      message.error('Failed to get events list');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  // Handle new alerts
  useEffect(() => {
    if (alerts.length > 0) {
      const latestAlert = alerts[alerts.length - 1];
      message.warning(`New alert: ${latestAlert.location} - ${latestAlert.event_type}`, 5);
      fetchEvents(); // Refresh events list
    }
  }, [alerts]);

  // Select event for review
  const handleSelectEvent = (event) => {
    setSelectedEvent(event);
    setReviewResult('');
    setReviewNotes('');
  };

  // Open review modal
  const handleReview = () => {
    if (!selectedEvent) {
      message.warning('Please select an event to review first');
      return;
    }
    setReviewModalVisible(true);
  };

  // Submit review result
  const handleSubmitReview = async () => {
    if (!reviewResult) {
      message.warning('Please select review result');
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
      message.success('Review successful');
      setReviewModalVisible(false);
      setSelectedEvent(null);
      fetchEvents(); // Refresh list
    } catch (error) {
      message.error('Review failed: ' + (error.response?.data?.detail || error.message));
    }
  };

  // Get event type color
  const getEventTypeColor = (type) => {
    const colors = {
      'Physical conflict': 'red',
      'Abnormal gathering': 'orange',
      'Verbal bullying': 'volcano',
      'Cyber bullying': 'purple',
      'Social isolation': 'cyan',
      'Other': 'default'
    };
    return colors[type] || 'default';
  };

  // Get priority color
  const getPriorityColor = (priority) => {
    if (priority >= 8) return 'red';
    if (priority >= 5) return 'orange';
    return 'green';
  };

  return (
    <div style={{ padding: '24px', display: 'flex', gap: '16px', height: 'calc(100vh - 64px)' }}>
      {/* Left: Events list */}
      <Card
        title="Pending Review Events"
        style={{ width: '400px', overflowY: 'auto' }}
        extra={
          <Button size="small" onClick={fetchEvents}>
            Refresh
          </Button>
        }
      >
        <Spin spinning={loading}>
          {events.length === 0 ? (
            <Empty description="No pending review events" />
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
                          Priority: {event.priority}
                        </Tag>
                      </Space>
                    }
                    description={
                      <div>
                        <div>Location: {event.location}</div>
                        <div>Time: {dayjs(event.occurred_at).format('YYYY-MM-DD HH:mm:ss')}</div>
                        <div>Confidence: {(event.confidence * 100).toFixed(1)}%</div>
                      </div>
                    }
                  />
                </List.Item>
              )}
            />
          )}
        </Spin>
      </Card>

      {/* Right: Event details and review */}
      <Card
        title={selectedEvent ? `Event Details - ${selectedEvent.event_id}` : 'Please select an event'}
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        extra={
          selectedEvent && (
            <Button type="primary" icon={<CheckCircleOutlined />} onClick={handleReview}>
              Review Event
            </Button>
          )
        }
      >
        {selectedEvent ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', height: '100%' }}>
            {/* Event basic information */}
            <Card size="small" title="Basic Information">
              <Space direction="vertical" style={{ width: '100%' }}>
                <div><strong>Event ID:</strong> {selectedEvent.event_id}</div>
                <div><strong>Occurrence Time:</strong> {dayjs(selectedEvent.occurred_at).format('YYYY-MM-DD HH:mm:ss')}</div>
                <div><strong>Occurrence Location:</strong> {selectedEvent.location}</div>
                <div><strong>Alert Type:</strong> <Tag color={getEventTypeColor(selectedEvent.event_type)}>{selectedEvent.event_type}</Tag></div>
                <div><strong>AI Confidence:</strong> {(selectedEvent.confidence * 100).toFixed(1)}%</div>
                <div><strong>Priority:</strong> <Tag color={getPriorityColor(selectedEvent.priority)}>{selectedEvent.priority}</Tag></div>
              </Space>
            </Card>

            {/* Video clip player */}
            {selectedEvent.video_urls && selectedEvent.video_urls.length > 0 && (
              <Card size="small" title="Video Segments">
                <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
                  {selectedEvent.video_urls.map((url, index) => (
                    <div key={index} style={{ width: '100%', maxWidth: '400px' }}>
                      <div style={{ marginBottom: '8px' }}>
                        {selectedEvent.video_segments && selectedEvent.video_segments[index] 
                          ? `Segment ${index + 1}: ${selectedEvent.video_segments[index].description || 'Key Segment'}`
                          : `Video ${index + 1}`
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

            {/* Audio files */}
            {selectedEvent.audio_urls && selectedEvent.audio_urls.length > 0 && (
              <Card size="small" title="Audio Files">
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
          <Empty description="Please select an event from the left list for review" />
        )}
      </Card>

      {/* Review modal */}
      <Modal
        title="Event Review"
        open={reviewModalVisible}
        onOk={handleSubmitReview}
        onCancel={() => setReviewModalVisible(false)}
        okText="Submit Review"
        cancelText="Cancel"
        width={600}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          <div>
            <div style={{ marginBottom: '8px' }}><strong>Review Result:</strong></div>
            <Select
              style={{ width: '100%' }}
              placeholder="Please select review result"
              value={reviewResult}
              onChange={setReviewResult}
            >
              <Option value="confirm_bullying">
                <CheckCircleOutlined style={{ color: 'red' }} /> Confirm Bullying
              </Option>
              <Option value="confirm_playful">
                <WarningOutlined style={{ color: 'orange' }} /> Confirm as Playful
              </Option>
              <Option value="false_positive">
                <CloseCircleOutlined style={{ color: 'green' }} /> False Positive
              </Option>
            </Select>
          </div>
          <div>
            <div style={{ marginBottom: '8px' }}><strong>Review Notes:</strong></div>
            <TextArea
              rows={6}
              placeholder="Enter review notes (optional)"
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

