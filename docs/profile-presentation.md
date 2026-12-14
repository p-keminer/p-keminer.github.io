# Markierbare Profilansicht

Das Profil unter `public/ueber-mich/` bietet eine durchgehend markierbare Ansicht
mit einem per Tastatur bedienbaren Sprachschalter für Deutsch und Englisch. Farben,
Schriften, Koordinaten, Abschnittsgrößen und Animationen stammen aus den
vier Desktop-SVGs der [GitHub-Profil-README](https://github.com/p-keminer/p-keminer)
in `assets/`. Die feste Gestaltung hat weiterhin
eine Mindestbreite von 48rem und ist auf schmalen Bildschirmen horizontal scrollbar.

Die sichtbaren Texte sind native SVG-Textknoten und lassen sich auswählen und
kopieren. Ein separater, nur visuell ausgeblendeter HTML-Textbaum enthält
Überschriften, Absätze, Listen und die Tech-Stack-Begriffe für assistive Technik.
Die redundanten SVGs sind `aria-hidden`, damit Inhalte nicht doppelt vorgelesen
werden.

Beim Sprachwechsel werden Darstellung, semantische Inhalte und die Kurzbeschreibung
in der Seitenleiste aktualisiert. Die SVG-Animationen beginnen neu. Die gewählte Sprache steht im URL-Parameter
`lang`; beispielsweise öffnet `/ueber-mich/?lang=en` die englische Fassung.

Die SVG-Quellen enthalten je einen Abschnitt. Dieser Befehl prüft die
Quellgrafiken und erzeugt das Modul für die Profilansicht:

```sh
python scripts/generate_profile_text_graphics.py
```

Das Ergebnis `public/ueber-mich/profile-text-graphics.js` wird mit eingecheckt.
Der Browser importiert das lokale Modul; ein Runtime-Fetch oder eine Lockerung
der Content Security Policy ist nicht nötig.

Bei Änderungen am GitHub-Profil die SVG-Quellen übernehmen, das Modul neu
erzeugen und die semantischen HTML-Vorlagen in `public/ueber-mich/index.html` mit
`scripts/profile-content.json` aus dem Profil-Repository abgleichen. Die
`data-profile-segment`-Markierungen ordnen die Vorlagen dem Profiltext und Tech
Stack zu. Die Kurzbeschreibung übernimmt den ersten Absatz der gewählten Sprache.
Anschließend prüfen:

```sh
python scripts/generate_profile_text_graphics.py --check
npm run build
```

Zusätzlich beide Sprachen im Browser vergleichen, den Sprachschalter per Tastatur
bedienen und den sichtbaren Profiltext markieren. Der Generator prüft Quellen und
Schnittgrenzen, ersetzt aber keine Browserprüfung von Schriften und Auswahl.
