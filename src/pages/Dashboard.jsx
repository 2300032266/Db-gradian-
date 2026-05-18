/**
 * Dashboard Page
 * Main real-time monitoring dashboard with simulation fallback and incident prediction
 */

import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useMetrics } from '../context/MetricsContext';
import SummaryCards from '../components/SummaryCards';
import RiskGauge from '../components/RiskGauge';
import MetricsCharts from '../components/MetricsCharts';
import AlertsPanel from '../components/AlertsPanel';
import PredictionPanel from '../components/PredictionPanel';
import metricsService from '../services/api';

const Dashboard = () => {
  const {
    isLoading,
    error,
    currentMetrics,
    anomalyScore,
    riskProbability,
    riskLevel,
    historicalData,
    alerts,
    prediction: contextPrediction,
    isConnected,
    setSelectedDatabase
  } = useMetrics();

  // Local state for simulation
  const [localMetrics, setLocalMetrics] = useState({
    cpuUsage: 0,
    memoryUsage: 0,
    diskIOWait: 0,
    activeConnections: 0,
    queryLatency: 0,
    transactionRate: 0,
    deadlocks: 0
  });
  
  const [localAnomalyScore, setLocalAnomalyScore] = useState(0);
  const [localRiskProbability, setLocalRiskProbability] = useState(0);
  const [localRiskLevel, setLocalRiskLevel] = useState('LOW');
  const [localHistoricalData, setLocalHistoricalData] = useState([]);
  const [localAlerts, setLocalAlerts] = useState([]);
  
  // Incident Prediction state
  const [incidentPrediction, setIncidentPrediction] = useState({
    crashWindow: null,
    earlyWarning: false,
    confidenceScore: 0,
    mitigationActions: []
  });
  
  const [soundEnabled, setSoundEnabled] = useState(false);
  const [useSimulation, setUseSimulation] = useState(true);
  const [selectedDB, setSelectedDB] = useState("Production DB");
  const intervalRef = useRef(null);

  // Generate random value within range
  const randomInRange = (min, max) => Math.random() * (max - min) + min;

  // Get database-specific ranges
  const getDBRanges = useCallback(() => {
    switch (selectedDB) {
      case "Production DB":
        return { cpuMin: 60, cpuMax: 95, memMin: 65, memMax: 98, riskMin: 50, riskMax: 90 };
      case "Staging DB":
        return { cpuMin: 30, cpuMax: 70, memMin: 40, memMax: 75, riskMin: 20, riskMax: 60 };
      case "Development DB":
      default:
        return { cpuMin: 10, cpuMax: 50, memMin: 20, memMax: 60, riskMin: 5, riskMax: 40 };
    }
  }, [selectedDB]);

  // Generate random metrics
  const generateMetrics = useCallback(() => {
    const ranges = getDBRanges();
    const cpu = randomInRange(ranges.cpuMin, ranges.cpuMax);
    const memory = randomInRange(ranges.memMin, ranges.memMax);
    const diskIO = randomInRange(1, 50);
    const connections = Math.round(randomInRange(10, 500));
    const latency = randomInRange(10, 500);
    const transactions = Math.round(randomInRange(100, 2000));
    const deadlock = Math.round(randomInRange(0, 5));

    return {
      cpuUsage: cpu,
      memoryUsage: memory,
      diskIOWait: diskIO,
      activeConnections: connections,
      queryLatency: latency,
      transactionRate: transactions,
      deadlocks: deadlock
    };
  }, []);

  // Calculate anomaly score from metrics
  const calculateAnomalyScore = useCallback((metrics) => {
    const { cpuUsage, memoryUsage, queryLatency, diskIOWait } = metrics;
    
    let score = 0;
    if (cpuUsage > 80) score += 0.4;
    else if (cpuUsage > 60) score += 0.2;
    
    if (memoryUsage > 85) score += 0.4;
    else if (memoryUsage > 70) score += 0.2;
    
    if (queryLatency > 300) score += 0.3;
    else if (queryLatency > 150) score += 0.1;
    
    if (diskIOWait > 40) score += 0.2;
    else if (diskIOWait > 25) score += 0.1;
    
    // Add some randomness
    score += randomInRange(-0.1, 0.1);
    
    // Clamp between 0 and 1
    return Math.max(0, Math.min(1, score));
  }, []);

  // Get risk level from score
  const getRiskLevel = useCallback((score) => {
    if (score >= 0.7) return 'HIGH';
    if (score >= 0.4) return 'MODERATE';
    return 'LOW';
  }, []);

  // Calculate incident prediction based on metrics
  const calculatePrediction = useCallback((metrics, anomaly, riskProb) => {
    const { cpuUsage, memoryUsage } = metrics;
    
    // Check conditions
    const isHighCPU = cpuUsage > 80;
    const isHighMemory = memoryUsage > 85;
    const isHighRisk = riskProb > 70;
    const isHighAnomaly = anomaly > 0.7;
    
    const shouldAlert = isHighCPU || isHighMemory || isHighRisk || isHighAnomaly;
    
    console.log('[Prediction] CPU:', cpuUsage.toFixed(1), '| Memory:', memoryUsage.toFixed(1), 
                '| Risk:', (riskProb * 100).toFixed(0) + '%', '| Anomaly:', anomaly.toFixed(2),
                '| Alert:', shouldAlert);
    
    if (shouldAlert) {
      return {
        crashWindow: 'High risk in next 5 minutes',
        earlyWarning: 'Potential database overload detected',
        confidenceScore: randomInRange(0.7, 0.95),
        mitigationActions: [
          'Kill long-running queries',
          'Scale up database resources',
          'Restart idle connections'
        ]
      };
    } else {
      return {
        crashWindow: null,
        earlyWarning: 'System operating normally',
        confidenceScore: randomInRange(0.05, 0.30),
        mitigationActions: []
      };
    }
  }, []);

  // Add alert for high risk
  const addAlert = useCallback((score) => {
    if (score >= 0.7) {
      const newAlert = {
        severity: 'HIGH',
        message: `High anomaly detected: ${score.toFixed(2)}`,
        metric: 'Anomaly Score',
        timestamp: new Date().toISOString()
      };
      setLocalAlerts(prev => [newAlert, ...prev].slice(0, 50));
    }
  }, []);

  // Simulate real-time data
  const simulateData = useCallback(() => {
    const ranges = getDBRanges();
    const metrics = generateMetrics();
    const score = calculateAnomalyScore(metrics);
    
    // Calculate risk probability based on selectedDB
    const riskProb = randomInRange(ranges.riskMin / 100, ranges.riskMax / 100);
    const riskLvl = getRiskLevel(score);

    console.log('[Simulation] New metrics:', { ...metrics, anomalyScore: score, riskLevel: riskLvl });

    // Update local state
    setLocalMetrics(metrics);
    setLocalAnomalyScore(score);
    setLocalRiskProbability(score);
    setLocalRiskLevel(riskLvl);

    // Update incident prediction
    const prediction = calculatePrediction(metrics, score, riskProb);
    setIncidentPrediction(prediction);

    // Add to historical data
    setLocalHistoricalData(prev => {
      const newData = [
        ...prev,
        {
          ...metrics,
          anomalyScore: score,
          timestamp: new Date().toLocaleTimeString()
        }
      ].slice(-50);
      return newData;
    });

    // Check for alerts
    addAlert(score);
  }, [generateMetrics, calculateAnomalyScore, getRiskLevel, calculatePrediction, addAlert, getDBRanges]);

  // Update prediction when real-time metrics change
  useEffect(() => {
    if (!useSimulation && currentMetrics) {
      const prediction = calculatePrediction(currentMetrics, anomalyScore, riskProbability);
      setIncidentPrediction(prediction);
    }
  }, [useSimulation, currentMetrics, anomalyScore, riskProbability, calculatePrediction]);

  // Start/stop simulation
  useEffect(() => {
    if (useSimulation) {
      console.log('[Dashboard] Starting simulation...');
      
      // Clear any existing interval first
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      
      // Generate initial data
      simulateData();
      
      // Update every 2 seconds
      intervalRef.current = setInterval(simulateData, 2000);
    } else {
      if (intervalRef.current) {
        console.log('[Dashboard] Stopping simulation');
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    }

    // Cleanup
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [useSimulation, simulateData, selectedDB]);

  // Play sound on high risk
  useEffect(() => {
    const currentRisk = useSimulation ? localRiskLevel : riskLevel;
    if (soundEnabled && currentRisk === 'HIGH') {
      const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdH2Onp2XjoCAgIaQo6熏衣草');
      audio.play().catch(() => {});
    }
  }, [useSimulation ? localRiskLevel : riskLevel, soundEnabled]);

  // Toggle sound
  const toggleSound = () => {
    setSoundEnabled(!soundEnabled);
  };

  // Toggle simulation
  const toggleSimulation = () => {
    setUseSimulation(!useSimulation);
  };

  // Handle mitigation action click
  const handleMitigationAction = useCallback(async (actionType) => {
    console.log('[Dashboard] Executing mitigation action:', actionType);
    
    try {
      let result;
      switch (actionType) {
        case 'killQuery':
          result = await metricsService.killQuery();
          break;
        case 'scaleResources':
          result = await metricsService.scaleResources();
          break;
        case 'restartConnections':
          result = await metricsService.restartConnections();
          break;
        case 'loadBalance':
          result = await metricsService.loadBalance();
          break;
        default:
          throw new Error('Unknown action type');
      }
      
      console.log('[Dashboard] Mitigation action result:', result);
      return result;
    } catch (error) {
      console.error('[Dashboard] Error executing mitigation action:', error);
      throw error;
    }
  }, []);

  // Determine which data to display
  const displayMetrics = useSimulation ? localMetrics : currentMetrics;
  const displayAnomalyScore = useSimulation ? localAnomalyScore : anomalyScore;
  const displayRiskProbability = useSimulation ? localRiskProbability : riskProbability;
  const displayRiskLevel = useSimulation ? localRiskLevel : riskLevel;
  const displayHistoricalData = useSimulation ? localHistoricalData : historicalData;
  const displayAlerts = useSimulation ? localAlerts : alerts;
  const displayPrediction = useSimulation ? incidentPrediction : contextPrediction;

  // Show loading only when both loading AND no data
  if (isLoading && !useSimulation && Object.values(currentMetrics).every(v => v === 0)) {
    return (
      <div className="min-h-screen bg-dark-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 border-4 border-accent-cyan border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-400">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-dark-900 p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-white">DB Guardian AI</h1>
          <p className="text-gray-400 text-sm">Real-time Database Anomaly Detection</p>
        </div>
        
        <div className="flex items-center gap-4">
          {/* Connection Status */}
          <div className={`px-3 py-1 rounded-full text-xs ${isConnected ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
            {isConnected ? '● Connected' : '○ Disconnected'}
          </div>
          
          {/* Simulation Toggle */}
          <button
            onClick={toggleSimulation}
            className={`px-3 py-1 rounded text-xs ${useSimulation ? 'bg-yellow-500/20 text-yellow-400' : 'bg-dark-600 text-gray-400'}`}
          >
            {useSimulation ? '⚡ Simulation On' : '⚡ Simulation Off'}
          </button>
          
          {/* Sound Toggle */}
          <button
            onClick={toggleSound}
            className={`px-3 py-1 rounded text-xs ${soundEnabled ? 'bg-accent-cyan/20 text-accent-cyan' : 'bg-dark-600 text-gray-400'}`}
          >
            {soundEnabled ? '🔊 Sound On' : '🔇 Sound Off'}
          </button>
          
          {/* Database Selector */}
          <select 
            className="bg-dark-700 border border-dark-500 rounded px-3 py-1 text-sm text-white"
            value={selectedDB}
            onChange={(e) => setSelectedDB(e.target.value)}
          >
            <option>Production DB</option>
            <option>Staging DB</option>
            <option>Development DB</option>
          </select>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="bg-red-500/20 border border-red-500/50 rounded-lg p-4 mb-6">
          <p className="text-red-400">{error}</p>
          <button 
            onClick={toggleSimulation}
            className="mt-2 text-sm text-red-300 hover:text-red-200 underline"
          >
            Or click here to use simulation mode
          </button>
        </div>
      )}

      {/* Main Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Summary Cards & Charts */}
        <div className="lg:col-span-2">
          {/* Summary Cards */}
          <SummaryCards
            metrics={displayMetrics}
            anomalyScore={displayAnomalyScore}
            riskProbability={displayRiskProbability}
            status={displayRiskLevel}
          />

          {/* Charts */}
          <MetricsCharts
            historicalData={displayHistoricalData}
            anomalyThreshold={0.7}
          />
        </div>

        {/* Right Column - Risk Gauge, Predictions & Alerts */}
        <div className="space-y-6">
          {/* Risk Gauge */}
          <RiskGauge score={displayAnomalyScore} />

          {/* Prediction Panel */}
          <PredictionPanel 
            prediction={displayPrediction} 
            onActionClick={handleMitigationAction}
          />

          {/* Alerts Panel */}
          <AlertsPanel alerts={displayAlerts} />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
