from pathlib import Path

from build.poema import carregar
from build.regras import validar

PASTA = Path(__file__).resolve().parent.parent / "conteudo" / "Poemas"


def test_conteudo_valido_e_todos_liberados():
    ps = carregar(PASTA)
    validar(ps)
    assert len(ps) == 78
    assert all(p.status == "liberado" for p in ps)


def test_abre_e_fecha_como_o_livro():
    ps = carregar(PASTA)
    assert ps[0].titulo == "Se eu morrer cedo?"
    assert ps[-1].titulo == "Escrevi"
    assert ps[-1].assinatura == "Allan Julianelli – abril de qualquer ano"


def test_partes_e_ordens_unicas():
    ps = carregar(PASTA)
    pares = [(p.parte, p.ordem) for p in ps]
    assert len(pares) == len(set(pares))
