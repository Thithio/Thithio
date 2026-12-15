#!/usr/bin/env python3
"""Gera os SVGs do README de perfil, nas versões clara e escura.

Uso:
    GITHUB_TOKEN=... python3 scripts/gerar_svgs.py <usuario>

Só usa a biblioteca padrão. Os arquivos saem em assets/.
"""
import json
import math
import os
import random
import sys
import urllib.request
from datetime import date
from pathlib import Path

SAIDA = Path(__file__).resolve().parent.parent / "assets"
DIAS = 90
LARGURA = 880
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"

TEMAS = {
    "escuro": dict(painel="#0f2430", texto="#eaf4f3", suave="#9db8bd", linha="#3fd0b6",
                   alerta="#ff9457", vazio="#2b4653"),
    "claro": dict(painel="#eaf3f2", texto="#12303a", suave="#48656d", linha="#0b7d6b",
                  alerta="#bd4a0c", vazio="#c3d5d5"),
}


def curva():
    """Pontos da série: normal, incidente acima do limite, recuperação."""
    sorteio = random.Random(7)
    pontos = []
    for x in range(40, 841, 8):
        if x < 290:
            y = 238
        elif x < 340:
            y = 238 - (x - 290) / 50 * 78
        elif x < 480:
            y = 158
        elif x < 560:
            y = 158 + (1 - math.cos((x - 480) / 80 * math.pi)) / 2 * 80
        else:
            y = 238
        pontos.append((x, y + sorteio.uniform(-5, 5)))
    return "M" + " L".join(f"{x} {y:.1f}" for x, y in pontos)


def banner(t):
    d = curva()
    traco = 'fill="none" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGURA} 290" role="img" aria-labelledby="t">
<title id="t">Thiago Angelim, SRE. Gráfico de monitoramento: um alerta dispara, o self-healing age e o serviço volta ao normal.</title>
<style>
text{{font-family:{SANS}}}
.cortina{{transform:translateX(840px);animation:varre 18s linear infinite}}
@keyframes varre{{0%{{transform:translateX(0)}}36%,100%{{transform:translateX(840px)}}}}
@media (prefers-reduced-motion:reduce){{.cortina{{animation:none}}}}
</style>
<defs>
<clipPath id="area"><rect x="30" y="112" width="820" height="150"/></clipPath>
<clipPath id="acima"><rect x="0" y="100" width="{LARGURA}" height="96"/></clipPath>
<clipPath id="abaixo"><rect x="0" y="196" width="{LARGURA}" height="90"/></clipPath>
</defs>
<rect width="{LARGURA}" height="290" rx="14" fill="{t['painel']}"/>
<text x="40" y="66" font-size="44" font-weight="700" letter-spacing="-1" fill="{t['texto']}">Thiago Angelim</text>
<text x="40" y="98" font-size="20" fill="{t['suave']}">SRE: observabilidade, automação e self-healing</text>
<g clip-path="url(#area)">
<path d="{d}" {traco} stroke="{t['linha']}" clip-path="url(#abaixo)"/>
<path d="{d}" {traco} stroke="{t['alerta']}" clip-path="url(#acima)"/>
<g font-size="18" font-weight="600">
<text x="306" y="138" text-anchor="end" fill="{t['alerta']}">alerta</text>
<text x="410" y="138" text-anchor="middle" fill="{t['alerta']}">self-healing</text>
<text x="572" y="184" fill="{t['linha']}">normalizado</text>
</g>
<g class="cortina">
<rect x="30" y="112" width="840" height="156" fill="{t['painel']}"/>
<path d="M30 120V256" stroke="{t['linha']}" stroke-width="2" opacity=".55"/>
</g>
</g>
<path d="M40 196H840" stroke="{t['suave']}" stroke-width="1.5" stroke-dasharray="3 7" opacity=".7"/>
</svg>
"""


def atividade(t, dias, total):
    """Uma barra por dia. A altura usa raiz quadrada para um pico não achatar o resto."""
    maior = max([n for _, n in dias] + [1])
    passo = 800 / len(dias)
    base = 150
    barras, meses = [], []
    for i, (dia, n) in enumerate(dias):
        x = 40 + i * passo
        altura = 5 if n == 0 else 10 + math.sqrt(n / maior) * 68
        cor = t["vazio"] if n == 0 else t["linha"]
        barras.append(f'<rect x="{x:.1f}" y="{base - altura:.1f}" width="{passo - 2.6:.1f}" '
                      f'height="{altura:.1f}" rx="2" fill="{cor}"/>')
        if dia.day == 1:
            meses.append(f'<text x="{x:.1f}" y="176" font-size="16" fill="{t["suave"]}">{MESES[dia.month - 1]}</text>')
    ativos = sum(n > 0 for _, n in dias)
    soma = f"{total:,}".replace(",", ".")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGURA} 194" role="img" aria-labelledby="t">
<title id="t">Atividade no GitHub: {ativos} dias com contribuição nos últimos {len(dias)} dias e {soma} contribuições em 12 meses.</title>
<style>text{{font-family:{SANS}}}</style>
<rect width="{LARGURA}" height="194" rx="14" fill="{t['painel']}"/>
<text x="40" y="44" font-size="20" font-weight="600" fill="{t['texto']}">{ativos} dias ativos nos últimos {len(dias)}</text>
<text x="840" y="44" font-size="18" text-anchor="end" fill="{t['suave']}">{soma} contribuições em 12 meses</text>
{chr(10).join(barras)}
{''.join(meses)}
</svg>
"""


def buscar(usuario, token):
    consulta = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": consulta, "variables": {"u": usuario}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "readme-perfil"})
    with urllib.request.urlopen(req, timeout=30) as resposta:
        corpo = json.load(resposta)
    if corpo.get("errors"):
        sys.exit(f"Erro da API do GitHub: {corpo['errors']}")
    cal = corpo["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    dias = [(date.fromisoformat(d["date"]), d["contributionCount"])
            for semana in cal["weeks"] for d in semana["contributionDays"]]
    return dias[-DIAS:], cal["totalContributions"]


def main():
    if len(sys.argv) != 2 or not os.environ.get("GITHUB_TOKEN"):
        sys.exit(__doc__)
    dias, total = buscar(sys.argv[1], os.environ["GITHUB_TOKEN"])
    SAIDA.mkdir(exist_ok=True)
    for nome, tema in TEMAS.items():
        (SAIDA / f"banner-{nome}.svg").write_text(banner(tema), encoding="utf-8")
        (SAIDA / f"atividade-{nome}.svg").write_text(atividade(tema, dias, total), encoding="utf-8")


if __name__ == "__main__":
    main()
