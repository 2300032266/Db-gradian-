/**
 * Settings Component - DB Guardian AI
 * Clean, production-ready settings management
 */

import React, { useState, useEffect, useMemo } from 'react';
import { metricsService } from '../services/api';

// Default settings
const DEFAULT_SETTINGS = {
  dbSettings: {
    host: 'localhost',
    port: '3306',
    database: 'dbguardianai',
    username: 'root',
    password: 'klu123',
    useSSL: false
  },
  thresholds: {
    cpuThreshold: 70,
    memoryThreshold: 80,
    diskIOThreshold: 50,
    connectionThreshold: 400,
    latencyThreshold: 200,
    anomalyThreshold: 0.7
  },
  preferences: {
    refreshInterval: 3,
    soundAlerts: true,
    autoScrollAlerts: true,
    showNotifications: true,
    darkMode: true,
    defaultTimeRange: '24h'
  },
  notifications: {
    highRiskAlert: true,
    criticalAlert: true,
    warningAlert: true,
    emailNotifications: false,
    email: ''
  }
};

// Mock data for when backend is unavailable
const MOCK_SETTINGS = {
  dbSettings: {
    host: 'localhost',
    port: '3306',
    database: 'dbguardianai',
    username: 'root',
    password: 'klu123',
    useSSL: false
  },
  thresholds: {
    cpuThreshold: 70,
    memoryThreshold: 80,
    diskIOThreshold: 50,
    connectionThreshold: 400,
    latencyThreshold: 200,
    anomalyThreshold: 0.7
  },
  preferences: {
    refreshInterval: 3,
    soundAlerts: true,
    autoScrollAlerts: true,
    showNotifications: true,
    darkMode: true,
    defaultTimeRange: '24h'
  },
  notifications: {
    highRiskAlert: true,
    criticalAlert: true,
    warningAlert: true,
    emailNotifications: true,
    email: 'bhanuakasam@gmail.com'
  }
};

const Settings = () => {
  // ==================== STATE ====================
  const [dbSettings, setDbSettings] = useState(DEFAULT_SETTINGS.dbSettings);
  const [thresholds, setThresholds] = useState(DEFAULT_SETTINGS.thresholds);
  const [preferences, setPreferences] = useState(DEFAULT_SETTINGS.preferences);
  const [notifications, setNotifications] = useState(DEFAULT_SETTINGS.notifications);
  
  // UI State
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [isTesting, setIsTesting] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('idle'); // idle, testing, connected, failed
  const [showToast, setShowToast] = useState(false);
  const [toastMessage, setToastMessage] = useState('');
  const [toastType, setToastType] = useState('success');
  const [hasChanges, setHasChanges] = useState(false);
  const [originalSettings, setOriginalSettings] = useState(null);
  const [error, setError] = useState(null);

  // ==================== VALIDATION ====================
  const dbErrors = useMemo(() => {
    const errors = {};
    const host = dbSettings?.host || '';
    const port = dbSettings?.port || '';
    const database = dbSettings?.database || '';
    
    if (!host.trim()) errors.host = 'Host is required';
    if (!port.trim()) errors.port = 'Port is required';
    else if (!/^\d+$/.test(port)) errors.port = 'Port must be numeric';
    if (!database.trim()) errors.database = 'Database name is required';
    return errors;
  }, [dbSettings]);

  const emailError = useMemo(() => {
    if (notifications?.emailNotifications && notifications?.email) {
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(notifications.email)) {
        return 'Invalid email format';
      }
    }
    return null;
  }, [notifications?.emailNotifications, notifications?.email]);

  // ==================== EFFECTS ====================
  useEffect(() => {
    loadSettings();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (originalSettings) {
      const currentSettings = JSON.stringify({ dbSettings, thresholds, preferences, notifications });
      const original = JSON.stringify({
        dbSettings: originalSettings.dbSettings,
        thresholds: originalSettings.thresholds,
        preferences: originalSettings.preferences,
        notifications: originalSettings.notifications
      });
      setHasChanges(currentSettings !== original);
    }
  }, [dbSettings, thresholds, preferences, notifications, originalSettings]);

  // ==================== FUNCTIONS ====================
  const parseBackendSettings = (settings) => {
    const parsed = { ...settings };
    const jsonKeys = ['dbSettings', 'thresholds', 'preferences', 'notifications'];
    
    for (const key of jsonKeys) {
      if (parsed[key] && typeof parsed[key] === 'string') {
        try {
          let fixed = parsed[key]
            .replace(/True/gi, 'true')
            .replace(/False/gi, 'false')
            .replace(/'/g, '"');
          parsed[key] = JSON.parse(fixed);
        } catch (e) {
          console.log(`Error parsing ${key}:`, e);
          parsed[key] = DEFAULT_SETTINGS[key];
        }
      }
    }
    
    return parsed;
  };

  const loadSettings = async () => {
    console.log('[Settings] Loading settings...');
    setIsLoading(true);
    setError(null);
    
    try {
      // Try to load from backend
      const response = await metricsService.loadSettings();
      console.log('[Settings] Backend response:', response);
      
      if (response && Object.keys(response).length > 0) {
        const parsed = parseBackendSettings(response);
        
        setDbSettings({ ...DEFAULT_SETTINGS.dbSettings, ...(parsed.dbSettings || {}) });
        setThresholds({ ...DEFAULT_SETTINGS.thresholds, ...(parsed.thresholds || {}) });
        setPreferences({ ...DEFAULT_SETTINGS.preferences, ...(parsed.preferences || {}) });
        setNotifications({ ...DEFAULT_SETTINGS.notifications, ...(parsed.notifications || {}) });
        
        setOriginalSettings({
          dbSettings: parsed.dbSettings || DEFAULT_SETTINGS.dbSettings,
          thresholds: parsed.thresholds || DEFAULT_SETTINGS.thresholds,
          preferences: parsed.preferences || DEFAULT_SETTINGS.preferences,
          notifications: parsed.notifications || DEFAULT_SETTINGS.notifications
        });
        
        console.log('[Settings] Settings loaded successfully from backend');
      } else {
        // No data from backend, use defaults
        console.log('[Settings] No data from backend, using defaults');
        applyDefaultSettings();
      }
    } catch (error) {
      console.error('[Settings] Error loading settings:', error);
      // Use mock data when backend fails
      console.log('[Settings] Using mock data due to error');
      applyMockSettings();
    } finally {
      setIsLoading(false);
    }
  };

  const applyDefaultSettings = () => {
    setDbSettings(DEFAULT_SETTINGS.dbSettings);
    setThresholds(DEFAULT_SETTINGS.thresholds);
    setPreferences(DEFAULT_SETTINGS.preferences);
    setNotifications(DEFAULT_SETTINGS.notifications);
    setOriginalSettings(DEFAULT_SETTINGS);
  };

  const applyMockSettings = () => {
    setDbSettings(MOCK_SETTINGS.dbSettings);
    setThresholds(MOCK_SETTINGS.thresholds);
    setPreferences(MOCK_SETTINGS.preferences);
    setNotifications(MOCK_SETTINGS.notifications);
    setOriginalSettings(MOCK_SETTINGS);
    setError('Using offline settings - backend unavailable');
  };

  const showToastMessage = (message, type = 'success') => {
    setToastMessage(message);
    setToastType(type);
    setShowToast(true);
    setTimeout(() => setShowToast(false), 3000);
  };

  const handleSave = async () => {
    if (Object.keys(dbErrors).length > 0 || emailError) return;
    
    setIsSaving(true);
    const settingsToSave = { dbSettings, thresholds, preferences, notifications };
    
    try {
      const settingsToSave = { dbSettings, thresholds, preferences, notifications };
      
      // Try backend first
      await metricsService.saveSettings(settingsToSave);
      
      // Also save to localStorage as backup
      localStorage.setItem('dbGuardianSettings', JSON.stringify(settingsToSave));
      
      setOriginalSettings({ dbSettings, thresholds, preferences, notifications });
      setHasChanges(false);
      showToastMessage('Settings saved successfully!', 'success');
    } catch (error) {
      console.error('Error saving settings:', error);
      // Save to localStorage anyway
      localStorage.setItem('dbGuardianSettings', JSON.stringify(settingsToSave));
      setOriginalSettings({ dbSettings, thresholds, preferences, notifications });
      setHasChanges(false);
      showToastMessage('Settings saved to local storage (offline mode)', 'warning');
    } finally {
      setIsSaving(false);
    }
  };

  const handleTestConnection = async () => {
    if (Object.keys(dbErrors).length > 0) return;
    
    setIsTesting(true);
    setConnectionStatus('testing');
    
    try {
      const result = await metricsService.testConnection(dbSettings);
      if (result.success) {
        setConnectionStatus('connected');
        showToastMessage('Database connection successful!', 'success');
      } else {
        setConnectionStatus('failed');
        showToastMessage(result.message || 'Connection failed', 'error');
      }
    } catch (error) {
      console.error('Connection test error:', error);
      setConnectionStatus('failed');
      showToastMessage('Connection test failed', 'error');
    } finally {
      setIsTesting(false);
    }
  };

  const handleReset = () => {
    setDbSettings(DEFAULT_SETTINGS.dbSettings);
    setThresholds(DEFAULT_SETTINGS.thresholds);
    setPreferences(DEFAULT_SETTINGS.preferences);
    setNotifications(DEFAULT_SETTINGS.notifications);
    showToastMessage('Settings reset to defaults', 'info');
  };

  // ==================== RENDER HELPERS ====================
  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-t-4 border-b-4 border-blue-500 mx-auto mb-4"></div>
          <p className="text-gray-400 text-lg">Loading settings...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center p-4">
        <div className="bg-gray-800 rounded-lg p-6 max-w-md w-full">
          <div className="text-yellow-500 text-lg mb-4">⚠️ {error}</div>
          <button
            onClick={loadSettings}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  // ==================== RENDER ====================
  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">⚙️ Settings</h1>
          <div className="flex gap-3">
            <button
              onClick={handleReset}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg transition-colors"
            >
              Reset
            </button>
            <button
              onClick={handleSave}
              disabled={!hasChanges || isSaving || Object.keys(dbErrors).length > 0 || emailError}
              className={`px-6 py-2 rounded-lg font-semibold transition-colors ${
                hasChanges && Object.keys(dbErrors).length === 0 && !emailError
                  ? 'bg-blue-600 hover:bg-blue-700 text-white'
                  : 'bg-gray-600 text-gray-400 cursor-not-allowed'
              }`}
            >
              {isSaving ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </div>

        {/* Error Banner */}
        {error && (
          <div className="bg-yellow-900/50 border border-yellow-600 text-yellow-200 px-4 py-3 rounded-lg mb-6">
            {error}
          </div>
        )}

        {/* Database Settings */}
        <section className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            🗄️ Database Connection
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-gray-400 text-sm mb-1">Host</label>
              <input
                type="text"
                value={dbSettings.host}
                onChange={(e) => setDbSettings({ ...dbSettings, host: e.target.value })}
                className={`w-full bg-gray-700 border rounded px-3 py-2 ${dbErrors.host ? 'border-red-500' : 'border-gray-600'}`}
              />
              {dbErrors.host && <p className="text-red-500 text-xs mt-1">{dbErrors.host}</p>}
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Port</label>
              <input
                type="text"
                value={dbSettings.port}
                onChange={(e) => setDbSettings({ ...dbSettings, port: e.target.value })}
                className={`w-full bg-gray-700 border rounded px-3 py-2 ${dbErrors.port ? 'border-red-500' : 'border-gray-600'}`}
              />
              {dbErrors.port && <p className="text-red-500 text-xs mt-1">{dbErrors.port}</p>}
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Database</label>
              <input
                type="text"
                value={dbSettings.database}
                onChange={(e) => setDbSettings({ ...dbSettings, database: e.target.value })}
                className={`w-full bg-gray-700 border rounded px-3 py-2 ${dbErrors.database ? 'border-red-500' : 'border-gray-600'}`}
              />
              {dbErrors.database && <p className="text-red-500 text-xs mt-1">{dbErrors.database}</p>}
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Username</label>
              <input
                type="text"
                value={dbSettings.username}
                onChange={(e) => setDbSettings({ ...dbSettings, username: e.target.value })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Password</label>
              <input
                type="password"
                value={dbSettings.password}
                onChange={(e) => setDbSettings({ ...dbSettings, password: e.target.value })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div className="flex items-center">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={dbSettings.useSSL}
                  onChange={(e) => setDbSettings({ ...dbSettings, useSSL: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Use SSL Connection</span>
              </label>
            </div>
          </div>
          <div className="mt-4 flex items-center gap-4">
            <button
              onClick={handleTestConnection}
              disabled={isTesting || Object.keys(dbErrors).length > 0}
              className={`px-4 py-2 rounded font-semibold ${
                isTesting || Object.keys(dbErrors).length > 0
                  ? 'bg-gray-600 text-gray-400 cursor-not-allowed'
                  : 'bg-green-600 hover:bg-green-700'
              }`}
            >
              {isTesting ? 'Testing...' : 'Test Connection'}
            </button>
            {connectionStatus === 'connected' && (
              <span className="text-green-500">✓ Connected</span>
            )}
            {connectionStatus === 'failed' && (
              <span className="text-red-500">✗ Failed</span>
            )}
          </div>
        </section>

        {/* Thresholds */}
        <section className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            📊 Alert Thresholds
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-gray-400 text-sm mb-1">CPU Usage (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                value={thresholds.cpuThreshold}
                onChange={(e) => setThresholds({ ...thresholds, cpuThreshold: parseInt(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Memory Usage (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                value={thresholds.memoryThreshold}
                onChange={(e) => setThresholds({ ...thresholds, memoryThreshold: parseInt(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Disk I/O (%)</label>
              <input
                type="number"
                min="0"
                max="100"
                value={thresholds.diskIOThreshold}
                onChange={(e) => setThresholds({ ...thresholds, diskIOThreshold: parseInt(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Active Connections</label>
              <input
                type="number"
                min="0"
                value={thresholds.connectionThreshold}
                onChange={(e) => setThresholds({ ...thresholds, connectionThreshold: parseInt(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Query Latency (ms)</label>
              <input
                type="number"
                min="0"
                value={thresholds.latencyThreshold}
                onChange={(e) => setThresholds({ ...thresholds, latencyThreshold: parseInt(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Anomaly Score</label>
              <input
                type="number"
                min="0"
                max="1"
                step="0.1"
                value={thresholds.anomalyThreshold}
                onChange={(e) => setThresholds({ ...thresholds, anomalyThreshold: parseFloat(e.target.value) || 0 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
          </div>
        </section>

        {/* Preferences */}
        <section className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            ⚡ Preferences
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-gray-400 text-sm mb-1">Refresh Interval (seconds)</label>
              <input
                type="number"
                min="1"
                max="60"
                value={preferences.refreshInterval}
                onChange={(e) => setPreferences({ ...preferences, refreshInterval: parseInt(e.target.value) || 3 })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              />
            </div>
            <div>
              <label className="block text-gray-400 text-sm mb-1">Default Time Range</label>
              <select
                value={preferences.defaultTimeRange}
                onChange={(e) => setPreferences({ ...preferences, defaultTimeRange: e.target.value })}
                className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2"
              >
                <option value="15m">Last 15 minutes</option>
                <option value="1h">Last 1 hour</option>
                <option value="6h">Last 6 hours</option>
                <option value="24h">Last 24 hours</option>
                <option value="7d">Last 7 days</option>
              </select>
            </div>
            <div className="flex items-center">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={preferences.darkMode}
                  onChange={(e) => setPreferences({ ...preferences, darkMode: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Dark Mode</span>
              </label>
            </div>
            <div className="flex items-center">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={preferences.soundAlerts}
                  onChange={(e) => setPreferences({ ...preferences, soundAlerts: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Sound Alerts</span>
              </label>
            </div>
            <div className="flex items-center">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={preferences.autoScrollAlerts}
                  onChange={(e) => setPreferences({ ...preferences, autoScrollAlerts: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Auto-scroll Alerts</span>
              </label>
            </div>
            <div className="flex items-center">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={preferences.showNotifications}
                  onChange={(e) => setPreferences({ ...preferences, showNotifications: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Show Notifications</span>
              </label>
            </div>
          </div>
        </section>

        {/* Notifications */}
        <section className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            🔔 Notifications
          </h2>
          <div className="space-y-4">
            <div className="flex flex-wrap gap-4">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={notifications.highRiskAlert}
                  onChange={(e) => setNotifications({ ...notifications, highRiskAlert: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">High Risk Alerts</span>
              </label>
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={notifications.criticalAlert}
                  onChange={(e) => setNotifications({ ...notifications, criticalAlert: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Critical Alerts</span>
              </label>
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={notifications.warningAlert}
                  onChange={(e) => setNotifications({ ...notifications, warningAlert: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Warning Alerts</span>
              </label>
            </div>
            <div className="flex items-center gap-4">
              <label className="flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={notifications.emailNotifications}
                  onChange={(e) => setNotifications({ ...notifications, emailNotifications: e.target.checked })}
                  className="w-5 h-5 mr-2"
                />
                <span className="text-gray-300">Email Notifications</span>
              </label>
              {notifications.emailNotifications && (
                <div className="flex-1 max-w-md">
                  <input
                    type="email"
                    placeholder="Enter email address"
                    value={notifications.email}
                    onChange={(e) => setNotifications({ ...notifications, email: e.target.value })}
                    className={`w-full bg-gray-700 border rounded px-3 py-2 ${emailError ? 'border-red-500' : 'border-gray-600'}`}
                  />
                  {emailError && <p className="text-red-500 text-xs mt-1">{emailError}</p>}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Toast Notification */}
        {showToast && (
          <div className={`fixed bottom-4 right-4 px-6 py-3 rounded-lg shadow-lg ${
            toastType === 'success' ? 'bg-green-600' :
            toastType === 'error' ? 'bg-red-600' :
            toastType === 'warning' ? 'bg-yellow-600' : 'bg-blue-600'
          }`}>
            {toastMessage}
          </div>
        )}
      </div>
    </div>
  );
};

export default Settings;
