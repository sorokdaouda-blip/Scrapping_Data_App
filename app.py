"""FRONT : application Streamlit  —  lancer avec :  streamlit run app.py

Le scraping, le nettoyage et la base SQLite sont dans backend.py (inchangé).
Ici : thème « entreprise », navigation à gauche et 7 pages :
  1. Vue d'ensemble      synthèse multi-sources + points clés
  2. Analyse du marché   filtres, KPI, graphiques, données (par source)
  3. Opportunités        annonces sous le prix du marché
  4. Qualité des données score de qualité, complétude, valeurs aberrantes
  5. Collecte            scraping Selenium + historique des exécutions
  6. Données brutes      CSV de Web Scraper (sans code)
  7. Évaluation          formulaires Kobo / Google Forms
"""
import itertools
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import backend

# =====================================================================
# RÉGLAGES
# =====================================================================
RAW_DIR = Path("data_no_code")   # CSV bruts de Web Scraper

KOBO_URL = "https://ee.kobotoolbox.org/x/REMPLACE_MOI"                       # <-- ton lien Kobo
GOOGLE_FORM_URL = "https://docs.google.com/forms/d/e/REMPLACE_MOI/viewform"  # <-- ton lien Google Forms

CURRENT_YEAR = datetime.now().year

# Colonnes utilisées par le dashboard pour chaque source
VIEW = {
    "Dakar-Auto": {"gearbox": "transmission", "donuts": ["vehicle_category", "fuel_type", "condiction"]},
    "Gaaraas": {"gearbox": "gearbox_type", "donuts": ["region_of_sale"]},
}
LABELS = {"brand": "Marque", "model": "Modèle", "year": "Année", "condiction": "État",
          "price": "Prix (FCFA)", "mileage": "Kilométrage (km)", "transmission": "Boîte",
          "gearbox_type": "Boîte", "fuel_type": "Carburant", "owner": "Vendeur",
          "image_url": "Image", "vehicle_category": "Catégorie", "region_of_sale": "Région"}

PALETTE = ["#2563EB", "#0EA5E9", "#14B8A6", "#F59E0B", "#8B5CF6",
           "#EF4444", "#64748B", "#22C55E", "#EC4899", "#F97316"]

PAGES = [  # (clé, libellé, icône Material)
    ("overview", "Vue d'ensemble", ":material/space_dashboard:"),
    ("market", "Analyse du marché", ":material/analytics:"),
    ("deals", "Opportunités", ":material/local_offer:"),
    ("quality", "Qualité des données", ":material/verified:"),
    ("scrape", "Collecte (Selenium)", ":material/travel_explore:"),
    ("raw", "Données brutes", ":material/folder_open:"),
    ("feedback", "Évaluation", ":material/rate_review:"),
]


def _svg(inner):
    return ('<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">' + inner + "</svg>")


ICONS = {  # icônes type « feather » pour les cartes KPI
    "bar": _svg('<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/>'
                '<line x1="6" y1="20" x2="6" y2="14"/>'),
    "dollar": _svg('<line x1="12" y1="1" x2="12" y2="23"/>'
                   '<path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'),
    "activity": _svg('<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>'),
    "database": _svg('<ellipse cx="12" cy="5" rx="9" ry="3"/>'
                     '<path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>'
                     '<path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>'),
    "tag": _svg('<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/>'
                '<line x1="7" y1="7" x2="7.01" y2="7"/>'),
    "layers": _svg('<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/>'
                   '<polyline points="2 12 12 17 22 12"/>'),
    "check": _svg('<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>'),
    "alert": _svg('<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
                  '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>'),
    "clock": _svg('<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>'),
    "award": _svg('<circle cx="12" cy="8" r="7"/><polyline points="8.21 13.89 7 23 12 20 17 23 15.79 13.88"/>'),
    "down": _svg('<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/>'),
}

CSS = """
<style>
.stApp {background:#F1F5F9;}
.block-container {padding-top:1.2rem; padding-bottom:3rem; max-width:1400px;}
#MainMenu, footer {visibility:hidden;}
header[data-testid="stHeader"] {background:transparent;}

/* ---------- barre latérale ---------- */
section[data-testid="stSidebar"] {background:#FFFFFF; border-right:1px solid #E2E8F0;}
section[data-testid="stSidebar"] .stButton>button {
    justify-content:flex-start; border:0; background:transparent; color:#334155;
    font-weight:500; box-shadow:none; padding:.55rem .8rem; border-radius:10px;}
section[data-testid="stSidebar"] .stButton>button:hover {background:#EFF6FF; color:#1D4ED8;}
section[data-testid="stSidebar"] .stButton>button[kind="primary"],
section[data-testid="stSidebar"] .stButton>button[data-testid="stBaseButton-primary"] {
    background:#EFF6FF; color:#1D4ED8; font-weight:600; box-shadow:inset 3px 0 0 #2563EB;}
.brand {display:flex; align-items:center; gap:12px; padding:4px 4px 14px;}
.brand .logo {width:40px; height:40px; border-radius:11px; background:linear-gradient(135deg,#1E3A8A,#2563EB);
    color:#fff; font-weight:700; display:flex; align-items:center; justify-content:center;}
.brand .bn {font-weight:700; color:#0F172A; line-height:1.1;}
.brand .bsub {font-size:.75rem; color:#64748B;}
.nav-title {font-size:.7rem; font-weight:700; letter-spacing:.08em; color:#94A3B8; margin:6px 4px 6px;}
.status {background:#F8FAFC; border:1px solid #E2E8F0; border-radius:12px; padding:10px 12px;
    font-size:.78rem; color:#475569;}
.status b {color:#0F172A;}

/* ---------- bandeau de page ---------- */
.banner {background:linear-gradient(120deg,#0B1B3A 0%,#1E3A8A 55%,#2563EB 100%); border-radius:16px;
    padding:24px 30px; margin-bottom:20px; display:flex; justify-content:space-between;
    align-items:center; gap:16px; box-shadow:0 8px 24px rgba(30,58,138,.25);}
.banner .bt {color:#fff; font-size:1.65rem; font-weight:700; line-height:1.2;}
.banner .bs {color:#BFDBFE; margin-top:4px; font-size:.95rem;}
.chip {background:rgba(255,255,255,.14); color:#fff; border:1px solid rgba(255,255,255,.25);
    border-radius:999px; padding:6px 14px; font-size:.8rem; white-space:nowrap;}

/* ---------- cartes KPI ---------- */
.kpi {background:#fff; border:1px solid #E2E8F0; border-radius:14px; padding:16px 18px;
    box-shadow:0 1px 2px rgba(15,23,42,.05);}
.kpi-top {display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;}
.kpi .l {color:#64748B; font-size:.74rem; font-weight:600; text-transform:uppercase; letter-spacing:.05em;}
.kpi .v {color:#0F172A; font-size:1.6rem; font-weight:700; line-height:1.1;}
.kpi .s {color:#64748B; font-size:.8rem; margin-top:6px;}
.ico {width:38px; height:38px; border-radius:10px; display:flex; align-items:center; justify-content:center;}
.ico svg {width:20px; height:20px; stroke:currentColor; fill:none; stroke-width:2;
    stroke-linecap:round; stroke-linejoin:round;}
.tone-blue {background:#DBEAFE; color:#1D4ED8;}
.tone-green {background:#DCFCE7; color:#15803D;}
.tone-amber {background:#FEF3C7; color:#B45309;}
.tone-red {background:#FEE2E2; color:#B91C1C;}
.tone-violet {background:#EDE9FE; color:#6D28D9;}
.tone-slate {background:#E2E8F0; color:#334155;}

/* ---------- cartes (conteneurs) ---------- */
[class*="st-key-card_"] {background:#fff; border:1px solid #E2E8F0; border-radius:14px;
    padding:14px 16px; box-shadow:0 1px 2px rgba(15,23,42,.05);}
.sec {font-weight:700; color:#0F172A; font-size:1.02rem; margin:4px 0 8px;}
.insight {display:flex; gap:12px; align-items:center; padding:9px 0; border-bottom:1px solid #F1F5F9; color:#334155;}
.insight:last-child {border-bottom:0;}
.insight .ico {flex:0 0 34px; width:34px; height:34px;}
.muted {color:#64748B; font-size:.85rem;}
.foot {text-align:center; color:#94A3B8; font-size:.78rem; margin-top:28px;}
.stButton>button, .stDownloadButton>button, .stLinkButton>a {border-radius:10px; font-weight:600;}
</style>
"""

_card_ids = itertools.count()   # clés uniques pour les cartes (reset à chaque exécution du script)


# =====================================================================
# DONNÉES
# =====================================================================
def db_stamp():
    p = Path(backend.DB_FILE)
    return p.stat().st_mtime if p.exists() else 0.0


@st.cache_data(show_spinner=False)
def _load(source, stamp):
    return backend.load_table(source)


def get(source):
    """Table nettoyée d'une source (cache invalidé quand la base change)."""
    return _load(source, db_stamp())


def prep(df):
    """Valeurs impossibles -> NaN, et ajout de l'âge du véhicule."""
    d = df.copy()
    d.loc[~d["year"].between(1980, CURRENT_YEAR + 1), "year"] = np.nan
    d.loc[d["price"] <= 0, "price"] = np.nan
    d.loc[d["mileage"] < 0, "mileage"] = np.nan
    d["age"] = (CURRENT_YEAR - d["year"]).clip(lower=0)
    return d


def unified():
    """Les deux sources dans un schéma commun (pour comparer)."""
    frames = []
    for s in backend.SOURCES:
        d = get(s)
        if d.empty:
            continue
        u = pd.DataFrame({"source": s, "brand": d["brand"], "model": d["model"], "year": d["year"],
                          "price": d["price"], "mileage": d["mileage"],
                          "gearbox": d[VIEW[s]["gearbox"]]})
        frames.append(u)
    if not frames:
        return pd.DataFrame(columns=["source", "brand", "model", "year", "price", "mileage", "gearbox", "age"])
    return prep(pd.concat(frames, ignore_index=True))


def clip_q(df, col, q=0.99):
    """Retire les valeurs extrêmes d'une colonne (pour des graphiques lisibles)."""
    s = df[col].dropna()
    return df if s.empty else df[df[col].isna() | (df[col] <= s.quantile(q))]


# =====================================================================
# OUTILS D'AFFICHAGE
# =====================================================================
def fmt(v):
    return "—" if pd.isna(v) else f"{v:,.0f}".replace(",", " ")


def short(v):
    """2 300 000 -> '2,3 M'."""
    if pd.isna(v):
        return "—"
    a = abs(v)
    if a >= 1e9:
        s = f"{v / 1e9:.2f} Md"
    elif a >= 1e6:
        s = f"{v / 1e6:.1f} M"
    elif a >= 1e4:
        s = f"{v / 1e3:.0f} k"
    else:
        s = f"{v:,.0f}".replace(",", " ")
    return s.replace(".", ",")


def card():
    return st.container(key=f"card_{next(_card_ids)}")


def kpi(label, value, sub="", icon="bar", tone="blue"):
    st.markdown(f'<div class="kpi"><div class="kpi-top"><div class="l">{label}</div>'
                f'<div class="ico tone-{tone}">{ICONS[icon]}</div></div>'
                f'<div class="v">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)


def kpi_row(items):
    for col, it in zip(st.columns(len(items)), items):
        with col:
            kpi(*it)
    st.write("")


def section(title):
    st.markdown(f'<div class="sec">{title}</div>', unsafe_allow_html=True)


def header(title, subtitle):
    stamp = db_stamp()
    chip = (f"Base mise à jour le {datetime.fromtimestamp(stamp):%d/%m/%Y à %H:%M}"
            if stamp else "Base de données vide")
    st.markdown(f'<div class="banner"><div><div class="bt">{title}</div>'
                f'<div class="bs">{subtitle}</div></div><div class="chip">{chip}</div></div>',
                unsafe_allow_html=True)


def style(fig, height=360):
    fig.update_layout(template="plotly_white", height=height, colorway=PALETTE,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color="#334155", size=12), margin=dict(l=10, r=10, t=50, b=10),
                      legend_title_text="", title=dict(font=dict(size=15, color="#0F172A"), x=0.01))
    fig.update_xaxes(gridcolor="#E2E8F0", zeroline=False)
    fig.update_yaxes(gridcolor="#E2E8F0", zeroline=False)
    return fig


def show(fig, height=360):
    """Graphique Plotly dans une carte blanche."""
    with card():
        st.plotly_chart(style(fig, height), width="stretch", config={"displayModeBar": False})


def table_config(df):
    cfg = {}
    for c in df.columns:
        lab = LABELS.get(c, c)
        if c == "image_url":
            cfg[c] = st.column_config.ImageColumn(lab)
        elif c in ("price", "mileage", "year"):
            cfg[c] = st.column_config.NumberColumn(lab, format="%d")
        else:
            cfg[c] = st.column_config.TextColumn(lab)
    return cfg


def go_to(page):
    st.session_state.page = page


def empty_state(msg="Aucune donnée dans la base pour le moment."):
    with card():
        section("Aucune donnée disponible")
        st.write(msg)
        st.button("Aller à la collecte", icon=":material/travel_explore:", on_click=go_to,
                  args=("scrape",), type="primary")


# =====================================================================
# ANALYSES
# =====================================================================
def depreciation(u):
    """Perte de valeur moyenne par an (régression log-prix ~ âge)."""
    d = u.dropna(subset=["price", "age"])
    d = d[d["age"] <= 20]
    if len(d) < 30 or d["age"].nunique() < 3:
        return None
    slope = np.polyfit(d["age"], np.log(d["price"]), 1)[0]
    return 1 - np.exp(slope)


def insights(u):
    """Points clés générés automatiquement : liste de (icône, ton, texte HTML)."""
    out = []
    vc = u["brand"].value_counts()
    if len(vc):
        out.append(("award", "blue", f"<b>{vc.index[0]}</b> est la marque la plus présente "
                                     f"({vc.iloc[0] / len(u):.0%} des annonces)."))
    g = u.dropna(subset=["price"]).groupby("brand")["price"].agg(["median", "size"])
    g = g[g["size"] >= 20]
    if len(g):
        top = g["median"].idxmax()
        out.append(("dollar", "violet", f"Marque la plus chère (≥ 20 annonces) : <b>{top}</b>, "
                                        f"prix médian {short(g.loc[top, 'median'])} FCFA."))
    gb = u["gearbox"].dropna().astype(str)
    if len(gb) > 50:
        share = gb.str.contains("auto", case=False).mean()
        out.append(("activity", "green", f"Les boîtes automatiques représentent <b>{share:.0%}</b> "
                                         "des annonces renseignées."))
    dep = depreciation(u)
    if dep is not None:
        out.append(("down", "amber", f"Un véhicule perd en moyenne environ <b>{dep:.0%}</b> de sa valeur par an."))
    med = u.groupby("source")["price"].median().dropna()
    if len(med) == 2:
        lo, hi = med.idxmin(), med.idxmax()
        out.append(("tag", "slate", f"Prix médian plus bas sur <b>{lo}</b> ({short(med[lo])} FCFA) "
                                    f"que sur <b>{hi}</b> ({short(med[hi])} FCFA)."))
    return out


def score_deals(df):
    """Compare chaque prix à la médiane de son groupe (modèle+année, sinon marque+année, sinon marque)."""
    d = df.dropna(subset=["price", "brand"]).copy()
    ref = pd.Series(np.nan, index=d.index)
    basis = pd.Series("", index=d.index)
    for cols, name in ((["brand", "model", "year"], "modèle + année"),
                       (["brand", "year"], "marque + année"), (["brand"], "marque")):
        grp = d.groupby(cols, dropna=True)["price"]
        med, cnt = grp.transform("median"), grp.transform("size")
        mask = ref.isna() & (cnt >= 5)
        ref[mask] = med[mask]
        basis[mask] = name
    d["ref_price"] = ref
    d["basis"] = basis
    d = d.dropna(subset=["ref_price"])
    d["gap_pct"] = (d["price"] / d["ref_price"] - 1) * 100
    return d


def quality_report(df, source):
    cols = backend.SOURCES[source]["columns"]
    n = len(df)
    miss = df[cols].isna().mean() * 100
    bad_year = int((~df["year"].dropna().between(1980, CURRENT_YEAR + 1)).sum())
    bad_price = int((df["price"].dropna() <= 0).sum())
    p = df["price"].where(df["price"] > 0).dropna()
    outliers = 0
    if len(p) > 10:
        q1, q3 = p.quantile([0.25, 0.75])
        iqr = q3 - q1
        outliers = int(((p < q1 - 3 * iqr) | (p > q3 + 3 * iqr)).sum())
    score = 100 - miss.mean() - (bad_year + bad_price) / n * 100 - 0.5 * outliers / n * 100
    return {"n": n, "miss": miss, "bad_year": bad_year, "bad_price": bad_price,
            "outliers": outliers, "score": float(np.clip(score, 0, 100))}


# =====================================================================
# PAGE 1 : VUE D'ENSEMBLE
# =====================================================================
def page_overview():
    header("Vue d'ensemble", "Synthèse du marché automobile au Sénégal : Dakar-Auto et Gaaraas")
    u = unified()
    if u.empty:
        empty_state("Lance une première collecte pour alimenter le tableau de bord.")
        return

    kpi_row([
        ("Annonces", fmt(len(u)), f"{u['source'].nunique()} source(s) de données", "layers", "blue"),
        ("Prix médian", short(u["price"].median()), "FCFA, toutes sources", "dollar", "green"),
        ("Âge moyen", f"{u['age'].mean():.1f} ans", f"Année médiane : {fmt(u['year'].median())}", "clock", "amber"),
        ("Marques", fmt(u["brand"].nunique()), f"{fmt(u['model'].nunique())} modèles", "tag", "violet"),
        ("Prix renseignés", f"{u['price'].notna().mean():.0%}", "Complétude de la colonne prix", "check", "slate"),
    ])

    a, b = st.columns(2)
    with a:
        n = u["source"].value_counts().reset_index()
        n.columns = ["source", "n"]
        show(px.pie(n, names="source", values="n", hole=0.6, title="Répartition des annonces par source"), 340)
    with b:
        bx = clip_q(u.dropna(subset=["price"]), "price")
        show(px.box(bx, x="source", y="price", color="source", title="Distribution des prix par source",
                    labels={"price": "Prix (FCFA)", "source": ""}), 340)

    a, b = st.columns(2)
    top = u["brand"].value_counts().head(10).index
    with a:
        n = u[u["brand"].isin(top)].groupby(["brand", "source"]).size().reset_index(name="n")
        order = n.groupby("brand")["n"].sum().sort_values().index
        show(px.bar(n, x="n", y="brand", color="source", orientation="h", title="Top 10 des marques",
                    labels={"n": "Annonces", "brand": ""}, category_orders={"brand": list(order)}), 380)
    with b:
        m = (u[u["brand"].isin(top)].groupby("brand")["price"].median().dropna().sort_values().reset_index())
        show(px.bar(m, x="price", y="brand", orientation="h", title="Prix médian des 10 marques les plus présentes",
                    labels={"price": "Prix médian (FCFA)", "brand": ""}), 380)

    a, b = st.columns([1, 1.4])
    with a:
        with card():
            section("Points clés")
            html = "".join(f'<div class="insight"><div class="ico tone-{tone}">{ICONS[ic]}</div><div>{txt}</div></div>'
                           for ic, tone, txt in insights(u))
            st.markdown(html or '<span class="muted">Pas assez de données.</span>', unsafe_allow_html=True)
    with b:
        with card():
            section("Comparaison des sources")
            rows = []
            for s, d in u.groupby("source"):
                rows.append({"Source": s, "Annonces": len(d), "Marques": d["brand"].nunique(),
                             "Prix médian": d["price"].median(), "Prix moyen": d["price"].mean(),
                             "Km médian": d["mileage"].median(), "Année médiane": d["year"].median(),
                             "Prix renseignés": d["price"].notna().mean() * 100})
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True, column_config={
                "Annonces": st.column_config.NumberColumn(format="%d"),
                "Marques": st.column_config.NumberColumn(format="%d"),
                "Prix médian": st.column_config.NumberColumn(format="%d"),
                "Prix moyen": st.column_config.NumberColumn(format="%d"),
                "Km médian": st.column_config.NumberColumn(format="%d"),
                "Année médiane": st.column_config.NumberColumn(format="%d"),
                "Prix renseignés": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f %%"),
            })


# =====================================================================
# PAGE 2 : ANALYSE DU MARCHÉ
# =====================================================================
def apply_filters(raw, source):
    g = VIEW[source]["gearbox"]
    with card():
        section("Filtres")
        c = st.columns(4)
        brands = c[0].multiselect("Marque", sorted(raw["brand"].dropna().unique()),
                                  placeholder="Toutes les marques", key=f"f_brand_{source}")
        gears = c[1].multiselect("Boîte de vitesses", sorted(raw[g].dropna().unique()),
                                 placeholder="Toutes", key=f"f_gear_{source}")
        y = raw["year"].dropna()
        p = raw["price"].dropna()
        yr = c[2].slider("Année", int(y.min()), int(y.max()), (int(y.min()), int(y.max())),
                         key=f"f_year_{source}") if len(y) and y.min() < y.max() else None
        pr = c[3].slider("Prix (M FCFA)", round(p.min() / 1e6, 1), round(p.max() / 1e6 + 0.05, 1),
                         (round(p.min() / 1e6, 1), round(p.max() / 1e6 + 0.05, 1)), step=0.1,
                         key=f"f_price_{source}") if len(p) and p.min() < p.max() else None
    df = raw
    if brands:
        df = df[df["brand"].isin(brands)]
    if gears:
        df = df[df[g].isin(gears)]
    if yr:
        df = df[df["year"].isna() | df["year"].between(*yr)]
    if pr:
        df = df[df["price"].isna() | df["price"].between(pr[0] * 1e6, pr[1] * 1e6)]
    return df


def page_market(source):
    header(f"Analyse du marché · {source}", "Explore les annonces avec des filtres, des KPI et des graphiques")
    raw = prep(get(source))
    if raw.empty:
        empty_state(f"La table de {source} est vide : lance une collecte.")
        return
    df = apply_filters(raw, source)
    if df.empty:
        st.info("Aucune annonce ne correspond aux filtres.")
        return
    view = VIEW[source]
    has_price = df["price"].notna().any()

    ref = raw["price"].median()
    delta = df["price"].median() / ref - 1 if has_price and pd.notna(ref) and ref else np.nan
    top = df["brand"].mode().iat[0] if df["brand"].notna().any() else "—"
    kpi_row([
        ("Annonces", fmt(len(df)), f"{len(df) / len(raw):.0%} du stock {source}", "layers", "blue"),
        ("Prix médian", short(df["price"].median()), "FCFA" + ("" if pd.isna(delta) else f" · {delta:+.0%} vs marché"),
         "dollar", "green"),
        ("Prix moyen", short(df["price"].mean()), "FCFA", "bar", "violet"),
        ("Km médian", short(df["mileage"].median()), "kilomètres", "activity", "amber"),
        ("Âge moyen", "—" if df["age"].isna().all() else f"{df['age'].mean():.1f} ans", "depuis la mise en circulation",
         "clock", "slate"),
        ("Marque n°1", str(top), f"{df['brand'].nunique()} marques", "award", "blue"),
    ])

    t1, t2, t3 = st.tabs(["Aperçu", "Prix & kilométrage", "Données"])

    with t1:
        a, b = st.columns(2)
        with a:
            n = df["brand"].value_counts().head(10).sort_values().reset_index()
            n.columns = ["brand", "n"]
            show(px.bar(n, x="n", y="brand", orientation="h", title="Top 10 des marques",
                        labels={"n": "Annonces", "brand": ""}))
        with b:
            yr = df["year"].dropna().astype(int).value_counts().sort_index().reset_index()
            yr.columns = ["year", "n"]
            show(px.area(yr, x="year", y="n", title="Annonces par année",
                         labels={"n": "Annonces", "year": "Année"}))
        donuts = [c for c in view["donuts"] if df[c].notna().any()]
        if donuts:
            for col, name in zip(st.columns(len(donuts)), donuts):
                vc = df[name].value_counts().head(8).reset_index()
                vc.columns = [name, "n"]
                with col:
                    show(px.pie(vc, names=name, values="n", hole=0.6, title=LABELS[name]), 340)
        models = (df.dropna(subset=["model"]).assign(vehicule=lambda d: d["brand"].astype(str) + " " + d["model"].astype(str))
                  ["vehicule"].value_counts().head(15).sort_values().reset_index())
        models.columns = ["vehicule", "n"]
        show(px.bar(models, x="n", y="vehicule", orientation="h", title="Top 15 des modèles",
                    labels={"n": "Annonces", "vehicule": ""}), 460)

    with t2:
        if not has_price:
            st.info("Graphiques de prix indisponibles : aucun prix exploitable. Relance le scraping.")
        else:
            top10 = df["brand"].value_counts().head(10).index
            a, b = st.columns(2)
            with a:
                avg = (df[df["brand"].isin(top10)].groupby("brand")["price"].median().dropna().sort_values().reset_index())
                show(px.bar(avg, x="price", y="brand", orientation="h", title="Prix médian par marque (top 10)",
                            labels={"price": "Prix médian (FCFA)", "brand": ""}))
            with b:
                show(px.histogram(clip_q(df.dropna(subset=["price"]), "price"), x="price", nbins=40,
                                  title="Distribution des prix (99 % des annonces)", labels={"price": "Prix (FCFA)"}))
            a, b = st.columns(2)
            with a:
                g = df.dropna(subset=["price", "year"]).groupby("year")["price"].agg(med="median", n="size").reset_index()
                g = g[g["n"] >= 3]
                if not g.empty:
                    fig = go.Figure()
                    fig.add_bar(x=g["year"], y=g["n"], name="Annonces", yaxis="y2", marker_color="rgba(37,99,235,.18)")
                    fig.add_scatter(x=g["year"], y=g["med"], name="Prix médian", mode="lines+markers",
                                    line=dict(color="#2563EB", width=3))
                    fig.update_layout(title="Dépréciation : prix médian selon l'année",
                                      yaxis=dict(title="Prix médian (FCFA)"),
                                      yaxis2=dict(overlaying="y", side="right", showgrid=False, title="Annonces"),
                                      legend=dict(orientation="h", y=-0.15))
                    show(fig)
            with b:
                gcol = view["gearbox"]
                bx = df.dropna(subset=["price", gcol])
                if not bx.empty:
                    show(px.box(clip_q(bx, "price"), x=gcol, y="price", color=gcol, title="Prix selon la boîte de vitesses",
                                labels={"price": "Prix (FCFA)", gcol: ""}))
            sc = df.dropna(subset=["price", "mileage"])
            if not sc.empty:
                sc = sc.sample(min(len(sc), 1500), random_state=1).copy()
                sc["Marque"] = sc["brand"].where(sc["brand"].isin(top10[:8]), "Autres")
                show(px.scatter(sc, x="mileage", y="price", color="Marque", hover_data=["model", "year"], opacity=0.7,
                                title="Kilométrage vs prix", labels={"mileage": "Kilométrage (km)", "price": "Prix (FCFA)"}),
                     460)

    with t3:
        show_df = df.drop(columns=["age"])
        with card():
            st.dataframe(show_df, width="stretch", height=480, column_config=table_config(show_df))
            st.download_button("Exporter la sélection (CSV)", show_df.to_csv(index=False).encode("utf-8"),
                               file_name=f"{source}_filtre.csv", mime="text/csv", icon=":material/download:")


# =====================================================================
# PAGE 3 : OPPORTUNITÉS
# =====================================================================
def page_deals(source):
    header(f"Opportunités · {source}", "Annonces proposées sous le prix habituel d'un véhicule comparable")
    raw = prep(get(source))
    d = score_deals(raw) if not raw.empty else pd.DataFrame()
    if d.empty:
        empty_state("Pas assez d'annonces avec un prix pour calculer des opportunités (minimum 5 par groupe).")
        return

    with card():
        section("Paramètres")
        c1, c2 = st.columns(2)
        seuil = c1.slider("Remise minimale par rapport au marché (%)", 5, 60, 20, key="deal_seuil")
        verif = c2.checkbox("Masquer les écarts > 70 % (probables erreurs de scraping)", value=True, key="deal_verif")
    st.write("")
    deals = d[d["gap_pct"] <= -seuil]
    if verif:
        deals = deals[deals["gap_pct"] >= -70]
    deals = deals.sort_values("gap_pct")

    kpi_row([
        ("Annonces analysées", fmt(len(d)), "avec prix de référence", "layers", "blue"),
        ("Opportunités", fmt(len(deals)), f"≥ {seuil} % sous le marché", "tag", "green"),
        ("Remise moyenne", "—" if deals.empty else f"{deals['gap_pct'].mean():.0f} %", "sur les opportunités", "down", "amber"),
        ("Meilleure remise", "—" if deals.empty else f"{deals['gap_pct'].min():.0f} %", "écart maximal retenu", "award", "violet"),
    ])
    if deals.empty:
        st.info("Aucune opportunité avec ce seuil : baisse la remise minimale.")
        return

    a, b = st.columns([1, 1.6])
    with a:
        show(px.histogram(d[d["gap_pct"].between(-100, 100)], x="gap_pct", nbins=50,
                          title="Écart au prix du marché (%)", labels={"gap_pct": "Écart (%)"}), 380)
    with b:
        with card():
            section("Meilleures offres")
            cols = [c for c in ("image_url", "brand", "model", "year", "price", "ref_price", "gap_pct", "mileage", "basis")
                    if c in deals.columns]
            cfg = table_config(deals[cols])
            cfg["ref_price"] = st.column_config.NumberColumn("Prix du marché", format="%d")
            cfg["gap_pct"] = st.column_config.NumberColumn("Écart", format="%.0f %%")
            cfg["basis"] = st.column_config.TextColumn("Référence")
            st.dataframe(deals[cols].head(200), width="stretch", height=380, hide_index=True, column_config=cfg)
            st.download_button("Exporter les opportunités (CSV)", deals[cols].to_csv(index=False).encode("utf-8"),
                               file_name=f"{source}_opportunites.csv", mime="text/csv", icon=":material/download:")
    st.caption("Méthode : le prix de chaque annonce est comparé à la médiane des annonces comparables "
               "(même modèle et même année, sinon même marque et année, sinon même marque ; 5 annonces minimum).")


# =====================================================================
# PAGE 4 : QUALITÉ DES DONNÉES
# =====================================================================
def quality_block(source):
    df = get(source)
    if df.empty:
        st.info(f"Aucune donnée pour {source}.")
        return
    q = quality_report(df, source)
    tone = "green" if q["score"] >= 90 else "amber" if q["score"] >= 75 else "red"
    kpi_row([
        ("Score de qualité", f"{q['score']:.0f} / 100", "complétude, validité, aberrations", "check", tone),
        ("Lignes", fmt(q["n"]), f"{len(backend.SOURCES[source]['columns'])} colonnes", "database", "blue"),
        ("Complétude moyenne", f"{100 - q['miss'].mean():.1f} %", "cellules renseignées", "layers", "violet"),
        ("Années invalides", fmt(q["bad_year"]), f"hors 1980–{CURRENT_YEAR + 1}", "alert", "amber" if q["bad_year"] else "green"),
        ("Prix aberrants", fmt(q["outliers"]), "méthode IQR × 3", "alert", "amber" if q["outliers"] else "green"),
    ])
    a, b = st.columns([1, 1.6])
    with a:
        color = {"green": "#22C55E", "amber": "#F59E0B", "red": "#EF4444"}[tone]
        fig = go.Figure(go.Indicator(mode="gauge+number", value=q["score"], number={"suffix": " / 100"},
                                     gauge=dict(axis=dict(range=[0, 100]), bar=dict(color=color),
                                                steps=[dict(range=[0, 75], color="#FEE2E2"),
                                                       dict(range=[75, 90], color="#FEF3C7"),
                                                       dict(range=[90, 100], color="#DCFCE7")])))
        show(fig.update_layout(title="Score global"), 340)
    with b:
        comp = (100 - q["miss"]).sort_values().reset_index()
        comp.columns = ["col", "pct"]
        comp["col"] = comp["col"].map(lambda c: LABELS.get(c, c))
        show(px.bar(comp, x="pct", y="col", orientation="h", title="Complétude par colonne (%)",
                    labels={"pct": "% renseigné", "col": ""}, range_x=[0, 100]), 340)
    with card():
        section("Contrôles réalisés")
        ok = lambda cond: "✅ Conforme" if cond else "⚠️ À vérifier"
        st.dataframe(pd.DataFrame([
            {"Contrôle": "Colonnes complètes à 100 %", "Résultat": f"{int((q['miss'] == 0).sum())} / {len(q['miss'])}",
             "Statut": ok(q["miss"].max() < 5)},
            {"Contrôle": "Années plausibles", "Résultat": f"{q['bad_year']} invalide(s)", "Statut": ok(q["bad_year"] == 0)},
            {"Contrôle": "Prix strictement positifs", "Résultat": f"{q['bad_price']} invalide(s)", "Statut": ok(q["bad_price"] == 0)},
            {"Contrôle": "Prix aberrants (IQR × 3)", "Résultat": f"{q['outliers']} valeur(s)", "Statut": ok(q["outliers"] / q["n"] < 0.01)},
        ]), width="stretch", hide_index=True)


def page_quality():
    header("Qualité des données", "Fiabilité des données collectées avant analyse")
    tabs = st.tabs(list(backend.SOURCES))
    for tab, s in zip(tabs, backend.SOURCES):
        with tab:
            quality_block(s)


# =====================================================================
# PAGE 5 : COLLECTE
# =====================================================================
def page_scrape(source, nb_pages):
    header(f"Collecte · {source}", "Scraping Selenium, nettoyage automatique et ajout à la base SQLite")
    kpi_row([
        ("Source", source, "choisie dans le menu de gauche", "database", "blue"),
        ("Pages à parcourir", f"1 → {nb_pages}", f"sur {backend.SOURCES[source]['max_pages']} au maximum", "layers", "violet"),
        ("Durée estimée", f"~ {max(1, round(nb_pages * 2 / 60))} min", "environ 2 s par page", "clock", "amber"),
        ("Lignes en base", fmt(len(get(source))), f"table {backend.SOURCES[source]['table']}", "check", "green"),
    ])
    with card():
        section("Lancer l'exécution")
        st.write(f"Le scraping parcourt les pages **1 à {nb_pages}** de {source}, nettoie les données "
                 "puis les ajoute à la base sans créer de doublons.")
        if nb_pages > 200:
            st.warning("Plus de 200 pages : l'exécution sera longue. Sur Streamlit Cloud, préfère de petits lots.")
        run = st.button("Lancer le scraping", type="primary", icon=":material/play_arrow:")

    if run:
        before = len(get(source))
        t0 = time.perf_counter()
        bar = st.progress(0.0, text="Démarrage du navigateur…")
        try:
            raw = backend.scrape(source, nb_pages, progress=lambda p: bar.progress(
                min(p, 1.0), text=f"Page {max(1, round(p * nb_pages))}/{nb_pages} · {time.perf_counter() - t0:.0f} s"))
        except Exception as e:
            bar.empty()
            st.session_state.history.insert(0, _log(source, nb_pages, 0, before, before, t0, "Échec"))
            st.error(f"Erreur pendant le scraping : {e}")
            return
        bar.empty()
        df = backend.clean(raw, source)
        total = backend.save_to_db(df, source)
        st.cache_data.clear()
        st.session_state.history.insert(0, _log(source, nb_pages, len(df), before, total, t0, "Succès"))
        dur = time.perf_counter() - t0
        st.success(f"Terminé en {dur:.0f} s. La base contient maintenant {total} lignes pour {source}.")
        st.write("")
        kpi_row([
            ("Lignes scrapées", fmt(len(df)), f"{df.shape[1]} colonnes", "layers", "blue"),
            ("Nouvelles lignes", fmt(total - before), "ajoutées à la base", "check", "green"),
            ("Durée", f"{dur:.0f} s", f"{nb_pages / dur * 60:.0f} pages / min" if dur else "", "clock", "amber"),
            ("Total en base", fmt(total), source, "database", "violet"),
        ])
        with card():
            st.dataframe(df, width="stretch", height=320, column_config=table_config(df))
            st.download_button("Télécharger ces données (CSV)", df.to_csv(index=False).encode("utf-8"),
                               file_name=f"{source}_scrape.csv", mime="text/csv", icon=":material/download:")

    with card():
        section("Historique des exécutions (session en cours)")
        if st.session_state.history:
            st.dataframe(pd.DataFrame(st.session_state.history), width="stretch", hide_index=True)
        else:
            st.markdown('<span class="muted">Aucune exécution pour le moment.</span>', unsafe_allow_html=True)
    with st.expander("Bonnes pratiques de scraping"):
        st.markdown("- Vérifier `robots.txt` et les conditions d'utilisation du site.\n"
                    "- Garder une pause entre les pages (déjà 1 s dans le code) pour ne pas surcharger le serveur.\n"
                    "- Tester d'abord sur 2 ou 3 pages avant un gros lot.\n"
                    "- Ne collecter que des données publiques et utiles à l'analyse.")


def _log(source, pages, rows, before, after, t0, status):
    return {"Date": datetime.now().strftime("%d/%m/%Y %H:%M:%S"), "Source": source, "Pages": pages,
            "Lignes scrapées": rows, "Nouvelles lignes": after - before,
            "Durée (s)": round(time.perf_counter() - t0), "Statut": status}


# =====================================================================
# PAGE 6 : DONNÉES BRUTES
# =====================================================================
@st.cache_data(show_spinner=False)
def read_raw(path, mtime):
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    return pd.DataFrame()


def page_raw():
    header("Données brutes", "Fichiers CSV obtenus avec Web Scraper (sans code, sans nettoyage)")
    files = sorted(RAW_DIR.glob("*.csv"))
    if not files:
        with card():
            st.info("Aucun fichier CSV dans le dossier data_no_code/.")
        return
    frames = {p: read_raw(str(p), p.stat().st_mtime) for p in files}
    kpi_row([
        ("Fichiers", fmt(len(files)), "dans data_no_code/", "database", "blue"),
        ("Lignes totales", fmt(sum(len(d) for d in frames.values())), "avant nettoyage", "layers", "violet"),
        ("Taille", f"{sum(p.stat().st_size for p in files) / 1024:.0f} Ko", "sur le disque", "activity", "slate"),
    ])
    for path, df in frames.items():
        with st.expander(f"{path.name}  ·  {df.shape[0]} lignes × {df.shape[1]} colonnes", expanded=len(files) <= 2):
            st.dataframe(df.head(50), width="stretch", height=260)
            st.download_button("Télécharger", path.read_bytes(), file_name=path.name, mime="text/csv",
                               key=path.name, icon=":material/download:")


# =====================================================================
# PAGE 7 : ÉVALUATION
# =====================================================================
def page_feedback():
    header("Évaluation de l'application", "Ton avis nous aide à améliorer l'outil")
    c1, c2 = st.columns(2)
    with c1:
        with card():
            section("Formulaire Kobo")
            st.write("Évaluation en 6 sections : utilité, ergonomie, qualité des données…")
            st.link_button("Ouvrir le formulaire Kobo", KOBO_URL, width="stretch", icon=":material/assignment:")
    with c2:
        with card():
            section("Formulaire Google Forms")
            st.write("Même évaluation, version Google Forms (réponses dans un tableur).")
            st.link_button("Ouvrir Google Forms", GOOGLE_FORM_URL, width="stretch", icon=":material/fact_check:")


# =====================================================================
# PROGRAMME PRINCIPAL
# =====================================================================
st.set_page_config(page_title="Auto Data App · Sénégal", page_icon="🚗", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.session_state.setdefault("page", "overview")
st.session_state.setdefault("history", [])
page = st.session_state.page

with st.sidebar:
    st.markdown('<div class="brand"><div class="logo">AD</div><div><div class="bn">Auto Data</div>'
                '<div class="bsub">Sénégal · Analytics</div></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="nav-title">NAVIGATION</div>', unsafe_allow_html=True)
    for key, label, icon in PAGES:
        st.button(label, icon=icon, key=f"nav_{key}", on_click=go_to, args=(key,),
                  type="primary" if page == key else "secondary", width="stretch")

    source, nb_pages = list(backend.SOURCES)[0], 1
    if page in ("market", "deals", "scrape"):
        st.divider()
        st.markdown('<div class="nav-title">PARAMÈTRES</div>', unsafe_allow_html=True)
        source = st.selectbox("Source de données", list(backend.SOURCES), key="source")
    if page == "scrape":
        nb_pages = st.number_input("Page indexes (dernière page)", 1, backend.SOURCES[source]["max_pages"], 2)

    st.divider()
    lines = "".join(f"<div>{s} : <b>{fmt(len(get(s)))}</b> annonces</div>" for s in backend.SOURCES)
    st.markdown(f'<div class="status"><div style="font-weight:700;color:#0F172A;margin-bottom:4px">État des données</div>'
                f'{lines}</div>', unsafe_allow_html=True)
    if st.button("Actualiser", icon=":material/refresh:", width="stretch"):
        st.cache_data.clear()
        st.rerun()

if page == "overview":
    page_overview()
elif page == "market":
    page_market(source)
elif page == "deals":
    page_deals(source)
elif page == "quality":
    page_quality()
elif page == "scrape":
    page_scrape(source, int(nb_pages))
elif page == "raw":
    page_raw()
else:
    page_feedback()

st.markdown('<div class="foot">Auto Data App · Sénégal · Données publiques Dakar-Auto et Gaaraas</div>',
            unsafe_allow_html=True)