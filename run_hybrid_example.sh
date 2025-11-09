#!/bin/bash
# Hybrid Mode Example - Linux/Mac Shell Script
# Stage 1: Local model (Ollama) scores all stocks
# Stage 2: Online models (DeepSeek/Qwen) refine top 20

echo "========================================"
echo "Hybrid Mode Backtest Example"
echo "========================================"
echo ""
echo "Stage 1: Local model + RAG (all stocks)"
echo "Stage 2: Online models (top 20 only)"
echo ""
echo "Make sure Ollama is running:"
echo "  ollama serve"
echo ""
read -p "Press Enter to continue..."

python -m src.cli.main hybrid-backtest "少妇战法" 2024-09-01 \
  --days 30 \
  --limit 20 \
  --top-n 10 \
  --output-file hybrid_results.json

echo ""
echo "========================================"
echo "Done! Results saved to hybrid_results.json"
echo "========================================"
