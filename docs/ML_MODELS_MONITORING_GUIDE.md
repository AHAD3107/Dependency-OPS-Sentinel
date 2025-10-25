# ML Models for Signaling and Monitoring - Complete Guide

## Overview

This system uses multiple ML models working together to provide intelligent anomaly detection, root cause analysis, and automated remediation. The models continuously monitor system metrics, detect anomalies, identify root causes, and trigger appropriate alerts and remediation actions.

## System Architecture Flow

```mermaid
graph TB
    subgraph "Data Ingestion Layer"
        A[Data Sources] --> B[Data Ingestor]
        A1[Kubernetes Metrics] --> B
        A2[Cloud Metrics] --> B
        A3[Application Logs] --> B
    end
    
    subgraph "ML Processing Pipeline"
        B --> C[Metrics Buffer]
        C --> D[Anomaly Detector]
        C --> E[Dependency Graph Analyzer]
        
        D --> D1[LSTM Temporal Model]
        D --> D2[Seasonality Handler]
        D --> D3[Adaptive Thresholds]
        
        E --> E1[Graph Attention Network]
        E --> E2[Temporal Analyzer]
        E --> E3[PC Algorithm - Causal Discovery]
    end
    
    subgraph "Analysis & Decision Layer"
        D1 --> F[Combined Anomaly Scores]
        D2 --> F
        E1 --> F
        E2 --> F
        
        F --> G{Anomaly Detected?}
        G -->|Yes| H[Root Cause Analysis]
        G -->|No| C
        
        H --> I[Impact Analyzer]
        I --> J[Severity Classification]
    end
    
    subgraph "Action Layer"
        J --> K[Alert Manager]
        J --> L[Remediation Manager]
        
        K --> K1[Deduplication]
        K --> K2[Suppression Rules]
        K --> K3[Notification Channels]
        
        L --> L1[Execute Actions]
        L --> L2[Verify Success]
        L --> L3[Rollback on Failure]
    end
    
    subgraph "Model Monitoring"
        M[Model Monitor] --> M1[Drift Detection]
        M1 --> M2{Drift Detected?}
        M2 -->|Yes| M3[Auto Retrain]
        M2 -->|No| M4[Track Metrics]
        M3 --> M5[Validate New Model]
        M5 --> M6{Score > Threshold?}
        M6 -->|Yes| M7[Deploy New Model]
        M6 -->|No| M8[Rollback to Backup]
    end
    
    F -.-> M
    
    style D fill:#e1f5ff
    style E fill:#e1f5ff
    style M fill:#ffe1f5
    style K fill:#f5ffe1
    style L fill:#f5ffe1
```

## Detailed Component Flows

### 1. Real-Time Anomaly Detection Flow

```mermaid
sequenceDiagram
    participant DI as Data Ingestor
    participant MB as Metrics Buffer
    participant AD as Anomaly Detector
    participant LSTM as LSTM Model
    participant GAT as Graph Attention
    participant TH as Adaptive Threshold
    participant AM as Alert Manager
    
    DI->>MB: Push new metrics
    MB->>AD: Sliding window data
    
    par Temporal Analysis
        AD->>LSTM: Time series data
        LSTM->>LSTM: Bidirectional LSTM
        LSTM->>LSTM: Multi-head Attention
        LSTM->>AD: Temporal scores
    and Graph Analysis
        AD->>GAT: Node features + edges
        GAT->>GAT: Graph convolution
        GAT->>AD: Graph scores
    end
    
    AD->>AD: Combine scores (α*temporal + (1-α)*graph)
    AD->>TH: Get adaptive threshold
    TH->>TH: Consider time of day, history
    TH->>AD: Dynamic threshold
    
    AD->>AD: Compare scores vs threshold
    
    alt Anomaly Detected
        AD->>AM: Trigger alert
        AM->>AM: Deduplicate & suppress
        AM->>AM: Notify channels
    else No Anomaly
        AD->>MB: Continue monitoring
    end
```

### 2. LSTM Temporal Model - How It Works

