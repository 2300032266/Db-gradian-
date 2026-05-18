/**
 * RiskGauge Component
 * Animated gauge showing risk level (0-1) with visual indicator
 */

import React, { useEffect, useState } from 'react';

const RiskGauge = ({ score }) => {
  const [animatedScore, setAnimatedScore] = useState(0);

  // Animate the score change
  useEffect(() => {
    const timer = setTimeout(() => {
      setAnimatedScore(score);
    }, 100);
    return () => clearTimeout(timer);
  }, [score]);

  // Get color based on score
  const getColor = () => {
    if (animatedScore >= 0.7) return '#ef4444'; // red
    if (animatedScore >= 0.4) return '#f59e0b'; // yellow
    return '#10b981'; // green
  };

  // Get risk level text
  const getRiskLevel = () => {
    if (animatedScore >= 0.7) return 'HIGH';
    if (animatedScore >= 0.4) return 'MODERATE';
    return 'LOW';
  };

  // Calculate rotation (-90 to 90 degrees for semi-circle)
  const rotation = (animatedScore * 180) - 90;

  // SVG arc calculation
  const radius = 80;
  const strokeWidth = 12;
  const circumference = Math.PI * radius;
  const progress = ((1 - animatedScore) * circumference);

  return (
    <div className="bg-dark-700 rounded-lg p-6 shadow-lg border border-dark-500">
      <h3 className="text-gray-400 text-sm mb-4 text-center">RISK GAUGE</h3>
      
      <div className="relative flex justify-center items-center">
        <svg width="200" height="120" viewBox="0 0 200 120">
          {/* Background arc */}
          <path
            d="M 10 100 A 90 90 0 0 1 190 100"
            fill="none"
            stroke="#242430"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
          />
          
          {/* Colored arc segments */}
          <path
            d="M 10 100 A 90 90 0 0 1 55 25"
            fill="none"
            stroke="#10b981"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            opacity={animatedScore < 0.4 ? 1 : 0.3}
          />
          <path
            d="M 55 25 A 90 90 0 0 1 145 25"
            fill="none"
            stroke="#f59e0b"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            opacity={animatedScore >= 0.4 && animatedScore < 0.7 ? 1 : 0.3}
          />
          <path
            d="M 145 25 A 90 90 0 0 1 190 100"
            fill="none"
            stroke="#ef4444"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            opacity={animatedScore >= 0.7 ? 1 : 0.3}
          />

          {/* Animated needle */}
          <g transform={`rotate(${rotation} 100 100)`}>
            <line
              x1="100"
              y1="100"
              x2="100"
              y2="30"
              stroke={getColor()}
              strokeWidth="4"
              strokeLinecap="round"
            />
            <circle
              cx="100"
              cy="100"
              r="8"
              fill={getColor()}
            />
          </g>
        </svg>

        {/* Center display */}
        <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 text-center">
          <div className="text-4xl font-bold" style={{ color: getColor() }}>
            {Math.round(animatedScore * 100)}%
          </div>
          <div className="text-sm text-gray-400 mt-1">
            {getRiskLevel()} RISK
          </div>
        </div>
      </div>

      {/* Scale labels */}
      <div className="flex justify-between mt-2 px-4">
        <span className="text-green-400 text-xs">0%</span>
        <span className="text-yellow-400 text-xs">40%</span>
        <span className="text-red-400 text-xs">70%</span>
        <span className="text-red-400 text-xs">100%</span>
      </div>
    </div>
  );
};

export default RiskGauge;
