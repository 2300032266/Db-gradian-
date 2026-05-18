"""
Preprocessing Module for DB Guardian AI
========================================
Handles data preprocessing including:
- Missing value imputation
- MinMaxScaler normalization
- Sliding window sequence creation for LSTM
- Train/test splitting (training on normal data only)

Author: DB Guardian AI Team
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from typing import Tuple, Optional
import logging
import pickle

# Configure logging
logger = logging.getLogger(__name__)


class DataPreprocessor:
    """
    Preprocesses database metrics for LSTM Autoencoder anomaly detection.
    Handles missing values, normalization, and sequence creation.
    """
    
    def __init__(self, window_size: int = 10):
        """
        Initialize the preprocessor.
        
        Args:
            window_size: Number of timesteps in each sliding window
        """
        self.window_size = window_size
        self.scaler = MinMaxScaler()
        self.feature_names = None
        self.is_fitted = False
        
        logger.info(f"Initialized DataPreprocessor with window_size={window_size}")
    
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle missing values in the dataset using forward fill and interpolation.
        
        Args:
            df: Input DataFrame with potential missing values
            
        Returns:
            DataFrame with missing values imputed
        """
        logger.info(f"Handling missing values in dataset of shape {df.shape}")
        
        # Count missing values before
        missing_before = df.isnull().sum().sum()
        
        if missing_before > 0:
            logger.info(f"Found {missing_before} missing values")
        
        # Make a copy
        df_processed = df.copy()
        
        # Forward fill for time-series continuity
        df_processed = df_processed.ffill()
        
        # Backward fill for any remaining NaN at the start
        df_processed = df_processed.bfill()
        
        # Linear interpolation for any remaining gaps
        df_processed = df_processed.interpolate(method='linear', limit_direction='both')
        
        # If still any missing (e.g., all values in a column are NaN), fill with column mean
        df_processed = df_processed.fillna(df_processed.mean())
        
        # Final check - fill any remaining with 0
        df_processed = df_processed.fillna(0)
        
        missing_after = df_processed.isnull().sum().sum()
        logger.info(f"Missing values after processing: {missing_after}")
        
        return df_processed
    
    def fit_transform(self, df: pd.DataFrame) -> np.ndarray:
        """
        Fit the scaler on training data and transform it.
        Should only be called on normal data for training.
        
        Args:
            df: Input DataFrame (normal data only for fitting)
            
        Returns:
            Normalized numpy array
        """
        logger.info("Fitting scaler on training data...")
        
        # Store feature names
        self.feature_names = df.columns.tolist()
        
        # Handle missing values first
        df_clean = self.handle_missing_values(df)
        
        # Fit and transform
        data_normalized = self.scaler.fit_transform(df_clean)
        
        self.is_fitted = True
        logger.info(f"Scaler fitted. Feature range: [{self.scaler.data_min_}, {self.scaler.data_max_}]")
        
        return data_normalized
    
    def transform(self, df: pd.DataFrame) -> np.ndarray:
        """
        Transform data using the fitted scaler.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Normalized numpy array
        """
        if not self.is_fitted:
            raise ValueError("Scaler not fitted. Call fit_transform first.")
        
        # Handle missing values
        df_clean = self.handle_missing_values(df)
        
        # Transform using fitted scaler
        data_normalized = self.scaler.transform(df_clean)
        
        return data_normalized
    
    def fit_transform_with_windows(
        self,
        df: pd.DataFrame,
        labels: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Fit scaler and create sliding window sequences in one step.
        
        Args:
            df: Input DataFrame
            labels: Optional labels array
            
        Returns:
            Tuple of (windowed data, windowed labels)
        """
        logger.info(f"Creating sliding windows with window_size={self.window_size}")
        
        # Normalize data
        data_normalized = self.fit_transform(df)
        
        # Create sliding windows
        X_windows = self.create_sliding_windows(data_normalized)
        
        # Create windowed labels if provided
        y_windows = None
        if labels is not None:
            # For each window, label is the label of the last timestep
            y_windows = labels[self.window_size - 1:]
            # But we need to account for window creation
            # Actually, let's assign label based on whether any anomaly in window
            y_windows = self._create_window_labels(labels)
        
        logger.info(f"Created {len(X_windows)} windows")
        
        return X_windows, y_windows
    
    def transform_with_windows(
        self,
        df: pd.DataFrame,
        labels: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Transform data and create sliding window sequences.
        
        Args:
            df: Input DataFrame
            labels: Optional labels array
            
        Returns:
            Tuple of (windowed data, windowed labels)
        """
        # Normalize data
        data_normalized = self.transform(df)
        
        # Create sliding windows
        X_windows = self.create_sliding_windows(data_normalized)
        
        # Create windowed labels if provided
        y_windows = None
        if labels is not None:
            y_windows = self._create_window_labels(labels)
        
        return X_windows, y_windows
    
    def create_sliding_windows(self, data: np.ndarray) -> np.ndarray:
        """
        Create sliding window sequences for LSTM input.
        
        Args:
            data: Normalized data array of shape (n_samples, n_features)
            
        Returns:
            Array of shape (n_windows, window_size, n_features)
        """
        n_samples, n_features = data.shape
        n_windows = n_samples - self.window_size + 1
        
        if n_windows <= 0:
            logger.warning(f"Not enough samples ({n_samples}) for window size ({self.window_size})")
            # Pad the data if needed
            padding_needed = self.window_size - n_samples
            data = np.vstack([np.zeros((padding_needed, n_features)), data])
            n_samples = data.shape[0]
            n_windows = n_samples - self.window_size + 1
        
        windows = np.zeros((n_windows, self.window_size, n_features))
        
        for i in range(n_windows):
            windows[i] = data[i:i + self.window_size]
        
        logger.info(f"Created {n_windows} windows of shape {windows.shape}")
        
        return windows
    
    def _create_window_labels(self, labels: np.ndarray) -> np.ndarray:
        """
        Create labels for each window. A window is labeled as anomaly
        if any timestep in the window is anomalous.
        
        Args:
            labels: Original labels of shape (n_samples,)
            
        Returns:
            Window labels of shape (n_windows,)
        """
        n_labels = len(labels)
        n_windows = n_labels - self.window_size + 1
        
        if n_windows <= 0:
            # Pad labels if needed
            padding_needed = self.window_size - n_labels
            labels = np.concatenate([np.zeros(padding_needed, dtype=int), labels])
            n_labels = len(labels)
            n_windows = n_labels - self.window_size + 1
        
        window_labels = np.zeros(n_windows, dtype=int)
        
        for i in range(n_windows):
            window_labels[i] = int(labels[i:i + self.window_size].max())
        
        return window_labels
    
    def inverse_transform(self, data: np.ndarray) -> np.ndarray:
        """
        Inverse transform normalized data back to original scale.
        
        Args:
            data: Normalized data array
            
        Returns:
            Data in original scale
        """
        if not self.is_fitted:
            raise ValueError("Scaler not fitted. Call fit_transform first.")
        
        return self.scaler.inverse_transform(data)
    
    def save_scaler(self, filepath: str) -> None:
        """
        Save the fitted scaler to a file.
        
        Args:
            filepath: Path to save the scaler
        """
        with open(filepath, 'wb') as f:
            pickle.dump({
                'scaler': self.scaler,
                'feature_names': self.feature_names,
                'window_size': self.window_size,
                'is_fitted': self.is_fitted
            }, f)
        logger.info(f"Scaler saved to {filepath}")
    
    def load_scaler(self, filepath: str) -> None:
        """
        Load a fitted scaler from a file.
        
        Args:
            filepath: Path to the saved scaler
        """
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
            self.scaler = data['scaler']
            self.feature_names = data['feature_names']
            self.window_size = data['window_size']
            self.is_fitted = data['is_fitted']
        logger.info(f"Scaler loaded from {filepath}")


def prepare_training_data(
    df_train: pd.DataFrame,
    df_test: pd.DataFrame,
    labels_test: np.ndarray,
    window_size: int = 10
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, DataPreprocessor]:
    """
    Prepare training and testing data for LSTM Autoencoder.
    
    Training data: Normal only - used to fit the scaler and train the model
    Testing data: Both normal and anomaly - used for evaluation
    
    Args:
        df_train: Training DataFrame (normal data)
        df_test: Testing DataFrame (all data)
        labels_test: Labels for test data
        window_size: Sliding window size
        
    Returns:
        Tuple of (X_train, X_test, y_test, preprocessor)
    """
    logger.info("Preparing training and testing data...")
    
    # Initialize preprocessor
    preprocessor = DataPreprocessor(window_size=window_size)
    
    # Fit on training data (normal only) and transform
    X_train, _ = preprocessor.fit_transform_with_windows(df_train)
    
    # Transform test data using the fitted scaler
    X_test, y_test = preprocessor.transform_with_windows(df_test, labels_test)
    
    logger.info(f"Training data shape: {X_train.shape}")
    logger.info(f"Testing data shape: {X_test.shape}")
    logger.info(f"Test labels shape: {y_test.shape}")
    logger.info(f"Test anomaly ratio: {y_test.mean():.2%}")
    
    return X_train, X_test, y_test, preprocessor


if __name__ == "__main__":
    # Test the preprocessor
    logging.basicConfig(level=logging.INFO)
    
    # Create sample data
    df = pd.DataFrame({
        'cpu': np.random.randn(100) * 10 + 50,
        'memory': np.random.randn(100) * 15 + 60,
        'disk_io': np.random.randn(100) * 50 + 150
    })
    
    # Introduce some missing values
    df.iloc[10, 0] = np.nan
    df.iloc[20, 1] = np.nan
    
    preprocessor = DataPreprocessor(window_size=5)
    data_normalized = preprocessor.fit_transform(df)
    
    print(f"Original shape: {df.shape}")
    print(f"Normalized shape: {data_normalized.shape}")
    print(f"Normalized data range: [{data_normalized.min():.2f}, {data_normalized.max():.2f}]")
    
    # Test window creation
    windows = preprocessor.create_sliding_windows(data_normalized)
    print(f"Windows shape: {windows.shape}")
