"""Cria o .env a partir do .env.example com uma senha aleatória. Não sobrescreve."""
import secrets
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
destino = RAIZ / ".env"

if destino.exists():
    print(".env já existe; nada foi alterado")
else:
    modelo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    destino.write_text(modelo.replace("troque-esta-senha", secrets.token_urlsafe(24)), encoding="utf-8")
    print(".env criado")
