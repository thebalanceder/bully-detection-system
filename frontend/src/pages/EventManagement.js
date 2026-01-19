import React, { useState, useEffect } from 'react';
import { Table, Tag, Button, Space, Modal, Select, Input, message, Card, Timeline } from 'antd';
import { EyeOutlined, EditOutlined, MessageOutlined } from '@ant-design/icons';
import { getEvents, updateEvent, getEventComments, createComment } from '../services/api';
import { useAuth } from '../context/AuthContext';
import dayjs from 'dayjs';

const { TextArea } = Input;
const { Option } = Select;

const EventManagement = () => {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [detailModalVisible, setDetailModalVisible] = useState(false);
  const [commentModalVisible, setCommentModalVisible] = useState(false);
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    fetchEvents();
  }, [statusFilter]);

  const fetchEvents = async () => {
    setLoading(true);
    try {
      const params = statusFilter !== 'all' ? { status: statusFilter } : {};
      const response = await getEvents(params);
      setEvents(response.data);
    } catch (error) {
      message.error('获取事件列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetail = async (event) => {
    setSelectedEvent(event);
    setDetailModalVisible(true);
    // 加载评论
    try {
      const response = await getEventComments(event.id);
      setComments(response.data);
    } catch (error) {
      message.error('加载评论失败');
    }
  };

  const handleStatusChange = async (eventId, newStatus) => {
    try {
      await updateEvent(eventId, { status: newStatus });
      message.success('状态更新成功');
      fetchEvents();
      if (selectedEvent && selectedEvent.id === eventId) {
        setSelectedEvent({ ...selectedEvent, status: newStatus });
      }
    } catch (error) {
      message.error('状态更新失败');
    }
  };

  const handleAddComment = async () => {
    if (!newComment.trim()) {
      message.warning('请输入评论内容');
      return;
    }

    try {
      await createComment({
        event_id: selectedEvent.id,
        content: newComment
      });
      message.success('评论添加成功');
      setNewComment('');
      // 刷新评论列表
      const response = await getEventComments(selectedEvent.id);
      setComments(response.data);
    } catch (error) {
      message.error('添加评论失败');
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      '待处理': 'orange',
      '调查中': 'blue',
      '已约谈家长': 'purple',
      '已心理介入': 'cyan',
      '已闭环': 'green',
      '误报': 'default'
    };
    return colors[status] || 'default';
  };

  const columns = [
    {
      title: '事件ID',
      dataIndex: 'event_id',
      key: 'event_id',
    },
    {
      title: '发生时间',
      dataIndex: 'occurred_at',
      key: 'occurred_at',
      render: (text) => dayjs(text).format('YYYY-MM-DD HH:mm:ss'),
    },
    {
      title: '地点',
      dataIndex: 'location',
      key: 'location',
    },
    {
      title: '类型',
      dataIndex: 'event_type',
      key: 'event_type',
      render: (type) => <Tag>{type}</Tag>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => <Tag color={getStatusColor(status)}>{status}</Tag>,
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      sorter: (a, b) => a.priority - b.priority,
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EyeOutlined />}
            onClick={() => handleViewDetail(record)}
          >
            查看详情
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: '24px' }}>
      <Card
        title="事件管理"
        extra={
          <Select
            style={{ width: 150 }}
            value={statusFilter}
            onChange={setStatusFilter}
          >
            <Option value="all">全部状态</Option>
            <Option value="待处理">待处理</Option>
            <Option value="调查中">调查中</Option>
            <Option value="已约谈家长">已约谈家长</Option>
            <Option value="已心理介入">已心理介入</Option>
            <Option value="已闭环">已闭环</Option>
            <Option value="误报">误报</Option>
          </Select>
        }
      >
        <Table
          columns={columns}
          dataSource={events}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      {/* 事件详情模态框 */}
      <Modal
        title={`事件详情 - ${selectedEvent?.event_id}`}
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        footer={null}
        width={1000}
      >
        {selectedEvent && (
          <div>
            <Card title="基本信息" size="small" style={{ marginBottom: '16px' }}>
              <Space direction="vertical" style={{ width: '100%' }}>
                <div><strong>事件ID:</strong> {selectedEvent.event_id}</div>
                <div><strong>发生时间:</strong> {dayjs(selectedEvent.occurred_at).format('YYYY-MM-DD HH:mm:ss')}</div>
                <div><strong>发生地点:</strong> {selectedEvent.location}</div>
                <div><strong>预警类型:</strong> <Tag>{selectedEvent.event_type}</Tag></div>
                <div><strong>当前状态:</strong> <Tag color={getStatusColor(selectedEvent.status)}>{selectedEvent.status}</Tag></div>
                <div><strong>优先级:</strong> {selectedEvent.priority}</div>
                {selectedEvent.review_result && (
                  <div><strong>复核结果:</strong> {selectedEvent.review_result}</div>
                )}
                {selectedEvent.review_notes && (
                  <div><strong>复核备注:</strong> {selectedEvent.review_notes}</div>
                )}
              </Space>
            </Card>

            <Card
              title="状态管理"
              size="small"
              style={{ marginBottom: '16px' }}
              extra={
                <Select
                  style={{ width: 150 }}
                  value={selectedEvent.status}
                  onChange={(value) => handleStatusChange(selectedEvent.id, value)}
                >
                  <Option value="待处理">待处理</Option>
                  <Option value="调查中">调查中</Option>
                  <Option value="已约谈家长">已约谈家长</Option>
                  <Option value="已心理介入">已心理介入</Option>
                  <Option value="已闭环">已闭环</Option>
                </Select>
              }
            >
              <Timeline
                items={[
                  { children: '事件创建', color: 'blue' },
                  { children: `复核结果: ${selectedEvent.review_result || '待复核'}`, color: selectedEvent.review_result ? 'green' : 'gray' },
                  { children: `当前状态: ${selectedEvent.status}`, color: 'red' },
                ]}
              />
            </Card>

            <Card
              title="内部沟通"
              size="small"
              extra={
                <Button
                  type="primary"
                  icon={<MessageOutlined />}
                  onClick={() => setCommentModalVisible(true)}
                >
                  添加评论
                </Button>
              }
            >
              {comments.length === 0 ? (
                <div style={{ color: '#999', textAlign: 'center', padding: '20px' }}>
                  暂无评论
                </div>
              ) : (
                <Space direction="vertical" style={{ width: '100%' }}>
                  {comments.map((comment) => (
                    <Card key={comment.id} size="small">
                      <div><strong>{comment.author_name}</strong></div>
                      <div style={{ marginTop: '8px' }}>{comment.content}</div>
                      <div style={{ marginTop: '8px', color: '#999', fontSize: '12px' }}>
                        {dayjs(comment.created_at).format('YYYY-MM-DD HH:mm:ss')}
                      </div>
                    </Card>
                  ))}
                </Space>
              )}
            </Card>
          </div>
        )}
      </Modal>

      {/* 添加评论模态框 */}
      <Modal
        title="添加评论"
        open={commentModalVisible}
        onOk={handleAddComment}
        onCancel={() => {
          setCommentModalVisible(false);
          setNewComment('');
        }}
        okText="提交"
        cancelText="取消"
      >
        <TextArea
          rows={6}
          placeholder="请输入评论内容..."
          value={newComment}
          onChange={(e) => setNewComment(e.target.value)}
        />
      </Modal>
    </div>
  );
};

export default EventManagement;

