-- DB Guardian AI - MySQL Database Schema
-- ======================================

-- Create database
CREATE DATABASE IF NOT EXISTS dbguardianai;
USE dbguardianai;

-- Database metrics table
CREATE TABLE IF NOT EXISTS metrics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cpu_usage FLOAT NOT NULL,
    memory_usage FLOAT NOT NULL,
    disk_io FLOAT NOT NULL,
    query_latency FLOAT NOT NULL,
    active_connections INT NOT NULL,
    transaction_rate FLOAT NOT NULL,
    deadlocks INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_created_at (created_at)
);

-- Anomaly alerts table
CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    anomaly_score FLOAT NOT NULL,
    risk_level ENUM('LOW', 'MODERATE', 'HIGH') NOT NULL,
    cpu_usage FLOAT,
    memory_usage FLOAT,
    disk_io FLOAT,
    query_latency FLOAT,
    active_connections FLOAT,
    transaction_rate FLOAT,
    deadlocks FLOAT,
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_risk_level (risk_level),
    INDEX idx_created_at (created_at)
);

-- Settings table
CREATE TABLE IF NOT EXISTS settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(100) UNIQUE NOT NULL,
    setting_value TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Insert default settings
INSERT INTO settings (setting_key, setting_value) VALUES 
    ('cpu_threshold', '70'),
    ('memory_threshold', '80'),
    ('disk_io_threshold', '50'),
    ('connection_threshold', '400'),
    ('latency_threshold', '200'),
    ('anomaly_threshold', '0.7')
ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value);

-- Insert sample metrics data (for testing)
INSERT INTO metrics (cpu_usage, memory_usage, disk_io, query_latency, active_connections, transaction_rate, deadlocks) VALUES
(45.2, 62.3, 120.5, 25.3, 85, 450, 0),
(48.1, 64.1, 125.2, 27.1, 88, 465, 0),
(52.3, 66.8, 130.1, 29.5, 92, 480, 1),
(55.7, 68.2, 135.8, 32.1, 95, 490, 0),
(58.1, 70.5, 140.2, 35.8, 102, 510, 0);

-- Insert sample alerts (for testing)
INSERT INTO alerts (anomaly_score, risk_level, cpu_usage, memory_usage, disk_io, query_latency, active_connections, transaction_rate, deadlocks, message) VALUES
(0.75, 'HIGH', 95.2, 88.5, 250.5, 450.2, 350, 800.5, 5, 'High CPU and memory usage detected'),
(0.55, 'MODERATE', 78.3, 82.1, 180.3, 320.1, 280, 650.3, 2, 'Elevated memory usage'),
(0.82, 'HIGH', 92.1, 75.8, 320.7, 520.4, 420, 920.8, 8, 'CPU spike detected');
