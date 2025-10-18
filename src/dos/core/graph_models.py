# src/dos/core/graph_models.py
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv
from typing import List, Dict, Optional, Tuple, Union

class SpecializedGATv2(nn.Module):
    """
    Enhanced GATv2 with specialized attention heads for different dependency types.
    Implements multi-head attention specialized for:
    1. Performance dependencies
    2. Error propagation
    3. Resource contention
    4. Traffic patterns
    """
    
    def __init__(
        self,
        in_channels: int,
        hidden_channels: int,
        out_channels: int,
        num_heads: int = 4,
        dropout: float = 0.2,
        concat: bool = True,
        edge_dim: Optional[int] = None,
        **kwargs
    ):
        super().__init__()
        self.in_channels = in_channels
        self.hidden_channels = hidden_channels
        self.out_channels = out_channels
        self.num_heads = num_heads
        self.dropout = dropout
        self.concat = concat
        
        # Each head specializes in a different type of dependency
        self.performance_conv = GATv2Conv(
            in_channels, hidden_channels, heads=num_heads,
            dropout=dropout, concat=True, edge_dim=edge_dim
        )
        
        self.error_conv = GATv2Conv(
            in_channels, hidden_channels, heads=num_heads,
            dropout=dropout, concat=True, edge_dim=edge_dim
        )
        
        self.resource_conv = GATv2Conv(
            in_channels, hidden_channels, heads=num_heads,
            dropout=dropout, concat=True, edge_dim=edge_dim
        )
        
        self.traffic_conv = GATv2Conv(
            in_channels, hidden_channels, heads=num_heads,
            dropout=dropout, concat=True, edge_dim=edge_dim
        )
        
        # Learnable weights for combining different attention heads
        self.attention_weights = nn.Parameter(torch.ones(4) / 4)
        
        # Output projection
        self.proj = nn.Linear(hidden_channels * num_heads * 4, out_channels)
        
        # Edge type embeddings
        self.edge_type_emb = nn.Embedding(4, edge_dim if edge_dim else 16)
        
        # Layer normalization
        self.ln = nn.LayerNorm(hidden_channels * num_heads * 4)
        
        # Dropout
        self.dropout_layer = nn.Dropout(dropout)
        
        # Initialize weights
        self.reset_parameters()
    
    def reset_parameters(self):
        """Initialize parameters using Glorot initialization."""
        nn.init.xavier_uniform_(self.performance_conv.lin_src.weight)
        nn.init.xavier_uniform_(self.error_conv.lin_src.weight)
        nn.init.xavier_uniform_(self.resource_conv.lin_src.weight)
        nn.init.xavier_uniform_(self.traffic_conv.lin_src.weight)
        nn.init.xavier_uniform_(self.proj.weight)
        nn.init.constant_(self.proj.bias, 0)
        nn.init.ones_(self.attention_weights)
    
    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_attr: Optional[torch.Tensor] = None,
        edge_types: Optional[torch.Tensor] = None,
        return_attention_weights: bool = False
    ) -> Union[torch.Tensor, Tuple[torch.Tensor, torch.Tensor]]:
        """
        Forward pass with specialized attention heads.
        
        Args:
            x: Node features [N, in_channels]
            edge_index: Graph connectivity [2, E]
            edge_attr: Edge features [E, edge_dim]
            edge_types: Edge types [E] (0: performance, 1: error, 2: resource, 3: traffic)
            return_attention_weights: Whether to return attention weights
            
        Returns:
            Node embeddings [N, out_channels] or tuple of (embeddings, attention_weights)
        """
        # Apply each specialized attention head
        x_perf = self.performance_conv(
            x, edge_index, edge_attr=self._get_edge_features(edge_attr, edge_types, 0)
        )
        x_error = self.error_conv(
            x, edge_index, edge_attr=self._get_edge_features(edge_attr, edge_types, 1)
        )
        x_res = self.resource_conv(
            x, edge_index, edge_attr=self._get_edge_features(edge_attr, edge_types, 2)
        )
        x_traffic = self.traffic_conv(
            x, edge_index, edge_attr=self._get_edge_features(edge_attr, edge_types, 3)
        )
        
        # Apply learnable attention weights
        weights = F.softmax(self.attention_weights, dim=0)
        x_combined = torch.cat([
            x_perf * weights[0],
            x_error * weights[1],
            x_res * weights[2],
            x_traffic * weights[3]
        ], dim=-1)
        
        # Apply layer norm and dropout
        x_combined = self.ln(x_combined)
        x_combined = self.dropout_layer(x_combined)
        
        # Project to output dimension
        out = self.proj(x_combined)
        
        if return_attention_weights:
            # Return attention weights for interpretability
            return out, {
                'performance': x_perf.reshape(-1, self.num_heads, self.hidden_channels),
                'error': x_error.reshape(-1, self.num_heads, self.hidden_channels),
                'resource': x_res.reshape(-1, self.num_heads, self.hidden_channels),
                'traffic': x_traffic.reshape(-1, self.num_heads, self.hidden_channels),
                'weights': weights.detach()
            }
        return out
    
    def _get_edge_features(
        self,
        edge_attr: Optional[torch.Tensor],
        edge_types: Optional[torch.Tensor],
        target_type: int
    ) -> Optional[torch.Tensor]:
        """
        Get edge features for a specific edge type.
        
        Args:
            edge_attr: Original edge features [E, edge_dim]
            edge_types: Edge types [E]
            target_type: Target edge type (0-3)
            
        Returns:
            Edge features for the target type
        """
        if edge_attr is None:
            return None
            
        if edge_types is None:
            return edge_attr
            
        # Create a mask for the target edge type
        mask = (edge_types == target_type).float().unsqueeze(-1)
        
        # Apply type-specific embedding
        type_emb = self.edge_type_emb(
            torch.tensor([target_type], device=edge_attr.device)
        ).expand(edge_attr.size(0), -1)
        
        # Combine original features with type embedding
        return edge_attr + mask * type_emb
    
    def explain(self, node_idx: int, edge_index: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Generate explanations for a node's predictions.
        
        Args:
            node_idx: Node index to explain
            edge_index: Graph connectivity [2, E]
            
        Returns:
            Dictionary with attention weights and importance scores
        """
        # Get attention weights for all heads
        _, attention = self.forward(
            x=torch.zeros(edge_index.max() + 1, self.in_channels).to(next(self.parameters()).device),
            edge_index=edge_index,
            return_attention_weights=True
        )
        
        # Calculate importance scores
        importance = {
            'performance': attention['performance'][node_idx].mean(dim=0),
            'error': attention['error'][node_idx].mean(dim=0),
            'resource': attention['resource'][node_idx].mean(dim=0),
            'traffic': attention['traffic'][node_idx].mean(dim=0)
        }
        
        return {
            'attention': attention,
            'importance': importance,
            'head_weights': self.attention_weights.detach()
        }