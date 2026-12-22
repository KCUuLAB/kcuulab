"""Refaz o README.md e o README.en.md a partir da lista pública de links do KCU Lab.

Fonte: https://lab.gguerreiro232.com/go/links.json (gerada pelo funil do site).
Corre sozinho na GitHub Action `atualizar-readme.yml` (todos os dias e a pedido).
Só mexe no que está entre os marcadores <!-- LINKS:INICIO --> e <!-- LINKS:FIM -->.
Não publica links do YouTube, mesmo que a fonte os traga: os vídeos são não listados.
Os produtos ficam de fora da lista: têm uma secção própria no README, um cartão cada.
O inglês vem de scripts/ingles.json (texto em português -> inglês); um vídeo novo ainda sem tradução aparece lá só com o nome.
Sem dependências: só a biblioteca padrão do Python. `--teste` corre as verificações.
"""
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

FONTE = "https://lab.gguerreiro232.com/go/links.json"
README = Path(__file__).resolve().parent.parent / "README.md"
README_EN = README.with_name("README.en.md")
INGLES = Path(__file__).with_name("ingles.json")
INICIO, FIM = "<!-- LINKS:INICIO -->", "<!-- LINKS:FIM -->"

# O primeiro tema com uma palavra no endereço, no nome ou na descrição fica com o link.
TEMAS = [
    ("🕹️ Jogos e curiosidades", r"\bjog|doom|\bnes|xbox|ps5|duck|catcopter|sketch|museu|indigene|ginásio"),
    ("🎨 Criar: vídeo, imagem, som e 3D", r"craft|blender|hyperframes|overtone|guitar|chatterbox|mp3"),
    ("🏠 Homelab e servidor em casa", r"homelab-tour|meu homelab"),
    ("🧠 IA no teu PC e modelos", r"ollama|\blfm|local-?ia|ia-local|claude-code-local|kimi|deepseek|opus|sonnet|haiku|fable"),
    ("🏠 Homelab e servidor em casa", r"homelab|servidor(?!es mcp)|proxmox|kube|umbrel|wi-?fi|flipflop|pulse-local"),
    ("🤖 Agentes e Claude", r"claude|agente|\bmcp|opencode|hermes|openbot|melhora isto|aidlc|ruflo|\bskill|openai|lightpanda|\brea\b|produtividade|anthropic"),
    ("💻 Programar e trabalhar", r""),
]
ORDEM = "🤖🧠🏠🎨💻🕹"   # como aparecem na página


def celula(texto):
    """Texto seguro dentro de uma célula de tabela."""
    return html.escape(" ".join(str(texto).split()), quote=False).replace("|", "\\|")


def ler_links():
    pedido = urllib.request.Request(FONTE, headers={"User-Agent": "KCUuLAB-readme (+https://github.com/KCUuLAB/kcuulab)"})
    with urllib.request.urlopen(pedido, timeout=30) as r:
        dados = json.load(r)
    links = dados.get("links")
    if not isinstance(links, list) or not links:
        raise SystemExit("links.json sem links: o README fica como está")
    return links


def tema(link):
    texto = f"{link['slug']} {link['nome']} {link.get('descricao', '')}".lower()
    return next(nome for nome, padrao in TEMAS if re.search(padrao, texto))


def juntar(links):
    """Um só registo por nome: fica o mais recente."""
    vistos = {}
    for l in links:
        if l.get("categoria") == "produto":
            continue
        nome = l["nome"].replace("-", " ") if l["nome"] == l["slug"] and not l.get("descricao") else l["nome"]
        r = vistos.setdefault(nome.lower(), {**l, "nome": nome})
        r["descricao"] = r.get("descricao") or l.get("descricao", "")
    return list(vistos.values())


def blocos(links, ingles=None):
    """A lista em português ou, com o dicionário `ingles`, em inglês."""
    trad = ingles.get if ingles else lambda texto, _: texto
    grupos = {nome: [] for nome in sorted({n for n, _ in TEMAS}, key=lambda n: ORDEM.index(n[0]))}
    for l in juntar(links):
        grupos[tema(l)].append(l)
    saida = []
    for nome, itens in grupos.items():
        if not itens:
            continue
        linhas = [f"<details>\n<summary><b>{trad(nome, nome)}</b> · {len(itens)}</summary>\n", f"| | {trad('O que é', '')} |", "|---|---|"]
        for l in itens:
            desc = re.sub(rf"^{re.escape(l['nome'])}: (\w)", lambda m: m[1].upper(), l["descricao"]).rstrip(".")
            linhas.append(f"| **[{celula(trad(l['nome'], l['nome']))}]({l['url']})** | {celula(trad(desc, ''))} |")
        saida.append("\n".join(linhas) + "\n\n</details>")
    return "\n\n".join(saida)


def refazer(readme, lista):
    atual = readme.read_text(encoding="utf-8")
    if INICIO not in atual or FIM not in atual:
        raise SystemExit(f"{readme.name} sem os marcadores LINKS:INICIO / LINKS:FIM")
    antes, resto = atual.split(INICIO, 1)
    _, depois = resto.split(FIM, 1)
    novo = f"{antes}{INICIO}\n{lista}\n{FIM}{depois}"
    if novo == atual:
        print(f"{readme.name} já está em dia")
        return
    readme.write_text(novo, encoding="utf-8", newline="\n")
    print(f"{readme.name} atualizado")


def main():
    links = ler_links()
    refazer(README, blocos(links))
    refazer(README_EN, blocos(links, json.loads(INGLES.read_text(encoding="utf-8"))))
    return 0


def teste():
    u = "https://exemplo.pt/"
    a = {"slug": "x", "nome": "Claude | Code", "descricao": "Agente <novo>", "categoria": "ferramenta", "url": u, "youtube": "v1"}
    b = {**a, "slug": "y", "youtube": "v2"}
    p = {**a, "nome": "Produto", "categoria": "produto"}
    cru = {"slug": "jogo-novo", "nome": "jogo-novo", "categoria": "github", "url": u}
    t = blocos([a, b, p, cru])
    assert t.count("Claude \\| Code") == 1 and "&lt;novo&gt;" in t and "v1" not in t and "youtu" not in t
    assert "Produto" not in t and "jogo novo" in t and tema(cru) == TEMAS[0][0] and t.count("<details>") == 2
    en = blocos([a, cru], {"O que é": "What it is", "Agente <novo>": "New | agent"})
    assert "What it is" in en and "New \\| agent" in en and "novo&gt;" not in en and "O que é" not in en
    assert "**[jogo novo](https://exemplo.pt/)** |  |" in en   # sem tradução: só o nome
    print("ok")


if __name__ == "__main__":
    sys.exit(teste() if "--teste" in sys.argv else main())
