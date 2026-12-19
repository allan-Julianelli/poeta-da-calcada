"""Importa os poemas do texto da boneca (um .md exportado) para conteudo/Poemas, sempre como em-breve."""
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build.poema import slugify

ORIGEM = Path(sys.argv[1])
DESTINO = Path(__file__).resolve().parent.parent / "conteudo" / "Poemas"
DESTINO.mkdir(parents=True, exist_ok=True)
for antigo in DESTINO.glob("*.md"):
    antigo.unlink()

texto = ORIGEM.read_text(encoding="utf-8")
corpo = texto[texto.find("## Se eu morrer cedo?"):]
parte, ordem = 0, 0
total = 0
for sec in re.split(r"^(?=#{1,2} )", corpo, flags=re.M):
    if not sec.strip():
        continue
    cab, _, resto = sec.partition("\n")
    nivel = len(cab) - len(cab.lstrip("#"))
    titulo = cab.lstrip("# ").strip()
    if nivel == 1:
        m = re.match(r"([IVX]+) ·", titulo)
        parte = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}[m.group(1)] if m else 8
        ordem = 0
        continue
    ordem += 1
    versos = [re.sub(r"\\(.)", r"\1", v.strip()) for v in resto.split("\n\n") if v.strip()]
    meta = {"titulo": titulo, "parte": parte, "ordem": ordem, "status": "em-breve"}
    if titulo == "Escrevi":
        meta["ano"] = "abril de qualquer ano"
    total += 1
    nome = f"{parte}{ordem:02d}-{slugify(titulo)}.md"
    (DESTINO / nome).write_text(
        "---\n" + yaml.safe_dump(meta, allow_unicode=True, sort_keys=False) + "---\n" + "\n".join(versos) + "\n",
        encoding="utf-8",
    )
print(total, "poemas importados")
