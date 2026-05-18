"""
Model Module for DB Guardian AI
================================
Implements LSTM Autoencoder for anomaly detection in database metrics.
The model learns normal behavior patterns and detects anomalies based
on reconstruction error.

Author: DB Guardian AI Team
"""

import numpy as np
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, Model
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
from typing import Tuple, Optional, Dict
import logging

# Configure logging
logger = logging.getLogger(__name__)


class LSTMAutoencoder:
    """
    LSTM-based Autoencoder for time-series anomaly detection.
    
    The model learns to reconstruct normal data patterns.
    High reconstruction error indicates anomalous behavior.
    """
    
    def __init__(
        self,
        input_shape: Tuple[int, int],
        encoding_dim: int = 64,
        lstm_units: int = 128,
        dropout_rate: float = 0.2,
        learning_rate: float = 0.001
    ):
        """
        Initialize the LSTM Autoencoder.
        
        Args:
            input_shape: Shape of input data (timesteps, features)
            encoding_dim: Dimension of the encoded representation
            lstm_units: Number of LSTM units in each layer
            dropout_rate: Dropout rate for regularization
            learning_rate: Learning rate for optimizer
        """
        self.input_shape = input_shape
        self.encoding_dim = encoding_dim
        self.lstm_units = lstm_units
        self.dropout_rate = dropout_rate
        self.learning_rate = learning_rate
        
        self.model = None
        self.history = None
        self.threshold = None
        
        logger.info(f"Initialized LSTM Autoencoder with input_shape={input_shape}")
    
    def _build_encoder(self, inputs: layers.Input) -> layers.Layer:
        """
        Build the encoder part of the autoencoder.
        
        Args:
            inputs: Input layer
            
        Returns:
            Encoded representation
        """
        # First LSTM layer with return sequences
        x = layers.LSTM(
            self.lstm_units,
            return_sequences=True,
            activation='tanh'
        )(inputs)
        x = layers.Dropout(self.dropout_rate)(x)
        
        # Second LSTM layer with return sequences
        x = layers.LSTM(
            self.lstm_units // 2,
            return_sequences=True,
            activation='tanh'
        )(x)
        x = layers.Dropout(self.dropout_rate)(x)
        
        # Third LSTM layer - returns the final encoding
        x = layers.LSTM(
            self.encoding_dim,
            return_sequences=False,
            activation='tanh'
        )(x)
        
        return x
    
    def _build_decoder(self, encoded: layers.Layer) -> layers.Layer:
        """
        Build the decoder part of the autoencoder.
        
        Args:
            encoded: Encoded representation
            
        Returns:
            Reconstructed output
        """
        # Repeat the encoding for each timestep
        x = layers.RepeatVector(self.input_shape[0])(encoded)
        
        # LSTM layers to decode
        x = layers.LSTM(
            self.encoding_dim,
            return_sequences=True,
            activation='tanh'
        )(x)
        x = layers.Dropout(self.dropout_rate)(x)
        
        x = layers.LSTM(
            self.lstm_units // 2,
            return_sequences=True,
            activation='tanh'
        )(x)
        x = layers.Dropout(self.dropout_rate)(x)
        
        # Output layer
        outputs = layers.LSTM(
            self.input_shape[1],
            return_sequences=True,
            activation='linear'
        )(x)
        
        return outputs
    
    def build(self) -> Model:
        """
        Build and compile the LSTM Autoencoder model.
        
        Returns:
            Compiled Keras model
        """
        logger.info("Building LSTM Autoencoder model...")
        
        # Input layer
        inputs = layers.Input(shape=self.input_shape)
        
        # Encoder
        encoded = self._build_encoder(inputs)
        
        # Decoder
        decoded = self._build_decoder(encoded)
        
        # Create autoencoder model
        self.model = Model(inputs, decoded)
        
        # Compile with Adam optimizer and MSE loss
        optimizer = keras.optimizers.Adam(learning_rate=self.learning_rate)
        self.model.compile(
            optimizer=optimizer,
            loss='mse',
            metrics=['mae']
        )
        
        logger.info(f"Model built with {self.model.count_params():,} parameters")
        self.model.summary(print_fn=logger.info)
        
        return self.model
    
    def train(
        self,
        X_train: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        epochs: int = 100,
        batch_size: int = 32,
        verbose: int = 1
    ) -> keras.callbacks.History:
        """
        Train the autoencoder on normal data only.
        
        Args:
            X_train: Training data
            X_val: Validation data (optional)
            epochs: Number of training epochs
            batch_size: Batch size
            verbose: Verbosity level
            
        Returns:
            Training history
        """
        if self.model is None:
            self.build()
        
        # Callbacks
        callbacks = [
            EarlyStopping(
                monitor='val_loss' if X_val is not None else 'loss',
                patience=15,
                restore_best_weights=True,
                verbose=1
            ),
            ReduceLROnPlateau(
                monitor='val_loss' if X_val is not None else 'loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6,
                verbose=1
            )
        ]
        
        # Prepare validation data
        validation_data = None
        if X_val is not None:
            validation_data = (X_val, X_val)
        
        logger.info(f"Training autoencoder on {len(X_train)} samples...")
        logger.info(f"Epochs: {epochs}, Batch size: {batch_size}")
        
        # Train the model
        self.history = self.model.fit(
            X_train,
            X_train,  # Autoencoder trains to reconstruct input
            epochs=epochs,
            batch_size=batch_size,
            validation_data=validation_data,
            callbacks=callbacks,
            verbose=verbose
        )
        
        logger.info("Training completed!")
        
        return self.history
    
    def predict(self, X: np.ndarray) -> np.ndarray:
        """
        Predict reconstructions for input data.
        
        Args:
            X: Input data
            
        Returns:
            Reconstructed data
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        return self.model.predict(X, verbose=0)
    
    def calculate_reconstruction_error(
        self,
        X: np.ndarray,
        reduce_fn: str = 'mean'
    ) -> np.ndarray:
        """
        Calculate reconstruction error for each sample.
        
        Args:
            X: Input data
            reduce_fn: Reduction function ('mean', 'sum', 'last_timestep')
            
        Returns:
            Array of reconstruction errors
        """
        # Get reconstructions
        X_pred = self.predict(X)
        
        # Calculate MSE for each sample
        if reduce_fn == 'mean':
            # Mean across all timesteps and features
            errors = np.mean(np.square(X - X_pred), axis=(1, 2))
        elif reduce_fn == 'sum':
            # Sum across all timesteps and features
            errors = np.sum(np.square(X - X_pred), axis=(1, 2))
        elif reduce_fn == 'last_timestep':
            # Only use the last timestep (most recent state)
            errors = np.mean(np.square(X[:, -1, :] - X_pred[:, -1, :]), axis=1)
        else:
            raise ValueError(f"Unknown reduce_fn: {reduce_fn}")
        
        return errors
    
    def fit_threshold(
        self,
        X_normal: np.ndarray,
        percentile: float = 95.0,
        reduce_fn: str = 'mean'
    ) -> float:
        """
        Fit the anomaly threshold based on normal data reconstruction errors.
        
        Args:
            X_normal: Normal data for threshold fitting
            percentile: Percentile to use for threshold
            reduce_fn: Reduction function for error calculation
            
        Returns:
            Fitted threshold value
        """
        logger.info(f"Fitting anomaly threshold using {percentile}th percentile...")
        
        # Calculate reconstruction errors on normal data
        errors = self.calculate_reconstruction_error(X_normal, reduce_fn=reduce_fn)
        
        # Set threshold at the specified percentile
        self.threshold = np.percentile(errors, percentile)
        
        logger.info(f"Threshold fitted: {self.threshold:.6f}")
        logger.info(f"Normal data error stats: mean={errors.mean():.6f}, std={errors.std():.6f}")
        
        return self.threshold
    
    def predict_anomalies(
        self,
        X: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean'
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict anomalies based on reconstruction error threshold.
        
        Args:
            X: Input data
            threshold: Custom threshold (uses model threshold if None)
            reduce_fn: Reduction function for error calculation
            
        Returns:
            Tuple of (predictions, reconstruction_errors)
        """
        if threshold is None:
            if self.threshold is None:
                raise ValueError("Threshold not set. Call fit_threshold first.")
            threshold = self.threshold
        
        # Calculate reconstruction errors
        errors = self.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        
        # Predict anomalies (1 = anomaly, 0 = normal)
        predictions = (errors > threshold).astype(int)
        
        return predictions, errors
    
    def save_model(self, filepath: str) -> None:
        """
        Save the trained model to a file.
        
        Args:
            filepath: Path to save the model (.h5 format)
        """
        if self.model is None:
            raise ValueError("Model not trained. Call train() first.")
        
        self.model.save(filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str) -> None:
        """
        Load a trained model from a file.
        
        Args:
            filepath: Path to the saved model
        """
        self.model = keras.models.load_model(filepath)
        logger.info(f"Model loaded from {filepath}")
    
    def get_model_summary(self) -> str:
        """
        Get the model architecture summary.
        
        Returns:
            Model summary as string
        """
        if self.model is None:
            return "Model not built yet."
        
        # Capture model summary
        string_list = []
        self.model.summary(print_fn=lambda x: string_list.append(x))
        return '\n'.join(string_list)


def create_model(
    input_shape: Tuple[int, int],
    encoding_dim: int = 64,
    lstm_units: int = 128,
    dropout_rate: float = 0.2,
    learning_rate: float = 0.001
) -> LSTMAutoencoder:
    """
    Factory function to create and build an LSTM Autoencoder.
    
    Args:
        input_shape: Shape of input data (timesteps, features)
        encoding_dim: Dimension of the encoded representation
        lstm_units: Number of LSTM units in each layer
        dropout_rate: Dropout rate for regularization
        learning_rate: Learning rate for optimizer
        
    Returns:
        Built LSTM Autoencoder model
    """
    autoencoder = LSTMAutoencoder(
        input_shape=input_shape,
        encoding_dim=encoding_dim,
        lstm_units=lstm_units,
        dropout_rate=dropout_rate,
        learning_rate=learning_rate
    )
    
    autoencoder.build()
    
    return autoencoder


if __name__ == "__main__":
    # Test the model
    logging.basicConfig(level=logging.INFO)
    
    # Create sample input
    n_samples = 100
    n_timesteps = 10
    n_features = 7
    
    X_train = np.random.randn(n_samples, n_timesteps, n_features)
    
    # Create and train model
    autoencoder = LSTMAutoencoder(
        input_shape=(n_timesteps, n_features),
        encoding_dim=32,
        lstm_units=64
    )
    
    autoencoder.build()
    
    # Quick training test
    history = autoencoder.train(X_train, epochs=5, batch_size=16, verbose=0)
    print(f"Training loss: {history.history['loss'][-1]:.4f}")
    
    # Test prediction
    predictions = autoencoder.predict(X_train[:5])
    print(f"Prediction shape: {predictions.shape}")
    
    # Test anomaly detection
    errors = autoencoder.calculate_reconstruction_error(X_train)
    print(f"Reconstruction error stats: mean={errors.mean():.4f}, std={errors.std():.4f}")
