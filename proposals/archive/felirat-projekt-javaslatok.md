# Javaslatok a subtitle-translator szótáraihoz

> **Státusz: MEGVALÓSULT (2026-12-23)** — archiválva ugyanaznap. 19 bejegyzés
> módosult a négy kínai alap-szótárban (`b82bb9e`).
>
> - **1. pont:** átvéve (Heir Apparent = örökös; Memorial / Spirit Tablet = emléktábla).
> - **2. pont:** átvéve. Döntések: Sect Leader és Sect Master = rendfő (a megjegyzések
>   sem ajánlják már a „Rendmester” alakot); New Year's Eve = a holdújév előestéje a
>   `zh-xianxia`-ban is, a korábbi „óév estéje” kivétel megszűnt; Mentor = Mester
>   mindkét szótárban, kisbetűvel, ha nem megszólítás.
> - **3. pont:** sworn sister = esküdt nővér, poisoned wine = mérgezett bor; a Zi hour
>   és a martial skill fordítása maradt, a megjegyzésük bővült. A Duke / Prince
>   egybeesés szándékosan maradt: szükség esetén a sorozat `glossary.json`-ja választja szét.
> - **4. pont:** a három hibás megjegyzés javítva. A hiányzó `ja-common` és `ko-sageuk`
>   nem hiba (a program csak a létező alapokat állítja be); nyitott tételként a
>   [../deep_review_otletek_v3.md](../deep_review_otletek_v3.md) tartja számon.
>
> Az alábbi szöveg az eredeti javaslat, a „Most” oszlopok a módosítás előtti állapotot mutatják.

A `glossaries/` mappa átnézése alapján (a4f9d23 commit, 2026-12-22). Csak a kínai rétegeket (`zh-*`) néztem át tételesen.
A webnovella-projekt innen tölti le a szótárakat, ezért az itt javított elem az `nv bases --sync` futtatása után ott is érvényes lesz.

Módosítás után futtasd a kész sorozatokon: `py subtr.py bases check`. Megmutatja, hol tér el az új alak a már kész feliratoktól.

## 1. Javítandó: félreérthető vagy téves

### Heir Apparent (`zh-historical`, honorifics)
- **Most:** `trónörökös`, „世子; hercegi vagy királyi örökös”
- **Javaslat:** `örökös`
- **Miért:** a 世子 jellemzően főnemesi cím (herceg, márki) örököse, nem a császáré. A trónörökös a 太子, amely már megvan `Crown Prince` néven. Ha egy részben mindkettő szerepel, a néző egy személynek hiheti őket.
- **Kivétel:** koreai történelmi sorozatban a 世子 (seja) valóban a trónörökös, ott a majdani `ko-sageuk` szótárba a `trónörökös` való.
- **Új context:** `世子; főnemesi cím (herceg, márki) örököse. NEM a trónörökös (太子, Crown Prince).`

### Memorial Tablet és Spirit Tablet (`zh-historical`, special_terms)
- **Most:** `sírtábla`
- **Javaslat:** `emléktábla`
- **Miért:** a 牌位 a házi szentélyben vagy templomban álló, névvel ellátott fatábla, nem a síron van. A saját context meződ is emléktáblának írja le.
- **Új context:** `牌位; az elhunyt nevét viselő fatábla a házi szentélyben. NE „sírtábla”, NE „szellemtábla”.`

## 2. Egységesítendő: a szótárak egymásnak is ellentmondanak

| Kifejezés | Most | Javaslat |
|---|---|---|
| Sect Leader | `a rend vezetője` (`zh-wuxia`, `zh-xianxia`), de `tisztelt rendfők` és `a rendfő felesége` (`zh-xianxia`) | mindenhol `rendfő`; névvel is használható: „Li rendfő” |
| Sect Master | `Rendmester` (`zh-xianxia`), a context szerint a Sect Leader másik angol alakja | `rendfő`, ha tényleg ugyanaz a tisztség |
| New Year's Eve | `a holdújév előestéje` (`zh-common`), `óév estéje` (`zh-xianxia`) | egy alak; a `zh-common` változata érthetőbb |
| New Year's Day | `újév napja`, miközben a `Chinese New Year` megjegyzése tiltja az önálló „újév” szót | `holdújév napja` |
| Heaven's will | `az ég akarata` (`zh-xianxia`), `az Ég akarata` (`zh-common`, the will of Heaven) | `az Ég akarata`, a nagybetűs `Heaven` = `Ég` elemhez igazítva; a „Heaven's will cannot be defied.” mondatban is |
| Mentor | `mester` (`zh-common`), `Mester` (`zh-xianxia`) | egy írásmód; megszólításként nagybetű, egyébként kicsi |

A `Sister-in-law` eltérése (`sógornő` / `sógorasszony`) szándékosnak látszik, azt nem bántanám.

## 3. Átgondolandó: helyzettől függ

- **Duke és Prince (`zh-historical`):** mindkettő `herceg`. A szótár is jelzi az egybeesést. Ha egy sorozatban mindkettő szerepel, a sorozat saját `glossary.json`-jában érdemes szétválasztani.
- **sworn sister (`zh-common`):** `fogadott nővér`, de a párja, a sworn brothers `esküdt testvérek`. Egységesebb az `esküdt nővér`; a „fogadott” örökbefogadást is sejtet.
- **poisoned wine (`zh-historical`):** `méregpohár`. A kegyelemből felkínált öngyilkosságra (鸩酒) találó, de magára az italra nem: a „méregpohárban áztatott szív” képzavar. Javaslat: `mérgezett bor`, a `méregpohár` pedig csak a kiszabott vagy felkínált halálnál. Új context: `鸩酒; maga az ital. Kegyelemből felkínált vagy kiszabott halálnál „méregpohár” is lehet.` Mindkét eddigi webnovellában a `mérgezett bor` vált be.
- **Zi hour (`zh-common`):** `éjfél`, holott 23 és 1 óra közötti időszak. Feliratban jó, de ha a pontos idő számít, „éjféltájt”.
- **martial skill (`zh-common`):** `harcművészet`. Ha egy szereplő képességéről van szó, inkább „harci tudás”.

## 4. Apró hibák a context mezőkben

- `zh-wuxia`, `Sect Leader`: „…igazítva; zh-xianxia). Döntés” – hiányzik a nyitó zárójel.
- `zh-wuxia`, `dantian`: „Nyugati utazás; zh-xianxia)” – ugyanez.
- `zh-xianxia`, `artifact`: a szöveg gondolatjellel végződik, a vége hiányzik.
- `index.json`: a `ja-common` és a `ko-sageuk` szerepel benne, de a fájljuk még nincs meg.

## Ami a webnovella-projektben szándékosan más

Ezekhez a felirat-projektben nem kell nyúlni:

- **top scholar / Zhuangyuan:** ott `császári vizsga győztese`, mert prózában magyarázat nélkül is érthető. Feliratban az `első helyezett` rövidebb.
- Amíg az 1. pont és a `Sect Leader` itt nem változik, ott a `glossary/zh.yaml` írja felül őket.
