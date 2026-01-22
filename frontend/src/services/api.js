import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: add token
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

// Response interceptor: handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired, clear token and redirect to login page
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Authentication related APIs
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

// Event related APIs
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

// Comment related APIs
export const getEventComments = async (eventId) => {
  return api.get(`/comments/event/${eventId}`);
};

export const createComment = async (commentData) => {
  return api.post('/comments', commentData);
};

// Dashboard APIs
export const getDashboardStats = async (params = {}) => {
  return api.get('/dashboard/stats', { params });
};

export default api;

