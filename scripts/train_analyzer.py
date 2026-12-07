#!/usr/bin/env python3
"""
Train DependencyGraphAnalyzer on simulated incidents and save a checkpoint.

The API loads the checkpoint from ``ml_models.anomaly_detection.model_path``
(default ``models/anomaly_detection.pt``) at startup.

Examples:
    python scripts/train_analyzer.py
    python scripts/train_analyzer.py --services 30 --steps 6000 --epochs 8
"""

import argparse
import json
import logging
import time

from dos_sentinel.core.training import (
    build_analyzer,
    evaluate,
    generate_dataset,
    save_checkpoint,
    train_analyzer,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--services", type=int, default=20, help="services in the simulation")
    parser.add_argument("--steps", type=int, default=3000, help="training time steps")
    parser.add_argument("--test-steps", type=int, default=1000, help="evaluation time steps")
    parser.add_argument("--window", type=int, default=12, help="history window per prediction")
    parser.add_argument("--hidden", type=int, default=32, help="hidden dimension")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--train-seed", type=int, default=1)
    parser.add_argument("--test-seed", type=int, default=2, help="different seed = unseen graph")
    parser.add_argument("--out", default="models/anomaly_detection.pt")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    started = time.time()
    print(
        f"Simulating {args.services} services: train seed {args.train_seed}, "
        f"test seed {args.test_seed}"
    )
    train = generate_dataset(args.services, args.steps, seed=args.train_seed)
    test = generate_dataset(args.services, args.test_steps, seed=args.test_seed)
    print(f"  incident rate: train {train.positive_rate:.1%}, test {test.positive_rate:.1%}")

    analyzer = build_analyzer(train, window_size=args.window, hidden_dim=args.hidden)
    baseline = evaluate(analyzer, test)
    train_analyzer(analyzer, train, epochs=args.epochs, lr=args.lr)
    metrics = evaluate(analyzer, test)

    print("\nHeld-out evaluation (per service, per time step):")
    print(f"  {'metric':<10}{'untrained':>12}{'trained':>12}")
    for key in ("precision", "recall", "f1", "auroc"):
        print(f"  {key:<10}{baseline[key]:>12.3f}{metrics[key]:>12.3f}")

    path = save_checkpoint(analyzer, args.out, train, metrics)
    print(f"\nSaved {path} in {time.time() - started:.0f}s")
    print(json.dumps({k: round(v, 4) for k, v in metrics.items()}))


if __name__ == "__main__":
    main()
