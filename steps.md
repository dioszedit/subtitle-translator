# Lépések — másolható parancslista

> **Platform:** a parancsok Windows-ra vannak írva (`py` launcher + backslash).
> macOS / Linux alatt:
>
> - `py` helyett `python3`
> - `pip` helyett `pip3`
> - `del` helyett `rm`
> - backslash (`\`) helyett forward slash (`/`) az útvonalakban
>
> Pl.: `python3 subtr.py split "input/Sorozat - S01E01.eng.srt"`

A szürke kódblokkok parancsai másolhatók. Az *Opcionális* / *Alternatíva*
címkéjű blokkok csak akkor kellenek, ha a leírásuk illik a helyzetedre.

---

## 0. Előkészítés (egyszer, vagy csak ha kell)

### 0/a. Új sorozatnál, egyszer: TRANSLATION.local.md létrehozása TMDB-linkből

Részletek: `addons\tmdb-init\README.md` (TMDB_API_KEY kell a `.env`-be, csomag nem).

```powershell
py addons\tmdb-init\init_local.py https://www.themoviedb.org/tv/12345-sorozat-cime
```

Utána töltsd ki a TODO sorokat: megszólítási regiszter (+ magyar cím, ha a
TMDB-n nincs — ha van, a script átveszi, `--hu-title` felülírja).

- A `glossary.json`-ba automatikusan bekerül a sorozat címe (angol + natív) —
  így a fordító nem próbálja lefordítani. Kikapcsolás: `--no-glossary`
- Szereplőneveket NEM vesz fel (a TMDB írásmódja eltérhet a feliratétól);
  azokat az 1.5 lépés szedi ki magából a feliratból.
- Alap-szótárak (udvari rangok, megszólítások stb.): a script az ország és a
  TMDB-műfaj alapján javasol, és a létezőket beírja a `glossary.json`
  `meta.bases`-ébe. Felülírás: `--base zh-common,zh-historical`; kihagyás:
  `--no-base`. Futó sorozatnál: `--glossary-only --base <id,...>`
  Részletek: `glossaries\README.md`

### 0/b. (Opcionális) SDH-forrás előtisztítása — általában NEM kell

SDH-forrásnál (beszélőcímkék `[Anna]`, `NÉV:`, hangjegyzetek `[sighs]`,
`[door opens]`) a projekt alapmenete: a fordító zárójelben lefordítja a
címkéket (így látja, ki beszél), és a 6/b lépés a kész fájlból egy külön
`.hun.clean.srt`-be tisztítja — a verify/review/triage/glossary addig 1:1-ben
fut az eredeti forrással.

Előtisztítás csak akkor kell, ha a forrás WebVTT-artefaktumokat (`STYLE`,
`::cue`) tartalmaz, vagy ha a fordítót nem akarod a jegyzetekkel terhelni.
Részletek: `addons\srt-preclean\README.md`, TRANSLATION.md 4. szabály.

*Opcionális:*

```powershell
py addons\srt-preclean\preclean_srt.py "input\Sorozat - S01E01.eng.srt"
```

Kimenet: `input\Sorozat - S01E01.eng.clean.srt` + a blokkok `input\blocks\<X>.eng\`
alá (NEM a gyökér `blocks\` alá). Innen háromféleképp mehetsz tovább:

- `py subtr.py translate "input\blocks\Sorozat - S01E01.eng"` (az 1. lépés kimarad), vagy
- `--blocks-dir blocks` kapcsolóval eleve a gyökér `blocks\`-ba kéred őket, vagy
- a `.clean.srt`-t splitteled az 1. lépéssel — ekkor NEM ANGOL forrásnál add meg
  a `--source-lang`-ot, mert a `.clean` tag elfedi a fájlnév nyelvkódját.

> **FONTOS:** preclean után a 4. lépés ellenőrzését a `.clean.srt` ellen futtasd
> (az addon töröl cue-kat és ÚJRASZÁMOZ, ezért az eredeti `.eng.srt`-hez
> képest hamis hibákat jelezne), vagy használd az addon `verify_preclean.py`-át.

### 0/c. Forrásnyelv — alapból ANGOL

Ha egy epizódhoz nincs használható angol sáv (pl. a kiadó rosszat muxolt be),
másik nyelvből is fordíthatsz. NINCS teendő, ha a fájlnév viseli a nyelvkódot:
`input\Sorozat - S01E02.ger.srt` → a split, translate, review, glossary és
register mind felismeri belőle, hogy német a forrás.

- Kézi felülbírálás bárhol: `--source-lang ger` (env: `SUBTR_SOURCE_LANG`)
- Kódok: `ara chi eng fre ger hin ind ita jpn kor may pol por rus spa tha tur vie`

**Miért számít:** az angol `you` nem jelöli a formalitást, a legtöbb más nyelv
igen (német Sie/du, kínai 您/你). Ahol jelöli, ott a tegezés/magázás nem
találgatás, hanem leolvasás — a promptok automatikusan átállnak erre.
Részletek: `docs/04-forditas.md` → Forrásnyelv.

### 0/d. (Csak ha kell) Meglévő fordítás átvétele

Ha a sorozat korábbi részei már le vannak fordítva más forrásból (pl. vtt-ben),
és a maradékot a pipeline-nal fordítod, a következetességet három lépésben
veszed át (részletek: `addons\vtt2srt\README.md` — csak stdlib, nincs
telepítendő függőség).

1. **vtt → srt** (a pipeline SRT-t vár; az időzítés és a szöveg változatlan marad):

   ```powershell
   py addons\vtt2srt\vtt2srt.py "Season 01\Sorozat - S01E01.hun.vtt"
   py addons\vtt2srt\vtt2srt.py input\*.eng.vtt
   ```

2. **Szójegyzék a KÉSZ párokból** — a 6. lépés utólagos módja, néhány jellemző
   részre (az eleje a nevekhez, a vége a végállapothoz):

   ```powershell
   py subtr.py glossary "input\Sorozat - S01E01.eng.srt" "Season 01\Sorozat - S01E01.hun.srt" --yes
   ```

   **Figyelem:** a párosítás sorszám szerint megy — az angol és a magyar fájl
   cue-számának egyeznie kell (ha a magyar más forrásból készült, előbb
   ellenőrizd), különben a darabolás elcsúszik.

3. **Megszólítási regiszter a KÉSZ MAGYAR szövegből** — a tegezés/magázás ott
   nem következtetés, hanem leolvasás:

   ```powershell
   py subtr.py register "Season 01\Sorozat - S01E30.hun.srt" "Season 01\Sorozat - S01E32.hun.srt" --hungarian
   ```

### 0/e. (Ha a felirat a videóban van, vagy kell az eredeti nyelvű sáv) Feliratsávok kicsomagolása mkv-ből

NYELVCÍMKE szerint (ffmpeg kell hozzá):

```powershell
py addons\mkv-subs\extract_subs.py "Season 01\Sorozat - S01E01.mkv"            # listáz
py addons\mkv-subs\extract_subs.py "Season 01\*.mkv" --lang eng --out-dir input
```

A kimenet a névkonvenciót követi (`Sorozat - S01E01.eng.srt`), így a split /
translate / glossary / register a fájlnévből felismeri a forrásnyelvet.
AZ EREDETI NYELVŰ SÁV a megszólítási regiszterhez kell — lásd 1.6.
Részletek: `addons\mkv-subs\README.md`

### 0/f. (Ha nincs eredeti nyelvű feliratsáv, de a hang koreai/japán/kínai…) A hangsáv gépi átirata Whisperrel

A REGISZTERHEZ, nem fordítási forrásnak (`pip install faster-whisper`; ffmpeg
kell; az első futás letölti a ~3 GB-os modellt):

```powershell
py addons\audio-asr\transcribe.py "Season 01\*.mkv" --lang kor
py subtr.py register "input\asr\Sorozat - S01E01.kor.asr.srt" "input\asr\Sorozat - S01E02.kor.asr.srt"
```

Részletek: `addons\audio-asr\README.md`

### 0/g. (Ha az eredeti nyelvű felirat a képbe van égetve, külön sáv nélkül) OCR

Kiolvasva, az angol SRT cue-ihoz igazítva (üres cue: `—`; kimenet:
`input\<név>.<kód>.ocr.srt`) — a REGISZTERHEZ, nem fordítási forrásnak
(ffmpeg kell; macOS: beépített Vision, máshol: `pip install -e ".[ocr]"`):

```powershell
py addons\hardsub-ocr\ocr_subs.py "Season 01\*.mp4"                 # kínai (alap)
py addons\hardsub-ocr\ocr_subs.py "Season 01\*.mkv" --lang kor      # más nyelv
py subtr.py register "input\Sorozat - S01E01.chi.ocr.srt"
```

A felirat-sáv helye: `HARDSUB_OCR_TOP` / `HARDSUB_OCR_BOTTOM` a `.env`-ben.
Részletek: `addons\hardsub-ocr\README.md`

---

## 1. SRT szétvágás

Ezt TE futtatod, nem kell hozzá Claude.

```powershell
py subtr.py split "input\Sorozat - S01E01.eng.srt"
```

Újra-splitnél (pl. más `--block-size`) a régi blokkok törléséhez: `--clean`
(enélkül leáll, hogy a régi + új blokkok ne keveredjenek a merge-nél).

### 1.5 (Opcionális, ajánlott) Glossary feltöltése MÉG A FORDÍTÁS ELŐTT

Csak a forrásfeliratból kinyeri a neveket / megszólításokat / helyszíneket, az
agent JAVASLATOT tesz a magyar fordításra (a TRANSLATION.md szabályai alapján),
te jóváhagyod (y/n/e/q). Így a párhuzamos fordítás már EGYSÉGES nevekkel indul.
(Csak a forrásfájlt add meg — a magyar argumentum elhagyása kapcsolja be ezt a
módot.) A BIZTOS találatokat magától átveszi, csak a BIZONYTALANOKAT kérdezi
(biztos = a modell is annak mondja ÉS legalább 2x előfordul a feliratban).

```powershell
py subtr.py glossary "input\Sorozat - S01E01.eng.srt"
```

- Csak a biztosak, kérdés nélkül: `--yes`
- Mindent végigkérdez: `--all-interactive`
- Próbafutás, nem ír fájlba: `--dry-run`

*Alternatíva* — másik providerrel (alapérték: `SUBTR_GLOSSARY_PROVIDER`, a
`defaults.env`-ben claude; a Gemini ág darabonként 1 API-hívás — hosszú
feliratnál nézd a kvótát):

```powershell
py subtr.py glossary "input\Sorozat - S01E01.eng.srt" --provider codex
py subtr.py glossary "input\Sorozat - S01E01.eng.srt" --provider gemini
py subtr.py glossary "input\Sorozat - S01E01.eng.srt" --provider grok
py subtr.py glossary "input\Sorozat - S01E01.eng.srt" --provider antigravity
```

### 1.6 (Ajánlott) Megszólítási regiszter frissítése a TRANSLATION.local.md-ben

Ki kit tegez / magáz — ez kerül bele minden blokk promptjába, és ez az egyetlen,
ami a párhuzamosan futó blokkok között egységes formát tud tartani.
MINDEN epizód előtt nézd át: volt-e tegeződésre váltás, új szereplő, előléptetés.
Egy elavult sor rosszabb, mint a hiányzó — a hiányzónál a fordító kikerüli a
döntést. A szabályokat lásd: TRANSLATION.md → „Tegezés/magázás”.

**Opcionális segédlet:** a regisztert egy modell is felvázolhatja a
forrásfeliratból — a javaslatot te hagyod jóvá, a fájl kézzel bármikor
javítható. Nem angol forrásnál ez PONTOSABB: a német Sie/du, kínai 您/你 stb.
közvetlen bizonyíték, nem következtetés.

> **HA A VIDEÓBAN VAN EREDETI NYELVŰ FELIRATSÁV, A REGISZTERT ABBÓL VEDD KI —
> AKKOR IS, HA ANGOLBÓL FORDÍTASZ.** A kettő nem ugyanaz a döntés: a translate
> maradhat angolon, a register meg kap egy `.jpn`/`.kor` fájlt, és a fájlnév
> tagjából magától átvált a „leolvasás” ágra.

```powershell
py addons\mkv-subs\extract_subs.py "Season 01\Sorozat - S01E01.mkv"           # mi van benne
py addons\mkv-subs\extract_subs.py "Season 01\Sorozat - S01E01.mkv" --lang jpn
py subtr.py register "Season 01\Sorozat - S01E01.jpn.srt"
```

- **Miért éri meg:** (1) a formalitás-alak közvetlen bizonyíték; (2) az eredeti
  nyelvű CC gyakran BESZÉLŐCÍMKÉS (（緑）, （伸子）) — a regiszter-hiba sokszor
  nem a formalitás félreolvasása, hanem az, hogy KI BESZÉL; az ilyen hiba
  konzisztensnek látszik, tehát magától nem bukik ki.
- **Figyelem:** a sávok sorrendje fájlonként változik (ugyanabban a sorozatban
  a japán az egyik részben a 3., a másikban az 5. stream) — ezért NYELVCÍMKE
  szerint válassz, a beégetett `-map 0:5` némán rossz nyelvet csomagol ki.
- Nyelvenként nem egyforma az erő: koreai a legerősebb, japán erős, kínai
  (您/你) gyenge. Részletek: `docs/04-forditas.md` → Forrásnyelv.

**Két csapda a regiszter olvasásakor:**

- a japán/koreai BELSŐ MONOLÓG alapból plain alakú, akkor is, ha a szereplő
  magázza az illetőt — ebből nem következik tegezés;
- ha valaki egy jelenet erejéig szándékosan kilép a saját regiszteréből
  (dramaturgiai csúcspont), az nem VÁLTÁS: `kivétel:` sorként rögzítsd,
  különben a következő review „kijavítja”.

Ha nincs eredeti nyelvű sáv, a forrásfeliratból:

```powershell
py subtr.py register "input\Sorozat - S01E01.eng.srt"
```

Több rész pontosabb (a részek közti eltérés VÁLTÁS-jelöltként jön fel):

```powershell
py subtr.py register "input\S01E01.eng.srt" "input\S01E02.eng.srt"
```

Kapcsolók:

- `--provider gemini|claude|codex|grok|antigravity` — alapérték: `SUBTR_REGISTER_PROVIDER`
- `--dry-run` — csak kiírja, nem ír a fájlba
- `--all-interactive` — minden párnál kérdezzen
- `--yes` — ne kérdezzen (csak a biztos sorok)

A biztos sorok (2+ idézhető bizonyíték) automatikusan bemennek, a
bizonytalanoknál kérdez. A meglévő regisztert nem írja felül csendben:
ütközésnél megkérdez. Mentés előtt `TRANSLATION.local.md.bak` készül.

### Beállítások ellenőrzése

A provider, a modell és az effort funkciónként a `.env`-ből jön
(`SUBTR_<FUNKCIÓ>_PROVIDER` / `_MODEL` / `_EFFORT`; alapértékek:
`subtr\defaults.env`). Hogy ebből a mappából éppen mi futna:

```powershell
py subtr.py config
```

---

## 2. Fordítás

A `--provider` választja ki a fordítót (nélküle a `.env`
`SUBTR_TRANSLATE_PROVIDER` sora dönt).

```powershell
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider claude --agents 3
```

### Alternatíva: Gemini API (olcsóbb, ugyanazt a blocks/ mappát fordítja)

A provider-ek ugyanúgy checkpoint-olnak, ezért provider-váltással is
folytatható. Default modell: `gemini-3.8-flash`.

```powershell
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider gemini --agents 3
```

- `--model gemini-3.5-flash-lite` — olcsóbb, bő napi kvóta (kvótahiba esetén)
- `--model gemini-3.8-flash` — a legújabb Flash (a 3.5 és a 3.7 kivezetve, 2026-10)
- `--block 3` — csak a 3. blokk újrafordítása (auto zero-pad)
- `--max-retries 6` — több retry rate-limit/5xx esetén

Előfeltétel: `pip install google-genai python-dotenv pydantic`, és `.env` fájl
`GEMINI_API_KEY=...` bejegyzéssel.

### Alternatíva: Codex CLI

Előfeltétel: telepített és bejelentkezett `codex` parancs. Először mindig csak
egy blokkot tesztelj, utána jöhetnek a hiányzó blokkok:

```powershell
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider codex --block 1 --agents 1
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider codex --agents 1
```

### Alternatíva: Grok CLI (modell: `SUBTR_GROK_MODEL`)

Előfeltétel: telepített és bejelentkezett `grok` parancs, vagy `XAI_API_KEY`.

```powershell
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider grok --block 1 --agents 1
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider grok --agents 1
```

### Alternatíva: Antigravity CLI — Gemini-modellek ELŐFIZETÉSBŐL

Nincs `GEMINI_API_KEY`, nincs napi API-kvóta; modell: `SUBTR_ANTIGRAVITY_MODEL`
+ `_EFFORT`. Előfeltétel: telepített és bejelentkezett `agy` parancs.
Modellek: `agy models`.

```powershell
py subtr.py translate "blocks\Sorozat - S01E01.eng" --provider antigravity --agents 3
```

Átmeneti „503 No capacity” hibára az adapter magától vár és újrapróbál.

---

## 3. Összefűzés

Megint csak sima Python.

```powershell
py subtr.py merge "blocks\Sorozat - S01E01.eng" "output\Sorozat - S01E01.hun.srt"
```

Hiányzó blokkoknál leáll és listázza őket; `--force` kapcsolóval mégis összefűz.

---

## 4. Ellenőrzés

✓ vagy ✗ jelzi, ha valami nem stimmel.

```powershell
py subtr.py verify "input\Sorozat - S01E01.eng.srt" "output\Sorozat - S01E01.hun.srt"
```

---

## 5. Stilisztikai review

A `--provider` választja ki a lektort; nélküle a `.env` `SUBTR_REVIEW_PROVIDER`
sora dönt (alapérték: antigravity, gemini-4-hydrogen, high effort — Gemini
előfizetésből, `GEMINI_API_KEY` és napi API-kvóta nélkül).

```powershell
py subtr.py review "output\Sorozat - S01E01.hun.srt"
```

Ha megtalálja a forrásnyelvi SRT-t (`input\Sorozat - S01E01.eng.srt`),
automatikusan odaadja a modellnek szekciónként `[FORRÁS]` sorként — így
kevesebb a téves találat.

Kapcsolók:

- `--chunk-size 150` — nagyobb chunkok = kevesebb hívás
- `--model <név>` — más modell (Antigravity: lásd `agy models`, pl. `claude-opus-5-5-high`)
- `--effort low|medium|high` — gondolkodási szint (`.env`: `SUBTR_REVIEW_EFFORT`)
- `--source "input\....srt"` — forrásnyelvi SRT kézi megadása (bármilyen nyelv;
  a régi név, `--english`, továbbra is működik)
- `--no-source` — forrásnyelvi SRT kihagyása
- `--start-chunk N --end-chunk N --suffix _part2` — csak egy chunk-tartomány
  (külön riportba: a `--suffix` védi a meglévő riportot)
- `--no-resume` — a megszakadt futás részeredményét eldobja
- `--from-partial` — riport a kész részből, a provider hívása nélkül

**Megszakadt vagy hiányos futás:** a kész chunkok a riport melletti `.partial`
fájlba mentődnek. Ugyanez a parancs újra → csak a hiányzó chunkok futnak.
Kvóta elfogyásakor (vagy két egymást követő hibás chunk után) a futás megáll,
és HIÁNYOS riportot ír a kész részből — ez triage-olható, közben a teljes részt
egy másik providerrel is lektoráltathatod. Ctrl+C után nem készül riport:
folytasd ugyanazzal a paranccsal, vagy kérd a kész részt `--from-partial`
kapcsolóval. Ha a felirat egy része közben megváltozott (pl. átvezetett
javítások), csak az érintett chunkok mennek újra. Ha a modell, az effort vagy a
szójegyzék változott, a részeredmény `.partial.stale` néven félrekerül, és a
review elölről indul.

Kimenet:

- `output\Sorozat - S01E01.hun_REVIEW_ANTIGRAVITY.txt` (olvasható riport)
- `output\Sorozat - S01E01.hun_REVIEW_ANTIGRAVITY.json` (a `subtr.py apply`-hoz)
- (a riport neve a providert követi: `_REVIEW_GEMINI`, `_REVIEW_CLAUDE`, …)

A javításokat az 5b. lépés (`subtr.py apply`) viszi át interaktívan.

### 5. Második kör (ajánlott): review Claude Code-dal, Opus modellel

A két lektor mást vesz észre, ezért érdemes mindkettőt lefuttatni, és a
találatokat együtt átnézni (az 5b. lépés a riportokat összefésüli).
Mérés (2026-11, három rész, Opus-fordítás, 2151 felirat): az Opus-review 59
valódi javítást adott, az Antigravity-review 36-ot; ebből 17 volt közös, 19-et
csak az Antigravity talált meg. Együtt 78, vagyis a második kör kb. harmadával
több valódi hibát hoz. Ha csak egy kör fér bele, az Opus az erősebb.

```powershell
py subtr.py review "output\Sorozat - S01E01.hun.srt" --provider claude --model opus
```

`--model` nélkül: `SUBTR_CLAUDE_MODEL` (default chunk-size: 100).

- `--model haiku|sonnet|opus` — modell-választás
- `--source` / `--no-source` — mint fent
- `--start-chunk` / `--end-chunk` / `--suffix` — mint fent

Kimenet: `output\Sorozat - S01E01.hun_REVIEW_CLAUDE.txt` (olvasható riport) és
`.json` (a `subtr.py apply`-hoz).

### 5. Alternatíva/kiegészítés: review Codex CLI-vel

```powershell
py subtr.py review "output\Sorozat - S01E01.hun.srt" --provider codex
```

Kimenet: `output\Sorozat - S01E01.hun_REVIEW_CODEX.txt` + `.json`

### 5. Alternatíva/kiegészítés: review Grok CLI-vel (modell: `SUBTR_GROK_MODEL`)

```powershell
py subtr.py review "output\Sorozat - S01E01.hun.srt" --provider grok
```

Kimenet: `output\Sorozat - S01E01.hun_REVIEW_GROK.txt` + `.json`

### 5. Alternatíva/kiegészítés: review Gemini API-val

Modell: `SUBTR_GEMINI_MODEL`; pl. `--model gemini-3.5-flash-lite` = olcsó/bő kvóta.

```powershell
py subtr.py review "output\Sorozat - S01E01.hun.srt" --provider gemini
```

Kimenet: `output\Sorozat - S01E01.hun_REVIEW_GEMINI.txt` + `.json`

### (5. lépéshez) Gemini kvóta — mennyi hívás van még ma?

A Gemini API NEM adja vissza a maradék napi kvótát (kipróbálva: a Service Usage
API 403-at ad API kulccsal, a válaszfejlécekben nincs `ratelimit-*`), ezért a
`subtr.py quota` HELYBEN könyveli a hívásokat.

```powershell
py subtr.py quota                 # mai fogyás modellenként
```

- `--days 7` — utolsó 7 nap
- `--projects` — projektmappa szerinti bontás is (hol fogyott el az adag)
- `--model <név>` — csak egy modell
- `--where` — hol van a napló
- `--reset` — mai számlálók nullázása (ha félrement a könyvelés)
- `--forget-limit <modell>` — egy megtanult napi limit elfelejtése (a limitek
  tartósak, a `--reset` nem érinti őket)

**A napló GÉPSZINTŰ, NEM projektszintű** — ez fontos:
`~\.gemini_quota\usage.json` (felülírható: `GEMINI_QUOTA_FILE` env-változóval).
A napi kvóta az API KULCSHOZ tartozik, nem a mappához. Ha egy gépen több
felirat-projekt fut ugyanazzal a kulccsal, MIND ugyanabból a napi adagból
fogyaszt — ezért közös a napló, és a kulcs ujjlenyomata szerint van bontva
(maga a kulcs SOHA nem kerül a fájlba).

A `subtr.py review` (gemini ág) és a `subtr.py translate --provider gemini`
automatikusan használja:

- indulás előtt kiírja, belefér-e a tervezett futás a napi limitbe
- minden sikeres hívást könyvel
- NAPI limitbe futáskor (429) kiolvassa a tényleges limitet a hibából és
  elmenti, így onnantól arra a modellre pontos limitet ismer (nem becsül)

**A 429 nem mind egyforma!** A Gemini percenkénti (RPM) és token-limitre is
429-et ad — azok MÚLÓ hibák, a parancsok retry-logikája átvészeli őket. A
könyvelés ezért a hiba `quotaId` mezője alapján osztályoz, és CSAK a napi
(PerDay) limitet tanulja meg. Enélkül egy múló percenkénti hiba (magas
`--agents` értéknél ez rutinszerű) rossz napi limitet égetne be, és hamisan
„kimerült”-nek jelölné a modellt a nap hátralévő részére.

**Figyelem: a nap NEM helyi éjfélkor vált!** A Google ingyenes napi kvótája
csendes-óceáni idő (PT) szerint nullázódik. A parancs PT szerint könyvel, és
kiírja, hány óra van a nullázásig.

Tapasztalat: az ingyenes szinten a nem-lite modellek napi limitje 20 kérés
MODELLENKÉNT (a limit modellenként külön van, ezért modellváltással lehet
tovább dolgozni). Egy ~400 szekciós rész review-ja 4-5 kérés.

### 5b. Review-javaslatok alkalmazása (a riportokat összefésüli és deduplikálja)

```powershell
py subtr.py apply "output\Sorozat - S01E01.hun.srt"
```

Automatikusan megtalálja a fájl melletti `_REVIEW_CLAUDE` / `_REVIEW_GEMINI` /
`_REVIEW_CODEX` / `_REVIEW_GROK` / `_REVIEW_ANTIGRAVITY` riportokat (a `.json` a
kanonikus, a `.txt`-t is érti). Találatonként kérdez:
`y` = alkalmaz, `1..9` = adott variáns, `e` = kézi szerkesztés, `n` = kihagy,
`q` = kilépés (az addig alkalmazottak mentődnek).

Az első íráskor `.bak` mentés készül az eredetiről. Csak listázás módosítás
nélkül: `--dry-run`

### 5c. Alternatíva: review-javítások NEM interaktív alkalmazása

Az 5b. lépés konzolon kérdez minden találatnál — sok részt átnézve ez több száz
kérdés. Ha egy agent (vagy Te, előre elkészített listával) vezeti át a
javításokat, ez a parancs kérdés nélkül dolgozik:

```powershell
py subtr.py apply-auto "output\Sorozat - S01E01.hun.srt" decisions.json
```

A döntés-fájl neve szabad (a `/review-triage` skill `<stem>_decisions.json`
néven, a hun.srt mellé írja). Formátuma (a sorszám + időbélyeg SOHA nem módosul):

```json
[
  {"sorszam": 12, "eredeti": "A régi szöveg", "javaslat": "Az új magyar szöveg"},
  {"sorszam": 40, "javaslat": "Első sor\nMásodik sor"}
]
```

Csak listázás módosítás nélkül: `--dry-run`. Az első íráskor `.bak` mentés
készül (ha még nincs).

Az `"eredeti"` mező OPCIONÁLIS, de AJÁNLOTT: ha megadod, a parancs ellenőrzi,
hogy tényleg az áll-e a fájlban, és eltérésnél kihagyja a bejegyzést. Ez azért
kell, mert a sorszámok nem örökérvényűek — a `subtr.py resegment reflow --split`
ÚJRASZÁMOZZA a cue-kat, és onnantól egy régebbi döntés-fájl más szekciókra
mutat. Enélkül a parancs némán rossz helyekre írna. A review riportokban
(`_REVIEW_*.json`) amúgy is benne van ez a mező, csak át kell másolni.
Felülbírálás: `--ignore-drift`

A döntés-fájl összeállítását (javaslatok forráshoz mérése, szűrés) a
`/review-triage` skill végzi el Claude Code-ban — kézzel nem kell.

**Miért érdemes így:** a review-modellek javaslatainak jó része téves — mért
adat 10 részen: a gemini-3.1-flash-lite találatainak ~13%-a szó szerint azonos
volt az eredetivel (no-op), és ezen felül is sokat el kell dobni (nem létező
szóalakok, hamis tegezés/magázás-riasztások). A javaslatokat ezért érdemes
egyesével az ANGOL EREDETIHEZ mérni, és a jóváhagyott (esetleg átírt) szöveget
ebben a fájlban átadni.

---

## 6. Szójegyzék bővítése a KÉSZ fordításból (fordítás UTÁNI mód)

Itt MINDKÉT fájlt megadod → a „hu” a magyar feliratban TÉNYLEGESEN használt
fordítás. (Az 1.5 lépés a fordítás ELŐTT javasol; ez a lépés UTÓLAG, a kész
párból tanul.)

```powershell
py subtr.py glossary "input\Sorozat - S01E01.eng.srt" "output\Sorozat - S01E01.hun.srt"
```

Interaktívan jóváhagyod a javasolt kifejezéseket (y/n/e/q). A `glossary.json`-t
minden fordító- és review-provider automatikusan betölti és átadja a modellnek
(system prompt-ként) a következő futáskor.

### 6/b. SDH-tisztítás — CSAK SDH-forrásnál (beszélőcímkék, hangjegyzetek)

A lefordított `[Anna]`, `[sóhajt]`, `[nyílik az ajtó]` jegyzetek törlése; a
sorozatcím-kártyát megtartja. A csak jegyzetből álló feliratokat eldobja és
ÚJRASZÁMOZ (időbélyeg változatlan). A bemenetet NEM írja felül: a tisztított
változat külön fájl (`.hun.clean.srt`) az output mappában — a 7. lépés és a
Season 01-be másolás ezzel megy tovább, a review/triage az 1:1-es `.hun.srt`-n.
Nem SDH forrásnál TILOS (ott a `[...]` képi szöveg) — a szkript ezt ellenőrzi.
Előnézet: `--dry-run`

```powershell
py addons\srt-preclean\postclean_srt.py "output\Sorozat - S01E01.hun.srt"
```

Kimenet: `output\Sorozat - S01E01.hun.clean.srt`

---

## 7. Szegmentálás — sorhossz + CPS

Véglegesítő formázás, a kézi review-javítások UTÁN. Csak Python stdlib, nincs
telepítendő függőség. Kiegészíti a `subtr.py verify`-t (az CPS-t jelzi, de
sorhosszt/tördelést nem). Részletek: `resegment_srt.md`.
SDH-forrásnál a 6/b kimenetén (`.hun.clean.srt`) futtasd.

### 7a. QA-riport (csak olvasás) — bármikor futtatható, ez a QA-kapu

```powershell
py subtr.py resegment report "output\Sorozat - S01E01.hun.srt"
```

### 7b. Sorhossz-tisztítás (időzítést NEM változtat) — a VÉGLEGES szövegen futtasd

```powershell
py subtr.py resegment reflow "output\Sorozat - S01E01.hun.srt" -o "output\Sorozat - S01E01.hun.reflow.srt"
```

- `--in-place` — a bemenet felülírása (új fájl helyett)
- `--split` — 2 sorba nem férő cue-k idő-arányos bontása (cue-számot változtat)
- `--max-chars 42 --target-cps 17` — plafonok (más csatorna = más érték)
- `--lang hu` — nyelvi töréslogika (kötőszavak, névelők)

### 7c. Gyors cue-k összevonása

Újraszámoz; a riport-sorszámok utána elavulnak. `--ref` NÉLKÜL, ha az eredeti
nyelvű sáv csak gépi átirat (több beszélő egy sorban):

```powershell
py subtr.py resegment merge "output\Sorozat - S01E01.hun.reflow.srt" -o "output\Sorozat - S01E01.hun.merge.srt"
```

### 7d. Merge utáni utómunka (helyben, a .merge.srt-n)

A képernyőfelirattal összevont cue-k visszabontása + a ≤42 karakteres kétsoros
cue-k egy sorba vonása (kivétel: dal ♪, két mondat, párbeszéd, címkártya).
Végleges: `.hun.merge.srt`

```powershell
py addons\resegment-post\postmerge.py "output\Sorozat - S01E01.hun"
```

### 7e. Dal és beszéd ütközése (helyben, a végleges .merge.srt-n; újraszámoz)

A beszéddel átfedő ♫ dalszöveg törlése, a megszakított dalsor végére `...`
(TRANSLATION.md 3. szabály). Előbb mindig `--dry-run`.
Részletek: `addons\song-overlap\README.md`

```powershell
py addons\song-overlap\song_overlap.py "output\Sorozat - S01E01.hun.merge.srt" --dry-run
py addons\song-overlap\song_overlap.py "output\Sorozat - S01E01.hun.merge.srt"
```

---

## Tippek

- Először mindig egy blokkot teszteld `--agents 1`-gyel; ha jó, emeld 3-ra.
- A translate parancs checkpoint-os: ha leáll, egyszerűen futtasd újra, csak a
  hiányzó blokkokat fordítja.
- A TRANSLATION.md és glossary.json változtatása automatikusan érvényesül a
  következő futáskor (mind translate-nél, mind review-nál).
