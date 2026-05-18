"""
Main Module for DB Guardian AI
==============================
Orchestrates the complete anomaly detection pipeline:
- Data generation
- Preprocessing
- Model training
- Evaluation
- Real-time streaming simulation

Author: DB Guardian AI Team
"""

import numpy as np
import pandas as pd
import logging
import os
import sys
import time
from datetime import datetime
from typing import Tuple, Optional
import warnings

# Suppress TensorFlow warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'
warnings.filterwarnings('ignore')

# Import project modules
from data_generator import DatabaseMetricsGenerator, generate_train_test_split
from preprocessing import DataPreprocessor, prepare_training_data
from model import LSTMAutoencoder
from evaluation import ModelEvaluator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('db_guardian.log')
    ]
)
logger = logging.getLogger(__name__)


class DBGuardianAI:
    """
    Main orchestrator for DB Guardian AI anomaly detection system.
    Handles the complete pipeline from data generation to real-time monitoring.
    """
    
    def __init__(
        self,
        n_samples: int = 10000,
        window_size: int = 10,
        anomaly_ratio: float = 0.15,
        random_state: int = 42
    ):
        """
        Initialize DB Guardian AI.
        
        Args:
            n_samples: Number of samples to generate
            window_size: Sliding window size for LSTM
            anomaly_ratio: Ratio of anomalous samples
            random_state: Random seed
        """
        self.n_samples = n_samples
        self.window_size = window_size
        self.anomaly_ratio = anomaly_ratio
        self.random_state = random_state
        
        # Components
        self.data_generator = None
        self.preprocessor = None
        self.model = None
        self.evaluator = None
        
        # Data
        self.df_full = None
        self.labels_full = None
        self.X_train = None
        self.X_test = None
        self.y_test = None
        
        # Configuration
        self.model_config = {
            'encoding_dim': 64,
            'lstm_units': 128,
            'dropout_rate': 0.2,
            'learning_rate': 0.001,
            'epochs': 50,
            'batch_size': 32
        }
        
        logger.info("=" * 60)
        logger.info("DB GUARDIAN AI - Anomaly Detection System")
        logger.info("=" * 60)
    
    def generate_data(self) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Generate synthetic database metrics data.
        
        Returns:
            Tuple of (DataFrame, labels)
        """
        logger.info("Step 1: Generating database metrics data...")
        
        self.data_generator = DatabaseMetricsGenerator(
            n_samples=self.n_samples,
            n_timesteps=self.window_size,
            anomaly_ratio=self.anomaly_ratio,
            random_state=self.random_state
        )
        
        self.df_full, self.labels_full = self.data_generator.generate_dataset()
        
        logger.info(f"Generated {len(self.df_full)} samples with {sum(self.labels_full)} anomalies")
        
        return self.df_full, self.labels_full
    
    def prepare_data(self) -> None:
        """
        Preprocess data: handle missing values, normalize, create windows.
        """
        logger.info("Step 2: Preprocessing data...")
        
        # Split into train (normal only) and test (all data)
        df_train, df_test, labels_train, self.labels_full = generate_train_test_split(
            self.df_full,
            self.labels_full,
            test_size=0.2,
            random_state=self.random_state
        )
        
        # Prepare training and testing data
        self.X_train, self.X_test, self.y_test, self.preprocessor = prepare_training_data(
            df_train,
            df_test,
            self.labels_full,
            window_size=self.window_size
        )
        
        logger.info(f"Training data shape: {self.X_train.shape}")
        logger.info(f"Testing data shape: {self.X_test.shape}")
    
    def train_model(self, epochs: Optional[int] = None) -> None:
        """
        Train the LSTM Autoencoder on normal data.
        
        Args:
            epochs: Number of training epochs (uses config default if None)
        """
        logger.info("Step 3: Training LSTM Autoencoder...")
        
        if epochs is None:
            epochs = self.model_config['epochs']
        
        # Create and build model
        self.model = LSTMAutoencoder(
            input_shape=(self.window_size, self.X_train.shape[2]),
            encoding_dim=self.model_config['encoding_dim'],
            lstm_units=self.model_config['lstm_units'],
            dropout_rate=self.model_config['dropout_rate'],
            learning_rate=self.model_config['learning_rate']
        )
        
        self.model.build()
        
        # Train on normal data only
        self.model.train(
            self.X_train,
            epochs=epochs,
            batch_size=self.model_config['batch_size'],
            verbose=1
        )
        
        # Fit the threshold using validation data
        # Use only normal data from test set for threshold fitting
        normal_mask = self.y_test == 0
        if sum(normal_mask) > 0:
            X_normal = self.X_test[normal_mask]
            self.model.fit_threshold(X_normal, percentile=95.0)
        
        logger.info("Model training completed!")
    
    def evaluate_model(self) -> dict:
        """
        Evaluate the model and generate visualizations.
        
        Returns:
            Dictionary of evaluation metrics
        """
        logger.info("Step 4: Evaluating model...")
        
        # Create evaluator
        self.evaluator = ModelEvaluator(
            self.model,
            self.preprocessor,
            threshold_percentile=95.0
        )
        
        # Find optimal threshold
        self.evaluator.find_optimal_threshold(self.X_test, self.y_test)
        
        # Evaluate
        metrics = self.evaluator.evaluate(self.X_test, self.y_test)
        
        # Print classification report
        self.evaluator.print_classification_report(self.X_test, self.y_test)
        
        # Generate plots
        try:
            self.evaluator.generate_all_plots(self.X_test, self.y_test, output_dir='plots')
        except Exception as e:
            logger.warning(f"Could not generate plots: {e}")
        
        return metrics
    
    def save_model_and_preprocessor(self, model_path: str = 'models/db_autoencoder.h5') -> None:
        """
        Save the trained model and preprocessor.
        
        Args:
            model_path: Path to save the model
        """
        logger.info(f"Saving model to {model_path}...")
        
        # Create models directory if it doesn't exist
        os.makedirs('models', exist_ok=True)
        
        # Save model
        self.model.save_model(model_path)
        
        # Save preprocessor
        preprocessor_path = 'models/preprocessor.pkl'
        self.preprocessor.save_scaler(preprocessor_path)
        
        logger.info("Model and preprocessor saved successfully!")
    
    def load_model_and_preprocessor(self, model_path: str = 'models/db_autoencoder.h5') -> None:
        """
        Load a pre-trained model and preprocessor.
        
        Args:
            model_path: Path to the saved model
        """
        logger.info(f"Loading model from {model_path}...")
        
        # Load preprocessor first
        preprocessor_path = 'models/preprocessor.pkl'
        self.preprocessor = DataPreprocessor(window_size=self.window_size)
        self.preprocessor.load_scaler(preprocessor_path)
        
        # Load model
        self.model = LSTMAutoencoder(
            input_shape=(self.window_size, 7),  # 7 features
            encoding_dim=self.model_config['encoding_dim'],
            lstm_units=self.model_config['lstm_units']
        )
        self.model.load_model(model_path)
        
        logger.info("Model and preprocessor loaded successfully!")
    
    def run_full_pipeline(self, epochs: Optional[int] = None) -> dict:
        """
        Run the complete anomaly detection pipeline.
        
        Args:
            epochs: Number of training epochs
            
        Returns:
            Dictionary of evaluation metrics
        """
        # Generate data
        self.generate_data()
        
        # Prepare data
        self.prepare_data()
        
        # Train model
        self.train_model(epochs=epochs)
        
        # Evaluate model
        metrics = self.evaluate_model()
        
        # Save model
        self.save_model_and_preprocessor()
        
        return metrics


class RealTimeSimulation:
    """
    Real-time streaming simulation for database anomaly detection.
    Simulates continuous monitoring of database metrics.
    """
    
    def __init__(
        self,
        model: LSTMAutoencoder,
        preprocessor: DataPreprocessor,
        threshold: float,
        data_generator: DatabaseMetricsGenerator
    ):
        """
        Initialize real-time simulation.
        
        Args:
            model: Trained LSTM Autoencoder
            preprocessor: Fitted data preprocessor
            threshold: Anomaly detection threshold
            data_generator: Data generator for simulation
        """
        self.model = model
        self.preprocessor = preprocessor
        self.threshold = threshold
        self.data_generator = data_generator
        
        self.buffer = []
        self.buffer_size = preprocessor.window_size
        
        logger.info("Real-time simulation initialized")
    
    def process_batch(self, batch: pd.DataFrame) -> Tuple[np.ndarray, float, int]:
        """
        Process a new batch of data.
        
        Args:
            batch: New batch of metrics
            
        Returns:
            Tuple of (reconstruction_error, risk_score, prediction)
        """
        # Add to buffer
        self.buffer.append(batch)
        
        # Keep buffer at correct size
        if len(self.buffer) > self.buffer_size:
            self.buffer.pop(0)
        
        # Need enough data
        if len(self.buffer) < self.buffer_size:
            return 0.0, 0.0, 0
        
        # Create window
        window_data = pd.concat(self.buffer[-self.buffer_size:])
        
        # Preprocess
        normalized = self.preprocessor.transform(window_data)
        
        # Reshape for LSTM
        X = normalized.reshape(1, self.buffer_size, -1)
        
        # Predict
        error = self.model.calculate_reconstruction_error(X, reduce_fn='mean')[0]
        
        # Calculate risk score (0-1)
        risk_score = min(1.0, error / (self.threshold * 2))
        
        # Predict anomaly
        prediction = 1 if error > self.threshold else 0
        
        return error, risk_score, prediction
    
    def run_simulation(
        self,
        n_batches: int = 50,
        anomaly_probability: float = 0.2,
        verbose: bool = True
    ) -> None:
        """
        Run the streaming simulation loop.
        
        Args:
            n_batches: Number of batches to process
            anomaly_probability: Probability of generating anomaly
            verbose: Whether to print detailed output
        """
        logger.info("=" * 60)
        logger.info("STARTING REAL-TIME SIMULATION")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("REAL-TIME DATABASE MONITORING SIMULATION")
        print("=" * 60)
        print(f"Threshold: {self.threshold:.6f}")
        print(f"Buffer Size: {self.buffer_size}")
        print("=" * 60 + "\n")
        
        for i in range(n_batches):
            # Decide if this batch should be anomaly
            is_anomaly = np.random.random() < anomaly_probability
            
            if is_anomaly:
                event_type = np.random.choice(['high_load', 'failure'])
                batch = self.data_generator.generate_streaming_batch(
                    pd.DataFrame(),
                    is_anomaly=True,
                    event_type=event_type
                )
            else:
                batch = self.data_generator.generate_streaming_batch(
                    pd.DataFrame(),
                    is_anomaly=False
                )
            
            # Process batch
            error, risk_score, prediction = self.process_batch(batch)
            
            # Print output
            timestamp = datetime.now().strftime("%H:%M:%S")
            
            if prediction == 1:
                print(f"[{timestamp}] ⚠️  HIGH RISK: Possible Database Hang!")
                print(f"    Reconstruction Error: {error:.6f}")
                print(f"    Risk Score: {risk_score:.2%}")
                print(f"    Threshold: {self.threshold:.6f}")
                print("-" * 40)
                
                # Log alert
                logger.warning(
                    f"ALERT: Anomaly detected! "
                    f"Error={error:.6f}, Risk={risk_score:.2%}"
                )
            else:
                if verbose and i % 5 == 0:
                    print(f"[{timestamp}] ✓ Normal - Risk Score: {risk_score:.2%}")
            
            # Small delay for simulation
            time.sleep(0.1)
        
        print("\n" + "=" * 60)
        print("SIMULATION COMPLETE")
        print("=" * 60)


def main():
    """
    Main entry point for DB Guardian AI.
    """
    logger.info("Starting DB Guardian AI System...")
    
    # Configuration
    config = {
        'n_samples': 10000,
        'window_size': 10,
        'anomaly_ratio': 0.15,
        'random_state': 42,
        'epochs': 50
    }
    
    print("\n" + "=" * 60)
    print("DB GUARDIAN AI - PRODUCTION ANOMALY DETECTION")
    print("=" * 60)
    print(f"Configuration:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    print("=" * 60 + "\n")
    
    try:
        # Initialize and run pipeline
        db_guardian = DBGuardianAI(**config)
        
        # Run full pipeline
        metrics = db_guardian.run_full_pipeline(epochs=config['epochs'])
        
        # Print final results
        print("\n" + "=" * 60)
        print("FINAL EVALUATION RESULTS")
        print("=" * 60)
        for metric, value in metrics.items():
            print(f"  {metric}: {value:.4f}")
        print("=" * 60 + "\n")
        
        # Run real-time simulation
        simulation = RealTimeSimulation(
            model=db_guardian.model,
            preprocessor=db_guardian.preprocessor,
            threshold=metrics['threshold'],
            data_generator=db_guardian.data_generator
        )
        
        simulation.run_simulation(n_batches=30, anomaly_probability=0.3)
        
        logger.info("DB Guardian AI completed successfully!")
        
    except Exception as e:
        logger.error(f"Error running DB Guardian AI: {e}")
        raise


if __name__ == "__main__":
    main()
