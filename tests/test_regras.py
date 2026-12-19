import pytest

from build.poema import Poema
from build.regras import em_breve, publicaveis, validar


def mk(titulo="T", status="liberado", estrofes=None, ano=None):
    return Poema(
        titulo=titulo, slug=titulo.lower(), parte=1, ordem=1, ano=ano,
        status=status, estrofes=estrofes if estrofes is not None else [["v"]],
    )


def test_publicaveis_so_liberados():
    ps = [mk("A"), mk("B", "em-breve"), mk("C", "fora")]
    assert [p.titulo for p in publicaveis(ps)] == ["A"]


def test_em_breve_nao_expoe_estrofes():
    ps = [mk("B", "em-breve", [["segredo"]])]
    assert em_breve(ps)[0].estrofes == []


def test_marcador_de_epigrafe_pendente_falha():
    with pytest.raises(ValueError, match="epígrafe"):
        validar([mk(estrofes=[["[epígrafe de Cecília Meireles: colar do original]"]])])


def test_epigrafe_pendente_em_breve_tambem_falha():
    with pytest.raises(ValueError, match="epígrafe"):
        validar([mk(status="em-breve", estrofes=[["[epígrafe de X: colar]"]])])


@pytest.mark.parametrize("titulo", ["qual amor", "A morte"])
def test_descartados_nao_entram(titulo):
    with pytest.raises(ValueError, match="Descartado"):
        validar([mk(titulo)])


def test_mendes_na_assinatura_falha():
    with pytest.raises(ValueError, match="Mendes"):
        validar([mk(ano="Mendes")])


def test_status_invalido_falha():
    with pytest.raises(ValueError, match="status"):
        validar([mk(status="publicado")])


def test_marcador_pendente_na_epigrafe_falha():
    p = mk()
    p.epigrafe = ["[epígrafe de Cecília Meireles: colar do original]"]
    with pytest.raises(ValueError, match="epígrafe"):
        validar([p])
