# Den stulna julen

*Sagan om julklappstrollet och de tjugofyra paketen*

En julkalender för två spelare: två nissar, Axling och Gustling, räddar ett stulet paket om dagen från trollet Grumle, 1–24 december. En ny lucka öppnas varje dag, och varje bana kräver att båda nissarna hjälps åt.

Spelet är tänkt att köras på en dator (gärna speglad till tv:n) med **två mobiler som handkontroller**. Vill ni bara prova direkt i webbläsaren, med tangentbordet, finns en webbversion: https://calavera85.github.io/den-stulna-julen/

## Installera hemma med mobilerna som handkontroller

*Den här delen är skriven så att du kan följa den själv eller be din Claude (eller annan AI-assistent) göra det åt dig: "Installera spelet enligt README i https://github.com/Calavera85/den-stulna-julen".*

**Det här behövs:**
- En Mac (Windows och Linux fungerar också, se nedan) med **Python 3**. Inga andra program eller paket behövs; servern använder bara Pythons standardbibliotek.
- **Google Chrome** rekommenderas (spelet öppnas då i ett eget fönster utan adressfält, och musiken startar direkt). Utan Chrome öppnas vanliga webbläsaren.
- Två mobiler på **samma wifi** som datorn.

**Steg:**

1. Hämta spelet:
   ```bash
   git clone https://github.com/Calavera85/den-stulna-julen.git
   ```
   (Eller ladda ner ZIP från GitHub via *Code → Download ZIP* och packa upp.)
2. Kontrollera att Python 3 finns: `python3 --version`. Saknas det på en Mac, kör `xcode-select --install`.
3. Starta spelet: dubbelklicka på **`Starta spelet.command`** i mappen, eller kör i terminalen:
   ```bash
   cd den-stulna-julen
   python3 server.py
   ```
   Om macOS säger att filen inte kan öppnas (vanligt om spelet laddades ner som ZIP): högerklicka på filen → *Öppna* → *Öppna*. Eller använd terminalkommandot ovan.
4. Frågar macOS om Python får **ta emot inkommande anslutningar**: välj *Tillåt*. Annars når mobilerna inte datorn.
5. Spelet öppnas i ett eget fönster och visar en **QR-kod**. Skanna den med båda mobilernas kamera. På varje mobil väljer man nissen man vill spela: Axling eller Gustling. När båda är anslutna stängs rutan och spelet börjar.
6. Låt terminalfönstret vara öppet så länge ni spelar. Stäng det för att avsluta.

Terminalen skriver också ut adresserna. Mobilerna går till `http://<datorns-ip>:8080/pad`.

**Tips:**
- **Helskärm på mobilen:** Safari kan inte dölja sina adressfält från en webbsida. Öppna mobilsidan, tryck *Dela → Lägg till på hemskärmen*, och starta den sedan från hemskärmen; då blir den helskärm.
- **På tv:n:** spegla Chrome-fönstret med AirPlay (välj just spelfönstret). Ännu lägre fördröjning får man om tv:n själv kör spelet: dubbelklicka på `Starta för tv.command` (eller `python3 server.py --tv`), och öppna adressen som skrivs ut i tv:ns webbläsare. Första tryck med fjärrkontrollen gör helskärm.
- **Utan mobiler:** i det riktiga spelet krävs två anslutna mobiler. `Starta testversion.command` (`python3 server.py --test`) öppnar en testversion där alla luckor är öppna och QR-rutan går att stänga, så att man kan spela på tangentbordet.
- Spelet sparar vilka luckor som är klara i webbläsaren (Chrome-fönstret har en egen profil). *Nollställ spelet* finns i nedre högra hörnet när man för musen dit.

**Windows och Linux:** kör `python server.py` (Windows, eller `py server.py`) respektive `python3 server.py` i spelmappen. `.command`-filerna är bara för Mac. På Windows: tillåt Python i brandväggen för *privata nätverk* när frågan kommer.

**Om mobilerna inte ansluter:**
- Datorn och mobilerna måste vara på samma wifi, och inte på ett gästnätverk (de stänger ofta av trafik mellan enheter).
- Kontrollera brandväggen: Python måste få ta emot inkommande anslutningar (Mac: *Systeminställningar → Nätverk → Brandvägg → Alternativ*).
- Är port 8080 upptagen väljer servern en annan och skriver det i terminalen; QR-koden följer med automatiskt.
- Mobilen använder WebSocket och byter själv till vanliga HTTP-anrop om WebSocket inte går igenom.

## Döpa nissarna

Nissarna heter Axling (grön, spelare 1) och Gustling (röd, spelare 2) från början. Vill ni döpa dem efter era egna barn, öppna **`Namn.txt`** i spelmappen och ändra namnen:

```
Nisse 1: Ella
Nisse 2: Noah
```

Spara och starta om spelet (eller ladda om spelfönstret och mobilsidan). De nya namnen syns sedan i alla filmer, i spelet, i QR-rutan och på mobilerna. Högst 14 tecken per namn. Det här gäller den nedladdade versionen; webbversionen använder alltid Axling och Gustling.

## Kontroller

**Mobilen:** pilar vänster/höger, HOPPA, LYFT (från dag 7) och en rund magiknapp (från dag 13). X-knappen uppe i hörnet pausar.

**Tangentbordet** (två spelare på samma tangentbord):

| | Axling | Gustling |
|---|---|---|
| Gå | A / D | ← / → |
| Hoppa | W | ↑ |
| Lyfta / sätta ner (från dag 7) | S | ↓ |
| Magi (från dag 13) | E | höger Shift |

Enter = välj, Esc eller X = paus, M = musik av/på, F = helskärm.

## Filer

- `index.html`: hela spelet (inga byggsteg).
- `pad.html`: mobilkontrollen.
- `server.py`: liten webbserver som skickar mobilernas knapptryck till spelet.
- `Namn.txt`: nissarnas namn.
- `Musik/`, `Cutscene art/`: musik och filmbilder.

## Tack

Musik: HydroGene, "28 High Quality 16-bit RPG Music" (CC0), https://hydrogene.itch.io/high-quality-16-bit-music
QR-kod: qrcode-generator av Kazuhiko Arase (MIT).
