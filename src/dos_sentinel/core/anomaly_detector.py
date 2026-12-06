import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Union
import numpy as np
from collections import deque, defaultdict
from datetime import datetime, timedelta
import math

class LSTMTemporalModel(nn.Module):
    """
    LSTM-based temporal model for time series forecasting and anomaly detection.
    Implements multi-scale analysis and attention mechanisms.
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int = 64,
        num_layers: int = 2,
        dropout: float = 0.2,
        num_heads: int = 4,
        forecast_steps: int = 1
    ):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.forecast_steps = forecast_steps
        
        # Bidirectional LSTM
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim // 2,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0
        )
        
        # Multi-head attention
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=num_heads,
            dropout=dropout,
            batch_first=True
        )
        
        # Output layers
        self.fc = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, input_dim * forecast_steps)
        )
        
        # Layer normalization
        self.ln1 = nn.LayerNorm(hidden_dim)
        self.ln2 = nn.LayerNorm(hidden_dim)
        
    def forward(
        self, 
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Forward pass with LSTM and attention.
        
        Args:
            x: Input sequence [batch_size, seq_len, input_dim]
            mask: Optional attention mask [batch_size, seq_len]
            
        Returns:
            Tuple of (reconstruction, forecast)
        """
        # LSTM encoding
        lstm_out, _ = self.lstm(x)  # [batch_size, seq_len, hidden_dim]
        
        # Self-attention
        attn_out, _ = self.attention(
            query=lstm_out,
            key=lstm_out,
            value=lstm_out,
            key_padding_mask=mask.bool() if mask is not None else None
        )
        
        # Residual connection and layer norm
        x = self.ln1(lstm_out + attn_out)
        
        # Get reconstruction
        reconstruction = self.fc(x)  # [batch_size, seq_len, input_dim * forecast_steps]
        
        # Reshape for multi-step forecasting
        batch_size, seq_len, _ = reconstruction.shape
        reconstruction = reconstruction.reshape(batch_size, seq_len, self.forecast_steps, -1)
        
        # Last time step's forecast
        forecast = reconstruction[:, -1]  # [batch_size, forecast_steps, input_dim]
        
        return x, forecast


class AnomalyDetector:
    """
    Enhanced Anomaly Detector with LSTM and adaptive thresholding.
    Implements real-time anomaly detection with seasonality handling.
    """
    
    def __init__(
        self,
        input_dim: int,
        window_size: int = 60,
        alpha: float = 0.7,
        min_anomaly_duration: int = 3,
        confidence_decay: float = 0.9,
        seasonality_periods: List[int] = None
    ):
        """
        Initialize the enhanced anomaly detector.
        
        Args:
            input_dim: Number of input features
            window_size: Size of the sliding window
            alpha: Weight for combining scores (0-1)
            min_anomaly_duration: Minimum consecutive anomalies to trigger alert
            confidence_decay: Decay factor for confidence scores
            seasonality_periods: List of seasonality periods to consider
        """
        self.window_size = window_size
        self.alpha = alpha
        self.min_anomaly_duration = min_anomaly_duration
        self.confidence_decay = confidence_decay
        self.seasonality_periods = seasonality_periods or [24, 168]  # Daily, weekly
        
        # Initialize LSTM model
        self.temporal_model = LSTMTemporalModel(
            input_dim=input_dim,
            hidden_dim=64,
            num_layers=2,
            dropout=0.2,
            forecast_steps=1
        )
        
        # Initialize buffers
        self.metrics_buffer = deque(maxlen=window_size * 2)  # Double for seasonality
        self.score_history = deque(maxlen=window_size)
        self.anomaly_streak = defaultdict(int)
        self.confidence_scores = defaultdict(float)
        
        # Adaptive thresholds
        self.thresholds = {
            'global': 3.0,  # Initial global threshold (z-score)
            'local': 2.0,   # Local deviation threshold
            'trend': 2.5    # Trend deviation threshold
        }
        
        # Track statistics
        self.stats = {
            'mean': np.zeros(input_dim),
            'std': np.ones(input_dim),
            'trend': np.zeros(input_dim),
            'count': 0
        }
        
    def update_metrics(self, metrics: np.ndarray, timestamp: Optional[datetime] = None):
        """
        Update the sliding window of metrics and update statistics.
        
        Args:
            metrics: Array of metric values [num_features]
            timestamp: Optional timestamp for seasonality handling
        """
        if not hasattr(self, 'metrics_buffer'):
            self.metrics_buffer = deque(maxlen=self.window_size * 2)
            
        self.metrics_buffer.append(metrics)
        self._update_statistics(metrics, timestamp)
        
    def _update_statistics(self, metrics: np.ndarray, timestamp: Optional[datetime] = None):
        """Update running statistics for adaptive thresholding."""
        # Online mean and std calculation
        self.stats['count'] += 1
        n = self.stats['count']
        old_mean = self.stats['mean'].copy()
        
        # Update mean and variance
        delta = metrics - old_mean
        self.stats['mean'] = old_mean + delta / n
        self.stats['std'] = np.sqrt(
            ((n-1) * self.stats['std']**2 + delta * (metrics - self.stats['mean'])) / n
        )
        
        # Update trend (exponentially weighted moving average)
        beta = 0.1  # Smoothing factor
        self.stats['trend'] = beta * metrics + (1 - beta) * self.stats['trend']
        
        # Handle seasonality if timestamp is provided
        if timestamp is not None:
            self._update_seasonal_patterns(metrics, timestamp)
    
    def _update_seasonal_patterns(self, metrics: np.ndarray, timestamp: datetime):
        """Update seasonal patterns based on timestamp."""
        if not hasattr(self, 'seasonal_patterns'):
            self.seasonal_patterns = {
                period: {
                    'buckets': [{'sum': np.zeros_like(metrics), 'count': 0} for _ in range(period)],
                    'last_updated': -1
                }
                for period in self.seasonality_periods
            }
        
        for period, pattern in self.seasonal_patterns.items():
            # Get the current bucket index
            if period == 24:  # Daily pattern (hours)
                bucket = timestamp.hour
            elif period == 168:  # Weekly pattern (hours in week)
                bucket = timestamp.weekday() * 24 + timestamp.hour
            else:
                bucket = timestamp.timestamp() % period
                
            # Reset if period has changed
            if pattern['last_updated'] >= 0 and (bucket <= pattern['last_updated']):
                # Decay old values
                for b in pattern['buckets']:
                    b['sum'] *= 0.9
                    b['count'] *= 0.9
            
            # Update bucket
            pattern['buckets'][int(bucket) % period]['sum'] += metrics
            pattern['buckets'][int(bucket) % period]['count'] += 1
            pattern['last_updated'] = bucket
    
    def _get_seasonal_component(self, timestamp: datetime) -> np.ndarray:
        """Get seasonal component for the given timestamp."""
        if not hasattr(self, 'seasonal_patterns'):
            return np.zeros_like(self.stats['mean'])
            
        seasonal_components = []
        
        for period, pattern in self.seasonal_patterns.items():
            if period == 24:  # Daily
                bucket = timestamp.hour
            elif period == 168:  # Weekly
                bucket = timestamp.weekday() * 24 + timestamp.hour
            else:
                bucket = timestamp.timestamp() % period
                
            bucket_data = pattern['buckets'][int(bucket) % period]
            if bucket_data['count'] > 0:
                seasonal_components.append(bucket_data['sum'] / bucket_data['count'])
            
        return np.mean(seasonal_components, axis=0) if seasonal_components else np.zeros_like(self.stats['mean'])
    
    def _compute_adaptive_threshold(
        self,
        scores: np.ndarray,
        context: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Compute adaptive thresholds based on historical data and context.
        
        Args:
            scores: Current anomaly scores
            context: Additional context (e.g., time of day, day of week)
            
        Returns:
            Dictionary of threshold values
        """
        # Update thresholds based on recent scores
        if len(self.score_history) > 0:
            recent_scores = np.array(list(self.score_history)[-self.window_size:])
            
            # Update global threshold (z-score based)
            score_mean = np.mean(recent_scores)
            score_std = np.std(recent_scores) + 1e-8  # Avoid division by zero
            
            # Adjust based on time of day (example: higher threshold at night)
            time_factor = 1.0
            if 'hour' in context:
                # Be more sensitive during business hours
                if 9 <= context['hour'] <= 17:  # 9am-5pm
                    time_factor = 0.8
                else:
                    time_factor = 1.2
            
            # Combine factors
            self.thresholds['global'] = max(2.0, score_mean + 3 * score_std * time_factor)
            self.thresholds['local'] = max(1.5, score_mean + 2 * score_std)
            self.thresholds['trend'] = max(2.0, score_mean + 2.5 * score_std)
        
        return self.thresholds
    
    def detect(
        self,
        metrics: np.ndarray,
        graph_scores: Optional[np.ndarray] = None,
        timestamp: Optional[datetime] = None,
        context: Optional[Dict] = None
    ) -> Dict[str, np.ndarray]:
        """
        Detect anomalies using combined temporal and graph analysis.
        
        Args:
            metrics: Current metric values [num_features]
            graph_scores: Optional graph-based anomaly scores [num_features]
            timestamp: Timestamp for seasonality handling
            context: Additional context for threshold adaptation
            
        Returns:
            Dictionary containing detection results
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        if context is None:
            context = {'hour': timestamp.hour, 'weekday': timestamp.weekday()}
        
        # Update metrics and statistics
        self.update_metrics(metrics, timestamp)
        
        # Prepare input for LSTM
        if len(self.metrics_buffer) >= self.window_size:
            # Get window of recent metrics
            window = np.array(list(self.metrics_buffer)[-self.window_size:])
            
            # Get seasonal component
            seasonal = self._get_seasonal_component(timestamp)
            
            # Remove seasonality
            if np.any(seasonal != 0):
                window = window - seasonal
            
            # Convert to tensor
            x = torch.FloatTensor(window).unsqueeze(0)  # [1, window_size, num_features]
            
            # Get reconstruction and forecast
            with torch.no_grad():
                _, forecast = self.temporal_model(x)
                forecast = forecast.squeeze(0).numpy()  # [num_features]
            
            # Calculate reconstruction error
            recon_error = np.abs(metrics - forecast)
            
            # Combine with graph scores if available
            if graph_scores is not None:
                combined_scores = self.alpha * recon_error + (1 - self.alpha) * graph_scores
            else:
                combined_scores = recon_error
            
            # Update score history
            self.score_history.append(combined_scores)
            
            # Get adaptive thresholds
            thresholds = self._compute_adaptive_threshold(combined_scores, context)
            
            # Detect anomalies
            is_anomaly = (
                (combined_scores > thresholds['global']) |
                (recon_error > thresholds['local']) |
                (np.abs(metrics - self.stats['trend']) > thresholds['trend'])
            )
            
            # Update confidence scores
            for i in range(len(is_anomaly)):
                if is_anomaly[i]:
                    self.confidence_scores[i] = min(1.0, self.confidence_scores.get(i, 0) + 0.1)
                    self.anomaly_streak[i] += 1
                else:
                    self.confidence_scores[i] *= self.confidence_decay
                    self.anomaly_streak[i] = 0
            
            # Only confirm anomalies after minimum duration
            confirmed_anomalies = np.array([
                is_anomaly[i] and self.anomaly_streak[i] >= self.min_anomaly_duration
                for i in range(len(is_anomaly))
            ])
            
            return {
                'scores': combined_scores,
                'thresholds': thresholds,
                'is_anomaly': confirmed_anomalies,
                'confidence': np.array([self.confidence_scores.get(i, 0) for i in range(len(metrics))]),
                'reconstruction_error': recon_error,
                'forecast': forecast,
                'seasonal': seasonal,
                'trend': self.stats['trend']
            }
        
        # Not enough data yet
        return {
            'scores': np.zeros_like(metrics),
            'thresholds': self.thresholds,
            'is_anomaly': np.zeros_like(metrics, dtype=bool),
            'confidence': np.zeros_like(metrics),
            'reconstruction_error': np.zeros_like(metrics),
            'forecast': np.zeros_like(metrics),
            'seasonal': np.zeros_like(metrics),
            'trend': self.stats['trend']
        }