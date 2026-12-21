"""Filtres Jinja : texte des ressources et rendu Markdown minimal (rapport d'évaluation)."""
import re

from markupsafe import Markup, escape


def _inline(s):
    s = str(escape(s))
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"_(.+?)_", r"<em>\1</em>", s)
    return s


def texte_riche(texte):
    """Paragraphes séparés par une ligne vide ; lignes commençant par « - » -> liste."""
    html = []
    for bloc in re.split(r"\n\s*\n", texte or ""):
        lignes = [l for l in bloc.split("\n") if l.strip()]
        if not lignes:
            continue
        intro = [l for l in lignes if not l.lstrip().startswith("- ")]
        items = [l.lstrip()[2:] for l in lignes if l.lstrip().startswith("- ")]
        if intro:
            html.append("<p>" + "<br>".join(_inline(l) for l in intro) + "</p>")
        if items:
            html.append("<ul>" + "".join(f"<li>{_inline(i)}</li>" for i in items) + "</ul>")
    return Markup("".join(html))


def markdown_simple(md):
    html, tableau, liste = [], [], False

    def vider_tableau():
        if not tableau:
            return
        lignes = [l for l in tableau if not re.match(r"^\|[\s\-|]+\|$", l)]
        out = ['<div class="table-responsive"><table class="table table-sm table-bordered align-middle">']
        for i, l in enumerate(lignes):
            cellules = [c.strip() for c in l.strip("|").split("|")]
            tag = "th" if i == 0 else "td"
            out.append("<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in cellules) + "</tr>")
        out.append("</table></div>")
        html.append("".join(out))
        tableau.clear()

    for ligne in (md or "").split("\n"):
        if ligne.startswith("|"):
            tableau.append(ligne)
            continue
        vider_tableau()
        if ligne.startswith("- "):
            if not liste:
                html.append("<ul>")
                liste = True
            html.append(f"<li>{_inline(ligne[2:])}</li>")
            continue
        if liste:
            html.append("</ul>")
            liste = False
        if ligne.startswith("### "):
            html.append(f"<h6>{_inline(ligne[4:])}</h6>")
        elif ligne.startswith("## "):
            html.append(f"<h5 class='mt-4'>{_inline(ligne[3:])}</h5>")
        elif ligne.startswith("# "):
            html.append(f"<h4>{_inline(ligne[2:])}</h4>")
        elif ligne.strip():
            html.append(f"<p>{_inline(ligne)}</p>")
    vider_tableau()
    if liste:
        html.append("</ul>")
    return Markup("\n".join(html))
