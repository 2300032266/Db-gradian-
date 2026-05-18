/**
 * API Service
 * Handles HTTP requests to the backend API
 */

import axios from 'axios';

// Base API URL - change this to your backend URL
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Create axios instance with default config
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
});

// API Service Functions
export const metricsService = {
  // Get current metrics
  getMetrics: async () => {
    try {
      const response = await api.get('/api/metrics');
      return response.data;
    } catch (error) {
      console.error('Error fetching metrics:', error);
      throw error;
    }
  },

  // Get anomaly score
  getAnomalyScore: async () => {
    try {
      const response = await api.get('/api/anomaly-score');
      return response.data;
    } catch (error) {
      console.error('Error fetching anomaly score:', error);
      throw error;
    }
  },

  // Get alerts
  getAlerts: async () => {
    try {
      const response = await api.get('/api/alerts');
      return response.data;
    } catch (error) {
      console.error('Error fetching alerts:', error);
      throw error;
    }
  },

  // Get historical data
  getHistoricalData: async (timeRange = '1h') => {
    try {
      const response = await api.get(`/api/history?range=${timeRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching historical data:', error);
      throw error;
    }
  },

  // Get model metrics (for analytics page)
  getModelMetrics: async () => {
    try {
      const response = await api.get('/api/model/metrics');
      return response.data;
    } catch (error) {
      console.error('Error fetching model metrics:', error);
      throw error;
    }
  },

  // Get training history
  getTrainingHistory: async () => {
    try {
      const response = await api.get('/api/model/training-history');
      return response.data;
    } catch (error) {
      console.error('Error fetching training history:', error);
      throw error;
    }
  },

  // Get anomaly history by severity
  getAnomalyHistory: async (timeRange = '24h') => {
    try {
      const response = await api.get(`/api/anomaly-history?range=${timeRange}`);
      return response.data;
    } catch (error) {
      console.error('Error fetching anomaly history:', error);
      throw error;
    }
  },

  // Save settings to backend
  saveSettings: async (settings) => {
    try {
      const response = await api.post('/api/settings', settings);
      return response.data;
    } catch (error) {
      console.error('Error saving settings:', error);
      throw error;
    }
  },

  // Load settings from backend
  loadSettings: async () => {
    try {
      const response = await api.get('/api/settings');
      return response.data;
    } catch (error) {
      console.error('Error loading settings:', error);
      throw error;
    }
  },

  // Test database connection
  testConnection: async (connectionData) => {
    try {
      const response = await api.post('/api/settings/test-connection', connectionData);
      return response.data;
    } catch (error) {
      console.error('Error testing connection:', error);
      throw error;
    }
  },

  // Execute mitigation action - Kill long-running queries
  killQuery: async () => {
    try {
      const response = await api.post('/api/mitigation/kill-query');
      return response.data;
    } catch (error) {
      console.error('Error killing query:', error);
      throw error;
    }
  },

  // Execute mitigation action - Scale database resources
  scaleResources: async () => {
    try {
      const response = await api.post('/api/mitigation/scale-resources');
      return response.data;
    } catch (error) {
      console.error('Error scaling resources:', error);
      throw error;
    }
  },

  // Execute mitigation action - Restart idle connections
  restartConnections: async () => {
    try {
      const response = await api.post('/api/mitigation/restart-connections');
      return response.data;
    } catch (error) {
      console.error('Error restarting connections:', error);
      throw error;
    }
  },

  // Execute mitigation action - Load balance
  loadBalance: async () => {
    try {
      const response = await api.post('/api/mitigation/load-balance');
      return response.data;
    } catch (error) {
      console.error('Error load balancing:', error);
      throw error;
    }
  }
};

export default api;
