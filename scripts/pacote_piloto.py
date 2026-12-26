"""Gera um ZIP reprodutível apenas com os arquivos públicos do piloto em HEAD."""

import argparse
import hashlib
import io
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo

RAIZ = Path(__file__).resolve().parents[1]
PUBLICOS = ("index.html", "style.css", "app.js", "demo.js")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=RAIZ)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    if git("status", "--porcelain", "--", "piloto"):
        parser.error("Há mudanças em piloto/. Revise e registre antes de empacotar.")
    revisao = git("rev-parse", "HEAD").decode().strip()
    pacote = io.BytesIO()
    with ZipFile(pacote, "w") as arquivo:
        for nome in PUBLICOS:
            info = ZipInfo(nome)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            arquivo.writestr(info, git("show", f"{revisao}:piloto/{nome}"))
    dados = pacote.getvalue()
    with args.destino.open("xb") as destino:
        destino.write(dados)
    print("Commit", revisao)
    print("SHA-256", hashlib.sha256(dados).hexdigest(), args.destino)


if __name__ == "__main__":
    main()
