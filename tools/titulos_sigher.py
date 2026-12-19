"""Monta títulos com as letras da fonte Sigher (imagem do alfabeto exportada do Canva).
Uso: python tools/titulos_sigher.py <alfabeto.png>"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

IMG = Path(__file__).resolve().parent.parent / "img"
LINHAS = [  # (y inicial, y final, letras da linha, na ordem)
    (150, 290, "ABCDEFGHIJKLMNOPQR"),
    (290, 440, "STUVWXYZ"),
    (500, 660, "abcdefghijklmnopqrstu"),
    (660, 800, "vwxyz"),
]


def extrair(caminho):
    im = Image.open(caminho).convert("L")
    a = np.array(im) < 128
    glifos = {}
    for y0, y1, letras in LINHAS:
        faixa = a[y0:y1]
        rot, n = ndimage.label(faixa, structure=np.ones((3, 3)))
        objs = ndimage.find_objects(rot)
        caixas = sorted([(o[1].start, o[1].stop, o[0].start, o[0].stop, i + 1) for i, o in enumerate(objs)])
        grupos = []
        for c in caixas:
            if grupos and c[0] <= grupos[-1]["x1"] - 2:
                g = grupos[-1]
                g["x1"] = max(g["x1"], c[1]); g["y0"] = min(g["y0"], c[2]); g["y1"] = max(g["y1"], c[3]); g["ids"].append(c[4])
            else:
                grupos.append({"x0": c[0], "x1": c[1], "y0": c[2], "y1": c[3], "ids": [c[4]]})
        grandes = [g for g in grupos if (g["y1"] - g["y0"]) > 30]
        assert len(grandes) == len(letras), (letras, len(grandes), len(grupos))
        base_linha = int(np.median([y0 + g["y1"] for g in grandes]))  # a maioria das letras apoia na linha de base
        for letra, g in zip(letras, grandes):
            m = np.isin(rot[:, g["x0"]:g["x1"]], g["ids"])
            m = m[g["y0"]:g["y1"]]
            glifos[letra] = (m, y0 + g["y1"] - base_linha)  # fundo relativo à linha de base
    return glifos


def montar(glifos, texto, espaco=18, entre=6):
    pecas, x = [], 0
    for ch in texto:
        if ch == " ":
            x += espaco * 2
            continue
        m, fundo = glifos[ch]
        pecas.append((x, fundo, m))
        x += m.shape[1] + entre
    topo = min(dy - m.shape[0] for _, dy, m in pecas)
    fundo = max(dy for _, dy, _ in pecas)
    h, w = fundo - topo + 20, x + 20
    tela = np.zeros((h, w), dtype="uint8")
    for px, dy, m in pecas:
        y = -topo + dy - m.shape[0] + 10
        tela[y:y + m.shape[0], px + 10:px + 10 + m.shape[1]] |= (m * 255).astype("uint8")
    out = np.zeros((h, w, 4), dtype="uint8")
    out[..., 3] = tela
    return Image.fromarray(out, "RGBA")


if __name__ == "__main__":
    g = extrair(sys.argv[1])
    for nome, texto in {"poesias": "Poesias", "o-livro": "O Livro"}.items():
        im = montar(g, texto)
        im.save(IMG / f"titulo-{nome}.webp", "WEBP", quality=90, method=6)
        print(nome, im.size)
