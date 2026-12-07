# 🧠 DOS Model Training Guide

Complete guide to training and running machine learning models in Dependency Ops Sentinel.

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Training Models](#training-models)
4. [Using Trained Models](#using-trained-models)
5. [Advanced Training](#advanced-training)
6. [Model Zoo](#model-zoo)

---

## 🎯 Overview

DOS includes several ML models for anomaly detection and root cause analysis:

- **LSTM Autoencoder**: Time series anomaly detection
- **Transformer**: Attention-based sequence modeling
- **Graph Neural Networks**: Dependency graph analysis
- **Temporal Analyzer**: LSTM with attention for temporal patterns

---

## 🧭 Training the core analyzer (used by the API)

`DependencyGraphAnalyzer` (Algorithm 1) is the model the API uses. Train it on simulated incidents and save a checkpoint where the API looks for it:

```bash
python scripts/train_analyzer.py            # ~1 minute on a laptop CPU
# -> models/anomaly_detection.pt
```

The API loads `ml_models.anomaly_detection.model_path` (default `models/anomaly_detection.pt`) at startup; `GET /health` reports `"model_trained": true` once it has.

**How it works** (`src/dos_sentinel/core/training.py`):

- **Data:** `MicroserviceSimulator` runs a system of `--services` services and records `rps`, `error_rate`, `latency_ms`, `cpu_usage` and `memory_usage` every 15 simulated seconds. The label is whether each service is in an incident at that step. Training and evaluation use **different seeds**, so the model is tested on a dependency graph and incident history it never saw.
- **Model input:** the last `--window` snapshots of every service, normalized with statistics stored in the checkpoint, plus the dependency graph.
- **Objective:** per-service binary cross-entropy on `alpha · temporal + (1 − alpha) · graph` logits, weighted for class imbalance.
- **Checkpoint:** weights, normalization, model shape, feature order, the training graph and the held-out metrics.

**Reference result** (defaults: 20 services, 3,000 training steps, 5 epochs, seed 1; tested on seed 2):

| | Precision | Recall | F1 | AUROC |
|---|---|---|---|---|
| Untrained | 0.903 | 0.046 | 0.088 | 0.711 |
| Trained | 0.980 | 0.942 | 0.961 | 0.992 |

**Limitations: read before quoting these numbers.** They measure detection on *simulated* data, where incidents cause large, clean metric shifts. They are not evidence of real-world performance. Evaluating on recorded incidents from real systems or public benchmark datasets is future work.

Useful options: `--services`, `--steps`, `--epochs`, `--window`, `--hidden`, `--train-seed`, `--test-seed`, `--out`. Run `python scripts/train_analyzer.py --help` to see them all.

### Analyze a snapshot through the API

With the API running (and a trained model in `models/`), send the current metrics of every service plus the dependency edges once per scrape interval:

```bash
curl -s -X POST http://localhost:8000/analyze -H 'Content-Type: application/json' -d '{
  "metrics": {
    "gateway":  {"rps": 950, "error_rate": 0.01, "latency_ms": 40,  "cpu_usage": 35, "memory_usage": 40},
    "orders":   {"rps": 120, "error_rate": 0.18, "latency_ms": 900, "cpu_usage": 92, "memory_usage": 71},
    "payments": {"rps": 110, "error_rate": 0.02, "latency_ms": 80,  "cpu_usage": 40, "memory_usage": 50}
  },
  "edges": [["gateway", "orders"], ["orders", "payments"]]
}'
```

The response contains:

- `services`: each service's `anomaly_score` (a probability from 0 to 1) and `is_anomaly`.
- `root_causes`: ranked by service name.
- `severity` and `recommendations`.
- `model_trained` and `warming_up` flags.

Things to know:

- **History matters.** Each distinct graph (set of services and edges) keeps its own sliding window, so the first ~10 snapshots return `warming_up: true` and flag nothing.
- **Flagging rule:** a service is flagged when its probability is above both the adaptive threshold and `ml_models.analyzer.min_anomaly_score` (default 0.5).
- **Units** must match training: `error_rate` 0–1, `cpu_usage`/`memory_usage` in percent, `latency_ms` in milliseconds.
- **The model only knows the simulator.** It was trained on simulated services, whose traffic levels and latencies won't match yours. Expect false alarms on real systems until you retrain on your own metrics (see #18 for Prometheus ingestion).
- **Persistent problems become the baseline.** The threshold adapts to recent history, so a service that has been degraded since the first snapshot gets treated as normal for that graph.
- `root_causes` lists only flagged services, ranked by Algorithm 2's score.
- With `AUTH_ENABLED=true`, send `X-API-Key`.

The rest of this guide covers the separate, **experimental** training stack in `src/dos_sentinel/modeling/` (LSTM autoencoder, TCN, Transformer), which the API does not use.

---

## 🚀 Quick Start

### Step 1: Install ML Dependencies

```bash
pip install torch torchvision tensorboard
```

### Step 2: Run Example Training

```bash
cd examples/modeling
python train_example.py
```

This trains an LSTM autoencoder on synthetic data.

---

## 🏋️ Training Models

### Option 1: Using the Training Script (Easiest)

```bash
# Navigate to examples
cd examples/modeling

# Run training with default config
python train_example.py
```

**What happens:**
- Generates 1000 samples of synthetic time series data
- Trains LSTM autoencoder for 100 epochs
- Saves best model to `checkpoints/best_model.pt`
- Logs metrics to TensorBoard

### Option 2: Custom Training Script

Create `my_training.py`:

```python
import numpy as np
import torch
from dos_sentinel.modeling import (
    LSTMAutoencoder,
    ModelConfig,
    TrainingConfig,
    DOSDataset,
    train_model
)

# 1. Prepare your data
# Shape: (num_samples, sequence_length, num_features)
data = np.random.randn(1000, 32, 10)

# 2. Create dataset
dataset = DOSDataset(data, window_size=32, stride=1)

# 3. Configure model
model_config = {
    'input_dim': 10,
    'hidden_dims': [64, 32, 16],
    'latent_dim': 8,
    'num_layers': 2,
    'dropout': 0.1
}

# 4. Initialize model
model = LSTMAutoencoder(model_config)

# 5. Configure training
training_config = TrainingConfig(
    epochs=100,
    batch_size=32,
    learning_rate=0.001,
    device='cuda' if torch.cuda.is_available() else 'cpu',
    checkpoint_dir='./checkpoints',
    log_dir='./logs'
)

# 6. Train
trained_model, history = train_model(model, dataset, training_config)

# 7. Save model
trained_model.save('my_model.pt')
```

Run it:
```bash
python my_training.py
```

### Option 3: Using Real Data

```python
import pandas as pd
import numpy as np
from dos_sentinel.modeling import DOSDataset, train_model, LSTMAutoencoder

# Load your metrics data
df = pd.read_csv('metrics.csv')

# Prepare data (example: CPU, memory, latency, error_rate)
features = ['cpu_usage', 'memory_usage', 'latency_ms', 'error_rate']
data = df[features].values

# Reshape to sequences
seq_len = 60  # 60 time steps
num_samples = len(data) // seq_len
data = data[:num_samples * seq_len].reshape(num_samples, seq_len, len(features))

# Create dataset
dataset = DOSDataset(data, window_size=seq_len)

# Train model
model = LSTMAutoencoder({'input_dim': len(features), 'hidden_dims': [64, 32]})
trained_model, history = train_model(model, dataset, training_config)
```

---

## 📊 Monitoring Training

### View TensorBoard

```bash
# Start TensorBoard
tensorboard --logdir=logs

# Open browser to http://localhost:6006
```

You'll see:
- Training/validation loss curves
- Learning rate schedule
- Model gradients
- Custom metrics

### Training Output

```
Epoch 1/100
Training: 100%|████████| 25/25 [00:02<00:00, 10.23it/s]
Validation: 100%|████████| 6/6 [00:00<00:00, 25.11it/s]
Train Loss: 0.245123, Val Loss: 0.198765

Epoch 2/100
Training: 100%|████████| 25/25 [00:02<00:00, 10.45it/s]
Validation: 100%|████████| 6/6 [00:00<00:00, 26.32it/s]
Train Loss: 0.187654, Val Loss: 0.165432
```

---

## 🎯 Using Trained Models

### Load and Use Model

```python
import torch
from dos_sentinel.modeling import LSTMAutoencoder

# Load trained model
model = LSTMAutoencoder.load('checkpoints/best_model.pt')
model.eval()

# Prepare input data
# Shape: (batch_size, sequence_length, num_features)
input_data = torch.randn(1, 32, 10)

# Get predictions
with torch.no_grad():
    output = model(input_data)
    reconstructed = output['reconstructed']
    latent = output['latent']

# Calculate anomaly score (reconstruction error)
mse = torch.mean((input_data - reconstructed) ** 2)
anomaly_score = mse.item()

print(f"Anomaly Score: {anomaly_score:.4f}")
```

### Integrate with API

```python
# In src/dos_sentinel/api/app.py
from dos_sentinel.modeling import LSTMAutoencoder

# Load model at startup
anomaly_model = LSTMAutoencoder.load('models/anomaly_detection.pt')
anomaly_model.eval()

@app.post("/detect-anomaly")
async def detect_anomaly(metrics: MetricsRequest):
    # Prepare data
    data = prepare_metrics(metrics)

    # Run inference
    with torch.no_grad():
        output = anomaly_model(data)
        score = calculate_anomaly_score(data, output)

    return {"anomaly_score": score}
```

---

## 🔬 Advanced Training

### Distributed Training (Multi-GPU)

```bash
# Train on 4 GPUs
torchrun --nproc_per_node=4 -m dos_sentinel.modeling.distributed \
    --config configs/lstm_config.yaml \
    --data-dir /path/to/data
```

### Mixed Precision Training

```python
from torch.cuda.amp import autocast, GradScaler

scaler = GradScaler()

for batch in train_loader:
    with autocast():
        output = model(batch)
        loss = criterion(output, batch)

    scaler.scale(loss).backward()
    scaler.step(optimizer)
    scaler.update()
```

### Custom Loss Functions

```python
class CustomLoss(nn.Module):
    def __init__(self):
        super().__init__()
        self.mse = nn.MSELoss()

    def forward(self, pred, target):
        # Reconstruction loss
        recon_loss = self.mse(pred, target)

        # Add custom penalty
        penalty = torch.mean(torch.abs(pred - target))

        return recon_loss + 0.1 * penalty

# Use in training
criterion = CustomLoss()
```

---

## 🏛️ Model Zoo

### 1. LSTM Autoencoder

**Use Case:** Time series anomaly detection

```python
from dos_sentinel.modeling import LSTMAutoencoder

model = LSTMAutoencoder({
    'input_dim': 10,
    'hidden_dims': [64, 32, 16],
    'latent_dim': 8,
    'num_layers': 2,
    'dropout': 0.1
})
```

**Architecture:**
- Encoder: LSTM layers → Latent representation
- Decoder: LSTM layers → Reconstructed sequence
- Loss: MSE between input and reconstruction

### 2. Transformer Model

**Use Case:** Long-range dependencies

```python
from dos_sentinel.modeling import TransformerModel

model = TransformerModel({
    'input_dim': 10,
    'd_model': 128,
    'nhead': 8,
    'num_layers': 6,
    'dim_feedforward': 512
})
```

### 3. Graph Neural Network

**Use Case:** Dependency graph analysis

```python
from dos_sentinel.core.graph_models import SpecializedGATv2

model = SpecializedGATv2(
    in_channels=10,
    hidden_channels=32,
    out_channels=64,
    num_heads=4
)
```

### 4. Temporal Analyzer

**Use Case:** Temporal pattern detection

```python
from dos_sentinel.core.analyzer import TemporalAnalyzer

model = TemporalAnalyzer(
    input_dim=10,
    hidden_dim=128,
    num_layers=2
)
```

---

## 📁 Data Format

### Input Data Format

```python
# Shape: (num_samples, sequence_length, num_features)
data = np.array([
    [[0.35, 0.45, 50, 0.01],  # Sample 1, timestep 1
     [0.36, 0.46, 52, 0.01],  # Sample 1, timestep 2
     ...],
    [[0.40, 0.50, 55, 0.02],  # Sample 2, timestep 1
     [0.41, 0.51, 57, 0.02],  # Sample 2, timestep 2
     ...],
])
```

### Feature Examples

Common features for monitoring:
- `cpu_usage`: 0.0 to 1.0
- `memory_usage`: 0.0 to 1.0
- `latency_ms`: milliseconds
- `error_rate`: 0.0 to 1.0
- `request_rate`: requests per second
- `network_io`: bytes per second

---

## 🎛️ Configuration

### Model Config

```yaml
model:
  model_type: "lstm_autoencoder"
  input_dim: 10
  hidden_dims: [64, 32, 16]
  latent_dim: 8
  num_layers: 2
  dropout: 0.1
```

### Training Config

```yaml
training:
  epochs: 100
  batch_size: 32
  learning_rate: 0.001
  weight_decay: 0.0001
  early_stopping_patience: 10
  save_interval: 10
  device: "cuda"
  checkpoint_dir: "./checkpoints"
  log_dir: "./logs"
```

---

## 🔍 Troubleshooting

### CUDA Out of Memory

```python
# Reduce batch size
training_config.batch_size = 16

# Or use gradient accumulation
for i, batch in enumerate(train_loader):
    loss = model(batch)
    loss = loss / accumulation_steps
    loss.backward()

    if (i + 1) % accumulation_steps == 0:
        optimizer.step()
        optimizer.zero_grad()
```

### Model Not Learning

- Check learning rate (try 1e-4 to 1e-2)
- Verify data normalization
- Check for NaN values in data
- Increase model capacity
- Add more training data

### Overfitting

- Increase dropout rate
- Add weight decay
- Use early stopping
- Reduce model size
- Add more training data

---

## 📚 Additional Resources

- [PyTorch Documentation](https://pytorch.org/docs/)
- [TensorBoard Guide](https://www.tensorflow.org/tensorboard)
- [Model Architecture Details](../src/dos_sentinel/modeling/README.md)

---

## ✅ Quick Reference

```bash
# Train model
python examples/modeling/train_example.py

# View training progress
tensorboard --logdir=logs

# Load trained model
model = LSTMAutoencoder.load('checkpoints/best_model.pt')

# Run inference
output = model(input_data)
```

---

**Happy Training! 🚀**
