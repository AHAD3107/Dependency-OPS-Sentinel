# src/dos/core/rca/advanced_rca.py
from typing import Dict, List, Set, Optional, Tuple, Any
import networkx as nx
import pandas as pd
import numpy as np
from ..causal.pc_algorithm import PCAlgorithm
from dataclasses import dataclass
from datetime import datetime
from collections import defaultdict
import logging

@dataclass
class RCAResult:
    """
    Container for Root Cause Analysis results with enhanced correlation analysis.
    
    Attributes:
        root_causes: List of dictionaries containing root cause information
        impact_graph: Directed graph showing impact relationships
        confidence_scores: Dictionary mapping root causes to confidence scores
        supporting_metrics: Dictionary mapping root causes to lists of supporting metrics
        temporal_correlation: Matrix of temporal correlations between metrics
        spatial_correlation: Matrix of spatial correlations between services
        metric_names: List of metric names in the same order as correlation matrices
    """
    root_causes: List[Dict]
    impact_graph: nx.DiGraph
    confidence_scores: Dict[str, float]
    supporting_metrics: Dict[str, List[str]]
    temporal_correlation: Optional[np.ndarray] = None
    spatial_correlation: Optional[np.ndarray] = None
    metric_names: Optional[List[str]] = None
    
    def get_correlated_metrics(self, metric: str, threshold: float = 0.7, 
                             correlation_type: str = 'temporal') -> List[Tuple[str, float]]:
        """
        Get metrics that are correlated with the given metric above the threshold.
        
        Args:
            metric: Name of the metric to find correlations for
            threshold: Minimum absolute correlation coefficient to include (0-1)
            correlation_type: Type of correlation to use ('temporal' or 'spatial')
            
        Returns:
            List of (metric_name, correlation) tuples sorted by absolute correlation
        """
        if correlation_type not in ['temporal', 'spatial']:
            raise ValueError("correlation_type must be 'temporal' or 'spatial'")
            
        corr_matrix = self.temporal_correlation if correlation_type == 'temporal' else self.spatial_correlation
        if corr_matrix is None:
            return []
            
        if self.metric_names is None:
            raise ValueError("Metric names not available")
            
        try:
            idx = self.metric_names.index(metric)
        except ValueError:
            return []
            
        # Get correlations and filter by threshold
        correlations = []
        for i, corr in enumerate(corr_matrix[idx]):
            if i != idx and abs(corr) >= threshold:
                correlations.append((self.metric_names[i], float(corr)))
                
        # Sort by absolute correlation descending
        return sorted(correlations, key=lambda x: abs(x[1]), reverse=True)
    
    def get_impacted_services(self, root_cause: str, min_confidence: float = 0.5) -> List[Dict]:
        """
        Get services impacted by a root cause with confidence scores.
        
        Args:
            root_cause: Name of the root cause metric
            min_confidence: Minimum confidence score to include
            
        Returns:
            List of dictionaries with impacted service and confidence
        """
        if root_cause not in self.confidence_scores:
            return []
            
        impacted = []
        for node in self.impact_graph.successors(root_cause):
            # Get edge data which contains impact scores
            edge_data = self.impact_graph.get_edge_data(root_cause, node)
            if edge_data and 'confidence' in edge_data and edge_data['confidence'] >= min_confidence:
                impacted.append({
                    'service': node,
                    'confidence': edge_data['confidence'],
                    'impact_score': edge_data.get('impact', 1.0)
                })
                
        # Sort by impact score descending
        return sorted(impacted, key=lambda x: x['impact_score'], reverse=True)
    
    def get_root_cause_summary(self, top_n: int = 5) -> List[Dict]:
        """
        Get a summary of top root causes with their impacts.
        
        Args:
            top_n: Number of top root causes to return
            
        Returns:
            List of dictionaries with root cause details
        """
        result = []
        for rc in self.root_causes[:top_n]:
            rc_name = rc.get('metric', 'unknown')
            rc_data = {
                'root_cause': rc_name,
                'score': rc.get('score', 0),
                'confidence': self.confidence_scores.get(rc_name, 0),
                'impacted_services': len(list(self.impact_graph.successors(rc_name))),
                'supporting_metrics': self.supporting_metrics.get(rc_name, [])
            }
            result.append(rc_data)
            
        return result

class AdvancedRCA:
    """
    Advanced Root Cause Analysis using causal inference with temporal and spatial analysis.
    
    This class implements a comprehensive RCA system that combines:
    - Causal graph learning using the PC algorithm
    - Temporal correlation analysis
    - Spatial correlation from service topology
    - Impact set calculation
    - Confidence scoring
    """
    
    def __init__(self, alpha: float = 0.05, max_lag: int = 5):
        """
        Initialize the AdvancedRCA instance.
        
        Args:
            alpha: Significance level for statistical tests
            max_lag: Maximum time lag for causal relationships
        """
        self.alpha = alpha
        self.max_lag = max_lag
        self.pc_algorithm = PCAlgorithm(alpha=alpha)
        self.causal_graph = None
        self.var_names = None
        self.logger = logging.getLogger(__name__)
        
    def analyze(
        self,
        metrics: Dict[str, pd.Series],
        anomalies: Dict[str, float],
        topology: Optional[nx.DiGraph] = None,
        adj_matrix: Optional[np.ndarray] = None
    ) -> RCAResult:
        """
        Perform root cause analysis using causal inference.
        
        Args:
            metrics: Dictionary of metric name to time series
            anomalies: Dictionary of detected anomalies with scores
            topology: Optional service dependency graph
            adj_matrix: Optional adjacency matrix for spatial constraints
            
        Returns:
            RCAResult containing analysis results
        """
        try:
            # 1. Prepare data for causal discovery
            df = self._prepare_data(metrics)
            metric_names = df.columns.tolist()
            self.var_names = metric_names
            
            # 2. Compute temporal correlation
            temporal_corr = self._compute_temporal_correlation(metrics)
            
            # 3. Compute spatial correlation if adjacency matrix is provided
            spatial_corr = None
            if adj_matrix is not None:
                spatial_corr = self._compute_spatial_correlation(adj_matrix)
            
            # 4. Learn or augment causal graph
            if topology is None:
                self.causal_graph = self._learn_causal_graph(df)
            else:
                self.causal_graph = self._augment_topology(topology, df)
                
            # 5. Apply spatial constraints if adjacency matrix is provided
            if adj_matrix is not None:
                self._constrain_with_adjacency(adj_matrix)
                
            # 6. Identify potential root causes
            candidates = self._identify_candidates(anomalies)
            
            # 7. Calculate causal impact scores with correlation awareness
            root_causes = self._score_root_causes(candidates, anomalies)
            
            # 8. Build impact graph with correlation information
            impact_graph = self._build_impact_graph(root_causes)
            
            # 9. Create result object with enhanced correlation data
            result = RCAResult(
                root_causes=sorted(root_causes, key=lambda x: x['score'], reverse=True),
                impact_graph=impact_graph,
                confidence_scores=self._calculate_confidence_scores(impact_graph),
                supporting_metrics=self._find_supporting_metrics(impact_graph),
                temporal_correlation=temporal_corr,
                spatial_correlation=spatial_corr,
                metric_names=metric_names
            )
            
            # 10. Enrich root causes with correlation data
            for rc in result.root_causes:
                rc_metric = rc.get('metric')
                if rc_metric:
                    # Add correlated metrics to each root cause
                    rc['correlated_metrics'] = {
                        'temporal': result.get_correlated_metrics(rc_metric, threshold=0.6, correlation_type='temporal'),
                        'spatial': result.get_correlated_metrics(rc_metric, threshold=0.6, correlation_type='spatial') if spatial_corr is not None else []
                    }
                    # Add impacted services
                    rc['impacted_services'] = result.get_impacted_services(rc_metric)
            
            return result
            
        except Exception as e:
            raise RuntimeError(f"Root cause analysis failed: {str(e)}") from e
    
    def _prepare_data(self, metrics: Dict[str, pd.Series]) -> pd.DataFrame:
        """
        Convert metrics to a properly aligned DataFrame.
        
        Args:
            metrics: Dictionary of metric name to time series
            
        Returns:
            pd.DataFrame: Aligned and cleaned time series data
        """
        if not metrics:
            raise ValueError("No metrics provided")
            
        try:
            # Convert to DataFrame and align indices
            dfs = []
            for name, series in metrics.items():
                if not isinstance(series, pd.Series):
                    raise ValueError(f"Metric {name} is not a pandas Series")
                dfs.append(series.rename(name))
                
            if not dfs:
                raise ValueError("No valid time series data found")
                
            df = pd.concat(dfs, axis=1)
            
            # Handle missing values
            df = df.dropna()
            
            if df.empty:
                raise ValueError("No valid data points after cleaning")
                
            return df
            
        except Exception as e:
            raise ValueError(f"Failed to prepare data: {str(e)}") from e
    
    def _compute_temporal_correlation(self, metrics: Dict[str, pd.Series]) -> np.ndarray:
        """
        Compute temporal correlation matrix between metrics.
        
        Args:
            metrics: Dictionary of metric name to time series values
            
        Returns:
            Correlation matrix as numpy array
        """
        try:
            # Convert to 2D array [n_metrics, n_timesteps]
            data = np.vstack([m.values for m in metrics.values()])
            return np.corrcoef(data)
        except Exception as e:
            raise ValueError(f"Failed to compute temporal correlation: {str(e)}")
    
    def _compute_spatial_correlation(self, adj_matrix: np.ndarray) -> np.ndarray:
        """
        Compute spatial correlation from graph structure.
        
        Args:
            adj_matrix: Adjacency matrix of the service dependency graph
            
        Returns:
            Normalized adjacency matrix
        """
        try:
            return adj_matrix / (np.sum(adj_matrix, axis=1, keepdims=True) + 1e-6)
        except Exception as e:
            raise ValueError(f"Failed to compute spatial correlation: {str(e)}")
    
    def _constrain_with_adjacency(self, adj_matrix: np.ndarray) -> None:
        """
        Constrain the causal graph with known dependencies.
        
        Args:
            adj_matrix: Binary adjacency matrix of known dependencies
        """
        if self.causal_graph is None:
            raise ValueError("Causal graph not built. Call _learn_causal_graph() first.")
            
        try:
            # Convert adjacency matrix to networkx graph
            known_edges = set(zip(*np.where(adj_matrix > 0)))
            
            # Remove edges in causal graph that contradict known dependencies
            edges_to_remove = []
            for u, v in self.causal_graph.edges():
                u_name = self.var_names[u] if isinstance(u, int) else u
                v_name = self.var_names[v] if isinstance(v, int) else v
                
                # Check if there's a known edge in the opposite direction
                if (v_name, u_name) in known_edges and (u_name, v_name) not in known_edges:
                    edges_to_remove.append((u, v))
            
            if edges_to_remove:
                self.causal_graph.remove_edges_from(edges_to_remove)
                self.logger.info(f"Removed {len(edges_to_remove)} edges based on spatial constraints")
                
        except Exception as e:
            raise RuntimeError(f"Failed to apply spatial constraints: {str(e)}")
    
    def _learn_causal_graph(self, df: pd.DataFrame) -> nx.DiGraph:
        """
        Learn causal structure from time series data using the PC algorithm.
        
        Args:
            df: DataFrame containing time series data with columns as variables
            
        Returns:
            nx.DiGraph: Directed graph representing causal relationships
        """
        if df.empty:
            raise ValueError("Input DataFrame is empty")
            
        if df.isna().any().any():
            raise ValueError("Input data contains missing values")
            
        if len(df.columns) < 2:
            raise ValueError("At least two variables are required for causal discovery")
            
        try:
            # Run PC algorithm
            self.pc_algorithm.fit(df.values, var_names=df.columns.tolist())
            
            # Get the causal graph
            causal_graph = self.pc_algorithm.get_causal_graph()
            
            # Validate the graph
            if not isinstance(causal_graph, nx.DiGraph):
                raise RuntimeError("PC algorithm did not return a valid directed graph")
                
            if len(causal_graph.nodes) == 0:
                raise RuntimeError("Causal graph is empty")
                
            # Ensure all variables are present in the graph
            missing_vars = set(df.columns) - set(causal_graph.nodes)
            if missing_vars:
                raise RuntimeError(f"Some variables are missing from the causal graph: {missing_vars}")
                
            return causal_graph
            
        except Exception as e:
            raise RuntimeError(f"Failed to learn causal graph: {str(e)}") from e
    
    def _augment_topology(self, topology: nx.DiGraph, df: pd.DataFrame) -> nx.DiGraph:
        """
        Augment service topology with data-driven causal relationships.
        
        Args:
            topology: Service dependency graph
            df: Time series data for learning additional relationships
            
        Returns:
            nx.DiGraph: Augmented topology with data-driven relationships
        """
        if not isinstance(topology, nx.DiGraph):
            raise ValueError("Topology must be a directed graph")
            
        # Learn causal relationships from data
        data_graph = self._learn_causal_graph(df)
        
        # Merge topology with data-driven relationships
        merged = topology.copy()
        
        # Add data-driven edges that don't conflict with existing topology
        for u, v in data_graph.edges():
            if not merged.has_edge(u, v):
                merged.add_edge(u, v, source='data')
                
        return merged
    
    def _identify_candidates(self, anomalies: Dict[str, float]) -> List[str]:
        """Identify potential root cause candidates from anomalies."""
        if not anomalies:
            return []
            
        scores = np.array(list(anomalies.values()))
        if len(scores) > 1:
            threshold = np.percentile(scores, 90)
            return [k for k, v in anomalies.items() if v >= threshold]
        return list(anomalies.keys())
    
    def _score_root_causes(
        self,
        candidates: List[str],
        anomalies: Dict[str, float]
    ) -> List[Dict]:
        """Score potential root causes based on anomaly scores and graph structure."""
        if not self.causal_graph or not candidates:
            return []
            
        results = []
        for candidate in candidates:
            if candidate not in self.causal_graph:
                continue
                
            impact_set = self._get_impact_set(candidate)
            impact_score = sum(anomalies.get(m, 0) for m in impact_set)
            
            anomaly_score = anomalies.get(candidate, 0)
            combined_score = 0.7 * anomaly_score + 0.3 * impact_score
            
            results.append({
                'metric': candidate,
                'score': combined_score,
                'anomaly_score': anomaly_score,
                'impact_score': impact_score,
                'impact_set': impact_set
            })
            
        return results
    
    def _get_impact_set(self, node: str) -> List[str]:
        """Get all nodes reachable from the given node (impact set)."""
        if not self.causal_graph or node not in self.causal_graph:
            return []
            
        return list(nx.descendants(self.causal_graph, node))
    
    def _build_impact_graph(self, root_causes: List[Dict]) -> nx.DiGraph:
        """Build a graph showing impact relationships between root causes and affected metrics."""
        impact_graph = nx.DiGraph()
        
        for rc in root_causes:
            metric = rc['metric']
            impact_graph.add_node(metric, **{
                'type': 'root_cause',
                'score': rc['score'],
                'anomaly_score': rc['anomaly_score']
            })
            
            for affected in rc['impact_set']:
                impact_graph.add_edge(metric, affected, type='impacts')
                
        return impact_graph
    
    def _calculate_confidence_scores(self, impact_graph: nx.DiGraph) -> Dict[str, float]:
        """Calculate confidence scores for root causes based on impact graph structure."""
        if not impact_graph:
            return {}
            
        scores = {}
        for node in impact_graph.nodes():
            if impact_graph.nodes[node].get('type') == 'root_cause':
                out_degree = impact_graph.out_degree(node)
                node_score = impact_graph.nodes[node].get('score', 0)
                confidence = min(1.0, 0.3 + 0.7 * (1 - 1/(1 + out_degree))) * node_score
                scores[node] = round(confidence, 4)
                
        return scores
    
    def _find_supporting_metrics(self, impact_graph: nx.DiGraph) -> Dict[str, List[str]]:
        """Find supporting metrics that provide evidence for each root cause."""
        supporting = {}
        for node in impact_graph.nodes():
            predecessors = list(impact_graph.predecessors(node))
            if predecessors:
                for rc in predecessors:
                    if rc not in supporting:
                        supporting[rc] = []
                    supporting[rc].append(node)
        return supporting
        
    def plot_correlations(self, result: 'RCAResult', output_file: Optional[str] = None) -> None:
        """
        Plot correlation matrices for analysis.
        
        Args:
            result: RCAResult from analyze()
            output_file: Optional path to save the plot
        """
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        if result.temporal_correlation is None and result.spatial_correlation is None:
            self.logger.warning("No correlation data available to plot")
            return
            
        # Determine number of subplots needed
        plot_count = sum([result.temporal_correlation is not None, 
                         result.spatial_correlation is not None])
        
        fig, axes = plt.subplots(1, plot_count, figsize=(10 * plot_count, 8))
        if plot_count == 1:
            axes = [axes]  # Make it iterable
            
        current_ax = 0
        
        # Plot temporal correlation
        if result.temporal_correlation is not None:
            sns.heatmap(
                result.temporal_correlation,
                annot=True, 
                fmt=".2f", 
                cmap="coolwarm",
                center=0, 
                vmin=-1, 
                vmax=1,
                xticklabels=result.metric_names,
                yticklabels=result.metric_names,
                ax=axes[current_ax] if plot_count > 1 else axes
            )
            axes[current_ax].set_title("Temporal Correlation")
            current_ax += 1
        
        # Plot spatial correlation
        if result.spatial_correlation is not None:
            sns.heatmap(
                result.spatial_correlation,
                annot=True, 
                fmt=".2f", 
                cmap="YlOrRd",
                vmin=0, 
                vmax=1,
                xticklabels=result.metric_names,
                yticklabels=result.metric_names,
                ax=axes[current_ax] if plot_count > 1 else axes
            )
            axes[current_ax].set_title("Spatial Correlation")
        
        plt.tight_layout()
        if output_file:
            plt.savefig(output_file, bbox_inches='tight', dpi=300)
            self.logger.info(f"Saved correlation plot to {output_file}")
        else:
            plt.show()