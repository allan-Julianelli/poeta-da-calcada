# Poeta da Calçada

Site estático com a poesia de Allan Julianelli, na ordem do livro *Caminhos de subversão — Odes ao amor inabalável*.

- Poemas: `conteudo/Poemas/*.md` (cabeçalho com título, parte, ordem, ano e status).
- Gerar o site: `pip install -r requirements.txt` e `python -m build.build` (saída em `dist/`; abra `dist/index.html`).
- Testes: `python -m pytest -q`.
- Publicação: a cada envio para `main`, o GitHub Actions testa, gera o site e publica no GitHub Pages.
