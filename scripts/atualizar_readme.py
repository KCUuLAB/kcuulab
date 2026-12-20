"""Refaz o README.md a partir da lista pública de links do KCU Lab.

Fonte: https://lab.gguerreiro232.com/go/links.json (gerada pelo funil do site).
Corre sozinho na GitHub Action `atualizar-readme.yml` (todos os dias e a pedido).
Só mexe no que está entre os marcadores <!-- LINKS:INICIO --> e <!-- LINKS:FIM -->.
Os produtos ficam de fora da lista: têm uma secção própria no README, um cartão cada.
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
# Vídeos que faltam na fonte: {"slug": "id do YouTube"}. Só entram os que têm o link /go/<slug> na própria descrição.
VIDEOS = json.loads((Path(__file__).resolve().parent / "videos.json").read_text(encoding="utf-8"))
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
    """Um só registo por nome: fica o mais recente, com os vídeos de todos."""
    vistos = {}
    for l in links:
        if l.get("categoria") == "produto":
            continue
        nome = l["nome"].replace("-", " ") if l["nome"] == l["slug"] and not l.get("descricao") else l["nome"]
        r = vistos.setdefault(nome.lower(), {**l, "nome": nome, "videos": []})
        r["descricao"] = r.get("descricao") or l.get("descricao", "")
        video = l.get("youtube") or (f"https://youtu.be/{VIDEOS[l['slug']]}" if l["slug"] in VIDEOS else "")
        if video and video not in r["videos"]:
            r["videos"].append(video)
    return list(vistos.values())


def blocos(links):
    grupos = {nome: [] for nome in sorted({n for n, _ in TEMAS}, key=lambda n: ORDEM.index(n[0]))}
    for l in juntar(links):
        grupos[tema(l)].append(l)
    saida = []
    for nome, itens in grupos.items():
        if not itens:
            continue
        linhas = [f"<details>\n<summary><b>{nome}</b> · {len(itens)}</summary>\n", "| | O que é | Vídeo |", "|---|---|:---:|"]
        for l in itens:
            desc = re.sub(rf"^{re.escape(l['nome'])}: (\w)", lambda m: m[1].upper(), l["descricao"]).rstrip(".")
            videos = " ".join(f"[▶️]({v})" for v in l["videos"]) or "<sub>só link</sub>"
            linhas.append(f"| **[{celula(l['nome'])}]({l['url']})** | {celula(desc)} | {videos} |")
        saida.append("\n".join(linhas) + "\n\n</details>")
    return "\n\n".join(saida)


def main():
    links = ler_links()
    atual = README.read_text(encoding="utf-8")
    if INICIO not in atual or FIM not in atual:
        raise SystemExit("README sem os marcadores LINKS:INICIO / LINKS:FIM")
    antes, resto = atual.split(INICIO, 1)
    _, depois = resto.split(FIM, 1)
    novo = f"{antes}{INICIO}\n{blocos(links)}\n{FIM}{depois}"
    if novo == atual:
        print("README já está em dia")
        return 0
    README.write_text(novo, encoding="utf-8", newline="\n")
    print(f"README atualizado: {len(links)} links")
    return 0


def teste():
    u = "https://exemplo.pt/"
    a = {"slug": "x", "nome": "Claude | Code", "descricao": "Agente <novo>", "categoria": "ferramenta", "url": u, "youtube": "v1"}
    b = {**a, "slug": "y", "youtube": "v2"}
    p = {**a, "nome": "Produto", "categoria": "produto"}
    cru = {"slug": "jogo-novo", "nome": "jogo-novo", "categoria": "github", "url": u}
    t = blocos([a, b, p, cru])
    assert t.count("Claude \\| Code") == 1 and "[▶️](v1) [▶️](v2)" in t and "&lt;novo&gt;" in t
    assert "Produto" not in t and "jogo novo" in t and tema(cru) == TEMAS[0][0] and t.count("<details>") == 2 and "só link" in t
    assert juntar([{**cru, "slug": "homelab"}])[0]["videos"] == ["https://youtu.be/" + VIDEOS["homelab"]]
    print("ok")


if __name__ == "__main__":
    sys.exit(teste() if "--teste" in sys.argv else main())
