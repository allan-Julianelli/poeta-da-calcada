"""Reconstrói conteudo/Poemas a partir do .docx da boneca (estrofes = parágrafos com espaço depois de 200)
e dos Docs "- revisado" (JSON da busca do Drive), que trazem o ano e as epígrafes. Tudo entra como liberado."""
import json
import re
import sys
import zipfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build.poema import slugify

DOCX, JSON = sys.argv[1], sys.argv[2]
DESTINO = Path(__file__).resolve().parent.parent / "conteudo" / "Poemas"
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}


def limpa(t: str) -> str:
    t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"&lt;", "<", t)
    t = re.sub(r"&gt;", ">", t)
    t = re.sub(r"&quot;", '"', t)
    t = re.sub(r"&apos;", "'", t)
    return t.strip()


def norm(t: str) -> str:
    return re.sub(r"\W+", "", t.lower())


xml = zipfile.ZipFile(DOCX).read("word/document.xml").decode()
paras = []
for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
    estilo = re.search(r'<w:pStyle w:val="([^"]+)"', p)
    texto = limpa("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", p)))
    paras.append((estilo.group(1) if estilo else "", texto, 'w:after="200"' in p))

# poemas: títulos 'Ttulo2' depois do sumário; partes: 'Ttulo1'
poemas, atual, parte, ordem = [], None, 0, 0
iniciou = False
for estilo, texto, fim in paras:
    if estilo == "Ttulo2" and texto == "Se eu morrer cedo?":
        iniciou = True
    if not iniciou or not texto:
        continue
    if estilo == "Ttulo1":
        m = re.match(r"([IVX]+) ·", texto)
        parte, ordem, atual = (ROMANOS[m.group(1)] if m else 8), 0, None
    elif estilo == "Ttulo2":
        ordem += 1
        atual = {"titulo": texto, "parte": parte, "ordem": ordem, "estrofes": [[]]}
        poemas.append(atual)
    elif atual is not None:
        atual["estrofes"][-1].append(texto)
        if fim:
            atual["estrofes"].append([])

# assinaturas e epígrafes dos Docs revisados
rev = {}
for d in json.load(open(JSON, encoding="utf-8"))["files"]:
    itens = [i.strip() for i in re.sub(r"\\(.)", r"\1", d["contentSnippet"]).split("\n\n")]
    titulo = itens[0].lstrip("# ").strip()
    ano, depois, achou = None, [], False
    for it in itens[1:]:
        if achou:
            if it:
                depois.append(it)
        elif "Allan Julianelli" in it:
            achou = True
            resto = it.replace("Allan Julianelli", "").strip(" –—-")
            ano = resto or None
    rev[slugify(titulo.rstrip(".… ?"))] = (ano, depois)

for f in DESTINO.glob("*.md"):
    f.unlink()
sem_rev, sem_ano = [], []
for p in poemas:
    p["estrofes"] = [e for e in p["estrofes"] if e]
    ano, depois = rev.get(slugify(p["titulo"].rstrip(".… ?")), (None, []))
    if p["titulo"] not in sem_rev and slugify(p["titulo"].rstrip(".… ?")) not in rev:
        sem_rev.append(p["titulo"])
    nd = {norm(x) for x in depois if not x.lower().startswith("[epígrafe")}
    ep = [x for x in depois if not x.lower().startswith("[epígrafe")]
    novas = []
    for e in p["estrofes"]:
        junto = "".join(nd)
        e2 = [v for v in e if norm(v) not in nd and not (len(norm(v)) >= 15 and norm(v) in junto)]
        if e2:
            novas.append(e2)
    p["estrofes"] = novas
    meta = {"titulo": p["titulo"], "parte": p["parte"], "ordem": p["ordem"], "status": "liberado"}
    if p["titulo"] == "Escrevi":
        ano = "abril de qualquer ano"
    if ano:
        meta["ano"] = ano
    else:
        sem_ano.append(p["titulo"])
    if ep:
        meta["epigrafe"] = ep
    nome = f"{p['parte']}{p['ordem']:02d}-{slugify(p['titulo'])}.md"
    corpo = "\n\n".join("\n".join(e) for e in p["estrofes"])
    (DESTINO / nome).write_text("---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + corpo + "\n", encoding="utf-8")

print(len(poemas), "poemas")
print("sem Doc revisado:", sem_rev)
print("sem ano:", sem_ano)
print("um bloco só:", [p["titulo"] for p in poemas if len(p["estrofes"]) == 1])
