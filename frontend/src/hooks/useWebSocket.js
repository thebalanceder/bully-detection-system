import { useState, useEffect, useRef } from 'react';

const WS_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8001/ws';

export const useWebSocket = (token) => {
  const [alerts, setAlerts] = useState([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  useEffect(() => {
    if (!token) {
      return;
    }

    const connect = () => {
      try {
        const ws = new WebSocket(`${WS_URL}?token=${token}`);
        wsRef.current = ws;

        ws.onopen = () => {
          console.log('WebSocket连接已建立');
          setConnected(true);
          
          // 清除重连定时器
          if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
            reconnectTimeoutRef.current = null;
          }
        };

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            
            // 处理新预警消息
            if (data.type === 'new_alert') {
              setAlerts((prev) => [...prev, data]);
            } else if (data.type === 'connection') {
              console.log('WebSocket消息:', data.message);
            } else if (data.type === 'pong') {
              // 心跳响应
              console.log('收到心跳响应');
            }
          } catch (error) {
            console.error('解析WebSocket消息失败:', error);
          }
        };

        ws.onerror = (error) => {
          console.error('WebSocket错误:', error);
          setConnected(false);
        };

        ws.onclose = () => {
          console.log('WebSocket连接已关闭');
          setConnected(false);
          
          // 自动重连（5秒后）
          if (!reconnectTimeoutRef.current) {
            reconnectTimeoutRef.current = setTimeout(() => {
              reconnectTimeoutRef.current = null;
              connect();
            }, 5000);
          }
        };
      } catch (error) {
        console.error('WebSocket连接失败:', error);
        setConnected(false);
      }
    };

    connect();

    // 心跳检测（每30秒发送一次ping）
    const pingInterval = setInterval(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping' }));
      }
    }, 30000);

    return () => {
      // 清理
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      clearInterval(pingInterval);
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [token]);

  return { alerts, connected };
};

