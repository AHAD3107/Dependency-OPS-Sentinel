import torch
import torch.nn as nn
from typing import Optional, Tuple
import torch.nn.functional as F

class RootCauseAnalyzer(nn.Module):
    """
    Implements root cause analysis using graph propagation.
    
    The propagation follows the formula:
    r_t = α · a_t + (1 − α) · Ã^T r_{t-1}
    
    Where:
    - r_t: Root cause scores at time t
    - a_t: Current anomaly scores
    - Ã: Normalized adjacency matrix
    - α: Balance parameter between current and propagated scores
    """
    
    def __init__(self, num_nodes: int, alpha: float = 0.7):
        """
        Initialize the root cause analyzer.
        
        Args:
            num_nodes: Number of nodes in the dependency graph
            alpha: Balance parameter between current and propagated scores (0-1)
        """
        super().__init__()
        self.alpha = alpha
        self.register_buffer('prev_scores', torch.zeros(num_nodes))
        self.normalized_adj = None
        
    def set_adjacency(self, adj_matrix: torch.Tensor) -> None:
        """
        Set and normalize the adjacency matrix.
        
        Args:
            adj_matrix: Binary adjacency matrix of shape [num_nodes, num_nodes]
        """
        # Add self-loops
        adj_matrix = adj_matrix + torch.eye(adj_matrix.size(0), device=adj_matrix.device)
        
        # Row-normalize the adjacency matrix to get Ã
        degrees = adj_matrix.sum(dim=1, keepdim=True)
        self.normalized_adj = adj_matrix / (degrees + 1e-6)
        
    def forward(self, current_anomalies: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Perform one step of root cause propagation.
        
        Args:
            current_anomalies: Tensor of shape [num_nodes] with current anomaly scores
            
        Returns:
            Tuple of (root_cause_scores, propagated_scores)
        """
        if self.normalized_adj is None:
            raise ValueError("Adjacency matrix not set. Call set_adjacency() first.")
            
        # Propagate previous scores through the graph
        propagated = (1 - self.alpha) * (self.normalized_adj.t() @ self.prev_scores)
        
        # Combine with current anomalies
        current = self.alpha * current_anomalies
        root_cause_scores = current + propagated
        
        # Update for next step
        self.prev_scores = root_cause_scores.detach()
        
        return root_cause_scores, propagated
        
    def reset(self) -> None:
        """Reset the previous scores to zero."""
        self.prev_scores.zero_()
        
    def get_propagation_matrix(self) -> torch.Tensor:
        """
        Get the normalized propagation matrix.
        
        Returns:
            The normalized adjacency matrix Ã^T if set, None otherwise
        """
        return self.normalized_adj.t() if self.normalized_adj is not None else None
