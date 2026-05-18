"""
Evaluation Module for DB Guardian AI
=====================================
Handles model evaluation including:
- Classification metrics (Accuracy, Precision, Recall, F1-score, ROC-AUC)
- Dynamic threshold optimization
- Visualization (Loss curves, Reconstruction errors, Confusion matrix)

Author: DB Guardian AI Team
"""

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report,
    confusion_matrix,
    roc_curve,
    precision_recall_curve
)
from typing import Tuple, Dict, Optional
import logging

# Configure logging
logger = logging.getLogger(__name__)


class ModelEvaluator:
    """
    Evaluates LSTM Autoencoder anomaly detection model.
    Provides comprehensive metrics and visualizations.
    """
    
    def __init__(
        self,
        model,
        preprocessor,
        threshold_percentile: float = 95.0
    ):
        """
        Initialize the evaluator.
        
        Args:
            model: Trained LSTM Autoencoder
            preprocessor: Data preprocessor with fitted scaler
            threshold_percentile: Percentile for initial threshold
        """
        self.model = model
        self.preprocessor = preprocessor
        self.threshold_percentile = threshold_percentile
        self.threshold = None
        self.best_threshold = None
        self.best_f1 = 0
        
        logger.info(f"Initialized ModelEvaluator with threshold_percentile={threshold_percentile}")
    
    def find_optimal_threshold(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        reduce_fn: str = 'mean'
    ) -> float:
        """
        Find the optimal anomaly threshold by maximizing F1-score.
        
        Args:
            X: Input data
            y_true: True labels
            reduce_fn: Reduction function for error calculation
            
        Returns:
            Optimal threshold value
        """
        logger.info("Finding optimal threshold...")
        
        # Calculate reconstruction errors
        errors = self.model.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        
        # Try different threshold values
        thresholds = np.percentile(errors, np.linspace(50, 99, 100))
        
        best_f1 = 0
        best_threshold = thresholds[0]
        
        for thresh in thresholds:
            predictions = (errors > thresh).astype(int)
            f1 = f1_score(y_true, predictions, zero_division=0)
            
            if f1 > best_f1:
                best_f1 = f1
                best_threshold = thresh
        
        self.best_threshold = best_threshold
        self.best_f1 = best_f1
        self.threshold = best_threshold
        
        logger.info(f"Optimal threshold: {best_threshold:.6f}")
        logger.info(f"Best F1-score: {best_f1:.4f}")
        
        return best_threshold
    
    def evaluate(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean'
    ) -> Dict[str, float]:
        """
        Evaluate the model with comprehensive metrics.
        
        Args:
            X: Input data
            y_true: True labels
            threshold: Custom threshold (uses best if None)
            reduce_fn: Reduction function for error calculation
            
        Returns:
            Dictionary of evaluation metrics
        """
        if threshold is None:
            if self.threshold is None:
                raise ValueError("Threshold not set. Call find_optimal_threshold first.")
            threshold = self.threshold
        
        # Get predictions and errors
        predictions, errors = self.model.predict_anomalies(
            X,
            threshold=threshold,
            reduce_fn=reduce_fn
        )
        
        # Calculate metrics
        metrics = {
            'accuracy': accuracy_score(y_true, predictions),
            'precision': precision_score(y_true, predictions, zero_division=0),
            'recall': recall_score(y_true, predictions, zero_division=0),
            'f1_score': f1_score(y_true, predictions, zero_division=0),
            'roc_auc': roc_auc_score(y_true, errors),
            'threshold': threshold
        }
        
        logger.info("=" * 50)
        logger.info("MODEL EVALUATION RESULTS")
        logger.info("=" * 50)
        logger.info(f"Accuracy:  {metrics['accuracy']:.4f}")
        logger.info(f"Precision: {metrics['precision']:.4f}")
        logger.info(f"Recall:    {metrics['recall']:.4f}")
        logger.info(f"F1-Score:  {metrics['f1_score']:.4f}")
        logger.info(f"ROC-AUC:   {metrics['roc_auc']:.4f}")
        logger.info(f"Threshold: {metrics['threshold']:.6f}")
        logger.info("=" * 50)
        
        return metrics
    
    def print_classification_report(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean'
    ) -> None:
        """
        Print detailed classification report.
        
        Args:
            X: Input data
            y_true: True labels
            threshold: Custom threshold
            reduce_fn: Reduction function
        """
        if threshold is None:
            threshold = self.threshold
        
        predictions, _ = self.model.predict_anomalies(
            X,
            threshold=threshold,
            reduce_fn=reduce_fn
        )
        
        print("\n" + "=" * 60)
        print("CLASSIFICATION REPORT")
        print("=" * 60)
        print(classification_report(y_true, predictions, target_names=['Normal', 'Anomaly']))
        print("=" * 60)
    
    def plot_training_history(self, save_path: Optional[str] = None) -> None:
        """
        Plot training vs validation loss.
        
        Args:
            save_path: Path to save the plot
        """
        if self.model.history is None:
            logger.warning("No training history available")
            return
        
        history = self.model.history.history
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # Loss plot
        axes[0].plot(history['loss'], label='Training Loss', linewidth=2)
        if 'val_loss' in history:
            axes[0].plot(history['val_loss'], label='Validation Loss', linewidth=2)
        axes[0].set_xlabel('Epoch', fontsize=12)
        axes[0].set_ylabel('Loss (MSE)', fontsize=12)
        axes[0].set_title('Training vs Validation Loss', fontsize=14, fontweight='bold')
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)
        
        # MAE plot
        if 'mae' in history:
            axes[1].plot(history['mae'], label='Training MAE', linewidth=2)
        if 'val_mae' in history:
            axes[1].plot(history['val_mae'], label='Validation MAE', linewidth=2)
        axes[1].set_xlabel('Epoch', fontsize=12)
        axes[1].set_ylabel('Mean Absolute Error', fontsize=12)
        axes[1].set_title('Training vs Validation MAE', fontsize=14, fontweight='bold')
        axes[1].legend(fontsize=10)
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Training history plot saved to {save_path}")
        
        plt.show()
    
    def plot_reconstruction_error(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean',
        save_path: Optional[str] = None
    ) -> None:
        """
        Plot reconstruction error over time with anomaly highlighting.
        
        Args:
            X: Input data
            y_true: True labels
            threshold: Custom threshold
            reduce_fn: Reduction function
            save_path: Path to save the plot
        """
        if threshold is None:
            threshold = self.threshold
        
        errors = self.model.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        
        fig, axes = plt.subplots(2, 1, figsize=(14, 10))
        
        # Top plot: Error over time with anomaly highlighting
        sample_indices = np.arange(len(errors))
        
        # Color by actual label
        colors = ['green' if y == 0 else 'red' for y in y_true]
        
        axes[0].scatter(sample_indices, errors, c=colors, alpha=0.5, s=10)
        axes[0].axhline(y=threshold, color='blue', linestyle='--', linewidth=2, 
                       label=f'Threshold ({threshold:.4f})')
        axes[0].set_xlabel('Sample Index', fontsize=12)
        axes[0].set_ylabel('Reconstruction Error', fontsize=12)
        axes[0].set_title('Reconstruction Error Over Time\n(Green=Normal, Red=Anomaly)', 
                         fontsize=14, fontweight='bold')
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)
        
        # Mark predicted anomalies
        predictions = (errors > threshold).astype(int)
        anomaly_indices = np.where(predictions == 1)[0]
        axes[0].scatter(anomaly_indices, errors[anomaly_indices], 
                       facecolors='none', edgecolors='orange', s=50, linewidths=2,
                       label='Predicted Anomaly')
        
        # Bottom plot: Error distribution
        normal_errors = errors[y_true == 0]
        anomaly_errors = errors[y_true == 1]
        
        axes[1].hist(normal_errors, bins=50, alpha=0.7, label='Normal', color='green')
        axes[1].hist(anomaly_errors, bins=50, alpha=0.7, label='Anomaly', color='red')
        axes[1].axvline(x=threshold, color='blue', linestyle='--', linewidth=2,
                      label=f'Threshold')
        axes[1].set_xlabel('Reconstruction Error', fontsize=12)
        axes[1].set_ylabel('Frequency', fontsize=12)
        axes[1].set_title('Reconstruction Error Distribution', fontsize=14, fontweight='bold')
        axes[1].legend(fontsize=10)
        axes[1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Reconstruction error plot saved to {save_path}")
        
        plt.show()
    
    def plot_confusion_matrix(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean',
        save_path: Optional[str] = None
    ) -> None:
        """
        Plot confusion matrix.
        
        Args:
            X: Input data
            y_true: True labels
            threshold: Custom threshold
            reduce_fn: Reduction function
            save_path: Path to save the plot
        """
        if threshold is None:
            threshold = self.threshold
        
        predictions, _ = self.model.predict_anomalies(
            X,
            threshold=threshold,
            reduce_fn=reduce_fn
        )
        
        cm = confusion_matrix(y_true, predictions)
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
                   xticklabels=['Normal', 'Anomaly'],
                   yticklabels=['Normal', 'Anomaly'],
                   ax=ax, annot_kws={'size': 14})
        
        ax.set_xlabel('Predicted', fontsize=12)
        ax.set_ylabel('Actual', fontsize=12)
        ax.set_title('Confusion Matrix', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Confusion matrix plot saved to {save_path}")
        
        plt.show()
    
    def plot_roc_curve(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        reduce_fn: str = 'mean',
        save_path: Optional[str] = None
    ) -> None:
        """
        Plot ROC curve.
        
        Args:
            X: Input data
            y_true: True labels
            reduce_fn: Reduction function
            save_path: Path to save the plot
        """
        errors = self.model.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        
        fpr, tpr, thresholds = roc_curve(y_true, errors)
        roc_auc = roc_auc_score(y_true, errors)
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        ax.plot(fpr, tpr, color='darkorange', lw=2,
               label=f'ROC curve (AUC = {roc_auc:.4f})')
        ax.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('False Positive Rate', fontsize=12)
        ax.set_ylabel('True Positive Rate', fontsize=12)
        ax.set_title('Receiver Operating Characteristic (ROC) Curve', 
                    fontsize=14, fontweight='bold')
        ax.legend(loc='lower right', fontsize=10)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"ROC curve plot saved to {save_path}")
        
        plt.show()
    
    def plot_precision_recall_curve(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        reduce_fn: str = 'mean',
        save_path: Optional[str] = None
    ) -> None:
        """
        Plot Precision-Recall curve.
        
        Args:
            X: Input data
            y_true: True labels
            reduce_fn: Reduction function
            save_path: Path to save the plot
        """
        errors = self.model.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        
        precision, recall, thresholds = precision_recall_curve(y_true, errors)
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        ax.plot(recall, precision, color='blue', lw=2)
        
        ax.set_xlim([0.0, 1.0])
        ax.set_ylim([0.0, 1.05])
        ax.set_xlabel('Recall', fontsize=12)
        ax.set_ylabel('Precision', fontsize=12)
        ax.set_title('Precision-Recall Curve', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Precision-Recall curve plot saved to {save_path}")
        
        plt.show()
    
    def plot_anomaly_timeline(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        threshold: Optional[float] = None,
        reduce_fn: str = 'mean',
        save_path: Optional[str] = None
    ) -> None:
        """
        Plot timeline showing predicted vs actual anomalies.
        
        Args:
            X: Input data
            y_true: True labels
            threshold: Custom threshold
            reduce_fn: Reduction function
            save_path: Path to save the plot
        """
        if threshold is None:
            threshold = self.threshold
        
        errors = self.model.calculate_reconstruction_error(X, reduce_fn=reduce_fn)
        predictions = (errors > threshold).astype(int)
        
        fig, ax = plt.subplots(figsize=(16, 6))
        
        # Plot actual vs predicted
        sample_indices = np.arange(len(errors))
        
        # Fill areas for actual anomalies
        ax.fill_between(sample_indices, 0, 1, where=y_true == 1, 
                       alpha=0.3, color='red', label='Actual Anomaly')
        
        # Plot predictions as markers
        ax.scatter(sample_indices[predictions == 1], 
                  errors[predictions == 1],
                  c='orange', s=50, marker='^', label='Predicted Anomaly', zorder=5)
        
        # Plot threshold line
        ax.axhline(y=threshold, color='blue', linestyle='--', linewidth=2,
                  label=f'Threshold')
        
        ax.set_xlabel('Sample Index (Time)', fontsize=12)
        ax.set_ylabel('Reconstruction Error', fontsize=12)
        ax.set_title('Anomaly Detection Timeline', fontsize=14, fontweight='bold')
        ax.legend(loc='upper left', fontsize=10)
        ax.set_ylim([0, max(errors) * 1.1])
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Anomaly timeline plot saved to {save_path}")
        
        plt.show()
    
    def generate_all_plots(
        self,
        X: np.ndarray,
        y_true: np.ndarray,
        output_dir: str = 'plots'
    ) -> None:
        """
        Generate all evaluation plots.
        
        Args:
            X: Input data
            y_true: True labels
            output_dir: Directory to save plots
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info(f"Generating all plots in {output_dir}...")
        
        self.plot_training_history(save_path=f"{output_dir}/training_history.png")
        self.plot_reconstruction_error(X, y_true, save_path=f"{output_dir}/reconstruction_error.png")
        self.plot_confusion_matrix(X, y_true, save_path=f"{output_dir}/confusion_matrix.png")
        self.plot_roc_curve(X, y_true, save_path=f"{output_dir}/roc_curve.png")
        self.plot_precision_recall_curve(X, y_true, save_path=f"{output_dir}/precision_recall.png")
        self.plot_anomaly_timeline(X, y_true, save_path=f"{output_dir}/anomaly_timeline.png")
        
        logger.info("All plots generated successfully!")


def evaluate_model(
    model,
    preprocessor,
    X_test: np.ndarray,
    y_test: np.ndarray,
    find_optimal: bool = True,
    initial_percentile: float = 95.0
) -> Dict[str, float]:
    """
    Convenience function to evaluate the model.
    
    Args:
        model: Trained LSTM Autoencoder
        preprocessor: Data preprocessor
        X_test: Test data
        y_test: Test labels
        find_optimal: Whether to find optimal threshold
        initial_percentile: Initial threshold percentile
        
    Returns:
        Dictionary of evaluation metrics
    """
    evaluator = ModelEvaluator(model, preprocessor, initial_percentile)
    
    if find_optimal:
        evaluator.find_optimal_threshold(X_test, y_test)
    
    metrics = evaluator.evaluate(X_test, y_test)
    evaluator.print_classification_report(X_test, y_test)
    
    return metrics


if __name__ == "__main__":
    # Quick test
    import sys
    sys.path.append('.')
    
    # This would require a trained model to test properly
    logger.info("Evaluation module ready for use with trained models")
