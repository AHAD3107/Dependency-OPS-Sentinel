import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv
from typing import Dict, List, Optional
import numpy as np

class DependencyGraphAnalyzer(nn.Module):
    """
    Graph-based dependency analyzer using Graph Attention Networks.
    Models relationships and dependencies between system components.
    """
    
    def __init__(self, num_nodes: int, input_dim: int, hidden_dim: int = 128, 
                 num_heads: int = 4, alpha: float = 0.7):
        """
        Initialize the dependency graph analyzer.
        
        Args:
            num_nodes: Number of nodes in the dependency graph
            input_dim: Dimension of input node features
            hidden_dim: Hidden dimension size
            num_heads: Number of attention heads
            alpha: Balance parameter for root cause propagation (0-1)
        """
        super().__init__()
        self.conv1 = GATv2Conv(input_dim, hidden_dim, heads=num_heads, dropout=0.2)
        self.conv2 = GATv2Conv(hidden_dim * num_heads, hidden_dim, heads=1, concat=False)
        self.anomaly_scorer = nn.Linear(hidden_dim, 1)
        
        # Initialize root cause analyzer
        self.root_cause_analyzer = RootCauseAnalyzer(num_nodes, alpha=alpha)
        
    def set_adjacency(self, adj_matrix: torch.Tensor) -> None:
        """
        Set the adjacency matrix for root cause propagation.
        
        Args:
            adj_matrix: Binary adjacency matrix of shape [num_nodes, num_nodes]
        """
        self.root_cause_analyzer.set_adjacency(adj_matrix)
        
    def forward(self, x, edge_index, adj_matrix: Optional[torch.Tensor] = None):
        """
        Forward pass with graph attention and root cause analysis.
        
        Args:
            x: Node features [num_nodes, input_dim]
            edge_index: Graph connectivity [2, num_edges]
            adj_matrix: Optional full adjacency matrix [num_nodes, num_nodes]
            
        Returns:
            Tuple of (anomaly_scores, root_cause_scores, propagated_scores)
        """
        # Set adjacency matrix if provided
        if adj_matrix is not None:
            self.set_adjacency(adj_matrix)
            
        # Graph attention layers
        x = F.elu(self.conv1(x, edge_index))
        x = F.dropout(x, p=0.2, training=self.training)
        x = self.conv2(x, edge_index)
        
        # Generate anomaly scores
        anomaly_scores = torch.sigmoid(self.anomaly_scorer(x)).squeeze(-1)
        
        # Perform root cause analysis with propagation
        root_cause_scores, propagated_scores = self.root_cause_analyzer(anomaly_scores)
        
        return anomaly_scores, root_cause_scores, propagated_scores
        
    def reset(self) -> None:
        """Reset the root cause analyzer's state."""
        self.root_cause_analyzer.reset()

class TemporalAnalyzer(nn.Module):
    """
    Temporal pattern analyzer using LSTM for time-series data.
    """
    
    def __init__(self, input_dim: int, hidden_dim: int = 64, num_layers: int = 2):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=0.2,
            bidirectional=True
        )
        self.attention = nn.MultiheadAttention(embed_dim=hidden_dim*2, num_heads=4)
        self.output_layer = nn.Linear(hidden_dim * 2, 1)
        
    def forward(self, x):
        # x shape: (batch_size, seq_len, input_dim)
        lstm_out, _ = self.lstm(x)
        # Apply self-attention
        attn_out, _ = self.attention(
            lstm_out.transpose(0, 1),  # (seq_len, batch_size, hidden_dim*2)
            lstm_out.transpose(0, 1),
            lstm_out.transpose(0, 1)
        )
        # Weighted sum of attention outputs
        scores = self.output_layer(attn_out.transpose(0, 1))  # (batch_size, seq_len, 1)
        return scores.squeeze(-1)

from dos.core.thresholding.adaptive_threshold import AdaptiveThreshold

class ImpactAnalyzer:
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.thresholders = {}  # One per metric/service
        
    def _get_thresholder(self, metric_name: str) -> AdaptiveThreshold:
        if metric_name not in self.thresholders:
            self.thresholders[metric_name] = AdaptiveThreshold(
                window_size=self.config.get('window_size', 288),  # 24h of 5-min intervals
                lambda_param=self.config.get('lambda_param', 4.0)
            )
        return self.thresholders[metric_name]
        
    def analyze_impact(self, anomaly_scores: Dict[str, float], 
                      metadata: Optional[Dict] = None) -> Dict:
        results = {}
        
        for metric, score in anomaly_scores.items():
            thresholder = self._get_thresholder(metric)
            threshold = thresholder.update(score, metadata=metadata)
            
            # Determine severity based on threshold
            if score > threshold * 1.5:
                severity = 'critical'
            elif score > threshold * 1.2:
                severity = 'high'
            elif score > threshold:
                severity = 'medium'
            else:
                severity = 'low'
                
            results[metric] = {
                'score': score,
                'threshold': threshold,
                'severity': severity
            }
            
        return results