"""The same comparisons serve Market Intelligence and the recruiter dashboard."""
from collections import Counter
from datetime import timedelta
import pandas as pd
import streamlit as st
from briefings import comparison_brief
from market_comparison import publication_comparison, compare_samples
from radar_core import decision_metrics, parse_stamp
from radar_ui import panel, comparison_bars
from skill_demand import (ROLES, current_sample, eligible, role_match, role_emerging,
                          evidence)
from benchmark_metrics import unique_offers

SCOPES = ["Web Analytics et UX/UI", *ROLES, "Tous les métiers du Radar"]


def _window_label(dt, end):
    return f"{dt:%d/%m/%y} – {end:%d/%m/%y}"


def _export(frame, key):
    st.download_button("Exporter la comparaison (CSV)",frame.to_csv(index=False,sep=";").encode("utf-8-sig"),
                       file_name="radar369-comparaison.csv",mime="text/csv",key=key+"_download")


def _compare(result, left, right, key):
    a,b=result["a"],result["b"]
    title, lines=comparison_brief(result,left,right)
    if not result["rows"]:
        panel("Synthèse",title,lines)
        return
    small = min(len(a),len(b)) < 10
    note = "Moins de 10 fiches dans au moins un groupe. Une seule annonce peut fortement modifier le résultat." if small else ""
    panel("Synthèse de la comparaison", title, lines, note=note)
    st.subheader("Part des offres par compétence")
    rows=result["rows"]
    order, size=st.columns([2,1])
    sort_by = order.radio("Classement",["Les plus citées","Les plus grands écarts","Communes aux deux groupes"],
                          horizontal=True,key=key+"_sort",label_visibility="collapsed")
    limit=size.selectbox("Lignes visibles",[10,20,50,"Toutes"],key=key+"_limit",label_visibility="collapsed",
                         format_func=lambda x:f"{x} compétences" if x!="Toutes" else "Toutes les compétences")
    if sort_by=="Les plus grands écarts":
        rows=sorted(rows,key=lambda x:-abs(x["delta"]))
    if sort_by=="Communes aux deux groupes":
        rows=[r for r in rows if r["left"] and r["right"]]
    if not rows:
        st.info("Aucune compétence citée dans les deux groupes. Choisis « Les plus citées » pour les comparer.")
        return
    comparison_bars(rows if limit=="Toutes" else rows[:limit],left,right,len(a),len(b))
    st.caption(f"Écart en points = part du groupe « {right} » moins celle du groupe « {left} ». "
               "Chaque cellule indique la part et le nombre de fiches sur la base du groupe. Les écarts utilisent les parts avant arrondi.")
    frame=pd.DataFrame(rows).rename(columns={"skill":"Compétence","left":left+" · offres","right":right+" · offres",
        "left_pct":left+" (%)","right_pct":right+" (%)","delta":"Écart (points)"})
    frame[left+" · base"]=len(a)
    frame[right+" · base"]=len(b)
    _export(frame,key)
    with st.expander("Vérifier dans les annonces"):
        skill=st.selectbox("Compétence à vérifier",[r["skill"] for r in rows],key=key+"_proof")
        proof=[{"Groupe":name, "Entreprise":r["Entreprise"],"Poste":r["Offre"],
                "Publication":r["Date de publication"],"Extrait":r["Extrait de la mention"],"Lien":r["Lien"]}
               for name,group in ((left,a),(right,b)) for r in evidence(group,skill)]
        if proof:
            st.dataframe(pd.DataFrame(proof),hide_index=True,use_container_width=True,
                         column_config={"Lien":st.column_config.LinkColumn("Offre",display_text="Ouvrir ↗")})


def _observations(ledger, jobs, role, companies, related, days):
    date=parse_stamp(ledger.get("generated_at"))
    result=role_emerging(ledger,jobs,role,companies,related,days,today=date.date() if date else None)
    if not ledger.get("days"):
        st.info("La collecte quotidienne n’a pas encore enregistré de journée. Utilise les dates de publication pour comparer les annonces conservées.")
        return
    start, middle, end=[parse_stamp(result[k]).date() for k in ("previous_start","recent_start","end")]
    left, right = _window_label(start,middle-timedelta(days=1)), _window_label(middle,end)
    st.caption(f"{left}   →   {right} · dates de première observation (UTC)")
    if not result["ready"]:
        old, new=result["observed_days"]
        lines=[f"Le Radar a enregistré {len(ledger['days'])} journées de collecte. Le premier relevé de chaque recruteur sert de référence.",
               f"Jours exploitables hors référence · {old} sur {days} avant, {new} sur {days} récemment.",
               f"Il faut {result['min_days']} jours exploitables par recruteur dans chaque période et {result['min_jobs']} nouvelles fiches décrites par période sur ce périmètre."]
        if result["companies"]:
            lines.append(f"{len(result['companies'])} recruteurs comparables, {result['previous_n']} offres avant et {result['recent_n']} récemment.")
        else:
            lines.append("Aucun recruteur ne remplit encore les critères sur les deux périodes.")
        panel("Synthèse du suivi", "Le recul est insuffisant pour mesurer une évolution", lines,
              note="Choisis « Dates de publication » pour comparer dès maintenant les annonces datées qui ont été conservées.")
        return
    signals=result["signals"]
    lines=[f"Chez {len(result['companies'])} recruteurs comparables, {result['previous_n']} nouvelles annonces avant et {result['recent_n']} récemment."]
    if signals:
        first=signals[0]
        lines.append(f"{first['skill']} passe de {first['previous_share']} % à {first['recent_share']} % (+{first['delta_pp']} points).")
    panel("Synthèse du suivi", f"{len(signals)} compétences en progression" if signals else "Aucune hausse au-dessus du seuil",
          lines,note="Une progression exige au moins 3 mentions récentes et une hausse de 5 points. Les écarts restent descriptifs.")
    if result["movements"]:
        frame=pd.DataFrame(result["movements"]).rename(columns={"skill":"Compétence","previous_count":"Avant","recent_count":"Récent",
            "previous_share":"Avant (%)","recent_share":"Récent (%)","delta_pp":"Écart (points)"})
        frame["Signal"]=frame["Compétence"].map({s["skill"]:s["label"] for s in signals}).fillna("—")
        st.dataframe(frame,hide_index=True,use_container_width=True)
        _export(frame, "observation_"+("role" if role else "all"))
        if signals:
            with st.expander("Références des nouvelles offres"):
                for r in signals:
                    st.text(r["skill"]+" · "+", ".join(map(str, r["evidence_ids"])))


def periods(jobs, ledger, key, role=None, related=True, companies=None):
    cols=st.columns([1.7,1])
    mode=cols[0].radio("Comparer selon",["Dates de publication","Premières observations"],horizontal=True,key=key+"_date")
    days=cols[1].selectbox("Durée de chaque période",[7,14,30,60],index=2,format_func=lambda n:f"{n} jours",key=key+"_period")
    if mode=="Premières observations":
        _observations(ledger,jobs,role,companies,related,days)
        return
    common=st.checkbox("Garder uniquement les recruteurs présents sur les deux périodes",value=True,key=key+"_common")
    r=publication_comparison(jobs,days,role,related,companies,common)
    if not r["end"]:
        st.info("Aucune date de collecte valide pour délimiter les périodes.")
        return
    left=_window_label(r["start"],r["middle"]-timedelta(days=1))
    right=_window_label(r["middle"],r["end"])
    st.caption(f"{left}  ·  {len(r['a'])} fiches    →    {right}  ·  {len(r['b'])} fiches. "
               f"{len(r['common'])} recruteurs présents sur les deux périodes.")
    st.caption("Annonces conservées, actives ou closes, datées par l’employeur. Les offres retirées avant la collecte peuvent manquer. "
               "Ces écarts décrivent les archives disponibles et ne prouvent pas une tendance du marché.")
    if common and not r["common"] and min(r["available"]):
        st.info("Aucun recruteur commun. Décoche le filtre pour comparer les deux groupes d’entreprises différents.")
    elif not min(r["available"]):
        st.info("Une période ne contient aucune fiche datée exploitable. Élargis la durée ou le périmètre métier.")
    _compare(r,left,right,key)
    with st.expander("Périmètre et dates écartées"):
        st.write(f"Avant le filtre des employeurs communs · {r['available'][0]} et {r['available'][1]} annonces.")
        st.write(f"Sur ce périmètre, {r['undated']} fiches sans date de publication. Dans les deux périodes, {r['obsolete']} analyses avec un dictionnaire différent ou inconnu ont été exclues.")
        st.caption("Les dates suivent le calendrier UTC jusqu’au dernier relevé inclus. Chaque annonce est comptée une seule fois.")
        if r["common"]:
            st.text("Recruteurs communs · "+", ".join(r["common"]))


def render_comparator(jobs, ledger):
    mode=st.radio("Comparer",["Métiers","Recruteurs","Périodes"],horizontal=True,key="market_mode",label_visibility="collapsed")
    if mode=="Métiers":
        related=st.checkbox("Inclure les profils proches",True,key="market_adjacent")
        a,b=[current_sample(jobs, role, related=related)[1] for role in ROLES]
        names=sorted({j["company"] for j in a+b})
        selected=st.multiselect("Recruteurs",names,placeholder="Tous les recruteurs",key="market_companies")
        if selected:
            a,b=([r for r in group if r["company"] in selected] for group in (a,b))
        comparison=compare_samples(a,b)
        overlap=len(a)+len(b)-len(unique_offers(a+b))
        st.caption(f"Web Analytics · {len(a)} fiches chez {comparison['employers'][0]} recruteurs     /     "
                   f"UX/UI · {len(b)} fiches chez {comparison['employers'][1]} recruteurs. "
                   f"{overlap} fiches correspondent aux deux métiers.")
        _compare(comparison,"Web Analytics","UX/UI","roles")
        return
    scope=st.selectbox("Périmètre",SCOPES,key="scope_"+mode)
    related=st.checkbox("Inclure les profils proches",True,key="related_"+mode) if scope!=SCOPES[-1] else True
    role=scope if scope in ROLES else None
    if scope==SCOPES[0]:
        jobs={**jobs,"jobs":[j for j in jobs["jobs"] if any(role_match(j,r,related) for r in ROLES)]}
    if mode=="Périodes":
        periods(jobs,ledger,"market",role,related)
        return
    rows=[r for r in unique_offers(decision_metrics({},jobs)["evidence_jobs"]) if eligible(r)
          and (not role or role_match(r,role,related))]
    counts=Counter(r["company"] for r in rows)
    names=sorted(counts,key=lambda c:(-counts[c],c))
    if len(names)<2:
        st.info("Il faut deux recruteurs avec des annonces vérifiées et décrites. Élargis le périmètre ou consulte les périodes.")
        return
    a,b=st.columns(2)
    label=lambda c:f"{c} · {counts[c]} fiches"
    first=a.selectbox("Recruteur A",names,format_func=label,key="market_a")
    second=b.selectbox("Recruteur B",[c for c in names if c!=first],format_func=label,key="market_b")
    _compare(compare_samples(*[[j for j in rows if j["company"]==c] for c in (first,second)]),first,second,"employers")
