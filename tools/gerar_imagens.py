"""Gera img/ a partir do PDF do layout (imagens extraídas e títulos em Sigher) e da logo.
Uso: python tools/gerar_imagens.py <pdf> <pasta-com-imagens-extraidas> <logo.png>"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

PDF, EXTRAIDAS, LOGO = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
IMG = Path(__file__).resolve().parent.parent / "img"
ORIG = IMG / "originais"
IMG.mkdir(exist_ok=True)
ORIG.mkdir(exist_ok=True)


def webp(im, nome, largura, q=72):
    im = im.copy()
    if im.width > largura:
        im = im.resize((largura, round(im.height * largura / im.width)), Image.LANCZOS)
    im.save(IMG / nome, "WEBP", quality=q, method=6)


# fotos
fotos = {"img-001.jpg": "rua-noite", "img-002.jpg": "autor", "img-003.jpg": "barco"}
tamanhos = {"rua-noite": (864, 480), "autor": (800, 480), "barco": (1200, 640)}
for arq, nome in fotos.items():
    shutil.copy(EXTRAIDAS / arq, ORIG / f"{nome}.jpg")
    im = Image.open(EXTRAIDAS / arq).convert("RGB")
    grande, pequeno = tamanhos[nome]
    webp(im, f"{nome}.webp", grande)
    webp(im, f"{nome}-pequena.webp", pequeno, 70)

# logo sem a legenda
a = np.array(Image.open(LOGO).convert("RGBA")).astype(float)
g = a[..., :3].mean(axis=2)
al = a[..., 3]
txt = (g > 50) & (g < 135) & (al > 40)
txt[:395] = False
txt = ndi.binary_dilation(txt, iterations=2)
nucleo = ndi.binary_erosion((g < 35) & (al > 200), iterations=1)
a[txt & ~nucleo, 3] = 0
a[540:, 3] = 0
mask = a[..., 3] > 30
lab, n = ndi.label(ndi.binary_dilation(mask, iterations=3))
tam = ndi.sum(mask, lab, range(1, n + 1))
a[~np.isin(lab, [i + 1 for i, s in enumerate(tam) if s > 1500]), 3] = 0
logo = Image.fromarray(a.astype("uint8"), "RGBA")
logo = logo.crop(logo.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
logo.save(ORIG / "logo-sem-legenda.png")
logo.resize((320, round(logo.height * 320 / logo.width)), Image.LANCZOS).save(IMG / "logo.webp", "WEBP", quality=80, method=6)
logo.resize((64, round(logo.height * 64 / logo.width)), Image.LANCZOS).save(IMG / "favicon.png")

# títulos em Sigher: recorta do PDF a 4x e converte em imagem com fundo transparente
titulos = {  # nome: (x0, y0, x1, y1 em pt, fundo escuro?)
    "titulo-poeta-da-calcada": (440, 165, 800, 362, False),
    "titulo-poema-do-dia": (695, 606, 955, 661, True),
    "titulo-sobre-mim": (325, 1172, 530, 1340, False),
    "titulo-entre-em-contato": (85, 1805, 340, 1946, True),
}
ESC = 4
with tempfile.TemporaryDirectory() as tmp:
    for nome, (x0, y0, x1, y1, escuro) in titulos.items():
        base = Path(tmp) / nome
        subprocess.run(["pdftoppm", "-r", str(72 * ESC), "-x", str(x0 * ESC), "-y", str(y0 * ESC),
                        "-W", str((x1 - x0) * ESC), "-H", str((y1 - y0) * ESC), "-singlefile", "-png", PDF, str(base)], check=True)
        lum = np.array(Image.open(f"{base}.png").convert("L")).astype(float)
        if escuro:
            alfa, cor = lum / 255.0, 255
        else:
            alfa, cor = np.clip((237 - lum) / 237.0, 0, 1), 0
        alfa[alfa < 0.05] = 0  # tira a névoa do fundo
        out = np.zeros(lum.shape + (4,), dtype="uint8")
        out[..., :3] = cor
        out[..., 3] = (alfa * 255).astype("uint8")
        im = Image.fromarray(out, "RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)  # 2x para telas retina
        im.save(IMG / f"{nome}.webp", "WEBP", quality=92, method=6)
        print(nome, im.size)
