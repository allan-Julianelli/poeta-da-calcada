from __future__ import annotations

import shutil
import sys
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image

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
MAX_VERSOS_DO_DIA = 28


def candidatos_do_dia(poemas: list[Poema]) -> list[Poema]:
    """Poemas liberados, marcados como destaque e curtos o bastante para a página de entrada."""
    return [p for p in publicaveis(poemas) if p.destaque and p.num_versos <= MAX_VERSOS_DO_DIA]


def poema_do_dia(poemas: list[Poema], hoje: date) -> Poema | None:
    candidatos = candidatos_do_dia(poemas)
    if not candidatos:
        return None
    return candidatos[(hoje - date(1970, 1, 1)).days % len(candidatos)]


def _texto(arquivo: Path) -> list[str]:
    if not arquivo.exists():
        return []
    return [b.strip() for b in arquivo.read_text(encoding="utf-8").split("\n\n") if b.strip()]


def construir(conteudo: Path, saida: Path, hoje: date) -> None:
    conteudo, saida = Path(conteudo), Path(saida)
    todos = carregar(conteudo / "Poemas")
    validar(todos)
    liberados = publicaveis(todos)

    if saida.exists():
        shutil.rmtree(saida)
    saida.mkdir(parents=True)
    shutil.copytree(RAIZ / "static", saida / "static")
    shutil.copytree(RAIZ / "img", saida / "img", ignore=shutil.ignore_patterns("originais"))

    env = Environment(loader=FileSystemLoader(RAIZ / "templates"), autoescape=select_autoescape(["html"]))

    def dimensoes(caminho: str) -> tuple[int, int]:
        with Image.open(RAIZ / caminho) as im:
            return im.size

    def tem_imagem(caminho: str) -> bool:
        return (RAIZ / caminho).exists()

    env.globals.update(dimensoes=dimensoes, tem_imagem=tem_imagem, nomes_partes=NOMES_PARTES)

    def escrever(caminho: str, modelo: str, **dados):
        destino = saida / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        base = "../" * caminho.count("/")
        destino.write_text(env.get_template(modelo).render(base=base, **dados), encoding="utf-8")

    candidatos = candidatos_do_dia(todos)
    escrever(
        "index.html",
        "entrada.html",
        poema=poema_do_dia(todos, hoje),
        candidatos=[
            {"t": p.titulo, "u": f"poemas/{p.slug}.html", "e": p.estrofes, "a": p.assinatura}
            for p in candidatos
        ],
        sobre=_texto(conteudo / "sobre.md"),
    )

    partes: dict[int, list[Poema]] = {}
    for p in sorted(todos, key=lambda p: (p.parte, p.ordem)):
        if p.status == "fora":
            continue
        partes.setdefault(p.parte, []).append(p if p.status == "liberado" else em_breve([p])[0])
    escrever("poesias.html", "indice.html", partes=partes)

    for i, p in enumerate(liberados):
        escrever(
            f"poemas/{p.slug}.html",
            "poema.html",
            poema=p,
            anterior=liberados[i - 1] if i > 0 else None,
            proximo=liberados[i + 1] if i < len(liberados) - 1 else None,
        )

    escrever("livro.html", "livro.html", paragrafos=_texto(conteudo / "livro.md"))


if __name__ == "__main__":
    construir(RAIZ / "conteudo", RAIZ / "dist", date.today())
    print("dist/ gerado", file=sys.stderr)
