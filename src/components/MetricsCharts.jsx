/**
 * MetricsCharts Component
 * Real-time line charts for database metrics visualization
 */

import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  ComposedChart
} from 'recharts';

const MetricsCharts = ({ historicalData, anomalyThreshold = 0.7 }) => {
  // Custom tooltip for charts
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-dark-800 border border-dark-500 p-3 rounded-lg shadow-lg">
          <p className="text-gray-400 text-sm">Time: {label}</p>
          {payload.map((entry, index) => (
            <p key={index} className="text-sm" style={{ color: entry.color }}>
              {entry.name}: {entry.value?.toFixed(2)}
            </p>
          ))}
        </div>
      );
    }
    return null;
  };

  // Chart configurations
  const chartConfigs = [
    {
      title: 'CPU Usage Over Time',
      dataKey: 'cpuUsage',
      color: '#00d9ff',
      unit: '%',
      data: historicalData
    },
    {
      title: 'Query Latency Over Time',
      dataKey: 'queryLatency',
      color: '#8b5cf6',
      unit: 'ms',
      data: historicalData
    },
    {
      title: 'Disk I/O Wait Over Time',
      dataKey: 'diskIOWait',
      color: '#f59e0b',
      unit: 'ms',
      data: historicalData
    },
    {
      title: 'Active Connections',
      dataKey: 'activeConnections',
      color: '#10b981',
      unit: '',
      data: historicalData
    }
  ];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
      {/* Anomaly Score Timeline */}
      <div className="lg:col-span-2 bg-dark-700 rounded-lg p-4 shadow-lg border border-dark-500">
        <h3 className="text-gray-400 text-sm mb-4 flex items-center">
          <span className="w-3 h-3 bg-red-500 rounded-full mr-2 animate-pulse"></span>
          Anomaly Score Timeline
        </h3>
        <ResponsiveContainer width="100%" height={200}>
          <ComposedChart data={historicalData}>
            <defs>
              <linearGradient id="anomalyGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#242430" />
            <XAxis 
              dataKey="timestamp" 
              stroke="#6b7280" 
              tick={{ fontSize: 10 }}
              interval="preserveStartEnd"
            />
            <YAxis stroke="#6b7280" tick={{ fontSize: 10 }} domain={[0, 1]} />
            <Tooltip content={<CustomTooltip />} />
            {/* Danger zone highlight */}
            <Area
              type="monotone"
              dataKey="anomalyScore"
              stroke="none"
              fill="#ef4444"
              fillOpacity={0.1}
            />
            <Line
              type="monotone"
              dataKey="anomalyScore"
              stroke="#ef4444"
              strokeWidth={2}
              dot={false}
              name="Anomaly Score"
              animationDuration={300}
            />
            {/* Threshold line */}
            <Line
              type="monotone"
              dataKey="anomalyScore"
              stroke="#f59e0b"
              strokeWidth={2}
              strokeDasharray="5 5"
              dot={false}
              name="Threshold"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* Individual Metric Charts */}
      {chartConfigs.map((config, index) => (
        <div key={index} className="bg-dark-700 rounded-lg p-4 shadow-lg border border-dark-500">
          <h3 className="text-gray-400 text-sm mb-4">{config.title}</h3>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={config.data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#242430" />
              <XAxis 
                dataKey="timestamp" 
                stroke="#6b7280" 
                tick={{ fontSize: 10 }}
                interval="preserveStartEnd"
              />
              <YAxis stroke="#6b7280" tick={{ fontSize: 10 }} />
              <Tooltip content={<CustomTooltip />} />
              <Line
                type="monotone"
                dataKey={config.dataKey}
                stroke={config.color}
                strokeWidth={2}
                dot={false}
                name={config.title}
                animationDuration={300}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ))}
    </div>
  );
};

export default MetricsCharts;
