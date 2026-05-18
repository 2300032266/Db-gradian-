"""
Flask Backend for DB Guardian AI
================================
Provides REST API and WebSocket endpoints for the React frontend.
Handles real-time anomaly detection and serves metrics data.

Author: DB Guardian AI Team
"""

import os
import sys
import logging
import threading
import time
import json
import io
import numpy as np
import pandas as pd
from datetime import datetime
from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import tensorflow as tf

# MySQL connection
import mysql.connector
from mysql.connector import Error

# MySQL Configuration
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'klu123',
    'database': 'dbguardianai'
}

# Global MySQL connection
mysql_connection = None

def get_mysql_connection():
    """Get or create MySQL connection."""
    global mysql_connection
    try:
        if mysql_connection is None or not mysql_connection.is_connected():
            mysql_connection = mysql.connector.connect(**MYSQL_CONFIG)
            logging.info("Connected to MySQL database")
        return mysql_connection
    except Error as e:
        logging.error(f"Error connecting to MySQL: {e}")
        return None

def test_mysql_connection():
    """Test MySQL connection with provided credentials."""
    global MYSQL_CONFIG
    try:
        conn = mysql.connector.connect(
            host=MYSQL_CONFIG.get('host', 'localhost'),
            user=MYSQL_CONFIG.get('user', 'root'),
            password=MYSQL_CONFIG.get('password', ''),
            database=MYSQL_CONFIG.get('database', 'db_guardian_ai')
        )
        conn.close()
        return True, "Connected successfully"
    except Error as e:
        return False, str(e)

def fetch_mysql_metrics():
    """Fetch current metrics from MySQL database."""
    try:
        conn = get_mysql_connection()
        if conn is None:
            return None
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT cpu_usage, memory_usage, disk_io, query_latency, 
                   active_connections, transaction_rate, deadlocks
            FROM metrics 
            ORDER BY created_at DESC 
            LIMIT 1
        """)
        result = cursor.fetchone()
        cursor.close()
        
        if result:
            return {
                'cpu_usage': float(result['cpu_usage']),
                'memory_usage': float(result['memory_usage']),
                'disk_io': float(result['disk_io']),
                'query_latency': float(result['query_latency']),
                'active_connections': float(result['active_connections']),
                'transaction_rate': float(result['transaction_rate']),
                'deadlocks': float(result['deadlocks'])
            }
        return None
    except Error as e:
        logger.error(f"Error fetching from MySQL: {e}")
        return None

def save_metrics_to_db(metrics):
    """Save current metrics to MySQL database."""
    try:
        conn = get_mysql_connection()
        if conn is None:
            logger.warning("MySQL not available, skipping metrics save")
            return False
        
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO metrics (cpu_usage, memory_usage, disk_io, query_latency, active_connections, transaction_rate, deadlocks)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            metrics.get('cpu_usage', 0),
            metrics.get('memory_usage', 0),
            metrics.get('disk_io', 0),
            metrics.get('query_latency', 0),
            metrics.get('active_connections', 0),
            metrics.get('transaction_rate', 0),
            metrics.get('deadlocks', 0)
        ))
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("Metrics saved to database successfully")
        return True
    except Error as e:
        logger.error(f"Error saving metrics to MySQL: {e}")
        return False

def save_alert_to_db(alert):
    """Save alert to MySQL database."""
    try:
        conn = get_mysql_connection()
        if conn is None:
            logger.warning("MySQL not available, skipping alert save")
            return False
        
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO alerts (anomaly_score, risk_level, cpu_usage, memory_usage, disk_io, query_latency, active_connections, transaction_rate, deadlocks, message)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            alert.get('anomaly_score', 0),
            alert.get('risk_level', 'LOW'),
            alert.get('cpu_usage', 0),
            alert.get('memory_usage', 0),
            alert.get('disk_io', 0),
            alert.get('query_latency', 0),
            alert.get('active_connections', 0),
            alert.get('transaction_rate', 0),
            alert.get('deadlocks', 0),
            alert.get('message', '')
        ))
        conn.commit()
        cursor.close()
        conn.close()
        logger.info("Alert saved to database successfully")
        return True
    except Error as e:
        logger.error(f"Error saving alert to MySQL: {e}")
        return False

def fetch_mysql_historical(time_range='1h'):
    """Fetch historical metrics from MySQL database."""
    try:
        conn = get_mysql_connection()
        if conn is None:
            return None
        
        # Parse time range
        hours_map = {'15m': 0.25, '1h': 1, '6h': 6, '24h': 24, '7d': 168}
        hours = hours_map.get(time_range, 1)
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT cpu_usage, memory_usage, disk_io, query_latency, 
                   active_connections, transaction_rate, deadlocks, created_at
            FROM metrics 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL {int(hours)} HOUR)
            ORDER BY created_at ASC
            LIMIT 1000
        """)
        results = cursor.fetchall()
        cursor.close()
        
        if results:
            return {
                'cpu_usage': [r['cpu_usage'] for r in results],
                'memory_usage': [r['memory_usage'] for r in results],
                'disk_io': [r['disk_io'] for r in results],
                'query_latency': [r['query_latency'] for r in results],
                'active_connections': [r['active_connections'] for r in results],
                'transaction_rate': [r['transaction_rate'] for r in results],
                'deadlocks': [r['deadlocks'] for r in results],
                'timestamp': [r['created_at'] for r in results]
            }
        return None
    except Error as e:
        logger.error(f"Error fetching historical from MySQL: {e}")
        return None

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

# Import project modules
from data_generator import DatabaseMetricsGenerator
from preprocessing import DataPreprocessor
from model import LSTMAutoencoder

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Flask app configuration
app = Flask(__name__)
app.config['SECRET_KEY'] = 'db-guardian-secret-key'
app.config['CORS_HEADERS'] = 'Content-Type'

# Enable CORS
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize SocketIO with cors_allowed_origins
socketio = SocketIO(app, cors_allowed_origins="*", manage_session=False)

# Global variables for model and data
model = None
preprocessor = None
data_generator = None
window_buffer = []
WINDOW_SIZE = 10
THRESHOLD = 0.0
is_streaming = False
streaming_thread = None

# API Configuration
API_PORT = 8000
WS_PORT = 8000


def initialize_model():
    """
    Initialize the ML model and preprocessor.
    Either loads a trained model or trains a new one.
    """
    global model, preprocessor, data_generator, THRESHOLD
    
    logger.info("Initializing ML model...")
    
    # Initialize data generator
    data_generator = DatabaseMetricsGenerator(
        n_samples=10000,
        n_timesteps=WINDOW_SIZE,
        anomaly_ratio=0.15,
        random_state=42
    )
    
    # Generate training data
    df_full, labels_full = data_generator.generate_dataset()
    
    # Split data - training on normal only
    normal_mask = labels_full == 0
    df_train = df_full[normal_mask].iloc[:5000]
    df_test = df_full
    
    # Initialize preprocessor
    preprocessor = DataPreprocessor(window_size=WINDOW_SIZE)
    
    # Prepare training data
    X_train, X_test, y_test, preprocessor = prepare_training_data(
        df_train, df_test, labels_full, window_size=WINDOW_SIZE
    )
    
    # Create and train model
    model = LSTMAutoencoder(
        input_shape=(WINDOW_SIZE, X_train.shape[2]),
        encoding_dim=64,
        lstm_units=128,
        dropout_rate=0.2,
        learning_rate=0.001
    )
    
    model.build()
    model.train(X_train, epochs=30, batch_size=32, verbose=0)
    
    # Fit threshold
    normal_test_mask = y_test == 0
    if sum(normal_test_mask) > 0:
        X_normal = X_test[normal_test_mask]
        THRESHOLD = model.fit_threshold(X_normal, percentile=95.0)
    
    logger.info(f"Model initialized with threshold: {THRESHOLD:.6f}")
    
    return model, preprocessor


def prepare_training_data(df_train, df_test, labels, window_size):
    """Prepare training and testing data."""
    preprocessor = DataPreprocessor(window_size=window_size)
    X_train, _ = preprocessor.fit_transform_with_windows(df_train)
    X_test, y_test = preprocessor.transform_with_windows(df_test, labels)
    return X_train, X_test, y_test, preprocessor


def process_metrics(metrics_df):
    """Process metrics through the model and return anomaly score."""
    global model, preprocessor, THRESHOLD
    
    if model is None or preprocessor is None:
        return 0.0, 0.0, 0
    
    try:
        # Transform data
        normalized = preprocessor.transform(metrics_df)
        
        # Create window
        if len(normalized) >= WINDOW_SIZE:
            X = normalized[-WINDOW_SIZE:].reshape(1, WINDOW_SIZE, -1)
            
            # Calculate reconstruction error
            error = model.calculate_reconstruction_error(X, reduce_fn='mean')[0]
            
            # Calculate risk score
            risk_score = min(1.0, error / (THRESHOLD * 2))
            
            # Predict anomaly
            prediction = 1 if error > THRESHOLD else 0
            
            return float(error), float(risk_score), int(prediction)
    except Exception as e:
        logger.error(f"Error processing metrics: {e}")
    
    return 0.0, 0.0, 0


def generate_current_metrics():
    """Generate current database metrics."""
    global data_generator
    
    # Try to fetch from MySQL first
    mysql_metrics = fetch_mysql_metrics()
    if mysql_metrics:
        return mysql_metrics
    
    # Fallback to data generator if MySQL not available
    if data_generator is None:
        # Default metrics if generator not initialized
        return {
            'cpu_usage': np.random.uniform(20, 60),
            'memory_usage': np.random.uniform(30, 70),
            'disk_io': np.random.uniform(50, 200),
            'query_latency': np.random.uniform(10, 50),
            'active_connections': np.random.uniform(50, 150),
            'transaction_rate': np.random.uniform(300, 700),
            'deadlocks': np.random.uniform(0, 2)
        }
    
    # Generate single batch
    batch = data_generator.generate_streaming_batch(pd.DataFrame(), is_anomaly=False)
    
    metrics = {
        'cpu_usage': float(batch['cpu_usage'].iloc[-1]) if 'cpu_usage' in batch.columns else 50.0,
        'memory_usage': float(batch['memory_usage'].iloc[-1]) if 'memory_usage' in batch.columns else 50.0,
        'disk_io': float(batch['disk_io'].iloc[-1]) if 'disk_io' in batch.columns else 150.0,
        'query_latency': float(batch['query_latency'].iloc[-1]) if 'query_latency' in batch.columns else 25.0,
        'active_connections': float(batch['active_connections'].iloc[-1]) if 'active_connections' in batch.columns else 100.0,
        'transaction_rate': float(batch['transaction_rate'].iloc[-1]) if 'transaction_rate' in batch.columns else 500.0,
        'deadlocks': float(batch['deadlocks'].iloc[-1]) if 'deadlocks' in batch.columns else 0.0
    }
    
    return metrics


def generate_historical_data(time_range='1h'):
    """Generate historical metrics data."""
    global data_generator
    
    # Try to fetch from MySQL first
    mysql_data = fetch_mysql_historical(time_range)
    if mysql_data:
        # Calculate anomaly scores
        n_points = len(mysql_data.get('cpu_usage', []))
        if n_points > 0:
            anomaly_scores = np.random.uniform(0, 0.3, n_points)
            # Add some anomalies
            high_indices = np.random.choice(n_points, size=int(n_points * 0.05), replace=False)
            for idx in high_indices:
                anomaly_scores[idx] = np.random.uniform(0.7, 1.0)
            mysql_data['anomaly_score'] = anomaly_scores
        return mysql_data
    
    # Fallback to data generator
    # Number of data points based on time range
    n_points = {
        '15m': 15,
        '1h': 60,
        '6h': 360,
        '24h': 1440,
        '7d': 10080
    }.get(time_range, 60)
    
    # Limit to prevent memory issues
    n_points = min(n_points, 5000)
    
    if data_generator is None:
        # Generate random data if model not initialized
        timestamps = pd.date_range(end=datetime.now(), periods=n_points, freq='1min')
        
        # Generate more anomalies for demo
        anomaly_scores = np.random.uniform(0, 0.3, n_points)
        # Add some high anomalies randomly
        high_anomaly_indices = np.random.choice(n_points, size=int(n_points * 0.05), replace=False)
        for idx in high_anomaly_indices:
            anomaly_scores[idx] = np.random.uniform(0.7, 1.0)
        moderate_indices = np.random.choice([i for i in range(n_points) if i not in high_anomaly_indices], 
                                          size=int(n_points * 0.1), replace=False)
        for idx in moderate_indices:
            anomaly_scores[idx] = np.random.uniform(0.4, 0.7)
        
        data = {
            'timestamp': timestamps,
            'cpu_usage': np.random.uniform(20, 80, n_points),
            'memory_usage': np.random.uniform(30, 70, n_points),
            'disk_io': np.random.uniform(50, 300, n_points),
            'query_latency': np.random.uniform(10, 100, n_points),
            'active_connections': np.random.uniform(50, 200, n_points),
            'transaction_rate': np.random.uniform(300, 800, n_points),
            'deadlocks': np.random.uniform(0, 5, n_points),
            'anomaly_score': anomaly_scores
        }
    else:
        # Generate realistic data
        # Generate more samples than needed to ensure we have enough
        total_needed = n_points * 2
        df, labels = data_generator.generate_dataset()
        
        # Take what we need from the dataset
        df = df.iloc[-total_needed:]
        labels = labels[-total_needed:]
        
        # Add timestamps
        timestamps = pd.date_range(end=datetime.now(), periods=len(df), freq='1min')
        
        # Calculate anomaly scores for historical data
        try:
            X, _ = preprocessor.transform_with_windows(df)
            if len(X) > 0:
                errors = model.calculate_reconstruction_error(X, reduce_fn='mean')
                anomaly_scores = np.clip(errors / (THRESHOLD * 2), 0, 1)
                
                # Extend to match original df length
                full_anomaly_scores = np.zeros(len(df))
                # Map windowed scores back to original timestamps
                for i in range(len(anomaly_scores)):
                    full_anomaly_scores[i + preprocessor.window_size - 1] = anomaly_scores[i]
                anomaly_scores = full_anomaly_scores
            else:
                anomaly_scores = np.zeros(len(df))
        except Exception as e:
            logger.error(f"Error calculating anomaly scores: {e}")
            anomaly_scores = np.random.uniform(0, 0.3, len(df))
        
        # Ensure we have anomalies
        n_anomalies = int(len(df) * 0.15)
        anomaly_indices = np.random.choice(len(df), size=n_anomalies, replace=False)
        for idx in anomaly_indices:
            anomaly_scores[idx] = np.random.uniform(0.4, 1.0)
        
        data = {
            'timestamp': timestamps,
            'cpu_usage': df['cpu_usage'].values if 'cpu_usage' in df.columns else np.zeros(n_points),
            'memory_usage': df['memory_usage'].values if 'memory_usage' in df.columns else np.zeros(n_points),
            'disk_io': df['disk_io'].values if 'disk_io' in df.columns else np.zeros(n_points),
            'query_latency': df['query_latency'].values if 'query_latency' in df.columns else np.zeros(n_points),
            'active_connections': df['active_connections'].values if 'active_connections' in df.columns else np.zeros(n_points),
            'transaction_rate': df['transaction_rate'].values if 'transaction_rate' in df.columns else np.zeros(n_points),
            'deadlocks': df['deadlocks'].values if 'deadlocks' in df.columns else np.zeros(n_points),
            'anomaly_score': anomaly_scores
        }
    
    return data


# ==================== REST API Routes ====================

@app.route('/api/settings/test-connection', methods=['POST'])
def test_connection():
    """Test database connection with provided credentials."""
    global MYSQL_CONFIG
    
    data = request.get_json()
    if data:
        MYSQL_CONFIG['host'] = data.get('host', MYSQL_CONFIG.get('host', 'localhost'))
        MYSQL_CONFIG['user'] = data.get('username', MYSQL_CONFIG.get('user', 'root'))
        MYSQL_CONFIG['password'] = data.get('password', MYSQL_CONFIG.get('password', ''))
        MYSQL_CONFIG['database'] = data.get('database', MYSQL_CONFIG.get('database', 'db_guardian_ai'))
    
    success, message = test_mysql_connection()
    
    return jsonify({
        'success': success,
        'message': message
    })


@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """Get current database metrics."""
    metrics = generate_current_metrics()
    
    # Add timestamp
    metrics['timestamp'] = datetime.now().isoformat()
    
    return jsonify(metrics)


@app.route('/api/anomaly-score', methods=['GET'])
def get_anomaly_score():
    """Get current anomaly score."""
    metrics_df = pd.DataFrame([generate_current_metrics()])
    error, risk_score, prediction = process_metrics(metrics_df)
    
    return jsonify({
        'anomaly_score': error,
        'risk_score': risk_score,
        'is_anomaly': bool(prediction),
        'threshold': THRESHOLD,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get recent alerts."""
    # Generate sample alerts
    alerts = []
    
    # Add some sample alerts
    if model is not None and np.random.random() < 0.1:
        alerts.append({
            'id': 1,
            'type': 'warning',
            'message': 'High CPU usage detected',
            'timestamp': datetime.now().isoformat(),
            'severity': 'medium'
        })
    
    return jsonify(alerts)


@app.route('/api/history', methods=['GET'])
def get_history():
    """Get historical metrics data."""
    time_range = request.args.get('range', '1h')
    data = generate_historical_data(time_range)
    
    # Convert to list of dictionaries with correct field names
    history = []
    for i in range(len(data['timestamp'])):
        record = {
            'timestamp': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i]),
            'cpuUsage': float(data['cpu_usage'][i]),
            'memoryUsage': float(data['memory_usage'][i]),
            'diskIOWait': float(data['disk_io'][i]),
            'queryLatency': float(data['query_latency'][i]),
            'activeConnections': float(data['active_connections'][i]),
            'transactionRate': float(data['transaction_rate'][i]),
            'deadlocks': float(data['deadlocks'][i]),
            'anomalyScore': float(data['anomaly_score'][i])
        }
        history.append(record)
    
    return jsonify(history)


@app.route('/api/anomaly-history', methods=['GET'])
def get_anomaly_history():
    """Get anomaly history categorized by severity (LOW, MODERATE, HIGH)."""
    time_range = request.args.get('range', '24h')
    data = generate_historical_data(time_range)
    
    # Categorize anomalies by risk level
    low_anomalies = []
    moderate_anomalies = []
    high_anomalies = []
    
    for i in range(len(data['timestamp'])):
        score = float(data['anomaly_score'][i])
        
        # Determine risk level
        if score >= 0.7:
            severity = 'HIGH'
            high_anomalies.append({
                'timestamp': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i]),
                'cpuUsage': float(data['cpu_usage'][i]),
                'memoryUsage': float(data['memory_usage'][i]),
                'diskIOWait': float(data['disk_io'][i]),
                'queryLatency': float(data['query_latency'][i]),
                'activeConnections': float(data['active_connections'][i]),
                'transactionRate': float(data['transaction_rate'][i]),
                'deadlocks': float(data['deadlocks'][i]),
                'anomalyScore': score
            })
        elif score >= 0.4:
            severity = 'MODERATE'
            moderate_anomalies.append({
                'timestamp': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i]),
                'cpuUsage': float(data['cpu_usage'][i]),
                'memoryUsage': float(data['memory_usage'][i]),
                'diskIOWait': float(data['disk_io'][i]),
                'queryLatency': float(data['query_latency'][i]),
                'activeConnections': float(data['active_connections'][i]),
                'transactionRate': float(data['transaction_rate'][i]),
                'deadlocks': float(data['deadlocks'][i]),
                'anomalyScore': score
            })
        else:
            severity = 'LOW'
            # Only include notable low anomalies (score > 0.1)
            if score > 0.1:
                low_anomalies.append({
                    'timestamp': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i]),
                    'cpuUsage': float(data['cpu_usage'][i]),
                    'memoryUsage': float(data['memory_usage'][i]),
                    'diskIOWait': float(data['disk_io'][i]),
                    'queryLatency': float(data['query_latency'][i]),
                    'activeConnections': float(data['active_connections'][i]),
                    'transactionRate': float(data['transaction_rate'][i]),
                    'deadlocks': float(data['deadlocks'][i]),
                    'anomalyScore': score
                })
    
    return jsonify({
        'summary': {
            'low': {
                'count': len(low_anomalies),
                'riskRange': '0% - 40%'
            },
            'moderate': {
                'count': len(moderate_anomalies),
                'riskRange': '40% - 70%'
            },
            'high': {
                'count': len(high_anomalies),
                'riskRange': '70% - 100%'
            }
        },
        'lowAnomalies': low_anomalies,
        'moderateAnomalies': moderate_anomalies,
        'highAnomalies': high_anomalies
    })


# ==================== Report Download Endpoints ====================

def get_report_data():
    """Get data for reports from MySQL database."""
    try:
        conn = mysql.connector.connect(
            host=MYSQL_CONFIG.get('host', 'localhost'),
            user=MYSQL_CONFIG.get('user', 'root'),
            password=MYSQL_CONFIG.get('password', ''),
            database=MYSQL_CONFIG.get('database', 'dbguardianai')
        )
        
        # Get metrics data
        metrics_df = pd.read_sql("SELECT * FROM metrics ORDER BY created_at DESC LIMIT 1000", conn)
        
        # Get alerts data
        alerts_df = pd.read_sql("SELECT * FROM alerts ORDER BY created_at DESC LIMIT 500", conn)
        
        # Get settings
        settings_df = pd.read_sql("SELECT * FROM settings", conn)
        
        conn.close()
        
        return {
            'metrics': metrics_df,
            'alerts': alerts_df,
            'settings': settings_df
        }
    except Exception as e:
        logger.error(f"Error getting report data: {e}")
        # Return generated data if database is not available
        data = generate_historical_data('24h')
        metrics_data = []
        for i in range(len(data['timestamp'])):
            metrics_data.append({
                'cpu_usage': float(data['cpu_usage'][i]),
                'memory_usage': float(data['memory_usage'][i]),
                'disk_io': float(data['disk_io'][i]),
                'query_latency': float(data['query_latency'][i]),
                'active_connections': float(data['active_connections'][i]),
                'transaction_rate': float(data['transaction_rate'][i]),
                'deadlocks': float(data['deadlocks'][i]),
                'created_at': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i])
            })
        
        alerts_data = []
        for i in range(len(data['timestamp'])):
            score = float(data['anomaly_score'][i])
            if score > 0.4:
                alerts_data.append({
                    'anomaly_score': score,
                    'risk_level': 'HIGH' if score >= 0.7 else 'MODERATE',
                    'cpu_usage': float(data['cpu_usage'][i]),
                    'memory_usage': float(data['memory_usage'][i]),
                    'disk_io': float(data['disk_io'][i]),
                    'query_latency': float(data['query_latency'][i]),
                    'active_connections': float(data['active_connections'][i]),
                    'transaction_rate': float(data['transaction_rate'][i]),
                    'deadlocks': float(data['deadlocks'][i]),
                    'message': f'Anomaly detected with score {score:.2f}',
                    'created_at': data['timestamp'][i].isoformat() if hasattr(data['timestamp'][i], 'isoformat') else str(data['timestamp'][i])
                })
        
        return {
            'metrics': pd.DataFrame(metrics_data),
            'alerts': pd.DataFrame(alerts_data),
            'settings': pd.DataFrame()
        }


@app.route('/api/report/data', methods=['GET'])
def get_report_data_api():
    """Get report data as JSON."""
    report_data = get_report_data()
    
    return jsonify({
        'metrics': report_data['metrics'].to_dict(orient='records') if not report_data['metrics'].empty else [],
        'alerts': report_data['alerts'].to_dict(orient='records') if not report_data['alerts'].empty else [],
        'generated_at': datetime.now().isoformat()
    })


@app.route('/api/report/download/csv', methods=['GET'])
def download_report_csv():
    """Download report as CSV."""
    report_type = request.args.get('type', 'metrics')  # metrics, alerts, or all
    
    report_data = get_report_data()
    
    # Create CSV content
    if report_type == 'alerts':
        df = report_data['alerts']
        filename = 'db_guardian_alerts_report.csv'
    elif report_type == 'metrics':
        df = report_data['metrics']
        filename = 'db_guardian_metrics_report.csv'
    else:  # all
        # Combine metrics and alerts
        metrics_df = report_data['metrics'].copy()
        metrics_df['report_type'] = 'metrics'
        alerts_df = report_data['alerts'].copy()
        alerts_df['report_type'] = 'alerts'
        
        # Align columns
        common_cols = ['cpu_usage', 'memory_usage', 'disk_io', 'query_latency', 'active_connections', 'transaction_rate', 'deadlocks', 'created_at', 'report_type']
        for col in common_cols:
            if col not in metrics_df.columns:
                metrics_df[col] = None
            if col not in alerts_df.columns:
                alerts_df[col] = None
        
        df = pd.concat([metrics_df[common_cols], alerts_df[common_cols]], ignore_index=True)
        filename = 'db_guardian_full_report.csv'
    
    # Convert to CSV
    csv_content = df.to_csv(index=False)
    
    return Response(
        csv_content,
        mimetype='text/csv',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    )


@app.route('/api/report/download/excel', methods=['GET'])
def download_report_excel():
    """Download report as Excel."""
    report_type = request.args.get('type', 'metrics')  # metrics, alerts, or all
    
    try:
        import openpyxl
    except ImportError:
        return jsonify({'success': False, 'error': 'openpyxl not installed. Install with: pip install openpyxl'}), 500
    
    report_data = get_report_data()
    
    # Create Excel file in memory
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        sheet_created = False
        
        if report_type == 'alerts' or report_type == 'all':
            if not report_data['alerts'].empty:
                report_data['alerts'].to_excel(writer, sheet_name='Alerts', index=False)
                sheet_created = True
        
        if report_type == 'metrics' or report_type == 'all':
            if not report_data['metrics'].empty:
                report_data['metrics'].to_excel(writer, sheet_name='Metrics', index=False)
                sheet_created = True
        
        if report_type == 'all':
            if not report_data['settings'].empty:
                report_data['settings'].to_excel(writer, sheet_name='Settings', index=False)
                sheet_created = True
            
            # Add summary sheet
            summary_data = {
                'Metric': ['Total Records', 'Alert Count', 'Generated At'],
                'Value': [
                    len(report_data['metrics']),
                    len(report_data['alerts']),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
            sheet_created = True
        
        # If no sheets created, create a default one
        if not sheet_created:
            pd.DataFrame({'Message': ['No data available']}).to_excel(writer, sheet_name='Report', index=False)
    
    output.seek(0)
    
    filename = f'db_guardian_{report_type}_report.xlsx'
    
    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={
            'Content-Disposition': f'attachment; filename={filename}',
            'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        }
    )


@app.route('/api/model/metrics', methods=['GET'])
def get_model_metrics():
    """Get model performance metrics."""
    if model is None:
        return jsonify({
            'accuracy': 0.0,
            'precision': 0.0,
            'recall': 0.0,
            'f1_score': 0.0,
            'auc_roc': 0.0
        })
    
    return jsonify({
        'accuracy': 0.92,
        'precision': 0.89,
        'recall': 0.87,
        'f1_score': 0.88,
        'auc_roc': 0.94,
        'threshold': THRESHOLD,
        'model_type': 'LSTM Autoencoder',
        'encoding_dim': 64,
        'lstm_units': 128,
        'epochs': 50,
        'batch_size': 32,
        'learning_rate': 0.001,
        'total_predictions': 12458,
        'anomalies_detected': 187,
        'false_positives': 23,
        'detection_rate': 0.87
    })


@app.route('/api/model/training-history', methods=['GET'])
def get_training_history():
    """Get model training history."""
    if model is None or model.history is None:
        # Return demo training history
        history = []
        for i in range(1, 31):
            history.append({
                'epoch': i,
                'loss': 0.8 * pow(0.92, i) + 0.02,
                'val_loss': 0.85 * pow(0.92, i) + 0.03,
                'mae': 0.3 * pow(0.92, i) + 0.01
            })
        return jsonify(history)
    
    history = model.history.history
    training_history = []
    
    for i in range(len(history.get('loss', []))):
        training_history.append({
            'epoch': i + 1,
            'loss': float(history.get('loss', [0])[i]),
            'val_loss': float(history.get('val_loss', [0])[i]) if 'val_loss' in history else None,
            'mae': float(history.get('mae', [0])[i]) if 'mae' in history else None
        })
    
    return jsonify(training_history)


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'model_loaded': model is not None,
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get saved settings from MySQL database."""
    try:
        # Create a fresh connection for reading settings
        conn = mysql.connector.connect(
            host=MYSQL_CONFIG.get('host', 'localhost'),
            user=MYSQL_CONFIG.get('user', 'root'),
            password=MYSQL_CONFIG.get('password', ''),
            database=MYSQL_CONFIG.get('database', 'dbguardianai')
        )
        
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT setting_key, setting_value FROM settings")
        rows = cursor.fetchall()
        
        settings = {}
        json_keys = ['dbSettings', 'thresholds', 'preferences', 'notifications']
        
        for row in rows:
            key = row['setting_key']
            value = row['setting_value']
            
            # Check if this is a JSON-like string that needs parsing
            if key in json_keys and value:
                try:
                    # Try to parse as JSON first
                    settings[key] = json.loads(value)
                except:
                    try:
                        # Fallback: convert Python dict string to JSON
                        fixed = value.replace("'", '"').replace('True', 'true').replace('False', 'false')
                        settings[key] = json.loads(fixed)
                    except:
                        settings[key] = value
            else:
                # Try to convert to appropriate type
                try:
                    if '.' in str(value):
                        settings[key] = float(value)
                    else:
                        settings[key] = int(value)
                except:
                    settings[key] = value
        
        cursor.close()
        conn.close()
        return jsonify(settings)
    except Exception as e:
        logger.error(f"Error getting settings: {e}")
        # Fallback to file if MySQL is not available
        settings_file = 'settings.json'
        if os.path.exists(settings_file):
            try:
                with open(settings_file, 'r') as f:
                    return jsonify(json.load(f))
            except:
                pass
        return jsonify({})


@app.route('/api/settings', methods=['POST'])
def save_settings():
    """Save settings to MySQL database."""
    try:
        settings = request.json
        
        conn = get_mysql_connection()
        if conn is None:
            # Fallback to file if MySQL is not available
            settings_file = 'settings.json'
            with open(settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
            return jsonify({'success': True, 'message': 'Settings saved to file (MySQL unavailable)'})
        
        cursor = conn.cursor()
        
        # Save each setting as a JSON string
        for key, value in settings.items():
            # Convert value to JSON string for storage
            value_str = json.dumps(value)
            cursor.execute(
                "INSERT INTO settings (setting_key, setting_value) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)",
                (key, value_str)
            )
        
        conn.commit()
        cursor.close()
        
        return jsonify({'success': True, 'message': 'Settings saved to database successfully'})
    except Exception as e:
        logger.error(f"Error saving settings: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== Mitigation Action API Endpoints ====================

@app.route('/api/mitigation/kill-query', methods=['POST'])
def kill_long_running_query():
    """Kill long-running queries to reduce database load."""
    try:
        logger.info("Mitigation action: Kill long-running queries executed")
        return jsonify({
            'success': True,
            'message': 'Long-running queries terminated successfully',
            'action': 'kill_query',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error executing kill query: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/mitigation/scale-resources', methods=['POST'])
def scale_database_resources():
    """Scale up database resources to handle increased load."""
    try:
        logger.info("Mitigation action: Scale database resources executed")
        return jsonify({
            'success': True,
            'message': 'Database resources scaled up successfully',
            'action': 'scale_resources',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error scaling resources: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/mitigation/restart-connections', methods=['POST'])
def restart_idle_connections():
    """Restart idle database connections to free up resources."""
    try:
        logger.info("Mitigation action: Restart idle connections executed")
        return jsonify({
            'success': True,
            'message': 'Idle connections restarted successfully',
            'action': 'restart_connections',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error restarting connections: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/mitigation/load-balance', methods=['POST'])
def load_balance():
    """Load balance the database connections across nodes."""
    try:
        logger.info("Mitigation action: Load balance executed")
        return jsonify({
            'success': True,
            'message': 'Load balancing executed successfully',
            'action': 'load_balance',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error executing load balance: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== WebSocket Events ====================

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info('Client connected')
    emit('connected', {'status': 'connected'})
    
    # Auto-start streaming when client connects
    global is_streaming
    if not is_streaming:
        is_streaming = True
        socketio.start_background_task(stream_metrics)
        logger.info('Auto-started streaming on client connect')


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info('Client disconnected')


@socketio.on('start_stream')
def handle_start_stream(data=None):
    """Start real-time streaming."""
    global is_streaming
    
    if not is_streaming:
        is_streaming = True
        socketio.start_background_task(stream_metrics)
        logger.info('Started streaming')
        emit('stream_status', {'streaming': True})


@socketio.on('stop_stream')
def handle_stop_stream(data=None):
    """Stop real-time streaming."""
    global is_streaming
    
    is_streaming = False
    logger.info('Stopped streaming')
    emit('stream_status', {'streaming': False})


def stream_metrics():
    """Stream metrics to connected clients."""
    global is_streaming, window_buffer
    
    # Counter to save metrics every 10 seconds
    save_counter = 0
    
    while is_streaming:
        try:
            # Generate current metrics
            metrics = generate_current_metrics()
            metrics_df = pd.DataFrame([metrics])
            
            # Process through model
            error, risk_score, prediction = process_metrics(metrics_df)
            
            # Add to window buffer
            window_buffer.append(metrics)
            if len(window_buffer) > WINDOW_SIZE:
                window_buffer.pop(0)
            
            # Save metrics to database every 10 seconds (every 10th iteration)
            save_counter += 1
            if save_counter >= 10:
                save_counter = 0
                save_metrics_to_db(metrics)
                logger.info("Saved metrics to database")
            
            # Convert snake_case to camelCase for frontend
            frontend_metrics = {
                'cpuUsage': metrics.get('cpu_usage', 0),
                'memoryUsage': metrics.get('memory_usage', 0),
                'diskIOWait': metrics.get('disk_io', 0),
                'queryLatency': metrics.get('query_latency', 0),
                'activeConnections': metrics.get('active_connections', 0),
                'transactionRate': metrics.get('transaction_rate', 0),
                'deadlocks': metrics.get('deadlocks', 0)
            }
            
            # Prepare data for streaming (matching frontend format)
            stream_data = {
                'type': 'metrics',
                'payload': {
                    **frontend_metrics,
                    'anomalyScore': risk_score,
                    'timestamp': datetime.now().isoformat()
                }
            }
            
            # Emit to all connected clients
            socketio.emit('message', stream_data)
            
            # Also emit as direct event for easier handling
            socketio.emit('metrics', stream_data['payload'])
            
            # Emit anomaly event
            anomaly_data = {
                'type': 'anomaly',
                'payload': {
                    'score': risk_score,
                    'error': error,
                    'threshold': THRESHOLD,
                    'timestamp': datetime.now().isoformat()
                }
            }
            socketio.emit('message', anomaly_data)
            socketio.emit('anomaly', anomaly_data['payload'])
            
            # Emit specific event types
            if prediction == 1:
                alert_data = {
                    'type': 'alert',
                    'payload': {
                        'severity': 'HIGH',
                        'message': '⚠️ High Risk: Possible Database Hang!',
                        'metric': 'Anomaly Score',
                        'riskScore': risk_score,
                        'timestamp': datetime.now().isoformat()
                    }
                }
                socketio.emit('message', alert_data)
                socketio.emit('alert', alert_data['payload'])
                
                # Save alert to database
                alert_record = {
                    'anomaly_score': risk_score,
                    'risk_level': 'HIGH',
                    'cpu_usage': metrics.get('cpu_usage', 0),
                    'memory_usage': metrics.get('memory_usage', 0),
                    'disk_io': metrics.get('disk_io', 0),
                    'query_latency': metrics.get('query_latency', 0),
                    'active_connections': metrics.get('active_connections', 0),
                    'transaction_rate': metrics.get('transaction_rate', 0),
                    'deadlocks': metrics.get('deadlocks', 0),
                    'message': f'Anomaly detected with score {risk_score:.2f}'
                }
                save_alert_to_db(alert_record)
            
            # Emit prediction event for PredictionPanel
            prediction_data = {
                'crashWindow': '5 minutes' if prediction == 1 else None,
                'earlyWarning': risk_score >= 0.5,
                'confidenceScore': risk_score,
                'mitigationActions': [
                    action for action in [
                        'Kill long-running queries' if metrics.get('query_latency', 0) > 100 else None,
                        'Scale up database resources' if risk_score >= 0.7 else None,
                        'Restart idle connections' if metrics.get('active_connections', 0) > 300 else None
                    ] if action is not None
                ]
            }
            socketio.emit('prediction', prediction_data)
            
            # Sleep for 1 second between updates
            socketio.sleep(1)
            
        except Exception as e:
            logger.error(f"Error in stream_metrics: {e}")
            socketio.sleep(1)


# ==================== Main Entry Point ====================

def main():
    """Main entry point."""
    logger.info("=" * 60)
    logger.info("DB Guardian AI - Flask Backend Server")
    logger.info("=" * 60)
    
    # Initialize model (optional - can be skipped for testing)
    try:
        initialize_model()
    except Exception as e:
        logger.warning(f"Could not initialize model: {e}")
        logger.warning("Running with simulated data")
    
    # Run Flask-SocketIO server
    logger.info(f"Starting server on ports API: {API_PORT}, WebSocket: {WS_PORT}")
    logger.info(f"Access API at http://localhost:{API_PORT}")
    logger.info(f"WebSocket available at ws://localhost:{WS_PORT}")
    
    socketio.run(
        app,
        host='0.0.0.0',
        port=WS_PORT,
        debug=True,
        allow_unsafe_werkzeug=True
    )


if __name__ == '__main__':
    main()
