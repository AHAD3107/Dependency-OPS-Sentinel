# Design Document: LSTM Temporal Model Documentation

## Overview

This design document outlines the structure and content for comprehensive documentation of the LSTM Temporal Model within the OPS-Sentinel monitoring system. The documentation will be added to the existing `docs/ML_MODELS_MONITORING_GUIDE.md` file, specifically completing the empty "Section 2: LSTM Temporal Model - How It Works" section.

The LSTM model is a critical component of the anomaly detection pipeline, using a bidirectional LSTM architecture with multi-head attention to analyze temporal patterns in time series metrics and detect anomalies through reconstruction error analysis.

## Architecture

### Documentation Structure

The LSTM Temporal Model documentation will be organized into the following sections:

```
2. LSTM Temporal Model - How It Works
   2.1 Architecture Overview
   2.2 Data Flow and Processing Pipeline
   2.3 Model Components Deep Dive
   2.4 Training Process
   2.5 Integration with Anomaly Detection
   2.6 Configuration and Usage Examples
   2.7 Model Monitoring and Maintenance
```

### Component Breakdown

#### 2.1 Architecture Overview

**Purpose**: Provide a high-level understanding of the LSTM model architecture

**Content Elements**:
- Visual diagram showing encoder-decoder structure
- Layer-by-layer architecture description
- Input/output tensor specifications
- Hyperparameter overview table

**Diagrams**:
- Mermaid diagram showing LSTM architecture flow
- Attention mechanism visualization

#### 2.2 Data Flow and Processing Pipeline

**Purpose**: Explain how data moves through the LSTM model

**Content Elements**:
- Sliding window construction from raw metrics
- Data preprocessing and normalization steps
- Sequence diagram showing data transformation
- Buffer management explanation

**Diagrams**:
- Mermaid sequence diagram for data flow
- Visual representation of sliding window mechanism

#### 2.3 Model Components Deep Dive

**Purpose**: Detailed technical explanation of each model component

**Content Elements**:

**Bidirectional LSTM Layer**:
- Forward and backward pass explanation
- Hidden state dimensions and calculations
- Dropout mechanism
- Mathematical formulation

**Multi-Head Attention**:
- Attention mechanism overview
- Query, key, value computation
- Multi-head parallel processing
- Residual connections and layer normalization

**Output Layers**:
- Fully connected layers structure
- Activation functions (ReLU)
- Dropout for regularization
- Reconstruction output format

**Latent Space**:
- Dimensionality reduction purpose
- Learned representations
- Relationship to anomaly detection

#### 2.4 Training Process

**Purpose**: Document how to train and retrain the LSTM model

**Content Elements**:
- Loss function (MSE) explanation
- Optimizer configuration (Adam)
- Training data format requirements
- Validation strategy
- Early stopping mechanism
- Checkpoint management
- Hyperparameter tuning guidelines

**Code Examples**:
- Model instantiation
- Training loop example
- Loading from checkpoint

#### 2.5 Integration with Anomaly Detection

**Purpose**: Explain how LSTM fits into the broader anomaly detection system

**Content Elements**:
- Reconstruction error calculation
- Anomaly score generation
- Score combination with graph-based analysis (alpha weighting)
- Adaptive threshold interaction
- Seasonality handling
- Confidence scoring mechanism
- Anomaly streak tracking

**Diagrams**:
- Mermaid diagram showing integration points
- Score combination formula visualization

#### 2.6 Configuration and Usage Examples

**Purpose**: Provide practical examples for users

**Content Elements**:
- Configuration file structure
- Hyperparameter descriptions and defaults
- Code examples for:
  - Model initialization
  - Inference on new data
  - Interpreting outputs
  - Accessing attention weights
- Common configuration patterns

**Code Snippets**:
- Python code for model setup
- YAML configuration examples
- Inference examples with output interpretation

#### 2.7 Model Monitoring and Maintenance

**Purpose**: Document operational aspects of the LSTM model

**Content Elements**:
- Model drift detection mechanisms
- Performance metrics tracking
- Automatic retraining workflow
- Rollback procedures
- Model versioning strategy
- Manual retraining triggers
- Troubleshooting common issues

**Diagrams**:
- Mermaid flowchart for retraining workflow
- Model lifecycle diagram

## Components and Interfaces

### File Modifications

**Primary File**: `docs/ML_MODELS_MONITORING_GUIDE.md`
- Location: Section 2 (currently empty)
- Append comprehensive LSTM documentation

### Code References

The documentation will reference and explain code from:

1. **src/dos/core/anomaly_detector.py**
   - `LSTMTemporalModel` class (lines 8-80)
   - `AnomalyDetector` class (lines 83-400+)
   - Key methods: `forward()`, `detect()`, `_update_statistics()`

2. **src/dos/modeling/models/lstm_autoencoder.py**
   - `LSTMAutoencoder` class
   - Encoder/decoder architecture
   - Anomaly score computation

3. **src/dos/modeling/trainer.py**
   - `ModelTrainer` class
   - Training loop implementation
   - Checkpoint management

4. **src/dos/core/analyzer.py**
   - Integration with `DependencyGraphAnalyzer`
   - Score combination logic

### Diagram Specifications

#### Architecture Diagram
```mermaid
graph TB
    A[Input Metrics<br/>batch_size × seq_len × input_dim] --> B[Bidirectional LSTM<br/>hidden_dim=64, layers=2]
    B --> C[LSTM Output<br/>batch_size × seq_len × hidden_dim]
    C --> D[Multi-Head Attention<br/>num_heads=4]
    D --> E[Attention Output<br/>batch_size × seq_len × hidden_dim]
    C --> F[Residual Connection]
    E --> F
    F --> G[Layer Normalization]
    G --> H[Fully Connected Layers<br/>hidden_dim → hidden_dim/2 → input_dim]
    H --> I[Reconstruction Output<br/>batch_size × seq_len × input_dim]
    I --> J[Reconstruction Error<br/>MSE between input and output]
    J --> K[Anomaly Score]
```

#### Data Flow Diagram
```mermaid
sequenceDiagram
    participant M as Metrics Source
    participant B as Metrics Buffer
    participant P as Preprocessor
    participant L as LSTM Model
    participant D as Detector
    
    M->>B: Push new metrics
    B->>B: Maintain sliding window
    B->>P: Extract window sequence
    P->>P: Normalize data
    P->>P: Remove seasonality
    P->>L: Tensor [1, window_size, features]
    L->>L: Bidirectional LSTM pass
    L->>L: Multi-head attention
    L->>L: Fully connected layers
    L->>D: Reconstruction + Forecast
    D->>D: Calculate reconstruction error
    D->>D: Combine with graph scores
    D->>D: Apply adaptive threshold
    D->>D: Return anomaly detection results
```

## Data Models

### Configuration Schema

```yaml
lstm_model:
  input_dim: 10              # Number of input features
  hidden_dim: 64             # LSTM hidden dimension
  num_layers: 2              # Number of LSTM layers
  dropout: 0.2               # Dropout rate
  num_heads: 4               # Number of attention heads
  forecast_steps: 1          # Number of steps to forecast
  window_size: 60            # Sliding window size
  alpha: 0.7                 # Weight for temporal vs graph scores
  min_anomaly_duration: 3    # Minimum consecutive anomalies
  confidence_decay: 0.9      # Confidence score decay factor
  seasonality_periods:       # Seasonality periods to consider
    - 24                     # Daily (hours)
    - 168                    # Weekly (hours)
```

### Input/Output Specifications

**Input Tensor**:
- Shape: `[batch_size, seq_len, input_dim]`
- Type: `torch.FloatTensor`
- Description: Sequence of metric values over time

**Output Dictionary**:
```python
{
    'scores': np.ndarray,              # Combined anomaly scores
    'thresholds': Dict[str, float],    # Adaptive thresholds
    'is_anomaly': np.ndarray,          # Boolean anomaly flags
    'confidence': np.ndarray,          # Confidence scores
    'reconstruction_error': np.ndarray, # Raw reconstruction errors
    'forecast': np.ndarray,            # Forecasted values
    'seasonal': np.ndarray,            # Seasonal components
    'trend': np.ndarray                # Trend components
}
```

## Error Handling

### Documentation Coverage

The documentation will address common error scenarios:

1. **Insufficient Data**: Behavior when buffer size < window_size
2. **NaN/Inf Values**: Handling of invalid metric values
3. **Model Loading Failures**: Checkpoint corruption or version mismatch
4. **Memory Issues**: Large batch sizes or long sequences
5. **Training Failures**: Convergence issues, gradient explosions

### Troubleshooting Section

Include a troubleshooting table:

| Issue | Symptoms | Solution |
|-------|----------|----------|
| High false positive rate | Too many anomaly alerts | Adjust alpha parameter, increase min_anomaly_duration |
| Missed anomalies | Known issues not detected | Decrease threshold, check seasonality configuration |
| Slow inference | High latency in detection | Reduce window_size, optimize batch processing |
| Training instability | Loss oscillations | Reduce learning rate, increase dropout |
| Memory errors | OOM during training | Reduce batch_size, decrease hidden_dim |

## Testing Strategy

### Documentation Validation

The documentation will be validated through:

1. **Code Example Testing**: All code snippets must be executable
2. **Diagram Accuracy**: Diagrams must match actual implementation
3. **Technical Review**: Review by ML engineers and data scientists
4. **User Testing**: Feedback from operators and developers

### Example Test Cases

Include working examples that demonstrate:

1. **Basic Usage**: Simple anomaly detection on synthetic data
2. **Custom Configuration**: Modified hyperparameters for specific use case
3. **Integration**: Using LSTM within full anomaly detection pipeline
4. **Retraining**: Loading data and retraining the model
5. **Attention Visualization**: Extracting and plotting attention weights

## Implementation Notes

### Writing Style Guidelines

- Use clear, technical language appropriate for ML engineers
- Include mathematical formulations where relevant
- Provide both conceptual explanations and implementation details
- Use consistent terminology matching the codebase
- Include cross-references to related sections

### Code Example Standards

- All examples must be complete and runnable
- Include necessary imports
- Use realistic parameter values
- Add comments explaining key steps
- Show expected output format

### Diagram Standards

- Use Mermaid for all diagrams (consistency with existing docs)
- Include clear labels and legends
- Use consistent color scheme
- Keep diagrams focused and uncluttered
- Provide text descriptions for accessibility

## Dependencies

### Documentation Dependencies

- Existing file: `docs/ML_MODELS_MONITORING_GUIDE.md`
- Code references: Multiple files in `src/dos/`
- Related docs: `ML_MODELS_EXPLAINED.md`, `docs/MODEL_TRAINING_GUIDE.md`

### External References

- LSTM paper: Hochreiter & Schmidhuber (1997)
- Attention mechanism: Vaswani et al. (2017)
- Bidirectional RNNs: Schuster & Paliwal (1997)
- PyTorch documentation for nn.LSTM and nn.MultiheadAttention

## Success Criteria

The documentation will be considered complete when:

1. All 7 subsections are written with appropriate depth
2. All diagrams are created and integrated
3. All code examples are tested and working
4. Technical accuracy is verified against implementation
5. Readability is confirmed through peer review
6. All requirements from requirements.md are addressed
7. Documentation integrates seamlessly with existing guide
