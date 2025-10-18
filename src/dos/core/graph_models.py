# src/dos/core/graph_models.py
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATv2Conv, global_mean_pool
from typing import List, Dict, Optional, Tuple, Union, Any

class SpecializedGATv2(nn.Module):
    """
    Enhanced GATv2 with specialized attention heads for different dependency types.
    Implements multi-head attention specialized for:
    1. Performance dependencies
    2. Error propagation
    3. Resource contention
    4. Traffic patterns
    
    Attributes:
        performance_conv: GATv2 layer for performance dependencies
        error_conv: GATv2 layer for error propagation
        resource_conv: GATv2 layer for resource contention
        traffic_conv: GATv2 layer for traffic patterns
        attention_weights: Learnable weights for combining attention heads
        proj: Output projection layer
        edge_type_emb: Edge type embeddings
        ln: Layer normalization
        dropout_layer: Dropout layer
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
        num_edge_types: int = 4,
        **kwargs
    ):
        super().__init__()
        self.in_channels = in_channels
        self.hidden_channels = hidden_channels
        self.out_channels = out_channels
        self.num_heads = num_heads
        self.dropout = dropout
        self.concat = concat
        
        # Edge type embeddings
        self.edge_type_emb = nn.Embedding(num_edge_types, edge_dim if edge_dim else 16)
        
        # Specialized attention heads
        self.performance_conv = GATv2Conv(
            in_channels, hidden_channels, 
            heads=num_heads, edge_dim=edge_dim,
            dropout=dropout, concat=True
        )
        
        self.error_conv = GATv2Conv(
            in_channels, hidden_channels, 
            heads=num_heads, edge_dim=edge_dim,
            dropout=dropout, concat=True
        )
        
        self.resource_conv = GATv2Conv(
            in_channels, hidden_channels, 
            heads=num_heads, edge_dim=edge_dim,
            dropout=dropout, concat=True
        )
        
        self.traffic_conv = GATv2Conv(
            in_channels, hidden_channels,
            heads=num_heads, edge_dim=edge_dim,
            dropout=dropout, concat=True
        )
        
        # Learnable weights for combining attention heads
        self.attention_weights = nn.Parameter(torch.ones(4) / 4)
        
        # Output projection
        self.proj = nn.Linear(hidden_channels * num_heads * 4, out_channels)
        
        # Layer normalization
        self.ln = nn.LayerNorm(hidden_channels * num_heads * 4)
        
        # Dropout
        self.dropout_layer = nn.Dropout(dropout)
        
        self.reset_parameters()
        
        # Initialize parameters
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
        batch: Optional[torch.Tensor] = None,
        return_attention_weights: bool = False
    ) -> Union[torch.Tensor, Tuple[torch.Tensor, Dict[str, Any]]]:
        """
        Forward pass with specialized attention heads.
        
        Args:
            x: Node features [N, in_channels]
            edge_index: Graph connectivity [2, E]
            edge_attr: Edge features [E, edge_dim]
            edge_types: Edge types [E] (0: performance, 1: error, 2: resource, 3: traffic)
            batch: Batch vector [N] for graph-level tasks
            return_attention_weights: Whether to return attention weights
            
        Returns:
            Node embeddings [N, out_channels] or tuple of (embeddings, attention_dict)
        """
        # Process each attention head with its specific edge features
        perf_edge_attr = self._get_edge_features(edge_attr, edge_types, 0)
        error_edge_attr = self._get_edge_features(edge_attr, edge_types, 1)
        res_edge_attr = self._get_edge_features(edge_attr, edge_types, 2)
        traffic_edge_attr = self._get_edge_features(edge_attr, edge_types, 3)
        
        # Apply each specialized attention head
        x_perf = self.performance_conv(x, edge_index, perf_edge_attr)
        x_error = self.error_conv(x, edge_index, error_edge_attr)
        x_res = self.resource_conv(x, edge_index, res_edge_attr)
        x_traffic = self.traffic_conv(x, edge_index, traffic_edge_attr)
        
        # Combine with learned attention weights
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
            edge_types: Edge types [E] (0-3)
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
        
    def pool(self, x: torch.Tensor, batch: torch.Tensor) -> torch.Tensor:
        """
        Global pooling for graph-level tasks.
        
        Args:
            x: Node features [N, out_channels]
            batch: Batch vector [N]
            
        Returns:
            Graph-level representation [batch_size, out_channels]
        """
        return global_mean_pool(x, batch)

# Add LSTM-based temporal model for sequence processing
class TemporalLSTM(nn.Module):
    """
    LSTM-based temporal model with attention mechanism for time series analysis.
    
    Attributes:
        lstm: Bidirectional LSTM layer
        attention: Multi-head attention layer
        dropout: Dropout layer
        fc: Output projection
    """
    
    def __init__(
        self,
        input_dim: int,
        hidden_dim: int,
        num_layers: int = 2,
        dropout: float = 0.2,
        num_heads: int = 4
    ):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        # Bidirectional LSTM
        self.lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim // 2,  # Split for bidirection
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
        
        # Layer normalization and dropout
        self.ln1 = nn.LayerNorm(hidden_dim)
        self.ln2 = nn.LayerNorm(hidden_dim)
        self.dropout = nn.Dropout(dropout)
        
    def forward(
        self,
        x: torch.Tensor,
        mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass with LSTM and attention.
        
        Args:
            x: Input sequence [batch_size, seq_len, input_dim]
            mask: Optional attention mask [batch_size, seq_len]
            
        Returns:
            Sequence representation [batch_size, hidden_dim]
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
        x = self.ln1(lstm_out + self.dropout(attn_out))
        
        # Feedforward
        x = self.ln2(x + self.dropout(F.relu(self.fc(x))))
        
        return x


class GraphTemporalFusion(nn.Module):
    """
    Fusion model combining graph and temporal information.
    
    Attributes:
        graph_encoder: SpecializedGATv2 for graph encoding
        temporal_encoder: LSTM for temporal encoding
        fusion: MLP for fusing graph and temporal features
    """
    
    def __init__(
        self,
        graph_in_dim: int,
        graph_hidden_dim: int,
        graph_out_dim: int,
        temporal_in_dim: int,
        temporal_hidden_dim: int,
        num_heads: int = 4,
        dropout: float = 0.2
    ):
        super().__init__()
        
        # Graph encoder
        self.graph_encoder = SpecializedGATv2(
            in_channels=graph_in_dim,
            hidden_channels=graph_hidden_dim,
            out_channels=graph_out_dim,
            num_heads=num_heads,
            dropout=dropout
        )
        
        # Temporal encoder
        self.temporal_encoder = TemporalLSTM(
            input_dim=temporal_in_dim,
            hidden_dim=temporal_hidden_dim,
            num_heads=num_heads,
            dropout=dropout
        )
        
        # Fusion MLP
        self.fusion = nn.Sequential(
            nn.Linear(graph_out_dim + temporal_hidden_dim, graph_out_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.LayerNorm(graph_out_dim)
        )
        
    def forward(
        self,
        x_graph: torch.Tensor,
        edge_index: torch.Tensor,
        x_temporal: torch.Tensor,
        edge_attr: Optional[torch.Tensor] = None,
        edge_types: Optional[torch.Tensor] = None,
        temporal_mask: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass with graph and temporal fusion.
        
        Args:
            x_graph: Node features [N, graph_in_dim]
            edge_index: Graph connectivity [2, E]
            x_temporal: Temporal features [N, T, temporal_in_dim]
            edge_attr: Edge features [E, edge_dim]
            edge_types: Edge types [E]
            temporal_mask: Mask for temporal sequence [N, T]
            
        Returns:
            Fused node representations [N, graph_out_dim]
        """
        # Encode graph structure
        graph_emb = self.graph_encoder(
            x=x_graph,
            edge_index=edge_index,
            edge_attr=edge_attr,
            edge_types=edge_types
        )
        
        # Encode temporal patterns
        temporal_emb = self.temporal_encoder(x_temporal, temporal_mask)
        
        # Fuse features
        fused = self.fusion(torch.cat([graph_emb, temporal_emb], dim=-1))
        
        return fused
        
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