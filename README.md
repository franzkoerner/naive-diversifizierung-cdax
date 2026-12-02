# Naive Diversifizierung am deutschen Kapitalmarkt

Bachelorarbeit an der Martin-Luther-Universität Halle-Wittenberg (2026), Note 1,3.

Die Arbeit untersucht, wie viele zufällig ausgewählte, gleichgewichtete Aktien am deutschen Markt nötig sind, damit das Portfoliorisiko nur noch einen bestimmten Aufschlag über dem erreichbaren Minimum liegt. Grundlage sind alle CDAX-Titel von 2000 bis 2025 in 22 rollierenden Fünfjahresfenstern. Neben der analytischen Lösung nach Elton und Gruber (1977) wird eine Monte-Carlo-Simulation durchgeführt, um auch die Streuung einzelner Portfolios zu erfassen.

Die Arbeit als PDF: [Bachelorarbeit.pdf](Bachelorarbeit.pdf)

## Ergebnisse

Im Median sind 56 Titel für einen Aufschlag von 20 % und 164 Titel für 5 % nötig, deutlich mehr als bei Elton und Gruber für den US-Markt (28 bzw. 110). Hauptgrund ist das niedrige Verhältnis von durchschnittlicher Kovarianz zu durchschnittlicher Varianz im CDAX. Betrachtet man statt des Erwartungswerts die Verteilung der simulierten Portfolios, steigt die nötige Titelanzahl weiter.

![Aufschlag über dem erreichbaren Sockel nach Portfoliogröße](https://franzkoerner.com/projekte/diversifizierung/aufschlag-portfoliogroesse.png)

*Aufschlag über dem erreichbaren Sockel nach Portfoliogröße, je rollierendem Fenster.*

## Daten

Die Kurs-, Rendite- und Stammdaten stammen aus LSEG Workspace. Sie sind lizenziert und deshalb nicht im Repository enthalten. Der Abruf erfolgte mit `python_file/codebook_lseg_workspace_code.py` in der Codebook-Umgebung von LSEG Workspace.

Das R-Skript erwartet folgende Dateien im Ordner `datasets/`:

- `cdax_returns_monthly.csv`
- `cdax_stammdaten.csv`
- `cdax_prices_monthly.csv`
- `cdax_konstituenten_pit.csv`
- `cdax_waehrungen.csv`

## Ausführen

Benötigt werden R, Quarto und die Pakete tidyverse (dplyr ≥ 1.2), here, scales, knitr, kableExtra und showtext.

```         
quarto render Bachelorarbeit.qmd
```