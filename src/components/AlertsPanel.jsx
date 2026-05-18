/**
 * AlertsPanel Component
 * Displays real-time alert logs with auto-scroll functionality and sound alerts
 */

import React, { useEffect, useRef, useState } from 'react';

const AlertsPanel = ({ alerts = [], soundEnabled = true }) => {
  const scrollRef = useRef(null);
  const [lastAlertCount, setLastAlertCount] = useState(0);
  
  // Sound generation using Web Audio API
  const playAlertSound = (severity) => {
    if (!soundEnabled) return;
    
    try {
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();
      
      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);
      
      // Different tones for different severity levels
      if (severity === 'CRITICAL' || severity === 'HIGH') {
        oscillator.frequency.value = 880; // High pitch for critical
        oscillator.type = 'square';
      } else if (severity === 'MEDIUM') {
        oscillator.frequency.value = 660; // Medium pitch
        oscillator.type = 'sine';
      } else {
        oscillator.frequency.value = 440; // Low pitch for info
        oscillator.type = 'sine';
      }
      
      // Volume and duration
      gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
      gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.3);
      
      oscillator.start(audioContext.currentTime);
      oscillator.stop(audioContext.currentTime + 0.3);
    } catch (e) {
      console.log('Audio not supported');
    }
  };

  // Auto-scroll to newest alert
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [alerts]);

  // Play sound when new alert is added
  useEffect(() => {
    if (alerts.length > lastAlertCount && lastAlertCount > 0) {
      const latestAlert = alerts[alerts.length - 1];
      playAlertSound(latestAlert?.severity);
    }
    setLastAlertCount(alerts.length);
  }, [alerts, lastAlertCount, soundEnabled]);

  // Get severity color
  const getSeverityColor = (severity) => {
    switch (severity?.toUpperCase()) {
      case 'CRITICAL': return 'border-red-500 bg-red-500/10';
      case 'HIGH': return 'border-orange-500 bg-orange-500/10';
      case 'MEDIUM': return 'border-yellow-500 bg-yellow-500/10';
      case 'LOW': return 'border-blue-500 bg-blue-500/10';
      default: return 'border-gray-500 bg-gray-500/10';
    }
  };

  // Get severity badge color
  const getSeverityBadge = (severity) => {
    switch (severity?.toUpperCase()) {
      case 'CRITICAL': return 'bg-red-500';
      case 'HIGH': return 'bg-orange-500';
      case 'MEDIUM': return 'bg-yellow-500';
      case 'LOW': return 'bg-blue-500';
      default: return 'bg-gray-500';
    }
  };

  // Format timestamp
  const formatTime = (timestamp) => {
    if (!timestamp) return '--:--:--';
    const date = new Date(timestamp);
    return date.toLocaleTimeString();
  };

  // Test sound button
  const testSound = () => {
    playAlertSound('HIGH');
  };

  return (
    <div className="bg-dark-700 rounded-lg p-4 shadow-lg border border-dark-500 h-96 flex flex-col">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-gray-400 text-sm flex items-center">
          <span className="w-2 h-2 bg-red-500 rounded-full mr-2 animate-pulse"></span>
          Alerts Panel
        </h3>
        <div className="flex items-center gap-2">
          <button 
            onClick={testSound}
            className="text-xs text-gray-500 hover:text-gray-300 transition-colors"
            title="Test Sound"
          >
            🔊
          </button>
          <span className="text-xs text-gray-500">
            {alerts.length} alerts
          </span>
        </div>
      </div>

      {/* Alerts List */}
      <div 
        ref={scrollRef}
        className="flex-1 overflow-y-auto space-y-2 pr-2 scrollbar-thin scrollbar-thumb-dark-500 scrollbar-track-dark-800"
      >
        {(!alerts || alerts.length === 0) ? (
          <div className="text-gray-500 text-center py-8">
            No alerts yet
          </div>
        ) : (
          alerts.map((alert, index) => (
            <div
              key={index}
              className={`p-3 rounded-lg border-l-4 ${getSeverityColor(alert.severity)} transition-all duration-300 hover:scale-[1.01]`}
            >
              <div className="flex items-start justify-between mb-1">
                <span className={`text-xs text-white px-2 py-0.5 rounded ${getSeverityBadge(alert.severity)}`}>
                  {alert.severity || 'INFO'}
                </span>
                <span className="text-xs text-gray-400">
                  {formatTime(alert.timestamp)}
                </span>
              </div>
              
              <div className="text-sm text-gray-300 mb-1">
                {alert.message}
              </div>
              
              {alert.metric && (
                <div className="text-xs text-gray-500">
                  Metric: <span className="text-cyan-400">{alert.metric}</span>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default AlertsPanel;
