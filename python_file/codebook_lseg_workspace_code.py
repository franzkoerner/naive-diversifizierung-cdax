import time
import pandas as pd
import lseg.data as ld

# identische beobachtungszeiträume zu R code
start_date = "2000-01-31"
end_date = "2025-12-31"

# erzeugt stichtage für rollierende Fenster
stichtage = pd.to_datetime(
    [
        str(jahr) + "-01-01"
        for jahr in range(2000, 2022)
    ]
)

# einzelne blöcke für API Abfrage
block_size = 50 

# LSEG Session öffnen
ld.open_session()

# nimmy Titelkennungen an, abfrage führt LSEG abfrage durch
def fct_in_bloecken(rics, abfrage, beschreibung="Daten"):
# rechnet Anzahl an Bloecken aus
    n_bloecke = len(range(0, len(rics), block_size))
# reserviert Plätze für die Liste
    reservation_list = []

# nimmt den jeweiligen Ausschnitt der Liste
    for k in range(n_bloecke):
        start = k * block_size
        block = rics[start:start + block_size]
# nur nicht leere Titel werden übergeben
        res = abfrage(block)
        if res is not None and len(res) > 0:
            reservation_list.append(res)

# pause zwischen Abfragen
        time.sleep(1)

# Anhängen drr Tabellen untereinander
    if not reservation_list:
        return pd.DataFrame()
    return pd.concat(reservation_list, ignore_index=True)


# ausrechnen des aktuellen Bestandes des CDAX
chain = "0#.CDAX"
bestand = ld.get_data(chain, ["TR.ISIN"])

if bestand is None or len(bestand) == 0:
    raise SystemExit("error, chainric nicht gültig")

bestand_rics = set(bestand["Instrument"].dropna())


# aktuelles Datum suchen
abrufdatum = pd.Timestamp.now().strftime("%Y-%m-%d")
# sdate anfang, edate das ende, in dem fall der aktuelle Tag, ic = b eintritts und austrittsdaten (b = both)
spanne = "SDate=2000-01-01,EDate=" + abrufdatum + ",IC=B"

# cdax abfrage, joiner leaver protokoll abfragen (JL = joiner leaver)
# date und change Datum und Art der änderung
ereignisse = ld.get_data(
    ".CDAX",
    [
        "TR.IndexJLConstituentRIC(" + spanne + ")",
        "TR.IndexJLConstituentRIC(" + spanne + ").date",
        "TR.IndexJLConstituentRIC(" + spanne + ").change"
    ]
)

# zeilen ohne RIC oder Datum entfernen
ereignisse = ereignisse.dropna(
    subset=[
        "Constituent RIC",
        "Date"
    ]
# kopie erzeugen
).copy()
# in datum umwandeln für vergleichbarkeit nach datum
ereignisse["Date"] = pd.to_datetime(ereignisse["Date"])


rics = sorted(
# vereinigungsmenge, alle heutigen mitglieder und die, die jemals ein oder ausgetreten sind
    bestand_rics | set(ereignisse["Constituent RIC"].dropna())
)

# ISIN, Firmenname und Handelsplatz abrufen als Stammdaten
stamm = fct_in_bloecken(
    rics,
    lambda block: ld.get_data(
        block,
        [
            "TR.ISIN",
            "TR.CommonName",
            "TR.ExchangeName"
        ]
    ),
    beschreibung="Stammdaten"
)

# duplikate entfernen
stamm = stamm.drop_duplicates(
    subset=[
        "Instrument"
    ]
)

# als csv speichern
stamm.to_csv(
    "cdax_stammdaten.csv",
    sep=";",
    index=False
)

# dictionary erstellen mit ric und isin erstellen
ric_to_isin = {}
for ric, isin in zip(stamm["Instrument"], stamm["ISIN"]):
# mit strip leerzeichen entfernen
    if isinstance(isin, str) and isin.strip() != "":
        ric_to_isin[str(ric)] = isin.strip()

# gibt zu ric isin zurück, wenn keine vorhanden dann ric zurückgeben 
def fct_schluessel(ric):
    return ric_to_isin.get(str(ric), str(ric))



# point-in-time-mitgliedschaft 

# heutige mitglieder als startwert
mitglieder = set(
    fct_schluessel(ric)
    for ric in bestand_rics
)

# spalte isin hinzufuegen, wird per map aus ric übersetzt
ereignisse = ereignisse.assign(
    isin=ereignisse["Constituent RIC"].map(fct_schluessel)
# nach datum sortieren, neueste zuerst
).sort_values(
    "Date",
    ascending=False
# index zurücksetzen
).reset_index(
    drop=True
)

# stichtage auch sortieren vom neuestem zum aeltesten
stichtage_absteigend = sorted(
    stichtage,
    reverse=True
)
# eine reservierte liste, mit den 22 leeren plätzen
reservation_list = [None] * len(stichtage_absteigend)
pos = 0

# für jeden stichtag, also 22
for i in range(len(stichtage_absteigend)):
    tag = stichtage_absteigend[i]

# ereignisse, die nach dem stichtag liegen
# while läuft, solange noch unverarbeitere ereignisse sind und ein ereignis nach dem stichtag passiert
# schleife endet, wenn erginis am oder vor dem sitchtag passiert
    while pos < len(ereignisse) and ereignisse.loc[pos, "Date"] > tag:
        isin = ereignisse.loc[pos, "isin"]

# aufnahme am stichtag beduete, dass Titel am stichtag noch nicht dabei war und wird somit wegen rückwärtsrekonstruktion entfernt
        if ereignisse.loc[pos, "Change"] == "Joiner":
            mitglieder.discard(isin)
# else bedeutet leaver, austritt nach dem stichtag, titel war noch dabei und wird hinzugefuegt
        else:
            mitglieder.add(isin)
# wenn er schon in der menge ist passiert nichts

# weiter vorrücken
        pos = pos + 1

# tabelle für jeden Stichtag im long format
    reservation_list[i] = pd.DataFrame(
        {
            "stichtag": tag.strftime("%Y-%m-%d"),
            "isin": sorted(mitglieder)
        }
    )

# tabellen untereinander anhängen
konstituenten_pit = pd.concat(
    reservation_list,
    ignore_index=True
)

konstituenten_pit.to_csv(
    "cdax_konstituenten_pit.csv",
    sep=";",
    index=False
)



# monatliche renditen

def fct_historie(block):
# get_history für zeitreihen
    historie = ld.get_history(
        block,
        [
# total return für monatsrendite inklusive dividenden
            "TR.TotalReturn",
# schlusskurs am monatsende
            "TR.PriceClose"
        ],
        interval="monthly",
        start=start_date,
        end=end_date
    )

    if historie is None or len(historie) == 0:
        return None

    if not isinstance(historie.columns, pd.MultiIndex):
        historie.columns = pd.MultiIndex.from_product(
            [
                block,
                historie.columns
            ]
        )

# ins long format
    historie = historie.stack(
        level=0
    )
    historie.index.names = [
        "dates",
        "ric"
    ]
    historie = historie.reset_index()

# bessere namen vergeben
    neue_namen = {}
    for spalte in historie.columns:
        if "return" in str(spalte).lower():
            neue_namen[spalte] = "ret"
        elif "price" in str(spalte).lower():
            neue_namen[spalte] = "price_close"

    return historie.rename(
        columns=neue_namen
    )


kurse = fct_in_bloecken(
    rics,
    fct_historie,
    beschreibung="Kurse"
)

kurse = kurse.sort_values(
    [
        "ric",
        "dates",
        "ret"
    ],
    na_position="last"
).drop_duplicates(
    subset=[
        "dates",
        "ric"
    ],
    keep="first"
)

# renditen
kurse[["dates", "ric", "ret"]].dropna(
    subset=[
        "ret"
    ]
).to_csv(
    "cdax_returns_monthly.csv",
    sep=";",
    index=False
)

# preise
kurse[["dates", "ric", "price_close"]].dropna(
    subset=[
        "price_close"
    ]
).to_csv(
    "cdax_prices_monthly.csv",
    sep=";",
    index=False
)

# Währungen abfragen

waehrungen = fct_in_bloecken(
    rics,
    lambda block: ld.get_data(
        block,
        [
            "TR.PriceClose.currency"
        ]
    ),
    beschreibung="Waehrungen"
)

waehrungen.to_csv(
    "cdax_waehrungen.csv",
    sep=";",
    index=False
)

ld.close_session()

