import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Spin, message } from 'antd';
import { AlertOutlined, CheckCircleOutlined, ClockCircleOutlined, ExclamationCircleOutlined } from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { getDashboardStats } from '../services/api';
import dayjs from 'dayjs';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
    // 每30秒刷新一次数据
    const interval = setInterval(fetchStats, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const response = await getDashboardStats({ days: 30 });
      setStats(response.data);
    } catch (error) {
      message.error('获取统计数据失败');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '100px' }}>
        <Spin size="large" />
      </div>
    );
  }

  if (!stats) {
    return <div>暂无数据</div>;
  }

  // 事件类型分布图表配置
  const eventsByTypeOption = {
    title: {
      text: '事件类型分布',
      left: 'center'
    },
    tooltip: {
      trigger: 'item',
      formatter: '{a} <br/>{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [
      {
        name: '事件类型',
        type: 'pie',
        radius: '50%',
        data: Object.entries(stats.events_by_type).map(([name, value]) => ({
          value,
          name
        })),
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowOffsetX: 0,
            shadowColor: 'rgba(0, 0, 0, 0.5)'
          }
        }
      }
    ]
  };

  // 地点分布图表配置
  const eventsByLocationOption = {
    title: {
      text: '高频发生地点',
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'shadow'
      }
    },
    xAxis: {
      type: 'category',
      data: Object.keys(stats.events_by_location).slice(0, 10),
      axisLabel: {
        rotate: 45
      }
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '事件数量',
        type: 'bar',
        data: Object.values(stats.events_by_location).slice(0, 10),
        itemStyle: {
          color: '#1890ff'
        }
      }
    ]
  };

  // 时间分布图表配置
  const eventsByTimeOption = {
    title: {
      text: '事件发生时间分布（按小时）',
      left: 'center'
    },
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: Object.keys(stats.events_by_time).sort((a, b) => parseInt(a) - parseInt(b))
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '事件数量',
        type: 'line',
        data: Object.keys(stats.events_by_time)
          .sort((a, b) => parseInt(a) - parseInt(b))
          .map(hour => stats.events_by_time[hour]),
        smooth: true,
        itemStyle: {
          color: '#52c41a'
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(82, 196, 26, 0.3)' },
              { offset: 1, color: 'rgba(82, 196, 26, 0.1)' }
            ]
          }
        }
      }
    ]
  };

  return (
    <div style={{ padding: '24px' }}>
      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="总预警数"
              value={stats.total_alerts}
              prefix={<AlertOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="误报率"
              value={stats.false_alarm_rate}
              precision={2}
              suffix="%"
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="待处理事件"
              value={stats.pending_events}
              prefix={<ClockCircleOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="已闭环事件"
              value={stats.resolved_events}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginBottom: '24px' }}>
        <Col xs={24} lg={12}>
          <Card title="平均处理时长" extra={`${stats.average_processing_time.toFixed(2)} 小时`}>
            <div style={{ textAlign: 'center', fontSize: '48px', color: '#1890ff' }}>
              {stats.average_processing_time.toFixed(1)}
              <span style={{ fontSize: '24px', marginLeft: '8px' }}>小时</span>
            </div>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="关键指标">
            <Row gutter={[16, 16]}>
              <Col span={12}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: '32px', color: '#1890ff' }}>
                    {stats.pending_events}
                  </div>
                  <div style={{ color: '#999', marginTop: '8px' }}>待处理</div>
                </div>
              </Col>
              <Col span={12}>
                <div style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: '32px', color: '#52c41a' }}>
                    {stats.resolved_events}
                  </div>
                  <div style={{ color: '#999', marginTop: '8px' }}>已闭环</div>
                </div>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card>
            <ReactECharts option={eventsByTypeOption} style={{ height: '400px' }} />
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card>
            <ReactECharts option={eventsByLocationOption} style={{ height: '400px' }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: '16px' }}>
        <Col xs={24}>
          <Card>
            <ReactECharts option={eventsByTimeOption} style={{ height: '400px' }} />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;

