"""
Data Generator Module for DB Guardian AI
=========================================
Generates realistic time-series database metrics with simulated
high-load spikes and failure events for anomaly detection training.

Author: DB Guardian AI Team
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict
import logging

# Configure logging
logger = logging.getLogger(__name__)


class DatabaseMetricsGenerator:
    """
    Generates realistic time-series database metrics including:
    - CPU usage
    - Memory usage
    - Disk I/O
    - Query latency
    - Active connections
    - Transaction rate
    - Deadlocks
    
    Supports simulation of normal behavior, high-load spikes, and failure events.
    """
    
    def __init__(
        self,
        n_samples: int = 10000,
        n_timesteps: int = 1,
        anomaly_ratio: float = 0.15,
        random_state: int = 42
    ):
        """
        Initialize the database metrics generator.
        
        Args:
            n_samples: Number of time samples to generate
            n_timesteps: Number of timesteps per sample (for windowing)
            anomaly_ratio: Ratio of anomalous samples to generate
            random_state: Random seed for reproducibility
        """
        self.n_samples = n_samples
        self.n_timesteps = n_timesteps
        self.anomaly_ratio = anomaly_ratio
        self.random_state = random_state
        
        # Metric configuration (base statistics for normal operation)
        self.metric_config = {
            'cpu_usage': {'base': 35.0, 'std': 10.0, 'min': 5.0, 'max': 95.0},
            'memory_usage': {'base': 50.0, 'std': 15.0, 'min': 20.0, 'max': 98.0},
            'disk_io': {'base': 150.0, 'std': 50.0, 'min': 10.0, 'max': 1000.0},
            'query_latency': {'base': 25.0, 'std': 10.0, 'min': 1.0, 'max': 500.0},
            'active_connections': {'base': 100.0, 'std': 30.0, 'min': 10.0, 'max': 500.0},
            'transaction_rate': {'base': 500.0, 'std': 100.0, 'min': 50.0, 'max': 2000.0},
            'deadlocks': {'base': 0.5, 'std': 0.5, 'min': 0.0, 'max': 50.0}
        }
        
        np.random.seed(random_state)
        logger.info(f"Initialized DatabaseMetricsGenerator with {n_samples} samples")
    
    def _generate_normal_behavior(self, n_points: int) -> pd.DataFrame:
        """
        Generate normal database behavior metrics with realistic patterns.
        
        Args:
            n_points: Number of data points to generate
            
        Returns:
            DataFrame with normal behavior metrics
        """
        timestamps = pd.date_range(start='2024-01-01', periods=n_points, freq='1min')
        
        # Time-based patterns (diurnal patterns)
        hour_of_day = (timestamps.hour + timestamps.minute / 60).values
        daily_pattern = np.sin(2 * np.pi * hour_of_day / 24) * 0.3 + 0.5
        
        # Generate each metric with realistic correlations
        data = {}
        
        # CPU Usage - correlates with time of day and has autocorrelation
        cpu_base = self.metric_config['cpu_usage']['base']
        cpu_std = self.metric_config['cpu_usage']['std']
        cpu_noise = np.random.normal(0, cpu_std, n_points)
        cpu_trend = daily_pattern * 20
        data['cpu_usage'] = np.clip(cpu_base + cpu_trend + cpu_noise,
                                     self.metric_config['cpu_usage']['min'],
                                     self.metric_config['cpu_usage']['max'])
        
        # Memory Usage - slowly varying with daily pattern
        mem_base = self.metric_config['memory_usage']['base']
        mem_std = self.metric_config['memory_usage']['std']
        mem_noise = np.random.normal(0, mem_std, n_points)
        mem_trend = daily_pattern * 15
        data['memory_usage'] = np.clip(mem_base + mem_trend + mem_noise,
                                        self.metric_config['memory_usage']['min'],
                                        self.metric_config['memory_usage']['max'])
        
        # Disk I/O - varies with query load
        disk_base = self.metric_config['disk_io']['base']
        disk_std = self.metric_config['disk_io']['std']
        disk_noise = np.random.normal(0, disk_std, n_points)
        disk_trend = daily_pattern * 100
        data['disk_io'] = np.clip(disk_base + disk_trend + disk_noise,
                                   self.metric_config['disk_io']['min'],
                                   self.metric_config['disk_io']['max'])
        
        # Query Latency - spikes with high load
        latency_base = self.metric_config['query_latency']['base']
        latency_std = self.metric_config['query_latency']['std']
        latency_noise = np.random.normal(0, latency_std, n_points)
        latency_trend = daily_pattern * 15
        data['query_latency'] = np.clip(latency_base + latency_trend + latency_noise,
                                         self.metric_config['query_latency']['min'],
                                         self.metric_config['query_latency']['max'])
        
        # Active Connections - follows daily pattern
        conn_base = self.metric_config['active_connections']['base']
        conn_std = self.metric_config['active_connections']['std']
        conn_noise = np.random.normal(0, conn_std, n_points)
        conn_trend = daily_pattern * 40
        data['active_connections'] = np.clip(conn_base + conn_trend + conn_noise,
                                             self.metric_config['active_connections']['min'],
                                             self.metric_config['active_connections']['max'])
        
        # Transaction Rate - high during business hours
        tx_base = self.metric_config['transaction_rate']['base']
        tx_std = self.metric_config['transaction_rate']['std']
        tx_noise = np.random.normal(0, tx_std, n_points)
        tx_trend = daily_pattern * 200
        data['transaction_rate'] = np.clip(tx_base + tx_trend + tx_noise,
                                            self.metric_config['transaction_rate']['min'],
                                            self.metric_config['transaction_rate']['max'])
        
        # Deadlocks - rare in normal operation
        deadlock_base = self.metric_config['deadlocks']['base']
        deadlock_std = self.metric_config['deadlocks']['std']
        data['deadlocks'] = np.abs(np.random.normal(deadlock_base, deadlock_std, n_points))
        
        # Add small correlations between metrics
        data['cpu_usage'] += data['query_latency'] * 0.1
        data['memory_usage'] += data['active_connections'] * 0.05
        
        return pd.DataFrame(data, index=timestamps)
    
    def _generate_high_load_event(self, start_idx: int, duration: int = 30) -> Dict[str, np.ndarray]:
        """
        Generate high-load spike event metrics.
        
        Args:
            start_idx: Starting index for the event
            duration: Duration of the high-load event
            
        Returns:
            Dictionary of metric arrays for the event
        """
        data = {}
        
        # Gradual increase then decrease
        t = np.linspace(0, np.pi, duration)
        intensity = np.sin(t)
        
        # CPU spikes significantly
        cpu_spike = self.metric_config['cpu_usage']['base'] + 50 * intensity
        cpu_spike += np.random.normal(0, 5, duration)
        data['cpu_usage'] = np.clip(cpu_spike, 0, 100)
        
        # Memory usage increases
        mem_spike = self.metric_config['memory_usage']['base'] + 30 * intensity
        mem_spike += np.random.normal(0, 5, duration)
        data['memory_usage'] = np.clip(mem_spike, 0, 100)
        
        # Disk I/O spikes
        disk_spike = self.metric_config['disk_io']['base'] + 400 * intensity
        disk_spike += np.random.normal(0, 50, duration)
        data['disk_io'] = np.clip(disk_spike, 0, 2000)
        
        # Query latency increases dramatically
        latency_spike = self.metric_config['query_latency']['base'] + 200 * intensity
        latency_spike += np.random.normal(0, 20, duration)
        data['query_latency'] = np.clip(latency_spike, 0, 1000)
        
        # More connections
        conn_spike = self.metric_config['active_connections']['base'] + 200 * intensity
        conn_spike += np.random.normal(0, 20, duration)
        data['active_connections'] = np.clip(conn_spike, 0, 1000)
        
        # Transaction rate changes
        tx_spike = self.metric_config['transaction_rate']['base'] + 500 * intensity
        tx_spike += np.random.normal(0, 50, duration)
        data['transaction_rate'] = np.clip(tx_spike, 0, 3000)
        
        # Deadlocks increase
        deadlock_spike = self.metric_config['deadlocks']['base'] + 10 * intensity
        deadlock_spike += np.random.normal(0, 2, duration)
        data['deadlocks'] = np.clip(deadlock_spike, 0, 100)
        
        return data
    
    def _generate_failure_event(self, start_idx: int, duration: int = 20) -> Dict[str, np.ndarray]:
        """
        Generate database failure/hang event metrics.
        These represent critical anomalies that lead to database shutdown.
        
        Args:
            start_idx: Starting index for the failure
            duration: Duration of the failure event
            
        Returns:
            Dictionary of metric arrays for the failure
        """
        data = {}
        
        # Rapid escalation pattern
        t = np.linspace(0, 1, duration)
        intensity = t ** 2  # Exponential growth
        
        # CPU maxes out (resource exhaustion)
        cpu_failure = self.metric_config['cpu_usage']['base'] + 55 * intensity
        cpu_failure += np.random.normal(0, 3, duration)
        data['cpu_usage'] = np.clip(cpu_failure, 0, 100)
        
        # Memory exhaustion
        mem_failure = self.metric_config['memory_usage']['base'] + 45 * intensity
        mem_failure += np.random.normal(0, 3, duration)
        data['memory_usage'] = np.clip(mem_failure, 0, 100)
        
        # Disk I/O saturation
        disk_failure = self.metric_config['disk_io']['base'] + 800 * intensity
        disk_failure += np.random.normal(0, 30, duration)
        data['disk_io'] = np.clip(disk_failure, 0, 2000)
        
        # Query latency becomes extreme (database hanging)
        latency_failure = self.metric_config['query_latency']['base'] + 450 * intensity
        latency_failure += np.random.normal(0, 30, duration)
        data['query_latency'] = np.clip(latency_failure, 0, 1000)
        
        # Connection saturation
        conn_failure = self.metric_config['active_connections']['base'] + 380 * intensity
        conn_failure += np.random.normal(0, 15, duration)
        data['active_connections'] = np.clip(conn_failure, 0, 1000)
        
        # Transaction rate drops (database becoming unresponsive)
        tx_failure = self.metric_config['transaction_rate']['base'] - 400 * intensity
        tx_failure += np.random.normal(0, 30, duration)
        data['transaction_rate'] = np.clip(tx_failure, 0, 3000)
        
        # Deadlocks spike dramatically
        deadlock_failure = self.metric_config['deadlocks']['base'] + 40 * intensity
        deadlock_failure += np.random.normal(0, 5, duration)
        data['deadlocks'] = np.clip(deadlock_failure, 0, 100)
        
        return data
    
    def generate_dataset(self) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Generate the complete dataset with normal and anomalous data.
        
        Returns:
            Tuple of (DataFrame with metrics, numpy array with labels)
            Labels: 0 = normal, 1 = anomaly (high-load or failure)
        """
        logger.info("Generating database metrics dataset...")
        
        n_normal = int(self.n_samples * (1 - self.anomaly_ratio))
        n_anomalies = self.n_samples - n_normal
        
        # Generate normal data first
        df_normal = self._generate_normal_behavior(n_normal)
        df_normal['label'] = 0
        
        logger.info(f"Generated {n_normal} normal samples")
        
        # Generate anomalous data (mix of high-load and failures)
        anomaly_data = []
        labels = []
        
        # High-load events
        n_high_load = int(n_anomalies * 0.6)
        for i in range(n_high_load):
            duration = np.random.randint(20, 50)
            start_idx = np.random.randint(0, duration)
            event_data = self._generate_high_load_event(start_idx, duration)
            anomaly_data.append(pd.DataFrame(event_data))
            labels.extend([1] * duration)
        
        # Failure events
        n_failures = n_anomalies - n_high_load
        for i in range(n_failures):
            duration = np.random.randint(15, 30)
            start_idx = np.random.randint(0, duration)
            event_data = self._generate_failure_event(start_idx, duration)
            anomaly_data.append(pd.DataFrame(event_data))
            labels.extend([1] * duration)
        
        # Combine anomalous data
        df_anomaly = pd.concat(anomaly_data, ignore_index=True)
        df_anomaly['label'] = 1
        
        # Trim to exact number of anomaly samples needed
        df_anomaly = df_anomaly.iloc[:n_anomalies]
        
        logger.info(f"Generated {n_anomalies} anomalous samples ({n_high_load} high-load, {n_failures} failures)")
        
        # Combine and shuffle
        df = pd.concat([df_normal, df_anomaly], ignore_index=True)
        df = df.sample(frac=1, random_state=self.random_state).reset_index(drop=True)
        
        labels = df['label'].values
        df = df.drop('label', axis=1)
        
        logger.info(f"Final dataset shape: {df.shape}")
        logger.info(f"Anomaly ratio: {labels.mean():.2%}")
        
        return df, labels
    
    def generate_streaming_batch(
        self,
        previous_data: pd.DataFrame,
        is_anomaly: bool = False,
        event_type: str = 'normal'
    ) -> pd.DataFrame:
        """
        Generate a new batch of data for streaming simulation.
        
        Args:
            previous_data: Previous data point(s) for context
            is_anomaly: Whether to generate anomaly data
            event_type: Type of event ('normal', 'high_load', 'failure')
            
        Returns:
            DataFrame with new batch of metrics
        """
        batch_size = 10
        
        if not is_anomaly or event_type == 'normal':
            return self._generate_normal_behavior(batch_size)
        elif event_type == 'high_load':
            event_data = self._generate_high_load_event(0, batch_size)
            return pd.DataFrame(event_data)
        else:  # failure
            event_data = self._generate_failure_event(0, batch_size)
            return pd.DataFrame(event_data)


def generate_train_test_split(
    df: pd.DataFrame,
    labels: np.ndarray,
    test_size: float = 0.2,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray]:
    """
    Split data into training (normal only) and testing sets.
    
    For training, we only use normal data to learn normal patterns.
    Testing set contains both normal and anomalous data.
    
    Args:
        df: Full dataset
        labels: Labels (0=normal, 1=anomaly)
        test_size: Proportion of data for testing
        random_state: Random seed
        
    Returns:
        Tuple of (X_train, X_test, y_train, y_test)
    """
    logger.info("Splitting data into training and testing sets...")
    
    # For training: only normal data
    normal_mask = labels == 0
    X_train = df[normal_mask].copy()
    y_train = labels[normal_mask].copy()
    
    # For testing: all data
    X_test = df.copy()
    y_test = labels.copy()
    
    logger.info(f"Training set: {len(X_train)} samples (normal only)")
    logger.info(f"Testing set: {len(X_test)} samples ({sum(y_test)} anomalies)")
    
    return X_train, X_test, y_train, y_test


if __name__ == "__main__":
    # Test the data generator
    logging.basicConfig(level=logging.INFO)
    
    generator = DatabaseMetricsGenerator(n_samples=1000, anomaly_ratio=0.2)
    df, labels = generator.generate_dataset()
    
    print("\nDataset Summary:")
    print(df.describe())
    print(f"\nLabel distribution: Normal={sum(labels==0)}, Anomaly={sum(labels==1)}")
