from __future__ import annotations

from dataclasses import replace

from build.poema import Poema

STATUS_VALIDOS = {"liberado", "em-breve", "fora"}
DESCARTADOS = {"qual amor", "a morte"}


def publicaveis(poemas: list[Poema]) -> list[Poema]:
    return [p for p in poemas if p.status == "liberado"]


def em_breve(poemas: list[Poema]) -> list[Poema]:
    return [replace(p, estrofes=[]) for p in poemas if p.status == "em-breve"]


def validar(poemas: list[Poema]) -> None:
    for p in poemas:
        if p.status not in STATUS_VALIDOS:
            raise ValueError(f"status inválido em '{p.titulo}': {p.status}")
        if p.titulo.strip().lower() in DESCARTADOS:
            raise ValueError(f"Descartado não pode entrar no site: {p.titulo}")
        if "mendes" in p.assinatura.lower():
            raise ValueError(f"'Mendes' na assinatura de '{p.titulo}'")
        versos = [v for e in p.estrofes for v in e] + list(p.epigrafe)
        for verso in versos:
            if "[epígrafe" in verso.lower():
                raise ValueError(f"epígrafe pendente em '{p.titulo}'")
