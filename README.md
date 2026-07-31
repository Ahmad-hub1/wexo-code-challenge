# CineWex

CineWex er mit bud på WEXO's code challenge.

Projektet er en webapplikation, hvor man kan udforske film og serier efter genre, se detaljer om en titel og gemme favoritter på en ønskeliste. Alle data hentes fra TMDB's API.

## Kom godt i gang

Projektet kræver Python 3.10 eller nyere samt en gratis konto hos TMDB.

Installer først afhængighederne:

```bash
pip install -r requirements.txt
```

Opret derefter en `.env`-fil ud fra eksemplet:

```bash
cp .env.example .env
```

Tilføj din TMDB API-token i `TMDB_ACCESS_TOKEN`.

Den kan findes på themoviedb.org under **Settings → API** som **API Read Access Token**. Hvis du hellere vil bruge den gamle v3-nøgle, kan den sættes i `TMDB_API_KEY`.

Start derefter projektet:

```bash
python run.py
```

Applikationen kører nu på:

```
http://127.0.0.1:5000
```

Hvis der mangler en API-token, vises en forklarende fejlmeddelelse i stedet for at applikationen crasher.

---

## Tests

Alle tests kan køres med:

```bash
python -m pytest
```

Projektet indeholder 27 tests, som dækker blandt andet siderne, ønskelisten, "Load more"-funktionen og cachen.

Testene benytter mocks og kalder derfor ikke TMDB's API. Det betyder, at de kan køres både uden internetforbindelse og uden en API-nøgle.

---

## Funktionalitet

Projektet opfylder alle kravene i opgaven, inklusive de valgfrie dele.

- **Forsiden** viser de ni genrer fra opgaven med seks film pr. genre. "Load more" henter flere film uden at genindlæse siden, mens "See all" viser hele genren.
- **Genresiden** viser alle titler inden for en genre med paginering.
- **Detaljesiden** viser titel, beskrivelse, udgivelsesår, billeder, genrer, skuespillere, instruktør og trailer.
- **Ønskelisten** gør det muligt at gemme og fjerne film direkte fra både oversigter og detaljesiden uden reload. Listen gemmes i sessionen, hvilket passer til opgavens krav.
- **Responsivt layout**, der fungerer på både mobil og desktop.

---

## Ekstra funktioner

Jeg valgte også at implementere nogle ting ud over minimumskravene.

### Serier

Man kan skifte mellem film og serier via en knap øverst på siden.

TMDB bruger ikke helt de samme genrer til serier som til film. Derfor bliver de genrer, der findes under andre navne, oversat, mens de manglende genrer forklares på forsiden, så brugeren ved, hvorfor de ikke vises.

### Søgning

Jeg tilføjede en søgefunktion, så man hurtigt kan finde en bestemt film eller serie uden kun at navigere via genrer.

### Cache

Forsiden laver mange kald til TMDB. For at undgå unødige API-kald bliver svar gemt i cache i 15 minutter.

Samtidig hentes genrerne parallelt, hvilket gør forsiden mærkbart hurtigere.

---

## Bevidste valg

Der var også nogle ting, jeg valgte ikke at implementere.

### Login

Ønskelisten gemmes i sessionen, hvilket opfylder opgavens krav. Et egentligt login ville derfor ikke tilføre ret meget ekstra funktionalitet.

### React

Jeg valgte at bygge løsningen som en klassisk server-renderet Flask-applikation.

Til denne type hjemmeside synes jeg, det giver en enklere løsning med mindre kompleksitet og uden behov for et build-system. JavaScript bruges kun de steder, hvor det giver en bedre brugeroplevelse.

---

## Projektstruktur

```
run.py                  starter applikationen
app/
  __init__.py           initialisering og fejlhåndtering
  config.py             konfiguration fra .env
  cache.py              caching
  tmdb.py               kommunikation med TMDB
  genres.py             genrer og oversættelser
  wishlist.py           ønskeliste
  views/pages.py        HTML-sider
  views/api.py          API-endpoints
  templates/            templates
  static/css/style.css  styling
  static/js/app.js      JavaScript
tests/
```

---

## Arkitektur

Jeg har forsøgt at holde ansvaret for de forskellige dele adskilt.

- **`tmdb.py`** er det eneste sted, der kommunikerer direkte med TMDB. Resten af projektet arbejder kun med almindelige Python-objekter.
- Filmkortet genbruges overalt via én template (`partials/card.html`), så layoutet kun skal vedligeholdes ét sted.
- Applikationen fungerer stadig uden JavaScript. JavaScript bruges kun til funktioner som "Load more", trailer og ønskeliste.
- Traileren indlæses først, når brugeren klikker på den. På den måde undgår man unødige kald til YouTube.

---

## Konfiguration

Alle indstillinger findes i `.env`.

| Variabel | Standard | Beskrivelse |
|---|---|---|
| `TMDB_ACCESS_TOKEN` | – | TMDB Read Access Token |
| `TMDB_API_KEY` | – | Alternativ v3 API-nøgle |
| `SECRET_KEY` | tilfældig | Bruges til at signere sessioner |
| `TMDB_LANGUAGE` | `en-US` | Sprog for data fra TMDB |
| `CACHE_TTL` | `900` | Cachetid i sekunder |
| `ROW_SIZE` | `6` | Antal film pr. række |

---

## Hvis projektet skulle videreudvikles

Hvis løsningen skulle bruges i produktion, ville jeg blandt andet:

- flytte cachen til Redis
- gemme ønskelister i en database knyttet til brugere
- køre applikationen bag Gunicorn eller Waitress
- tilføje integrationstests mod TMDB's rigtige API

---

Projektet benytter TMDB's API, men er hverken godkendt eller certificeret af TMDB.
