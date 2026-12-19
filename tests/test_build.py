from datetime import date
from pathlib import Path

from build.build import construir, poema_do_dia
from build.poema import carregar

MD = "---\ntitulo: {t}\nparte: {p}\nordem: {o}\nstatus: {s}\n{extra}---\n{corpo}\n"


def criar(pasta: Path, nome, t, p, o, s, corpo="verso a\nverso b\n\nverso c", extra=""):
    (pasta / nome).write_text(MD.format(t=t, p=p, o=o, s=s, corpo=corpo, extra=extra), encoding="utf-8")


def montar(tmp_path):
    c = tmp_path / "conteudo"
    (c / "Poemas").mkdir(parents=True)
    criar(c / "Poemas", "1.md", "Primeiro", 1, 1, "liberado")
    criar(c / "Poemas", "2.md", "Segredo", 1, 2, "em-breve", corpo="TEXTO-SECRETO")
    criar(c / "Poemas", "3.md", "Terceiro", 1, 3, "liberado", extra="ano: 1998\n")
    (c / "sobre.md").write_text("Sobre o poeta.", encoding="utf-8")
    (c / "livro.md").write_text("Sobre o livro.", encoding="utf-8")
    return c


def test_constroi_pagina_de_cada_liberado(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    assert (saida / "index.html").exists()
    assert (saida / "poemas" / "primeiro.html").exists()
    assert (saida / "poemas" / "terceiro.html").exists()
    assert "Allan Julianelli – 1998" in (saida / "poemas" / "terceiro.html").read_text()


def test_em_breve_so_no_indice_sem_link_e_sem_texto(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    assert not (saida / "poemas" / "segredo.html").exists()
    for html in saida.rglob("*.html"):
        assert "TEXTO-SECRETO" not in html.read_text()
    indice = (saida / "poesias.html").read_text()
    assert "Segredo" in indice and 'poemas/segredo' not in indice


def test_anterior_proximo_pulam_em_breve(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    html = (saida / "poemas" / "primeiro.html").read_text()
    assert "segredo" not in html.lower()
    assert "poemas/terceiro.html" in html


def test_poema_do_dia_nunca_e_em_breve(tmp_path):
    ps = carregar(montar(tmp_path) / "Poemas")
    for dia in range(1, 29):
        assert poema_do_dia(ps, date(2026, 12, dia)).status == "liberado"


def test_sem_liberados_entrada_nao_quebra(tmp_path):
    c = tmp_path / "conteudo"
    (c / "Poemas").mkdir(parents=True)
    criar(c / "Poemas", "1.md", "Segredo", 1, 1, "em-breve")
    (c / "sobre.md").write_text("x", encoding="utf-8")
    (c / "livro.md").write_text("x", encoding="utf-8")
    saida = tmp_path / "dist"
    construir(c, saida, date(2026, 12, 19))
    assert poema_do_dia(carregar(c / "Poemas"), date(2026, 12, 19)) is None
    assert (saida / "index.html").exists()


def test_css_evita_rolagem_horizontal(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    assert "overflow-wrap: anywhere" in (saida / "static" / "site.css").read_text()


def test_fontes_acompanham_o_site(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    assert (saida / "static" / "fonts" / "Lora-Italic.woff2").exists()


def test_epigrafe_aparece_depois_da_assinatura(tmp_path):
    c = montar(tmp_path)
    (c / "Poemas" / "3.md").write_text(
        "---\ntitulo: Terceiro\nparte: 1\nordem: 3\nstatus: liberado\nano: 1998\nepigrafe:\n- Citação X\n---\nverso\n", encoding="utf-8")
    saida = tmp_path / "dist"
    construir(c, saida, date(2026, 12, 19))
    html = (saida / "poemas" / "terceiro.html").read_text()
    assert html.index("Allan Julianelli – 1998") < html.index("Citação X")


def test_links_relativos_funcionam_sem_servidor(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    poema = (saida / "poemas" / "primeiro.html").read_text()
    assert 'href="../static/site.css"' in poema
    assert 'href="../index.html"' in poema
    raiz = (saida / "index.html").read_text()
    assert 'href="static/site.css"' in raiz and 'href="poesias.html"' in raiz


def test_ano_so_o_ano_na_assinatura(tmp_path):
    c = montar(tmp_path)
    (c / "Poemas" / "3.md").write_text(
        "---\ntitulo: Terceiro\nparte: 1\nordem: 3\nstatus: liberado\nano: Rio de Janeiro, 23/09/2013\n---\nverso\n", encoding="utf-8")
    saida = tmp_path / "dist"
    construir(c, saida, date(2026, 12, 19))
    html = (saida / "poemas" / "terceiro.html").read_text()
    assert "Allan Julianelli – 2013" in html and "23/09" not in html


def test_menu_tem_as_quatro_opcoes_e_contato_no_rodape(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    for pagina in [saida / "index.html", saida / "livro.html", saida / "poemas" / "primeiro.html"]:
        html = pagina.read_text()
        for item in ("Poesias", "O Livro", "Sobre", "Contato"):
            assert f">{item}</a>" in html
        assert 'id="contato"' in html and "instagram.com/poetadacalcada" in html
    assert "facebook" not in (saida / "index.html").read_text().lower()


def test_imagens_vao_para_o_site(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    for nome in ("logo.webp", "rua-noite.webp", "barco.webp", "autor.webp"):
        assert (saida / "img" / nome).exists()
    assert not (saida / "img" / "originais").exists()


def test_so_escrevi_fica_fora_do_poema_do_dia():
    ps = carregar(Path(__file__).resolve().parent.parent / "conteudo" / "Poemas")
    fora = [p.titulo for p in ps if p.status == "liberado" and not p.destaque]
    assert fora == ["Escrevi"]


def test_poesias_sem_contato_e_com_home_por_ultimo(tmp_path):
    saida = tmp_path / "dist"
    construir(montar(tmp_path), saida, date(2026, 12, 19))
    html = (saida / "poesias.html").read_text()
    assert 'id="contato"' not in html and ">Contato</a>" not in html
    menu = html[html.index('class="menu"'):html.index("</nav>")]
    assert menu.rindex(">Home</a>") > menu.rindex(">Sobre</a>")
    assert 'href="index.html"' in html  # a logo também volta para a home
