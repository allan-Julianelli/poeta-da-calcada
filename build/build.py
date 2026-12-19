from __future__ import annotations

import os
import shutil
import sys
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from build.poema import Poema, carregar
from build.regras import em_breve, publicaveis, validar

RAIZ = Path(__file__).resolve().parent.parent
NOMES_PARTES = {
    0: "Abertura",
    1: "O amor que chega",
    2: "Desejo",
    3: "Ausência e saudade",
    4: "Rupturas e desamor",
    5: "Sombra, ironia e inquietação",
    6: "O tempo, a morte e a memória",
    7: "O ofício",
    8: "Fecho",
}


def poema_do_dia(poemas: list[Poema], hoje: date) -> Poema | None:
    liberados = publicaveis(poemas)
    if not liberados:
        return None
    return liberados[hoje.toordinal() % len(liberados)]


def _texto(arquivo: Path) -> list[str]:
    if not arquivo.exists():
        return []
    return [b.strip() for b in arquivo.read_text(encoding="utf-8").split("\n\n") if b.strip()]


def construir(conteudo: Path, saida: Path, hoje: date, base: str = "") -> None:
    conteudo, saida = Path(conteudo), Path(saida)
    todos = carregar(conteudo / "Poemas")
    validar(todos)
    liberados = publicaveis(todos)

    if saida.exists():
        shutil.rmtree(saida)
    saida.mkdir(parents=True)
    shutil.copytree(RAIZ / "static", saida / "static")

    env = Environment(
        loader=FileSystemLoader(RAIZ / "templates"),
        autoescape=select_autoescape(["html"]),
    )
    ctx = {"base": base, "nomes_partes": NOMES_PARTES}

    def escrever(caminho: str, modelo: str, **dados):
        destino = saida / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(env.get_template(modelo).render(**ctx, **dados), encoding="utf-8")

    escrever("index.html", "entrada.html", poema=poema_do_dia(todos, hoje))

    partes = {}
    for p in sorted(todos, key=lambda p: (p.parte, p.ordem)):
        if p.status == "fora":
            continue
        partes.setdefault(p.parte, []).append(
            p if p.status == "liberado" else em_breve([p])[0]
        )
    escrever("poemas/index.html", "indice.html", partes=partes)

    for i, p in enumerate(liberados):
        escrever(
            f"poemas/{p.slug}/index.html",
            "poema.html",
            poema=p,
            anterior=liberados[i - 1] if i > 0 else None,
            proximo=liberados[i + 1] if i < len(liberados) - 1 else None,
        )

    escrever("sobre/index.html", "sobre.html", paragrafos=_texto(conteudo / "sobre.md"))
    escrever("livro/index.html", "livro.html", paragrafos=_texto(conteudo / "livro.md"))


if __name__ == "__main__":
    construir(
        RAIZ / "conteudo",
        RAIZ / "dist",
        date.today(),
        base=os.environ.get("SITE_BASE", ""),
    )
    print("dist/ gerado", file=sys.stderr)
