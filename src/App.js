/**
 * DB Guardian AI - Main Application
 * Production-grade React dashboard for database anomaly detection
 */

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { MetricsProvider } from './context/MetricsContext';
import Dashboard from './pages/Dashboard';
import Analytics from './pages/Analytics';
import Settings from './components/Settings';
import './App.css';

// Navigation component
const Navigation = () => {
  const location = useLocation();
  
  const navItems = [
    { path: '/', label: 'Dashboard', icon: '📊' },
    { path: '/analytics', label: 'Analytics', icon: '📈' },
    { path: '/settings', label: 'Settings', icon: '⚙️' }
  ];
  
  return (
    <nav className="bg-dark-800 border-b border-dark-500 px-6 py-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-8">
          {/* Logo */}
          <div className="flex items-center gap-2">
            <span className="text-2xl">🛡️</span>
            <span className="text-white font-bold text-lg">DB Guardian AI</span>
          </div>
          
          {/* Nav Links */}
          <div className="flex gap-1">
            {navItems.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className={`px-4 py-2 rounded-lg text-sm transition-colors ${
                  location.pathname === item.path
                    ? 'bg-accent-cyan/20 text-accent-cyan'
                    : 'text-gray-400 hover:text-white hover:bg-dark-600'
                }`}
              >
                <span className="mr-2">{item.icon}</span>
                {item.label}
              </Link>
            ))}
          </div>
        </div>
        
        {/* Status Indicator */}
        <div className="flex items-center gap-4">
          <div className="text-xs text-gray-500">
            v1.0.0 • LSTM Autoencoder
          </div>
        </div>
      </div>
    </nav>
  );
};

// Main App component
function App() {
  return (
    <Router>
      <MetricsProvider>
        <div className="min-h-screen bg-dark-900">
          <Navigation />
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </div>
      </MetricsProvider>
    </Router>
  );
}

export default App;
