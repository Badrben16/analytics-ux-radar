"""Small shared presentation helpers. All dynamic HTML text is escaped."""
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import streamlit as st
from radar_core import parse_stamp
from briefings import news_brief


def theme():
    css = (Path(__file__).parent / "assets" / "radar.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def stamp(value):
    dt = parse_stamp(value)
    return dt.astimezone(ZoneInfo("Europe/Paris")).strftime("%d/%m/%Y · %H:%M") if dt else "Date indisponible"


def source_link(item):
    url = item.get("url") or ""
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            return ""
    except ValueError:
        return ""
    title = escape(item.get("title") or "Consulter la source")
    return (f'<a class="r-link" href="{escape(url)}" target="_blank" rel="noopener noreferrer">'
            f'{title} <span aria-hidden="true">↗</span></a>')


def panel(label, title, lines, *, tone="ink", note="", link=None):
    """Reusable brief, also returned as text for the Markdown export."""
    content = "".join(f"<p>{escape(line)}</p>" for line in lines)
    detail = f'<div class="r-note">{escape(note)}</div>' if note else ""
    target = source_link(link) if link else ""
    st.markdown(
        f'<article class="r-panel r-{tone}"><div class="r-tag">{escape(label)}</div>'
        f'<h3>{escape(title)}</h3>{content}{detail}{target}</article>', unsafe_allow_html=True)
    return [f"## {label}", title, *lines, note, (link.get("url") if target else ""), ""]


def news_card(label, window, ranked=None, change=False):
    title, lines, examples = news_brief(window, include_change=change)
    note = ""
    if ranked:
        top = ranked[0]
        note = f"Recrutement · {top['Compétence']} figure dans {top['Offres']} offres sur {top['Base']}."
    elif ranked is not None:
        note = "Recrutement · Aucune compétence vérifiable sur ce périmètre."
    elif examples:
        note = "À tester · " + window["rows"][0]["why"] if window["rows"] and window["rows"][0]["recent"] else ""
    tone = "web" if "Web" in label else "ux" if "UX" in label else "ink"
    return panel(label, title, lines, tone=tone, note=note, link=examples[0] if examples else None)


def comparison_bars(rows, left, right, n_left, n_right):
    def bar(value, count, base, group):
        label = f"{value:.1f}".replace(".", ",")
        return (f'<div class="r-value"><div class="r-track"><div class="{group}" style="width:{value}%"></div></div>'
                f'<span>{label} %</span><small>{count}/{base}</small></div>')
    body = []
    for r in rows:
        delta = f"{r['delta']:+.1f}".replace(".", ",") if r["delta"] else "0,0"
        body.append(f'<tr><th scope="row">{escape(r["skill"])}</th>'
                    f'<td>{bar(r["left_pct"], r["left"], n_left, "r-a")}</td>'
                    f'<td>{bar(r["right_pct"], r["right"], n_right, "r-b")}</td>'
                    f'<td>{delta}</td></tr>')
    st.markdown('<div class="r-scroll"><table class="r-table"><thead><tr><th>Compétence</th>'
                f'<th><i class="r-a"></i>{escape(left)} · {n_left}</th>'
                f'<th><i class="r-b"></i>{escape(right)} · {n_right}</th>'
                f'<th>Écart (pts)</th></tr></thead><tbody>{"".join(body)}</tbody></table></div>',
                unsafe_allow_html=True)


def rank_list(rows, total, tone="web"):
    if not rows or not total:
        st.caption("Aucune mention exploitable pour cette sélection.")
        return
    body = []
    for name, count in rows:
        pct = 100 * count / total
        body.append(f'<div class="r-rank"><span>{escape(name)}</span>'
                    f'<div class="r-track"><div class="r-{tone}" style="width:{pct}%"></div></div>'
                    f'<b>{count}/{total}</b><span>{pct:.0f} %</span></div>')
    st.markdown('<div class="r-list">' + "".join(body) + '</div>', unsafe_allow_html=True)
