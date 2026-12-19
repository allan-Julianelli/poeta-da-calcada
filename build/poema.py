from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml


def slugify(titulo: str) -> str:
    base = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "-", base.lower()).strip("-")
    return base or "poema"


@dataclass
class Poema:
    titulo: str
    slug: str
    parte: int
    ordem: int
    ano: str | None
    status: str
    estrofes: list[list[str]] = field(default_factory=list)
    epigrafe: list[str] = field(default_factory=list)

    @property
    def assinatura(self) -> str:
        return f"Allan Julianelli – {self.ano}" if self.ano else "Allan Julianelli"


def _ler(arquivo: Path) -> Poema:
    texto = arquivo.read_text(encoding="utf-8")
    _, cabecalho, corpo = texto.split("---\n", 2)
    meta = yaml.safe_load(cabecalho)
    estrofes = [
        [linha for linha in bloco.split("\n") if linha.strip()]
        for bloco in re.split(r"\n\s*\n", corpo.strip())
        if bloco.strip()
    ]
    ano = meta.get("ano")
    return Poema(
        titulo=meta["titulo"],
        slug=meta.get("slug") or slugify(meta["titulo"]),
        parte=int(meta["parte"]),
        ordem=int(meta["ordem"]),
        ano=str(ano) if ano else None,
        status=meta.get("status", "em-breve"),
        estrofes=estrofes,
        epigrafe=[str(x) for x in meta.get("epigrafe", [])],
    )


def carregar(pasta: Path) -> list[Poema]:
    poemas = [_ler(a) for a in sorted(Path(pasta).glob("*.md"))]
    vistos: set[str] = set()
    for p in poemas:
        if p.slug in vistos:
            raise ValueError(f"slug duplicado: {p.slug}")
        vistos.add(p.slug)
    return sorted(poemas, key=lambda p: (p.parte, p.ordem))
