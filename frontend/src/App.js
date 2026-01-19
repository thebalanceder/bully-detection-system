import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import 'antd/dist/reset.css';
import './App.css';

import Layout from './components/Layout';
import Login from './pages/Login';
import ReviewPanel from './pages/ReviewPanel';
import EventManagement from './pages/EventManagement';
import Dashboard from './pages/Dashboard';
import RealtimeDetection from './pages/RealtimeDetection';
import { AuthProvider, useAuth } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';

function AppRoutes() {
  const { isAuthenticated } = useAuth();

  return (
    <Routes>
      <Route path="/login" element={!isAuthenticated ? <Login /> : <Navigate to="/" />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/review" />} />
        <Route path="review" element={<ReviewPanel />} />
        <Route path="events" element={<EventManagement />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="realtime" element={<RealtimeDetection />} />
      </Route>
    </Routes>
  );
}

function App() {
  return (
    <ConfigProvider locale={zhCN}>
      <AuthProvider>
        <Router>
          <AppRoutes />
        </Router>
      </AuthProvider>
    </ConfigProvider>
  );
}

export default App;

