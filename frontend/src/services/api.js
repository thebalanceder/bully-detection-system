import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器：添加token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器：处理错误
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // token过期，清除token并跳转到登录页
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// 认证相关API
export const login = async (username, password) => {
  const formData = new FormData();
  formData.append('username', username);
  formData.append('password', password);
  return api.post('/auth/login', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const getCurrentUser = async () => {
  return api.get('/auth/me');
};

// 事件相关API
export const receiveAlert = async (alert, apiKey) => {
  return api.post('/events/alert', alert, {
    params: { api_key: apiKey },
  });
};

export const getEvents = async (params = {}) => {
  return api.get('/events', { params });
};

export const getEvent = async (eventId) => {
  return api.get(`/events/${eventId}`);
};

export const updateEvent = async (eventId, data) => {
  return api.put(`/events/${eventId}`, data);
};

export const reviewEvent = async (eventId, reviewData) => {
  return api.post(`/events/${eventId}/review`, reviewData);
};

// 评论相关API
export const getEventComments = async (eventId) => {
  return api.get(`/comments/event/${eventId}`);
};

export const createComment = async (commentData) => {
  return api.post('/comments', commentData);
};

// 数据看板API
export const getDashboardStats = async (params = {}) => {
  return api.get('/dashboard/stats', { params });
};

export default api;

