"""Prepara as fontes que vão embutidas nos SVGs do perfil (rodar só quando trocar de fonte).

    python -m venv /tmp/fv && /tmp/fv/bin/pip install fonttools brotli
    /tmp/fv/bin/python perfil/fontes/preparar.py ../PortfolioPessoal/assets/v4/fonts

As mesmas fontes do davicjc.com (v4): Bricolage Grotesque (títulos), IBM Plex Sans (texto)
e IBM Plex Mono (rótulos). Cada uma vira um arquivo estático, só com o alfabeto latino,
para ir em base64 dentro do SVG: imagem em <img> no GitHub não carrega fonte de fora.
O gerar.py só lê os .woff2 daqui; ele não precisa do fonttools.
Licença das fontes: SIL Open Font License 1.1 (OFL.txt).
"""
import os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools import subset

ORIGEM = sys.argv[1] if len(sys.argv) > 1 else "../PortfolioPessoal/assets/v4/fonts"
DESTINO = os.path.dirname(os.path.abspath(__file__))
LATIM = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x100))
         + [0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026])

FONTES = [  # (arquivo do site, peso para instanciar se for variável, saída)
    ("bricolage-var.woff2", 700, "bricolage-700.woff2"),
    ("plex-sans-400.woff2", None, "plex-sans-400.woff2"),
    ("plex-sans-500.woff2", None, "plex-sans-500.woff2"),
    ("plex-mono-500.woff2", None, "plex-mono-500.woff2"),
]

for arq, peso, saida in FONTES:
    f = TTFont(os.path.join(ORIGEM, arq))
    if peso and "fvar" in f:
        f = instancer.instantiateVariableFont(f, {"wght": peso})
    op = subset.Options()
    op.layout_features = ["kern", "liga"]
    op.hinting = False
    op.desubroutinize = True
    op.name_IDs = [0, 1, 2, 3, 4, 5, 6]
    op.flavor = "woff2"
    s = subset.Subsetter(op)
    s.populate(unicodes=LATIM)
    s.subset(f)
    f.flavor = "woff2"
    f.save(os.path.join(DESTINO, saida))
    print(saida, os.path.getsize(os.path.join(DESTINO, saida)), "bytes")
