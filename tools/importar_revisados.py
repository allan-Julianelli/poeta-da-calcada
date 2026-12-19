"""Atualiza conteudo/Poemas com texto, estrofes, ano e epígrafe vindos dos Docs "- revisado" (JSON da busca do Drive)."""
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build.poema import slugify

PASTA = Path(__file__).resolve().parent.parent / "conteudo" / "Poemas"
arquivos = {}
for f in PASTA.glob("*.md"):
    _, cab, corpo = f.read_text(encoding="utf-8").split("---\n", 2)
    arquivos[slugify(yaml.safe_load(cab)["titulo"])] = f

docs = json.load(open(sys.argv[1], encoding="utf-8"))["files"]
sem_par, sem_assinatura, sem_estrofe, truncados = [], [], [], []
usados = set()
for d in docs:
    itens = re.sub(r"\\(.)", r"\1", d["contentSnippet"]).split("\n\n")
    titulo = itens[0].strip()
    chave = slugify(titulo.rstrip(".… ?"))
    alvo = arquivos.get(slugify(titulo)) or next(
        (f for s, f in arquivos.items() if s.rstrip("-") == chave or s.startswith(chave + "-") and len(s) - len(chave) < 6 and False), None
    ) or arquivos.get(chave)
    if alvo is None:
        sem_par.append(titulo)
        continue
    usados.add(alvo)
    estrofes, atual, assinatura, depois = [], [], None, []
    for it in itens[1:]:
        t = it.strip()
        if assinatura is not None:
            if t:
                depois.append(t)
            continue
        if t.startswith("Allan Julianelli"):
            assinatura = t
            continue
        if not t:
            if atual:
                estrofes.append(atual); atual = []
            continue
        atual.append(t)
    if atual:
        estrofes.append(atual)
    if assinatura is None:
        sem_assinatura.append(titulo)
    meta = yaml.safe_load(alvo.read_text(encoding="utf-8").split("---\n", 2)[1])
    meta["status"] = "liberado"
    ano = None
    if assinatura and "–" in assinatura:
        ano = assinatura.split("–", 1)[1].strip()
    if ano:
        meta["ano"] = ano
    depois = [x for x in depois if not x.lower().startswith("[epígrafe")]
    if depois:
        meta["epigrafe"] = depois
    if len(estrofes) == 1:
        sem_estrofe.append(titulo)
    corpo = "\n\n".join("\n".join(e) for e in estrofes)
    alvo.write_text("---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + corpo + "\n", encoding="utf-8")

print("sem par:", sem_par)
print("sem assinatura:", sem_assinatura)
print("um bloco só:", sem_estrofe)
print("poemas da boneca sem Doc revisado:", [f.name for f in arquivos.values() if f not in usados])
