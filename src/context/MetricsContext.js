/**
 * MetricsContext
 * Global state management for metrics data
 */

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { wsService } from '../services/websocket';
import { metricsService } from '../services/api';

// Create context
const MetricsContext = createContext(null);

// Provider component
export const MetricsProvider = ({ children }) => {
  // State
  const [isConnected, setIsConnected] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  
  // Metrics state
  const [currentMetrics, setCurrentMetrics] = useState({
    cpuUsage: 0,
    memoryUsage: 0,
    diskIOWait: 0,
    activeConnections: 0,
    queryLatency: 0,
    transactionRate: 0,
    deadlocks: 0
  });
  
  const [anomalyScore, setAnomalyScore] = useState(0);
  const [riskProbability, setRiskProbability] = useState(0);
  const [riskLevel, setRiskLevel] = useState('LOW');
  
  // Historical data
  const [historicalData, setHistoricalData] = useState([]);
  
  // Alerts
  const [alerts, setAlerts] = useState([]);
  
  // Predictions
  const [prediction, setPrediction] = useState({
    crashWindow: null,
    earlyWarning: false,
    confidenceScore: 0,
    mitigationActions: []
  });

  // Selected database
  const [selectedDatabase, setSelectedDatabase] = useState('Production DB');
  
  // Get database profile
  const getDatabaseProfile = (dbName) => {
    if (dbName.toLowerCase().includes('production')) {
      return { baseLoad: 0.7, spikeChance: 0.3, name: 'production' };
    } else if (dbName.toLowerCase().includes('staging')) {
      return { baseLoad: 0.5, spikeChance: 0.2, name: 'staging' };
    } else {
      return { baseLoad: 0.3, spikeChance: 0.1, name: 'development' };
    }
  };

  // Update risk level based on anomaly score
  const updateRiskLevel = useCallback((score) => {
    if (score >= 0.7) {
      setRiskLevel('HIGH');
    } else if (score >= 0.4) {
      setRiskLevel('MODERATE');
    } else {
      setRiskLevel('LOW');
    }
  }, []);

  // Add new alert
  const addAlert = useCallback((alert) => {
    setAlerts((prev) => [
      {
        ...alert,
        timestamp: new Date().toISOString()
      },
      ...prev
    ].slice(0, 100)); // Keep last 100 alerts
  }, []);

  // Process incoming WebSocket message
  const handleMessage = useCallback((data) => {
    // Handle metrics from backend
    if (data.type === 'metrics') {
      const payload = data.payload || data;
      setCurrentMetrics({
        cpuUsage: payload.cpuUsage || 0,
        memoryUsage: payload.memoryUsage || 0,
        diskIOWait: payload.diskIOWait || 0,
        activeConnections: payload.activeConnections || 0,
        queryLatency: payload.queryLatency || 0,
        transactionRate: payload.transactionRate || 0,
        deadlocks: payload.deadlocks || 0
      });
      
      // Update anomaly score from metrics
      const score = payload.anomalyScore || 0;
      setAnomalyScore(score);
      setRiskProbability(score);
      updateRiskLevel(score);
      
      // Add to historical data
      setHistoricalData((prev) => {
        const newData = [
          ...prev,
          {
            ...payload,
            timestamp: new Date().toLocaleTimeString()
          }
        ].slice(-50); // Keep last 50 data points
        return newData;
      });
    } else if (data.type === 'anomaly') {
      const payload = data.payload || data;
      const newScore = payload.score || 0;
      setAnomalyScore(newScore);
      setRiskProbability(newScore);
      updateRiskLevel(newScore);
      
      // Add alert if high risk
      if (newScore >= 0.7) {
        addAlert({
          severity: 'HIGH',
          message: `High anomaly detected: ${newScore.toFixed(2)}`,
          metric: 'Anomaly Score'
        });
      }
    } else if (data.type === 'alert') {
      addAlert(data.payload || data);
    }
  }, [addAlert, updateRiskLevel]);

  // Handle direct metrics event from backend
  const handleMetrics = useCallback((data) => {
    setCurrentMetrics({
      cpuUsage: data.cpuUsage || 0,
      memoryUsage: data.memoryUsage || 0,
      diskIOWait: data.diskIOWait || 0,
      activeConnections: data.activeConnections || 0,
      queryLatency: data.queryLatency || 0,
      transactionRate: data.transactionRate || 0,
      deadlocks: data.deadlocks || 0
    });
    
    const score = data.anomalyScore || 0;
    setAnomalyScore(score);
    setRiskProbability(score);
    updateRiskLevel(score);
    
    // Add to historical data
    setHistoricalData((prev) => {
      const newData = [
        ...prev,
        {
          ...data,
          timestamp: new Date().toLocaleTimeString()
        }
      ].slice(-50);
      return newData;
    });
  }, [updateRiskLevel]);

  // Handle direct anomaly event from backend
  const handleAnomaly = useCallback((data) => {
    const newScore = data.score || 0;
    setAnomalyScore(newScore);
    setRiskProbability(newScore);
    updateRiskLevel(newScore);
    
    if (newScore >= 0.7) {
      addAlert({
        severity: 'HIGH',
        message: `High anomaly detected: ${newScore.toFixed(2)}`,
        metric: 'Anomaly Score'
      });
    }
  }, [addAlert, updateRiskLevel]);

  // Handle direct alert event from backend
  const handleAlert = useCallback((data) => {
    addAlert(data);
  }, [addAlert]);

  // Handle prediction event from backend
  const handlePrediction = useCallback((data) => {
    setPrediction({
      crashWindow: data.crashWindow || null,
      earlyWarning: data.earlyWarning || false,
      confidenceScore: data.confidenceScore || 0,
      mitigationActions: data.mitigationActions || []
    });
  }, []);

  // Connect to WebSocket
  const connect = useCallback(async () => {
    try {
      setIsLoading(true);
      await wsService.connect('/');
      setIsConnected(true);
      setError(null);
      
      // Send start_stream event to begin receiving live data
      wsService.send('start_stream', {});
      
      // Fetch initial historical data from backend
      try {
        const history = await metricsService.getHistoricalData('1h');
        if (history && history.length > 0) {
          // Format timestamp for display
          const formattedHistory = history.map(item => ({
            ...item,
            timestamp: new Date(item.timestamp).toLocaleTimeString()
          }));
          setHistoricalData(formattedHistory.slice(-50));
        }
      } catch (histErr) {
        console.log('Could not fetch historical data:', histErr);
      }
      
    } catch (err) {
      console.error('Failed to connect:', err);
      setError('Failed to connect to WebSocket');
      // Start with demo data
      startDemoMode();
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Disconnect from WebSocket
  const disconnect = useCallback(() => {
    wsService.disconnect();
    setIsConnected(false);
  }, []);

  // Demo mode - generates simulated data
  const startDemoMode = useCallback(() => {
    console.log('Starting demo mode...');
    setError(null); // Clear any connection errors
    
    const generateDemoData = () => {
      // Get database profile based on selected database
      const profile = getDatabaseProfile(selectedDatabase);
      const { baseLoad, spikeChance } = profile;
      
      // Random spike chance
      const isSpike = Math.random() < spikeChance;
      const spikeMultiplier = isSpike ? 1.5 : 1;
      
      // Production has higher load, staging medium, dev lower
      const cpu = Math.random() * 60 * baseLoad * spikeMultiplier + 20;
      const memory = Math.random() * 50 * baseLoad * spikeMultiplier + 30;
      const diskIO = Math.random() * 80 * baseLoad * spikeMultiplier + 10;
      const connections = Math.random() * 400 * baseLoad * spikeMultiplier + 50;
      const latency = Math.random() * 400 * baseLoad * spikeMultiplier + 20;
      
      const metrics = {
        cpuUsage: cpu,
        memoryUsage: memory,
        diskIOWait: diskIO,
        activeConnections: Math.round(connections),
        queryLatency: latency,
        transactionRate: Math.random() * 1500 * baseLoad + 300,
        deadlocks: Math.round(Math.random() * 8 * baseLoad)
      };
      
      setCurrentMetrics(metrics);
      
      // Generate anomaly score
      let anomalyScore = 0;
      if (cpu > 80 || memory > 80) {
        anomalyScore = 0.7 + Math.random() * 0.3;
        addAlert({
          severity: 'HIGH',
          message: `High resource usage detected - CPU: ${cpu.toFixed(1)}%, Memory: ${memory.toFixed(1)}%`,
          metric: 'Resource Usage'
        });
      } else if (cpu > 60 || memory > 60) {
        anomalyScore = 0.4 + Math.random() * 0.3;
      }
      
      setAnomalyScore(anomalyScore);
      setRiskProbability(anomalyScore);
      updateRiskLevel(anomalyScore);
      
      // Add to historical data
      setHistoricalData((prev) => {
        const newData = [
          ...prev,
          {
            ...metrics,
            anomalyScore,
            timestamp: new Date().toLocaleTimeString()
          }
        ].slice(-50);
        return newData;
      });
      
      // Prediction
      if (anomalyScore > 0.7) {
        setPrediction({
          crashWindow: '5-10 minutes',
          earlyWarning: true,
          confidenceScore: anomalyScore,
          mitigationActions: [
            'Kill long-running queries',
            'Scale database instance',
            'Restart blocked sessions'
          ]
        });
      } else {
        setPrediction({
          crashWindow: null,
          earlyWarning: false,
          confidenceScore: anomalyScore,
          mitigationActions: []
        });
      }
    };
    
    // Generate initial data
    generateDemoData();
    
    // Update every 3 seconds
    const interval = setInterval(generateDemoData, 3000);
    
    return () => clearInterval(interval);
  }, [addAlert, updateRiskLevel, selectedDatabase]);

  // Connect on mount
  useEffect(() => {
    connect();
    
    // Set up WebSocket listeners
    wsService.on('message', handleMessage);
    wsService.on('metrics', handleMetrics);
    wsService.on('anomaly', handleAnomaly);
    wsService.on('alert', handleAlert);
    wsService.on('prediction', handlePrediction);
    wsService.on('connected', setIsConnected);
    
    return () => {
      disconnect();
      wsService.off('message', handleMessage);
      wsService.off('metrics', handleMetrics);
      wsService.off('anomaly', handleAnomaly);
      wsService.off('alert', handleAlert);
    };
  }, [connect, disconnect, handleMessage, handleMetrics, handleAnomaly, handleAlert]);

  // Reset data when database changes
  useEffect(() => {
    setHistoricalData([]);
    setAlerts([]);
    console.log('Database changed to:', selectedDatabase);
  }, [selectedDatabase]);

  // Restart demo mode when database changes
  useEffect(() => {
    if (!isConnected && !isLoading) {
      // Only restart if in demo mode
    }
  }, [selectedDatabase, isConnected, isLoading]);

  // Load historical data from backend
  const loadHistoricalData = useCallback(async (timeRange = '1h') => {
    try {
      const history = await metricsService.getHistoricalData(timeRange);
      if (history && history.length > 0) {
        const formattedHistory = history.map(item => ({
          ...item,
          timestamp: new Date(item.timestamp).toLocaleTimeString()
        }));
        setHistoricalData(formattedHistory.slice(-50));
      }
    } catch (err) {
      console.error('Failed to load historical data:', err);
    }
  }, []);

  // Value object
  const value = {
    // State
    isConnected,
    isLoading,
    error,
    currentMetrics,
    anomalyScore,
    riskProbability,
    riskLevel,
    historicalData,
    alerts,
    prediction,
    selectedDatabase,
    
    // Actions
    connect,
    disconnect,
    addAlert,
    setSelectedDatabase,
    loadHistoricalData
  };

  return (
    <MetricsContext.Provider value={value}>
      {children}
    </MetricsContext.Provider>
  );
};

// Custom hook to use metrics context
export const useMetrics = () => {
  const context = useContext(MetricsContext);
  if (!context) {
    throw new Error('useMetrics must be used within a MetricsProvider');
  }
  return context;
};

export default MetricsContext;
