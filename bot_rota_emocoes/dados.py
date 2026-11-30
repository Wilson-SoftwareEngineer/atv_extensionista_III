"""Carrega os roteiros prontos (dados/roteiros.json) uma única vez na inicialização."""
import json
from pathlib import Path

with open(Path(__file__).parent / "dados" / "roteiros.json", encoding="utf-8") as arquivo:
    ROTEIROS = json.load(arquivo)
