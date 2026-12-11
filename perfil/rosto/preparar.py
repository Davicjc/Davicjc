"""Gera perfil/rosto/pontos.json: o rosto de pontos (meio-tom) do topo, o mesmo do davicjc.com.
Rodar só quando trocar a foto (precisa de Pillow):
    python3 perfil/rosto/preparar.py ../PortfolioPessoal/fotos/me/davi.webp
A foto tem fundo branco: o fundo sai por preenchimento a partir das bordas. Pontos escuros ficam maiores."""
import json, os, sys
from collections import deque
from PIL import Image, ImageOps

FOTO = sys.argv[1] if len(sys.argv) > 1 else "../PortfolioPessoal/fotos/me/davi.webp"
COLS = 64  # pontos na largura
im = ImageOps.grayscale(Image.open(FOTO).convert("RGB"))
w, h = im.size
rows = round(COLS * h / w)
g = im.resize((COLS, rows), Image.LANCZOS)
px = g.load()
fundo = [[False] * COLS for _ in range(rows)]
fila = deque((x, y) for x in range(COLS) for y in (0, rows - 1)) + deque((x, y) for y in range(rows) for x in (0, COLS - 1))
while fila:
    x, y = fila.popleft()
    if not (0 <= x < COLS and 0 <= y < rows) or fundo[y][x] or px[x, y] < 225:
        continue
    fundo[y][x] = True
    fila.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
pontos = []
for y in range(rows):
    for x in range(COLS):
        if fundo[y][x]:
            continue
        escuro = 1 - px[x, y] / 255  # 0 = branco, 1 = preto; o topo escolhe o tamanho pelo tema
        pontos.append([round(x / (COLS - 1), 4), round(y / (COLS - 1), 4), round(escuro, 3)])
saida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pontos.json")
json.dump({"proporcao": rows / COLS, "pontos": pontos}, open(saida, "w"), separators=(",", ":"))
print(len(pontos), "pontos")
