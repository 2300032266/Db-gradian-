/**
 * AnomalyHistory Component
 * Displays anomaly history categorized by severity (LOW, MODERATE, HIGH)
 */

import React, { useState, useEffect } from 'react';
import { metricsService } from '../services/api';

const AnomalyHistory = () => {
  const [loading, setLoading] = useState(true);
  const [anomalyData, setAnomalyData] = useState(null);
  const [timeRange, setTimeRange] = useState('24h');
  const [selectedTab, setSelectedTab] = useState('all');

  useEffect(() => {
    loadAnomalyHistory();
  }, [timeRange]);

  const loadAnomalyHistory = async () => {
    setLoading(true);
    try {
      const data = await metricsService.getAnomalyHistory(timeRange);
      setAnomalyData(data);
    } catch (error) {
      console.error('Error loading anomaly history:', error);
    } finally {
      setLoading(false);
    }
  };

  const getSeverityColor = (severity) => {
    switch (severity.toLowerCase()) {
      case 'high':
        return 'bg-red-500/20 text-red-400 border-red-500/30';
      case 'moderate':
        return 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30';
      case 'low':
        return 'bg-green-500/20 text-green-400 border-green-500/30';
      default:
        return 'bg-gray-500/20 text-gray-400 border-gray-500/30';
    }
  };

  const getAnomalies = () => {
    if (!anomalyData) return [];
    
    switch (selectedTab) {
      case 'high':
        return anomalyData.highAnomalies || [];
      case 'moderate':
        return anomalyData.moderateAnomalies || [];
      case 'low':
        return anomalyData.lowAnomalies || [];
      default:
        return [
          ...(anomalyData.highAnomalies || []),
          ...(anomalyData.moderateAnomalies || []),
          ...(anomalyData.lowAnomalies || [])
        ].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    }
  };

  const getRiskLevel = (score) => {
    if (score >= 0.7) return 'HIGH';
    if (score >= 0.4) return 'MODERATE';
    return 'LOW';
  };

  // Download CSV
  const downloadCSV = () => {
    if (!anomalyData) return;
    
    let csvContent = 'DB GUARDIAN AI - ANOMALY HISTORY REPORT\n';
    csvContent += `Generated,${new Date().toISOString()}\n`;
    csvContent += `Time Range,${timeRange}\n\n`;
    
    // Summary
    csvContent += 'SUMMARY\n';
    csvContent += 'Risk Level,Count,Range\n';
    csvContent += `Low,${anomalyData.summary?.low?.count || 0},0% - 40%\n`;
    csvContent += `Moderate,${anomalyData.summary?.moderate?.count || 0},40% - 70%\n`;
    csvContent += `High,${anomalyData.summary?.high?.count || 0},70% - 100%\n\n`;
    
    // All anomalies combined
    const allAnomalies = [
      ...(anomalyData.highAnomalies || []).map(a => ({...a, riskLevel: 'HIGH'})),
      ...(anomalyData.moderateAnomalies || []).map(a => ({...a, riskLevel: 'MODERATE'})),
      ...(anomalyData.lowAnomalies || []).map(a => ({...a, riskLevel: 'LOW'}))
    ].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    if (allAnomalies.length > 0) {
      csvContent += 'ANOMALIES\n';
      csvContent += 'Timestamp,Risk Level,CPU,Memory,Disk I/O,Latency,Connections,Transactions,Deadlocks,Score\n';
      allAnomalies.forEach(a => {
        csvContent += `${a.timestamp},${a.riskLevel},${a.cpuUsage},${a.memoryUsage},${a.diskIOWait},${a.queryLatency},${a.activeConnections},${a.transactionRate},${a.deadlocks},${(a.anomalyScore * 100).toFixed(1)}%\n`;
      });
    }
    
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `anomaly-history-${new Date().toISOString().split('T')[0]}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  // Download Excel
  const downloadExcel = async () => {
    if (!anomalyData) return;
    
    const XLSX = await import('xlsx').catch(() => null);
    
    if (!XLSX) {
      alert('Excel export not available. Please install xlsx package.');
      return;
    }
    
    const workbook = XLSX.utils.book_new();
    
    // Summary Sheet
    const summaryData = [
      ['ANOMALY HISTORY REPORT'],
      ['Generated:', new Date().toISOString()],
      ['Time Range:', timeRange],
      [],
      ['SUMMARY'],
      ['Risk Level', 'Count', 'Range'],
      ['Low', anomalyData.summary?.low?.count || 0, '0% - 40%'],
      ['Moderate', anomalyData.summary?.moderate?.count || 0, '40% - 70%'],
      ['High', anomalyData.summary?.high?.count || 0, '70% - 100%']
    ];
    XLSX.utils.book_append_sheet(workbook, XLSX.utils.aoa_to_sheet(summaryData), 'Summary');
    
    // All Anomalies Sheet
    const allAnomalies = [
      ...(anomalyData.highAnomalies || []).map(a => ({...a, riskLevel: 'HIGH'})),
      ...(anomalyData.moderateAnomalies || []).map(a => ({...a, riskLevel: 'MODERATE'})),
      ...(anomalyData.lowAnomalies || []).map(a => ({...a, riskLevel: 'LOW'}))
    ].sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    if (allAnomalies.length > 0) {
      const headers = ['Timestamp', 'Risk Level', 'CPU Usage', 'Memory Usage', 'Disk I/O', 'Query Latency', 'Active Connections', 'Transaction Rate', 'Deadlocks', 'Anomaly Score'];
      const rows = allAnomalies.map(a => [
        a.timestamp, a.riskLevel, a.cpuUsage, a.memoryUsage, a.diskIOWait, a.queryLatency, a.activeConnections, a.transactionRate, a.deadlocks, a.anomalyScore
      ]);
      XLSX.utils.book_append_sheet(workbook, XLSX.utils.aoa_to_sheet([headers, ...rows]), 'All Anomalies');
    }
    
    XLSX.writeFile(workbook, `anomaly-history-${new Date().toISOString().split('T')[0]}.xlsx`);
  };

  return (
    <div className="bg-dark-700 rounded-lg p-6 shadow-lg border border-dark-500">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-xl font-bold text-white">Anomaly History</h2>
        
        <div className="flex items-center gap-3">
          {/* Download Buttons */}
          <div className="relative group">
            <button 
              onClick={downloadCSV}
              className="bg-dark-600 hover:bg-dark-500 text-gray-300 px-3 py-1.5 rounded text-sm flex items-center gap-1 transition-colors"
            >
              📥 CSV
            </button>
          </div>
          <div className="relative group">
            <button 
              onClick={downloadExcel}
              className="bg-dark-600 hover:bg-dark-500 text-gray-300 px-3 py-1.5 rounded text-sm flex items-center gap-1 transition-colors"
            >
              📥 Excel
            </button>
          </div>
          
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="bg-dark-800 text-white px-4 py-2 rounded-lg border border-dark-500"
          >
            <option value="15m">Last 15 minutes</option>
            <option value="1h">Last 1 hour</option>
            <option value="6h">Last 6 hours</option>
            <option value="24h">Last 24 hours</option>
            <option value="7d">Last 7 days</option>
          </select>
        </div>
      </div>

      {/* Summary Cards */}
      {anomalyData && (
        <div className="grid grid-cols-3 gap-4 mb-6">
          <div className="bg-green-500/10 rounded-lg p-4 border border-green-500/30">
            <div className="text-green-400 text-sm">LOW Risk</div>
            <div className="text-2xl font-bold text-green-400">
              {anomalyData.summary?.low?.count || 0}
            </div>
            <div className="text-xs text-gray-400">
              {anomalyData.summary?.low?.riskRange || '0% - 40%'}
            </div>
          </div>
          
          <div className="bg-yellow-500/10 rounded-lg p-4 border border-yellow-500/30">
            <div className="text-yellow-400 text-sm">MODERATE Risk</div>
            <div className="text-2xl font-bold text-yellow-400">
              {anomalyData.summary?.moderate?.count || 0}
            </div>
            <div className="text-xs text-gray-400">
              {anomalyData.summary?.moderate?.riskRange || '40% - 70%'}
            </div>
          </div>
          
          <div className="bg-red-500/10 rounded-lg p-4 border border-red-500/30">
            <div className="text-red-400 text-sm">HIGH Risk</div>
            <div className="text-2xl font-bold text-red-400">
              {anomalyData.summary?.high?.count || 0}
            </div>
            <div className="text-xs text-gray-400">
              {anomalyData.summary?.high?.riskRange || '70% - 100%'}
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-2 mb-4">
        {['all', 'high', 'moderate', 'low'].map((tab) => (
          <button
            key={tab}
            onClick={() => setSelectedTab(tab)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              selectedTab === tab
                ? 'bg-primary-600 text-white'
                : 'bg-dark-800 text-gray-400 hover:bg-dark-600'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Loading State */}
      {loading ? (
        <div className="text-center py-8 text-gray-400">Loading anomaly history...</div>
      ) : (
        /* Anomaly List */
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {getAnomalies().length === 0 ? (
            <div className="text-center py-8 text-gray-400">
              No anomalies found for this time period
            </div>
          ) : (
            getAnomalies().slice(0, 50).map((anomaly, index) => (
              <div
                key={index}
                className={`p-4 rounded-lg border ${getSeverityColor(getRiskLevel(anomaly.anomalyScore))}`}
              >
                <div className="flex justify-between items-start">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-bold">{getRiskLevel(anomaly.anomalyScore)}</span>
                      <span className="text-sm">
                        Score: {(anomaly.anomalyScore * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="text-sm text-gray-400 mt-1">
                      {new Date(anomaly.timestamp).toLocaleString()}
                    </div>
                  </div>
                  
                  <div className="text-right text-sm">
                    <div>CPU: {anomaly.cpuUsage?.toFixed(1)}%</div>
                    <div>Memory: {anomaly.memoryUsage?.toFixed(1)}%</div>
                    <div>Latency: {anomaly.queryLatency?.toFixed(1)}ms</div>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
};

export default AnomalyHistory;
