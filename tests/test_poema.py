from pathlib import Path

import pytest

from build.poema import Poema, carregar, slugify


def escrever(pasta: Path, nome: str, texto: str):
    (pasta / nome).write_text(texto, encoding="utf-8")


def test_slug_remove_acentos_e_pontuacao():
    assert slugify("Se eu morrer cedo?") == "se-eu-morrer-cedo"
    assert slugify("10h58m55") == "10h58m55"
    assert slugify("Cansei de noites efêmeras (doido que sou)") == "cansei-de-noites-efemeras-doido-que-sou"


def test_estrofes_separadas_por_linha_em_branco(tmp_path):
    escrever(tmp_path, "a.md", "---\ntitulo: A\nparte: 1\nordem: 1\nstatus: liberado\n---\nverso 1\nverso 2\n\nverso 3\n")
    p = carregar(tmp_path)[0]
    assert p.estrofes == [["verso 1", "verso 2"], ["verso 3"]]


@pytest.mark.parametrize(
    "ano,esperado",
    [
        (None, "Allan Julianelli"),
        ("1998", "Allan Julianelli – 1998"),
        ("abril de qualquer ano", "Allan Julianelli – abril de qualquer ano"),
    ],
)
def test_assinatura(ano, esperado):
    p = Poema(titulo="X", slug="x", parte=1, ordem=1, ano=ano, status="liberado", estrofes=[["a"]])
    assert p.assinatura == esperado


def test_slugs_duplicados_levantam_erro(tmp_path):
    for nome in ("a.md", "b.md"):
        escrever(tmp_path, nome, "---\ntitulo: Igual\nparte: 1\nordem: 1\nstatus: liberado\n---\nv\n")
    with pytest.raises(ValueError, match="slug"):
        carregar(tmp_path)


def test_ordenado_por_parte_e_ordem(tmp_path):
    escrever(tmp_path, "a.md", "---\ntitulo: B\nparte: 2\nordem: 1\nstatus: liberado\n---\nv\n")
    escrever(tmp_path, "b.md", "---\ntitulo: A\nparte: 1\nordem: 5\nstatus: liberado\n---\nv\n")
    assert [p.titulo for p in carregar(tmp_path)] == ["A", "B"]
