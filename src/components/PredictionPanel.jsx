/**
 * PredictionPanel Component
 * Shows predicted crash window, early warnings, and mitigation recommendations
 */

import React, { useState } from 'react';

const PredictionPanel = ({ prediction, onActionClick }) => {
  // Default prediction if none provided
  const defaultPrediction = {
    crashWindow: null,
    earlyWarning: false,
    confidenceScore: 0,
    mitigationActions: []
  };

  const {
    crashWindow,
    earlyWarning,
    confidenceScore,
    mitigationActions
  } = prediction || defaultPrediction;

  // Loading state for actions
  const [loadingAction, setLoadingAction] = useState(null);
  const [actionResult, setActionResult] = useState(null);

  // Mitigation action icons
  const getActionIcon = (action) => {
    const actionLower = action?.toLowerCase() || '';
    if (actionLower.includes('kill')) return '🔪';
    if (actionLower.includes('scale')) return '📈';
    if (actionLower.includes('restart')) return '🔄';
    if (actionLower.includes('load')) return '⚖️';
    return '💡';
  };

  // Get confidence color
  const getConfidenceColor = () => {
    if (confidenceScore >= 0.8) return 'text-red-400';
    if (confidenceScore >= 0.5) return 'text-yellow-400';
    return 'text-green-400';
  };

  // Handle action click
  const handleActionClick = async (action) => {
    if (!onActionClick) return;
    
    // Prevent duplicate clicks
    if (loadingAction) return;
    
    // Determine action type from action string
    let actionType = null;
    const actionLower = action.toLowerCase();
    
    if (actionLower.includes('kill')) {
      actionType = 'killQuery';
    } else if (actionLower.includes('scale')) {
      actionType = 'scaleResources';
    } else if (actionLower.includes('restart')) {
      actionType = 'restartConnections';
    } else if (actionLower.includes('load')) {
      actionType = 'loadBalance';
    }
    
    if (!actionType) return;
    
    setLoadingAction(actionType);
    setActionResult(null);
    
    try {
      const result = await onActionClick(actionType);
      setActionResult({
        success: result.success,
        message: result.message
      });
    } catch (error) {
      setActionResult({
        success: false,
        message: error.message || 'Action failed'
      });
    } finally {
      setLoadingAction(null);
    }
  };

  // Check if action is loading
  const isActionLoading = (action) => {
    const actionLower = action.toLowerCase();
    if (actionLower.includes('kill') && loadingAction === 'killQuery') return true;
    if (actionLower.includes('scale') && loadingAction === 'scaleResources') return true;
    if (actionLower.includes('restart') && loadingAction === 'restartConnections') return true;
    if (actionLower.includes('load') && loadingAction === 'loadBalance') return true;
    return false;
  };

  return (
    <div className="bg-dark-700 rounded-lg p-4 shadow-lg border border-dark-500">
      <h3 className="text-gray-400 text-sm mb-4 flex items-center">
        <span className="w-3 h-3 bg-purple-500 rounded-full mr-2 animate-pulse"></span>
        Incident Prediction
      </h3>

      {/* Crash Window Prediction */}
      <div className="mb-4">
        <div className="text-xs text-gray-500 mb-1">Predicted Crash Window</div>
        {crashWindow ? (
          <div className="bg-red-500/20 border border-red-500/50 rounded-lg p-3 text-center">
            <span className="text-red-400 font-bold text-lg">
              {crashWindow}
            </span>
          </div>
        ) : (
          <div className="bg-green-500/20 border border-green-500/50 rounded-lg p-3 text-center">
            <span className="text-green-400 font-bold">
              No crash predicted
            </span>
          </div>
        )}
      </div>

      {/* Early Warning */}
      <div className="mb-4">
        <div className="text-xs text-gray-500 mb-1">Early Warning</div>
        {crashWindow ? (
          <div className="bg-yellow-500/20 border border-yellow-500/50 rounded-lg p-2 flex items-center justify-center gap-2">
            <span className="text-yellow-400 animate-pulse">⚠️</span>
            <span className="text-yellow-400 font-medium">
              {earlyWarning}
            </span>
          </div>
        ) : (
          <div className="bg-dark-600 rounded-lg p-2 text-center">
            <span className="text-gray-400">{earlyWarning || 'System operating normally'}</span>
          </div>
        )}
      </div>

      {/* Confidence Score */}
      <div className="mb-4">
        <div className="text-xs text-gray-500 mb-1">Confidence Score</div>
        <div className="flex items-center gap-3">
          <div className="flex-1 bg-dark-600 rounded-full h-2 overflow-hidden">
            <div 
              className={`h-full ${confidenceScore >= 0.7 ? 'bg-red-500' : confidenceScore >= 0.4 ? 'bg-yellow-500' : 'bg-green-500'}`}
              style={{ width: `${confidenceScore * 100}%` }}
            />
          </div>
          <span className={`font-bold ${getConfidenceColor()}`}>
            {Math.round(confidenceScore * 100)}%
          </span>
        </div>
      </div>

      {/* Mitigation Actions */}
      <div>
        <div className="text-xs text-gray-500 mb-2">Recommended Mitigation Actions</div>
        {mitigationActions && mitigationActions.length > 0 ? (
          <div className="space-y-2">
            {mitigationActions.map((action, index) => (
              <button
                key={index}
                onClick={() => handleActionClick(action)}
                disabled={loadingAction !== null}
                className={`w-full bg-dark-600 rounded-lg p-2 flex items-center gap-2 hover:bg-dark-500 transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                {loadingAction && isActionLoading(action) ? (
                  <div className="w-5 h-5 border-2 border-accent-cyan border-t-transparent rounded-full animate-spin" />
                ) : (
                  <span className="text-lg">{getActionIcon(action)}</span>
                )}
                <span className="text-sm text-gray-300">{action}</span>
              </button>
            ))}
          </div>
        ) : (
          <div className="text-gray-500 text-sm text-center py-2">
            No actions required
          </div>
        )}

        {/* Action Result Message */}
        {actionResult && (
          <div className={`mt-2 p-2 rounded-lg text-sm text-center ${
            actionResult.success 
              ? 'bg-green-500/20 text-green-400' 
              : 'bg-red-500/20 text-red-400'
          }`}>
            {actionResult.message}
          </div>
        )}
      </div>
    </div>
  );
};

export default PredictionPanel;
