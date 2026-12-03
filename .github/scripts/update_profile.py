#!/usr/bin/env python3
"""Atualiza o painel do README usando apenas dados públicos da API do GitHub."""
import html
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "jphs682"
ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
PROFILE_DIR = ROOT / "profile"
START = "<!-- AUTO-PROFILE:START -->"
END = "<!-- AUTO-PROFILE:END -->"
API = "https://api.github.com"

# Descrições curtas para repositórios que ainda não possuem descrição no GitHub.
PROJECT_DESCRIPTIONS = {
    "IPE": "Plataforma acadêmica para organizar oportunidades de iniciação, pesquisa e extensão.",
    "Carteira": "Ferramenta local para preparar e gerar carteirinhas de associados.",
    "ProjetoWeb2UnidadeII": "Plataforma de recomendações literárias para descobrir livros e explorar títulos.",
    "jphs.github.io-web": "Blog pessoal sobre Linux, programação, sistemas e tecnologia.",
    "Arvore": "Mapa interativo de uma proposta pedagógica para ensinar estruturas de dados no ensino médio.",
    "gestao_associacao": "Sistema para organizar associados, filiações e contribuições de associações comunitárias."
}

def api_get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "jphs682-profile-dashboard",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def svg_card(title, rows, width=760, height=190):
    bg, panel, text, muted, accent = "#0d1117", "#161b22", "#e6edf3", "#8b949e", "#58a6ff"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%s" height="%s" viewBox="0 0 %s %s">' % (width, height, width, height),
        '<rect width="100%%" height="100%%" rx="16" fill="%s"/>' % bg,
        '<text x="28" y="38" fill="%s" font-family="Segoe UI,Arial,sans-serif" font-size="17" font-weight="700">%s</text>' % (text, html.escape(title)),
    ]
    count = len(rows)
    gap = 12
    cell_w = (width - 56 - gap * (count - 1)) / max(count, 1)
    for i, (label, value) in enumerate(rows):
        x = 28 + i * (cell_w + gap)
        parts.append('<rect x="%.1f" y="58" width="%.1f" height="102" rx="10" fill="%s"/>' % (x, cell_w, panel))
        parts.append('<text x="%.1f" y="105" fill="%s" font-family="Segoe UI,Arial,sans-serif" font-size="27" font-weight="700">%s</text>' % (x + 16, accent, html.escape(str(value))))
        parts.append('<text x="%.1f" y="133" fill="%s" font-family="Segoe UI,Arial,sans-serif" font-size="12">%s</text>' % (x + 16, muted, html.escape(label)))
    parts.append('</svg>')
    return "\n".join(parts)

def language_svg(language_totals):
    width, height = 760, 210
    total = sum(language_totals.values()) or 1
    colors = ["#58a6ff", "#3fb950", "#d2a8ff", "#f0883e", "#f778ba", "#a5d6ff", "#8b949e"]
    items = sorted(language_totals.items(), key=lambda item: item[1], reverse=True)[:7]
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="210" viewBox="0 0 760 210">',
        '<rect width="760" height="210" rx="16" fill="#0d1117"/>',
        '<text x="28" y="38" fill="#e6edf3" font-family="Segoe UI,Arial,sans-serif" font-size="17" font-weight="700">Linguagens mais presentes nos repositórios</text>',
    ]
    x, y, bar_w = 28, 64, 704
    cursor = x
    for i, (name, amount) in enumerate(items):
        segment = bar_w * amount / total
        out.append('<rect x="%.2f" y="%s" width="%.2f" height="12" fill="%s"/>' % (cursor, y, max(segment, 1), colors[i % len(colors)]))
        cursor += segment
    for i, (name, amount) in enumerate(items):
        col = i % 2
        row = i // 2
        lx = 28 + col * 350
        ly = 112 + row * 24
        pct = amount * 100 / total
        out.append('<circle cx="%s" cy="%s" r="5" fill="%s"/>' % (lx + 5, ly - 4, colors[i % len(colors)]))
        out.append('<text x="%s" y="%s" fill="#e6edf3" font-family="Segoe UI,Arial,sans-serif" font-size="12">%s</text>' % (lx + 17, ly, html.escape(name)))
        out.append('<text x="%s" y="%s" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif" font-size="12">%.1f%%</text>' % (lx + 300, ly, pct))
    out.append('</svg>')
    return "\n".join(out)

def main():
    user = api_get("/users/" + USERNAME)
    repos = api_get("/users/" + USERNAME + "/repos?per_page=100&sort=updated&type=owner")
    repos = [r for r in repos if not r.get("fork") and not r.get("archived") and r.get("name") != USERNAME]
    repos.sort(key=lambda r: r.get("pushed_at") or r.get("updated_at") or "", reverse=True)

    languages = {}
    for repo in repos[:20]:
        try:
            for name, size in api_get("/repos/%s/%s/languages" % (USERNAME, repo["name"])).items():
                languages[name] = languages.get(name, 0) + size
        except Exception as error:
            print("Aviso: não foi possível obter linguagens de %s: %s" % (repo["name"], error))

    PROFILE_DIR.mkdir(exist_ok=True)
    stats = [
        ("Repositórios públicos", user.get("public_repos", 0)),
        ("Seguidores", user.get("followers", 0)),
        ("Estrelas recebidas", sum(r.get("stargazers_count", 0) for r in repos)),
        ("Forks", sum(r.get("forks_count", 0) for r in repos)),
    ]
    (PROFILE_DIR / "stats.svg").write_text(svg_card("Resumo do GitHub", stats), encoding="utf-8")
    if languages:
        (PROFILE_DIR / "languages.svg").write_text(language_svg(languages), encoding="utf-8")

    lines = [
        START,
        "## 📊 Painel do GitHub",
        "",
        '<p align="center"><img src="./profile/stats.svg" alt="Estatísticas do GitHub" width="100%"/></p>',
    ]
    if languages:
        lines += ['', '<p align="center"><img src="./profile/languages.svg" alt="Distribuição de linguagens" width="100%"/></p>']
    lines += ["", "### 🧩 Repositórios com atividade recente", ""]
    if repos:
        lines += ["| Projeto | Descrição | Linguagem | ⭐ | Atualizado |", "|---|---|---:|---:|---|"]
        for repo in repos[:8]:
            name = repo["name"]
            url = repo.get("html_url", "https://github.com/%s/%s" % (USERNAME, name))
            desc = (repo.get("description") or PROJECT_DESCRIPTIONS.get(name) or "Projeto em desenvolvimento.").replace("|", "\\|").replace("\n", " ")
            if len(desc) > 85:
                desc = desc[:82] + "..."
            lang = repo.get("language") or "—"
            stars = repo.get("stargazers_count", 0)
            pushed = (repo.get("pushed_at") or repo.get("updated_at") or "")[:10]
            lines.append("| [%s](%s) | %s | %s | %s | %s |" % (name, url, desc, lang, stars, pushed))
    else:
        lines.append("_Nenhum repositório público encontrado._")
    updated = datetime.now(timezone.utc).strftime("%d/%m/%Y às %H:%M UTC")
    lines += ["", "<sub>Atualizado automaticamente em %s por GitHub Actions.</sub>" % updated, END]
    block = "\n".join(lines)

    current = README.read_text(encoding="utf-8")
    if START in current and END in current:
        before, rest = current.split(START, 1)
        _, after = rest.split(END, 1)
        updated_readme = before + block + after
    else:
        anchor = "Este perfil reúne projetos acadêmicos, ferramentas pessoais e iniciativas em planejamento ou desenvolvimento. Nem todos estão concluídos: cada repositório apresenta seu próprio estágio de evolução."
        if anchor not in current:
            raise RuntimeError("Não foi possível localizar o ponto de inserção no README.")
        updated_readme = current.replace(anchor, anchor + "\n\n" + block, 1)
    README.write_text(updated_readme, encoding="utf-8")
    print("Painel atualizado: %s repositórios, %s linguagens." % (len(repos), len(languages)))

if __name__ == "__main__":
    main()
