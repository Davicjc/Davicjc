"""Gera o perfil a partir de perfil/projetos.json.

    python perfil/gerar.py

Saídas:
  perfil/svg/*.svg        topo, números, mapa e árvore (animados, tema claro e escuro, PT e EN)
  PROJETOS.md             a árvore completa, com o propósito e a situação de cada projeto
  README.md / README-en.md  montados a partir de perfil/README.pt.md e perfil/README.en.md

Para atualizar o perfil: edite perfil/projetos.json (situação, propósito, destaque...) e rode o script —
ou só faça o commit: a Action .github/workflows/perfil.yml roda ele sozinha.
"""
import base64
import hashlib, html, json, math, os, re
from datetime import date

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERFIL = os.path.join(RAIZ, "perfil")
SVG = os.path.join(PERFIL, "svg")
RAW = "https://raw.githubusercontent.com/Davicjc/{}/main/{}"
os.makedirs(SVG, exist_ok=True)

DADOS = json.load(open(os.path.join(PERFIL, "projetos.json"), encoding="utf-8"))
P = [p for p in DADOS["projetos"] if p.get("perfil") != "ocultar"]  # "ocultar" some do perfil inteiro
DATA_REF = date.fromisoformat(DADOS["atualizado"])  # data dos dados, não do relógio: rodar de novo não muda nada

TEMAS = {  # cores do davicjc.com (assets/v4/v4.css): papel, tinta, verde e sol
    "escuro": dict(bg="#12110e", painel="#1c1a16", linha="#34302a", texto="#f3efe6", fraco="#a8a093",
                   acento="#6cc48f", pacote="#f2b23f", grade="#25221d", heroi="#14231a", heroi_linha="#2c4434", ponto="#ebe6da"),
    "claro": dict(bg="#f6f1e7", painel="#fffdf8", linha="#e2d9c8", texto="#1f1c17", fraco="#5d564b",
                  acento="#1e7b48", pacote="#f2b23f", grade="#efe8da", heroi="#d9eadb", heroi_linha="#b7d1bd", ponto="#1f1c17"),
}
SITUACAO = {  # chave: (cor, PT, EN)
    "no_ar": ("#3fb950", "No ar", "Live"),
    "manutencao": ("#58a6ff", "Recebe atualizações", "Maintained"),
    "entregue": ("#8b949e", "Entregue", "Delivered"),
    "desenvolvimento": ("#d29922", "Em desenvolvimento", "In development"),
    "aguardando": ("#a371f7", "Aguardando o cliente", "Awaiting client"),
    "recusado": ("#f85149", "Proposta recusada", "Proposal declined"),
    "prototipo": ("#db61a2", "Protótipo", "Prototype"),
    "pausado": ("#6e7681", "Pausado", "Paused"),
    "abandonado": ("#bd561d", "Abandonado", "Abandoned"),
    "historico": ("#6e7681", "Histórico", "Archive"),
    "": ("#8b949e", "A confirmar", "To be confirmed"),
}
EMOJI = {"no_ar": "✅", "manutencao": "🔄", "entregue": "📦", "desenvolvimento": "🛠️", "aguardando": "👀",
         "recusado": "❌", "prototipo": "🧪", "pausado": "⏸️", "abandonado": "🛑", "historico": "🗄️", "": "❔"}
ORIGEM = {  # chave: (PT, EN, ordem)
    "cliente": ("Para clientes", "For clients", 0),
    "empresa": ("Para a empresa (Audicom)", "For my company (Audicom)", 1),
    "proposta": ("Propostas", "Proposals", 2),
    "pessoal": ("Projetos pessoais", "Personal projects", 3),
    "estudo": ("Faculdade e estudo", "College & study", 4),
}
# as fontes do davicjc.com vão embutidas em cada SVG (perfil/fontes/, ver gravar())
FONTE = "'Plex',ui-sans-serif,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "'Plex Mono',ui-monospace,SFMono-Regular,Consolas,monospace"
DISPLAY = "'Bricolage','Trebuchet MS',ui-sans-serif,sans-serif"


def esc(s):
    return html.escape(str(s), quote=True)


def _fonte(arq, familia, peso):
    b = base64.b64encode(open(os.path.join(PERFIL, "fontes", arq), "rb").read()).decode()
    return f"@font-face{{font-family:'{familia}';font-weight:{peso};src:url(data:font/woff2;base64,{b}) format('woff2')}}"

FONTES_SVG = [("'Bricolage'", lambda: _fonte("bricolage-700.woff2", "Bricolage", 700)),
              ("'Plex Mono'", lambda: _fonte("plex-mono-500.woff2", "Plex Mono", 500)),
              ("'Plex',", lambda: _fonte("plex-sans-400.woff2", "Plex", 400) + _fonte("plex-sans-500.woff2", "Plex", 500))]


def gravar(nome, conteudo):
    """Embute só as fontes que o SVG usa: imagem em <img> no GitHub não carrega fonte de fora."""
    css = "".join(f() for marca, f in FONTES_SVG if marca in conteudo)
    if css:
        i = conteudo.index(">") + 1
        conteudo = conteudo[:i] + f"<style>{css}</style>" + conteudo[i:]
    open(os.path.join(SVG, nome), "w", encoding="utf-8", newline="\n").write(conteudo)


def aparecer(atraso, dur=0.6, total=None):
    """Sem animação de entrada: o primeiro quadro precisa estar completo (prévias e apps não animam)."""
    return ""
    total = total or atraso + dur
    k = round(atraso / total, 4)
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{k};1" dur="{total:.2f}s" fill="freeze"/>')


def desenhar_traco(comp, atraso, dur=0.7):
    return ""  # linhas sempre visíveis; o movimento fica com os pacotes
    total = atraso + dur
    k = round(atraso / total, 4)
    return (f'stroke-dasharray="{comp:.0f}" '
            f'><animate attributeName="stroke-dashoffset" values="{comp:.0f};{comp:.0f};0" keyTimes="0;{k};1" '
            f'dur="{total:.2f}s" fill="freeze"/')


# ------------------------------------------------------------------ topo: o mesmo começo do davicjc.com
ROSTO = json.load(open(os.path.join(PERFIL, "rosto", "pontos.json"), encoding="utf-8"))  # perfil/rosto/preparar.py

def topo(tema, idioma, celular=False):
    """Desktop: texto à esquerda e rosto à direita. Celular (tela estreita): tudo empilhado, letra maior."""
    c = TEMAS[tema]
    larg = 440 if celular else 470
    alt = larg * ROSTO["proporcao"]
    W, H = (600, round(590 + alt * 0.9)) if celular else (1200, 640)
    t = {"pt": dict(rotulo="desenvolvedor full stack · uberlândia, mg", titulo=("Oi, eu sou", "o Davi."),
                    texto=("Faço sites e sistemas do começo ao fim, da", "tela ao servidor, e cuido da rede de um",
                           "provedor de internet. Gosto de coisa que", "funciona bem e é gostosa de usar."),
                    fatos=[("hoje", ("Programador Júnior na", "Audicom Telecom")), ("estudo", ("Sistemas de Informação ·", "Uniube · dez 2026")),
                           ("moro em", ("Uberlândia, Minas Gerais",)), ("falo", ("Português e inglês avançado",))]),
         "en": dict(rotulo="full-stack developer · uberlândia, brazil", titulo=("Hi, I'm", "Davi."),
                    texto=("I build websites and systems end to end,", "from the screen to the server, and I run",
                           "the network of an internet provider. I like", "things that work well and feel good to use."),
                    fatos=[("now", ("Junior Developer at", "Audicom Telecom")), ("studying", ("Information Systems ·", "Uniube · Dec 2026")),
                           ("based in", ("Uberlândia, Brazil",)), ("languages", ("Portuguese and advanced English",))])}[idioma]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" '
         f'aria-label="{esc(" ".join(t["titulo"]) + " " + " ".join(t["texto"]))}">',
         f'<rect width="{W}" height="{H}" rx="28" fill="{c["heroi"]}"/>']
    # rosto de pontos (meio-tom), à direita, como no site
    ox, oy = ((W - larg) / 2, 590) if celular else (W - larg - 40, (H - alt) / 2 + 6)
    passo = larg / 63
    s.append('<g>')
    for x, y, escuro in ROSTO["pontos"]:
        # meio-tom: no claro o ponto cresce com o escuro da foto; no escuro, com o claro (senão vira negativo)
        e = escuro if tema == "claro" else min(1, max(0, (1 - escuro - 0.2) / 0.55)) ** 0.7  # escuro: mais contraste no rosto
        if e < 0.07:
            continue
        e = 0.18 + 0.82 * e
        cor = c["acento"] if e < 0.36 else c["ponto"]
        s.append(f'<circle cx="{ox + x * larg:.1f}" cy="{oy + y * larg:.1f}" r="{passo * 0.5 * e:.2f}" fill="{cor}" opacity="{0.55 + 0.4 * e:.2f}"/>')
    s.append('</g>')
    # texto
    x0 = 40 if celular else 64
    tam, ty, py = (78, 170, 300) if celular else (96, 186, 346)
    s.append(f'<text x="{x0}" y="{80 if celular else 92}" font-family="{MONO}" font-size="{18 if celular else 16}" fill="{c["acento"]}">{esc(t["rotulo"])}</text>')
    for i, linha in enumerate(t["titulo"]):
        s.append(f'<text x="{x0 - 4}" y="{ty + i * tam * 0.96:.0f}" font-family="{DISPLAY}" font-size="{tam}" font-weight="700" letter-spacing="-3" fill="{c["texto"]}">{esc(linha)}</text>')
    for i, linha in enumerate(t["texto"]):
        s.append(f'<text x="{x0}" y="{py + i * 31}" font-size="{22 if celular else 21}" fill="{c["fraco"]}">{esc(linha)}</text>')
    # fatos em grade 2×2, com fio em cima (como o site)
    for i, (rot, val) in enumerate(t["fatos"]):
        fx, fy = x0 + (i % 2) * (270 if celular else 290), (468 if celular else 490) + (i // 2) * 88
        s.append(f'<line x1="{fx}" y1="{fy - 24}" x2="{fx + (250 if celular else 270)}" y2="{fy - 24}" stroke="{c["heroi_linha"]}" stroke-width="1.2"/>')
        s.append(f'<text x="{fx}" y="{fy}" font-family="{MONO}" font-size="14" fill="{c["acento"]}">{esc(rot)}</text>')
        for j, v in enumerate(val):
            s.append(f'<text x="{fx}" y="{fy + 24 + j * 22}" font-size="17" font-weight="500" fill="{c["texto"]}">{esc(v)}</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ trajetória (linha do tempo)
TRAJETORIA = {
    "pt": [("2023", "Início da faculdade", "Uniube · Sistemas de Informação", "O Face Safety, de reconhecimento facial, ficou em 1º entre 60 projetos.", ""),
           ("dez 2023", "Relacionamento empresarial bilíngue", "Algar Telecom", "Time de atacado: suporte técnico em inglês para Verizon, BT e China Telecom.", ""),
           ("2024", "Web pra Você", "freelas", "Mais de 20 sites e sistemas para pequenas e médias empresas, do desenho ao ar.", ""),
           ("set 2025", "Analista de Suporte", "Audicom Telecom", "A rede de um provedor por dentro: servidores, VPN, Grafana e Zabbix.", ""),
           ("jul 2026", "Programador Júnior", "Audicom Telecom", "Sistemas internos, catracas com biometria e reconhecimento facial, SSO.", "hoje"),
           ("dez 2026", "Formatura", "Uniube", "Bacharel em Sistemas de Informação.", "logo")],
    "en": [("2023", "Started college", "Uniube · Information Systems", "Face Safety, a face-recognition system, took 1st place among 60 projects.", ""),
           ("Dec 2023", "Bilingual business relations", "Algar Telecom", "Wholesale team: technical support in English for Verizon, BT and China Telecom.", ""),
           ("2024", "Web pra Você", "freelance", "20+ websites and systems for small and mid-sized businesses, from design to launch.", ""),
           ("Sep 2025", "Support Analyst", "Audicom Telecom", "An internet provider's network from the inside: servers, VPN, Grafana, Zabbix.", ""),
           ("Jul 2026", "Junior Developer", "Audicom Telecom", "Internal systems, turnstiles with biometrics and face recognition, SSO.", "now"),
           ("Dec 2026", "Graduation", "Uniube", "Bachelor's degree in Information Systems.", "soon")],
}


def quebrar(t, n):
    linhas, atual = [], ""
    for p in t.split():
        if atual and len(atual) + 1 + len(p) > n:
            linhas.append(atual); atual = p
        else:
            atual = f"{atual} {p}".strip()
    return linhas + ([atual] if atual else [])


def trajetoria(tema, idioma, celular=False):
    c = TEMAS[tema]
    itens = TRAJETORIA[idioma]
    rot = " · ".join(f"{d}: {t}, {o}" for d, t, o, _, _ in itens)
    if not celular:
        W, col = 1200, 184
        x0, ly = 64, 118
        s = [None, None]  # svg e fundo entram no fim, quando a altura for conhecida
        ymax = 0
        fim = x0 + col * (len(itens) - 1) + 7
        s.append(f'<line x1="{x0}" y1="{ly}" x2="{fim - col}" y2="{ly}" stroke="{c["acento"]}" stroke-width="2"/>')
        s.append(f'<line x1="{fim - col}" y1="{ly}" x2="{fim}" y2="{ly}" stroke="{c["acento"]}" stroke-width="2" stroke-dasharray="4 6"/>')
        for i, (data, titulo, org, texto, selo) in enumerate(itens):
            x = x0 + i * col
            s.append(f'<text x="{x}" y="{ly - 30}" font-family="{MONO}" font-size="14" fill="{c["acento"]}">{esc(data)}</text>')
            if selo:
                cx = x + 8 * len(data) + 18
                cor = c["pacote"] if selo in ("hoje", "now") else c["fraco"]
                s.append(f'<text x="{cx}" y="{ly - 30}" font-family="{MONO}" font-size="12" fill="{cor}">{esc(selo)}</text>')
            if selo in ("hoje", "now"):
                s.append(f'<circle cx="{x + 7}" cy="{ly}" r="13" fill="{c["acento"]}" opacity=".18"/>')
            vazio = selo in ("logo", "soon")
            s.append(f'<circle cx="{x + 7}" cy="{ly}" r="7" fill="{c["painel"] if vazio else c["acento"]}" stroke="{c["acento"]}" stroke-width="2"/>')
            y = ly + 44
            for l in quebrar(titulo, 15):
                s.append(f'<text x="{x}" y="{y}" font-family="{DISPLAY}" font-size="18" font-weight="700" fill="{c["texto"]}">{esc(l)}</text>'); y += 22
            y += 2
            for l in quebrar(org, 21):
                s.append(f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="12.5" fill="{c["fraco"]}">{esc(l)}</text>'); y += 17
            y += 12
            for l in quebrar(texto, 23):
                s.append(f'<text x="{x}" y="{y}" font-size="14.5" fill="{c["fraco"]}">{esc(l)}</text>'); y += 21
            ymax = max(ymax, y)
        H = ymax + 14
        s[0] = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" aria-label="{esc(rot)}">'
        s[1] = f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="{c["painel"]}" stroke="{c["linha"]}"/>'
        s.append("</svg>")
        return "".join(s)
    # celular: vertical, letra grande
    W, x0, lx = 600, 92, 48
    blocos, y = [], 64
    for data, titulo, org, texto, selo in itens:
        tl, dl = quebrar(titulo, 26), quebrar(texto, 38)
        h = 30 + len(tl) * 34 + 30 + len(dl) * 29 + 40
        blocos.append((y, data, tl, org, dl, selo)); y += h
    H = y + 10
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" aria-label="{esc(rot)}">',
         f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="{c["painel"]}" stroke="{c["linha"]}"/>',
         f'<line x1="{lx}" y1="{blocos[0][0] - 6}" x2="{lx}" y2="{blocos[-1][0] - 6}" stroke="{c["acento"]}" stroke-width="2"/>']
    for by, data, tl, org, dl, selo in blocos:
        vazio = selo in ("logo", "soon")
        if selo in ("hoje", "now"):
            s.append(f'<circle cx="{lx}" cy="{by - 6}" r="15" fill="{c["acento"]}" opacity=".18"/>')
        s.append(f'<circle cx="{lx}" cy="{by - 6}" r="8" fill="{c["painel"] if vazio else c["acento"]}" stroke="{c["acento"]}" stroke-width="2"/>')
        s.append(f'<text x="{x0}" y="{by}" font-family="{MONO}" font-size="18" fill="{c["acento"]}">{esc(data)}'
                 + (f'<tspan fill="{c["pacote"] if selo in ("hoje", "now") else c["fraco"]}" font-size="15">  {esc(selo)}</tspan>' if selo else "") + '</text>')
        y = by + 40
        for l in tl:
            s.append(f'<text x="{x0}" y="{y}" font-family="{DISPLAY}" font-size="28" font-weight="700" fill="{c["texto"]}">{esc(l)}</text>'); y += 34
        s.append(f'<text x="{x0}" y="{y}" font-family="{MONO}" font-size="16" fill="{c["fraco"]}">{esc(org)}</text>'); y += 34
        for l in dl:
            s.append(f'<text x="{x0}" y="{y}" font-size="20" fill="{c["fraco"]}">{esc(l)}</text>'); y += 29
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ botão para o site
def botao(tema, idioma):
    c = TEMAS[tema]
    txt = "Conheça meu trabalho em davicjc.com" if idioma == "pt" else "See my work at davicjc.com"
    W, H = 520, 64
    fundo, letra = (c["texto"], c["bg"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" aria-label="{esc(txt)}">'
            f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{(H - 2) / 2}" fill="{fundo}"/>'
            f'<text x="{W / 2 - 14}" y="{H / 2 + 6}" text-anchor="middle" font-size="19" font-weight="500" fill="{letra}">{esc(txt)}</text>'
            f'<path d="M{W - 70} {H / 2}h22m-8-8 8 8-8 8" fill="none" stroke="{letra}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# ------------------------------------------------------------------ números
def numeros(tema, idioma):
    c = TEMAS[tema]
    para_outros = sum(1 for p in P if p["origem"] in ("cliente", "empresa", "proposta"))
    no_ar = sum(1 for p in P if p["situacao"] in ("no_ar", "manutencao"))
    techs = len({t for p in P for t in p["stack"]})
    desde = min(int(p["ano"]) for p in P if str(p["ano"]).isdigit())
    itens = {"pt": [(len(P), "projetos"), (para_outros, "para clientes e empresa"), (no_ar, "no ar e em uso"),
                    (techs, "tecnologias"), (desde, "programando desde")],
             "en": [(len(P), "projects"), (para_outros, "for clients & company"), (no_ar, "live and in use"),
                    (techs, "technologies"), (desde, "coding since")]}[idioma]
    W, H, n = 1200, 132, len(itens)
    larg = (W - 16 * (n - 1)) / n
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" '
         f'aria-label="{esc(", ".join(f"{v} {t}" for v, t in itens))}">']
    for i, (v, t) in enumerate(itens):
        x = i * (larg + 16)
        s.append(f'<g>{aparecer(0.15 * i, 0.5)}'
                 f'<rect x="{x + .5:.1f}" y=".5" width="{larg - 1:.1f}" height="{H - 1}" rx="12" fill="{c["painel"]}" stroke="{c["linha"]}"/>'
                 f'<rect x="{x + 20:.1f}" y="22" width="26" height="3" rx="1.5" fill="{c["acento"]}"/>'
                 f'<text x="{x + 20:.1f}" y="80" font-family="{DISPLAY}" font-size="46" font-weight="700" fill="{c["texto"]}" letter-spacing="-1.5">{v}</text>'
                 f'<text x="{x + 20:.1f}" y="108" font-size="15" fill="{c["fraco"]}">{esc(t)}</text></g>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ grupos (origem) usados no mapa e na árvore
def grupos():
    g = {}
    for p in P:
        g.setdefault(p["origem"], []).append(p)
    return sorted(g.items(), key=lambda kv: ORIGEM.get(kv[0], ("", "", 9))[2])


def cadeado(x, y, cor):
    return (f'<g transform="translate({x},{y})" fill="none" stroke="{cor}" stroke-width="1.4">'
            f'<rect x="0" y="5" width="9" height="7" rx="1.5" fill="{cor}" stroke="none"/><path d="M2 5V3.2a2.5 2.5 0 0 1 5 0V5"/></g>')


# ------------------------------------------------------------------ mapa compacto (README)
def mapa(tema, idioma):
    c = TEMAS[tema]
    gs = grupos()
    W, lin = 1200, 74
    H = 40 + len(gs) * lin
    rx, ry = 70, H / 2
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" '
         f'aria-label="{"Mapa dos projetos" if idioma == "pt" else "Project map"}">']
    for i, (org, ps) in enumerate(gs):
        y = 20 + i * lin + lin / 2
        cam = f"M{rx + 34},{ry} C{rx + 150},{ry} {250},{y} {330},{y}"
        s.append(f'<path d="{cam}" fill="none" stroke="{c["acento"]}" stroke-width="1.6" opacity=".6" {desenhar_traco(900, 0.2 + i * 0.15)}></path>')
        s.append(f'<g opacity="0"><circle r="3.2" fill="{c["pacote"]}"/><animateMotion path="{cam}" dur="2.4s" begin="{1.5 + i * 0.6}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.1;.85;1" dur="2.4s" begin="{1.5 + i * 0.6}s" repeatCount="indefinite"/></g>')
        nome = ORIGEM.get(org, (org, org, 9))[0 if idioma == "pt" else 1]
        privados = sum(1 for p in ps if p["privado"])
        s.append(f'<g>{aparecer(0.4 + i * 0.15)}'
                 f'<rect x="330" y="{y - 22}" width="300" height="44" rx="22" fill="{c["painel"]}" stroke="{c["linha"]}"/>'
                 f'<text x="352" y="{y + 6}" font-size="17" font-weight="600" fill="{c["texto"]}">{esc(nome)}</text>'
                 f'<text x="612" y="{y + 6}" text-anchor="end" font-size="17" font-weight="700" fill="{c["acento"]}">{len(ps)}</text></g>')
        # barra de situação
        x0, larg = 660, 300
        cont = {}
        for p in ps:
            cont[p["situacao"]] = cont.get(p["situacao"], 0) + 1
        x = x0
        s.append(f'<g>{aparecer(0.6 + i * 0.15)}')
        for k in SITUACAO:
            if k in cont:
                w = larg * cont[k] / len(ps)
                s.append(f'<rect x="{x:.1f}" y="{y - 6}" width="{max(w - 2, 2):.1f}" height="12" rx="3" fill="{SITUACAO[k][0]}" '
                         f'opacity="{.35 if k == "" else .95}"/>')
                x += w
        pub = len(ps) - privados
        txt = f"{privados} privados · {pub} públicos" if idioma == "pt" else f"{privados} private · {pub} public"
        s.append(f'<text x="{x0 + larg + 18}" y="{y + 5}" font-size="14" fill="{c["fraco"]}">{esc(txt)}</text></g>')
    # raiz
    s.append(f'<circle cx="{rx}" cy="{ry}" r="34" fill="{c["painel"]}" stroke="{c["acento"]}" stroke-width="2"/>'
             f'<circle cx="{rx}" cy="{ry}" r="34" fill="none" stroke="{c["acento"]}" stroke-width="2">'
             f'<animate attributeName="r" values="34;50" dur="2.6s" repeatCount="indefinite"/><animate attributeName="opacity" values=".5;0" dur="2.6s" repeatCount="indefinite"/></circle>'
             f'<text x="{rx}" y="{ry + 5}" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="600" fill="{c["texto"]}">davicjc</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ árvore completa (PROJETOS.md)
def arvore(tema, idioma):
    c = TEMAS[tema]
    gs = grupos()
    W, lin, gap, topo_y = 1200, 30, 26, 70
    H = topo_y + sum(len(ps) * lin for _, ps in gs) + gap * (len(gs) - 1) + 30
    rx, ry = 66, topo_y + (H - topo_y) / 2 - 10
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONTE}" role="img" '
         f'aria-label="{"Árvore de projetos" if idioma == "pt" else "Project tree"}">',
         f'<rect width="{W}" height="{H}" rx="16" fill="{c["bg"]}"/><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{c["linha"]}"/>']
    # legenda
    x = 30
    usados = {p["situacao"] for p in P}
    for k, (cor, pt, en) in SITUACAO.items():
        rot = pt if idioma == "pt" else en
        if k not in usados:  # legenda só com o que aparece na árvore
            continue
        s.append(f'<circle cx="{x + 5}" cy="34" r="5" fill="{cor}" opacity="{.4 if k == "" else 1}"/>'
                 f'<text x="{x + 15}" y="39" font-size="13" fill="{c["fraco"]}">{esc(rot)}</text>')
        x += 34 + len(rot) * 7.1
    s.append(cadeado(x + 4, 27, c["fraco"]) + f'<text x="{x + 20}" y="39" font-size="13" fill="{c["fraco"]}">{"privado" if idioma == "pt" else "private"}</text>')
    y = topo_y
    atraso = 0.2
    for gi, (org, ps) in enumerate(gs):
        gy = y + len(ps) * lin / 2
        gx = 300
        cam = f"M{rx + 32},{ry} C{rx + 130},{ry} {gx - 130},{gy} {gx},{gy}"
        s.append(f'<path d="{cam}" fill="none" stroke="{c["acento"]}" stroke-width="1.8" opacity=".55" {desenhar_traco(1800, atraso, 1.0)}></path>')
        nome = ORIGEM.get(org, (org, org, 9))[0 if idioma == "pt" else 1]
        s.append(f'<g>{aparecer(atraso + 0.3)}<rect x="{gx}" y="{gy - 17}" width="230" height="34" rx="17" fill="{c["painel"]}" stroke="{c["linha"]}"/>'
                 f'<text x="{gx + 16}" y="{gy + 5}" font-size="14.5" font-weight="600" fill="{c["texto"]}">{esc(nome)}</text>'
                 f'<text x="{gx + 214}" y="{gy + 5}" text-anchor="end" font-size="14.5" font-weight="700" fill="{c["acento"]}">{len(ps)}</text></g>')
        for i, p in enumerate(ps):
            ly = y + i * lin + lin / 2
            folha = f"M{gx + 230},{gy} C{gx + 290},{gy} {560},{ly} {600},{ly}"
            a = atraso + 0.5 + i * 0.05
            s.append(f'<path d="{folha}" fill="none" stroke="{c["linha"]}" stroke-width="1.2" {desenhar_traco(900, a, 0.6)}></path>')
            cor = SITUACAO.get(p["situacao"], SITUACAO[""])[0]
            rot_sit = SITUACAO.get(p["situacao"], SITUACAO[""])[1 if idioma == "pt" else 2]
            prop = p["proposito"] if len(p["proposito"]) <= 50 else p["proposito"][:48].rstrip(" ,.;:—-") + "…"
            s.append(f'<g>{aparecer(a + 0.3, 0.4)}<circle cx="608" cy="{ly}" r="6" fill="{cor}" opacity="{.4 if not p["situacao"] else 1}"/>'
                     + (cadeado(624, ly - 7, c["fraco"]) if p["privado"] else "")
                     + f'<text x="{642 if p["privado"] else 624}" y="{ly + 5}" font-size="14" font-weight="600" fill="{c["texto"]}">{esc(p["titulo"][:30])}</text>'
                     + f'<text x="880" y="{ly + 5}" font-size="12.5" fill="{c["fraco"]}">{esc(prop)}</text>'
                     f'<title>{esc(p["titulo"])} — {esc(rot_sit)}</title></g>')
        y += len(ps) * lin + gap
        atraso += 0.35
    s.append(f'<circle cx="{rx}" cy="{ry}" r="32" fill="{c["painel"]}" stroke="{c["acento"]}" stroke-width="2"/>'
             f'<circle cx="{rx}" cy="{ry}" r="32" fill="none" stroke="{c["acento"]}" stroke-width="2"><animate attributeName="r" values="32;48" dur="2.6s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values=".5;0" dur="2.6s" repeatCount="indefinite"/></circle>'
             f'<text x="{rx}" y="{ry + 5}" text-anchor="middle" font-family="{MONO}" font-size="12.5" font-weight="600" fill="{c["texto"]}">davicjc</text>')
    s.append("</svg>")
    return "".join(s)


# ------------------------------------------------------------------ markdown
def versao(nome):
    """Versão do SVG tirada do conteúdo: o GitHub guarda imagens em cache pelo
    endereço, então números novos precisam de um endereço novo para aparecer."""
    return hashlib.sha1(open(os.path.join(SVG, nome), "rb").read()).hexdigest()[:8]


def imagem_tema(base, alt, larg="100%", celular=None):
    escuro, claro = f"{base}-escuro.svg", f"{base}-claro.svg"
    cel = ""
    if celular:  # tela estreita: versão empilhada (o 1º <source> que casar vence)
        ce, cc = f"{celular}-escuro.svg", f"{celular}-claro.svg"
        cel = (f'  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="perfil/svg/{ce}?v={versao(ce)}">\n'
               f'  <source media="(max-width: 600px)" srcset="perfil/svg/{cc}?v={versao(cc)}">\n')
    return (f'<picture>\n{cel}  <source media="(prefers-color-scheme: dark)" srcset="perfil/svg/{escuro}?v={versao(escuro)}">\n'
            f'  <img src="perfil/svg/{claro}?v={versao(claro)}" alt="{esc(alt)}" width="{larg}">\n</picture>')


def cartao(p, idioma, inteiro=False, largura_img=None):
    if p["privado"]:
        arq = os.path.join(RAIZ, "imagens", "projetos", p["repo"] + ".jpg")
        img = f"imagens/projetos/{p['repo']}.jpg" if os.path.exists(arq) else None
    else:
        img = p["imagem"]
    link = p["site"] or (None if p["privado"] else f"https://github.com/Davicjc/{p['repo']}")
    sit = p["situacao"]
    selo = SITUACAO[sit][1 if idioma == "pt" else 2]
    tag = ("privado" if idioma == "pt" else "private") if p["privado"] else ""
    texto = (p.get("proposito_en") or p["proposito"]) if idioma == "en" else p["proposito"]
    w = largura_img or ("50%" if inteiro else "100%")
    figura = f'<img src="{img}" alt="{esc(p["titulo"])}" width="{w}">' if img else ""
    if link and figura:
        figura = f'<a href="{link}">{figura}</a>'
    titulo = f'<b>{esc(p["titulo"])}</b>'
    if link:
        titulo = f'<a href="{link}">{titulo}</a>'
    extra = f" · <code>{tag}</code>" if tag else ""
    linha_selo = f"{selo}{extra}" if sit else extra.lstrip(" ·")
    # sem linhas vazias nem recuo de 4+ espaços: senão o GitHub encerra o bloco HTML e mostra código cru
    # sozinho na última linha (quantidade ímpar): ocupa a linha inteira, centralizado, sem buraco ao lado
    partes = ['<td colspan="2" align="center" valign="top">' if inteiro else '<td width="50%" valign="top">']
    if figura:
        partes.append(figura + "<br>")
    partes.append(titulo + "<br>")
    if linha_selo:
        partes.append(f"<sub>{linha_selo}</sub><br>")
    partes.append(f"<sub>{esc(texto)}</sub>")
    partes.append("</td>")
    return "\n".join(partes)


def grade(lista, idioma):
    normais = [p for p in lista if p.get("largura") != "inteira"]
    largos = [p for p in lista if p.get("largura") == "inteira"]
    linhas = ["<table>"]
    for i in range(0, len(normais), 2):
        par = normais[i:i + 2]
        linhas.append("<tr>\n" + "\n".join(cartao(p, idioma, inteiro=len(par) == 1) for p in par) + "\n</tr>")
    for p in largos:
        linhas.append("<tr>\n" + cartao(p, idioma, inteiro=True, largura_img="100%") + "\n</tr>")
    linhas.append("</table>")
    return "\n".join(linhas)


def bloco_destaques(idioma):
    proprios = [p for p in P if p["perfil"] == "destaque" and p["origem"] in ("pessoal", "estudo")]
    outros = [p for p in P if p["perfil"] == "destaque" and p["origem"] not in ("pessoal", "estudo")]
    t = {"pt": ("### Projetos meus", "### Feitos para clientes e para a empresa"),
         "en": ("### My own projects", "### Built for clients and for my company")}[idioma]
    return f"{t[0]}\n\n{grade(proprios, idioma)}\n\n{t[1]}\n\n{grade(outros, idioma)}"


def projetos_md():
    linhas = ["<!-- Gerado por perfil/gerar.py a partir de perfil/projetos.json — edite o JSON, não este arquivo. -->",
              "", '<p align="center">', "  " + imagem_tema("arvore", "Árvore de projetos do Davi Castro").replace("\n", "\n  "), "</p>", "",
              "# 🌳 Árvore de projetos", "",
              "Todos os meus projetos num só lugar: **para quem foi feito**, **para que serve** e **em que pé está**. "
              "Os privados (🔒) aparecem com nome e propósito, mas o código continua fechado.", "",
              f"*Atualizado em {DATA_REF.strftime('%d/%m/%Y')} · {len(P)} projetos · "
              f"{sum(1 for p in P if p['privado'])} privados · {sum(1 for p in P if not p['privado'])} públicos*", "",
              "## Legenda", "", "| Situação | Significa |", "|---|---|"]
    sig = {"no_ar": "entregue e funcionando, em uso", "manutencao": "entregue e ainda recebe melhorias",
           "entregue": "entregue, sem atualizações previstas", "desenvolvimento": "sendo construído agora",
           "aguardando": "pronto ou quase, esperando o cliente ver/aprovar", "recusado": "feito como proposta e não aprovado",
           "prototipo": "teste ou prova de conceito", "pausado": "parado por enquanto", "abandonado": "não vai continuar",
           "historico": "antigo, mantido só como registro", "": "ainda não classificado"}
    for k, (_, pt, _) in SITUACAO.items():
        linhas.append(f"| {EMOJI[k]} **{pt}** | {sig[k]} |")
    linhas += ["", "## Índice", ""]
    for org, ps in grupos():
        nome = ORIGEM.get(org, (org, org))[0]
        linhas.append(f"- [{nome}](#{re.sub(r'[^a-z0-9à-ú -]', '', nome.lower()).strip().replace(' ', '-')}) — {len(ps)}")
    for org, ps in grupos():
        nome = ORIGEM.get(org, (org, org))[0]
        linhas += ["", f"## {nome}", "", "| | Projeto | Para que serve | Situação | Ano | Links |", "|---|---|---|---|---|---|"]
        for p in ps:
            links = []
            if p["site"]:
                links.append(f"[site]({p['site']})")
            if not p["privado"]:
                links.append(f"[código](https://github.com/Davicjc/{p['repo']})")
            mesmo = p["cliente"].lower().replace(" ", "") in p["titulo"].lower().replace(" ", "")
            quem = f"<br><sub>{esc(p['cliente'])}</sub>" if p["cliente"] and not mesmo else ""
            stack = f"<br><sub>{esc(' · '.join(p['stack'][:4]))}</sub>" if p["stack"] else ""
            sit = f"{EMOJI[p['situacao']]} {SITUACAO[p['situacao']][1]}" if p["situacao"] else "—"
            linhas.append(f"| {'🔒' if p['privado'] else '🌐'} | **{esc(p['titulo'])}**{quem} | {esc(p['proposito'])}{stack} | "
                          f"{sit} | {p['ano']} | {' · '.join(links) or '—'} |")
    linhas += ["", "---", "", "**Como atualizar:** edite [`perfil/projetos.json`](perfil/projetos.json) (campo `situacao`, `proposito`, "
               "`perfil` = `destaque` / `lista` / `ocultar`) e faça o commit — a Action regenera esta página, a árvore e o README.", ""]
    return "\n".join(linhas)


def montar_readme(idioma):
    t = open(os.path.join(PERFIL, f"README.{idioma}.md"), encoding="utf-8").read()
    alt = {"pt": ("Davi Castro, desenvolvedor full stack e infraestrutura de redes", "Números", "Mapa dos projetos"),
           "en": ("Davi Castro, full-stack developer and network infrastructure", "Numbers", "Project map")}[idioma]
    suf = "" if idioma == "pt" else "-en"
    t = t.replace("{{TOPO}}", imagem_tema("inicio" + suf, alt[0], celular="inicio-celular" + suf)  # nome novo: o raw do GitHub guarda cache pelo caminho e ignora ?v=)
    t = t.replace("{{TRAJETORIA}}", imagem_tema("trajetoria" + suf, "Trajetória" if idioma == "pt" else "Path", celular="trajetoria-celular" + suf))
    t = t.replace("{{BOTAO}}", imagem_tema("botao" + suf, "davicjc.com", larg="360"))
    t = t.replace("{{NUMEROS}}", imagem_tema("numeros" + suf, alt[1]))
    t = t.replace("{{MAPA}}", imagem_tema("mapa" + suf, alt[2]))
    t = t.replace("{{DESTAQUES}}", bloco_destaques(idioma))
    t = t.replace("{{DATA}}", DATA_REF.strftime("%d/%m/%Y" if idioma == "pt" else "%Y-%m-%d"))
    return "<!-- Gerado por perfil/gerar.py. Edite perfil/README." + idioma + ".md e perfil/projetos.json. -->\n" + t


if __name__ == "__main__":
    for tema in TEMAS:
        for idioma, suf in (("pt", ""), ("en", "-en")):
            gravar(f"inicio{suf}-{tema}.svg", topo(tema, idioma))
            gravar(f"inicio-celular{suf}-{tema}.svg", topo(tema, idioma, celular=True))
            gravar(f"botao{suf}-{tema}.svg", botao(tema, idioma))
            gravar(f"trajetoria{suf}-{tema}.svg", trajetoria(tema, idioma))
            gravar(f"trajetoria-celular{suf}-{tema}.svg", trajetoria(tema, idioma, celular=True))
            gravar(f"numeros{suf}-{tema}.svg", numeros(tema, idioma))
            gravar(f"mapa{suf}-{tema}.svg", mapa(tema, idioma))
            gravar(f"arvore{suf}-{tema}.svg", arvore(tema, idioma))
    open(os.path.join(RAIZ, "PROJETOS.md"), "w", encoding="utf-8", newline="\n").write(projetos_md())
    for idioma, arq in (("pt", "README.md"), ("en", "README-en.md")):
        if os.path.exists(os.path.join(PERFIL, f"README.{idioma}.md")):
            open(os.path.join(RAIZ, arq), "w", encoding="utf-8", newline="\n").write(montar_readme(idioma))
    print("ok:", len(os.listdir(SVG)), "svgs, PROJETOS.md e READMEs")
