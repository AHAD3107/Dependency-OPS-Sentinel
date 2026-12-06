# src/dos_sentinel/core/causal/pc_algorithm.py
import numpy as np
import networkx as nx
from typing import List, Set, Tuple, Dict, Optional, Any
from itertools import combinations
from scipy import stats
import pandas as pd
from sklearn.preprocessing import StandardScaler

class PCAlgorithm:
    """
    Enhanced PC algorithm for causal discovery with root cause analysis capabilities.
    
    Features:
    1. Causal graph construction using PC algorithm
    2. Multi-signal correlation analysis
    3. Root cause identification
    4. Impact set calculation
    """
    
    def __init__(self, alpha: float = 0.05):
        """
        Initialize the PC algorithm.
        
        Args:
            alpha: Significance level for conditional independence tests
        """
        self.alpha = alpha
        self.graph = None
        self.correlation_matrix = None
        self.scaler = StandardScaler()
        self.var_names = None
        
    def fit(self, data: np.ndarray, var_names: Optional[List[str]] = None) -> 'PCAlgorithm':
        """
        Run PC algorithm on the input data.
        
        Args:
            data: 2D array of shape (n_samples, n_features)
            var_names: Optional list of variable names
            
        Returns:
            self: Returns the instance itself
        """
        n_vars = data.shape[1]
        self.var_names = var_names or [f'X{i}' for i in range(n_vars)]
        
        # Calculate correlation matrix
        self.correlation_matrix = pd.DataFrame(
            np.corrcoef(data.T),
            index=self.var_names,
            columns=self.var_names
        )
        
        # Start with a complete undirected graph
        self.graph = nx.complete_graph(n_vars, nx.Graph())
        
        # Skeleton discovery
        self._skeleton_discovery(data)
        
        # Convert to directed graph
        self.graph = self._orient_graph()
        
        return self
    
    def analyze_root_causes(
        self,
        metrics: Dict[str, np.ndarray],
        timestamps: np.ndarray
    ) -> Dict[str, Any]:
        """
        Perform root cause analysis on the given metrics.
        
        Args:
            metrics: Dictionary of metric name to time series values
            timestamps: Array of timestamps for the time series
            
        Returns:
            Dictionary containing analysis results
        """
        # Prepare data
        df = self._prepare_data(metrics, timestamps)
        
        # Fit PC algorithm if not already done
        if self.graph is None:
            self.fit(df.values, list(metrics.keys()))
            
        # Detect anomalies
        anomalies = self._detect_anomalies(df)
        
        # Find root causes
        root_causes = self._identify_root_causes(anomalies)
        
        # Calculate impact sets
        impact_sets = self._calculate_impact_sets(root_causes)
        
        return {
            'root_causes': root_causes,
            'impact_sets': impact_sets,
            'graph': self.get_named_graph(),
            'correlation_matrix': self.correlation_matrix,
            'anomalies': anomalies
        }
    
    def _prepare_data(
        self,
        metrics: Dict[str, np.ndarray],
        timestamps: np.ndarray
    ) -> pd.DataFrame:
        """Convert metrics to a pandas DataFrame with proper indexing."""
        df = pd.DataFrame(metrics)
        df.index = pd.to_datetime(timestamps)
        return pd.DataFrame(
            self.scaler.fit_transform(df),
            columns=df.columns,
            index=df.index
        )
    
    def _detect_anomalies(self, df: pd.DataFrame) -> Dict[str, float]:
        """Detect anomalies in the time series data."""
        anomalies = {}
        for col in df.columns:
            z_scores = np.abs(stats.zscore(df[col]))
            max_z = np.max(z_scores)
            if max_z > 3:  # Threshold for anomaly
                anomalies[col] = float(max_z)
        return anomalies
        
    def _identify_root_causes(self, anomalies: Dict[str, float]) -> List[Dict]:
        """Identify root causes from anomalies using causal graph."""
        if not anomalies or not self.var_names:
            return []
            
        named_graph = self.get_named_graph()
        impact_scores = {}
        
        for node in named_graph.nodes():
            if node in anomalies:
                in_degree = named_graph.in_degree(node)
                out_degree = named_graph.out_degree(node)
                impact_scores[node] = {
                    'score': (in_degree - out_degree) * anomalies[node],
                    'anomaly_score': anomalies[node],
                    'in_degree': in_degree,
                    'out_degree': out_degree
                }
                
        return [
            {'node': k, **v} 
            for k, v in sorted(
                impact_scores.items(),
                key=lambda x: x[1]['score'],
                reverse=True
            )
        ]
        
    def _calculate_impact_sets(
        self, 
        root_causes: List[Dict],
        max_distance: int = 3
    ) -> Dict[str, List[str]]:
        """Calculate impact sets for each root cause."""
        if not self.var_names:
            return {}
            
        named_graph = self.get_named_graph()
        impact_sets = {}
        
        for rc in root_causes:
            node = rc['node']
            impact_set = set()
            queue = [(node, 0)]
            
            while queue:
                current, distance = queue.pop(0)
                if distance > 0:
                    impact_set.add(current)
                if distance < max_distance:
                    for neighbor in named_graph.successors(current):
                        queue.append((neighbor, distance + 1))
                        
            impact_sets[node] = sorted(list(impact_set))
            
        return impact_sets
    
    def get_named_graph(self) -> nx.DiGraph:
        """Get the causal graph with named nodes."""
        if not self.var_names or not self.graph:
            return nx.DiGraph()
            
        named_graph = nx.DiGraph()
        named_graph.add_nodes_from(self.var_names)
        
        for u, v in self.graph.edges():
            named_graph.add_edge(
                self.var_names[u],
                self.var_names[v]
            )
            
        return named_graph
    
    # ... (keep existing PC algorithm methods unchanged) ...
    
    def get_causal_paths(
        self,
        source: str,
        target: str,
        max_path_length: int = 3
    ) -> List[List[str]]:
        """
        Get all causal paths from source to target.
        
        Args:
            source: Source node name
            target: Target node name
            max_path_length: Maximum path length to consider
            
        Returns:
            List of paths, where each path is a list of node names
        """
        named_graph = self.get_named_graph()
        try:
            return list(nx.all_simple_paths(
                named_graph,
                source=source,
                target=target,
                cutoff=max_path_length
            ))
        except (nx.NodeNotFound, nx.NetworkXNoPath):
            return []