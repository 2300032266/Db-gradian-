/**
 * SummaryCards Component
 * Displays top-level metrics: CPU, Memory, Disk I/O, Connections, Anomaly Score, Risk Probability
 */

import React from 'react';

const SummaryCards = ({ metrics, anomalyScore, riskProbability, status }) => {
  // Get status badge color
  const getStatusColor = () => {
    switch (status) {
      case 'HIGH': return 'bg-red-500';
      case 'MODERATE': return 'bg-yellow-500';
      default: return 'bg-green-500';
    }
  };

  const getStatusText = () => {
    switch (status) {
      case 'HIGH': return 'HIGH RISK';
      case 'MODERATE': return 'MODERATE RISK';
      default: return 'LOW RISK';
    }
  };

  const cards = [
    {
      label: 'CPU Usage',
      value: metrics?.cpuUsage ?? 0,
      unit: '%',
      color: metrics?.cpuUsage > 80 ? 'text-red-400' : 'text-cyan-400',
      icon: '⚡'
    },
    {
      label: 'Memory Usage',
      value: metrics?.memoryUsage ?? 0,
      unit: '%',
      color: metrics?.memoryUsage > 80 ? 'text-red-400' : 'text-purple-400',
      icon: '💾'
    },
    {
      label: 'Disk I/O Wait',
      value: metrics?.diskIOWait ?? 0,
      unit: 'ms',
      color: metrics?.diskIOWait > 50 ? 'text-red-400' : 'text-yellow-400',
      icon: '💽'
    },
    {
      label: 'Active Connections',
      value: metrics?.activeConnections ?? 0,
      unit: '',
      color: metrics?.activeConnections > 400 ? 'text-red-400' : 'text-green-400',
      icon: '🔗'
    },
    {
      label: 'Anomaly Score',
      value: (anomalyScore ?? 0).toFixed(2),
      unit: '',
      color: anomalyScore > 0.7 ? 'text-red-400' : anomalyScore > 0.4 ? 'text-yellow-400' : 'text-green-400',
      icon: '🔍'
    },
    {
      label: 'Risk Probability',
      value: Math.round((riskProbability ?? 0) * 100),
      unit: '%',
      color: riskProbability > 0.7 ? 'text-red-400' : riskProbability > 0.4 ? 'text-yellow-400' : 'text-green-400',
      icon: '⚠️'
    }
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-6">
      {/* Status Badge - Full Width on Mobile */}
      <div className="col-span-2 md:col-span-3 lg:col-span-6 mb-2">
        <div className={`${getStatusColor()} rounded-lg p-4 text-center shadow-lg`}>
          <span className="text-white font-bold text-xl tracking-wider">
            {getStatusText()}
          </span>
        </div>
      </div>

      {/* Metric Cards */}
      {cards.map((card, index) => (
        <div
          key={index}
          className="bg-dark-700 rounded-lg p-4 shadow-lg border border-dark-500 hover:border-accent-cyan transition-all duration-300"
        >
          <div className="flex items-center justify-between mb-2">
            <span className="text-gray-400 text-sm">{card.label}</span>
            <span className="text-lg">{card.icon}</span>
          </div>
          <div className={`text-2xl font-bold ${card.color}`}>
            {card.value}
            <span className="text-sm text-gray-400 ml-1">{card.unit}</span>
          </div>
        </div>
      ))}
    </div>
  );
};

export default SummaryCards;
