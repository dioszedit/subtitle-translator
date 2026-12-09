# song-overlap add-on (dal és beszéd ütközése)

A `TRANSLATION.md` 3. szabályának *Dal és beszéd ütközése* pontját hajtja végre
**időzítés alapján**: a beszéddel átfedő dalszöveget törli, és a beszéd által
megszakított dalsor végére három pontot tesz. Csak Python stdlib, nincs
telepítendő függőség.

## Miért kell külön lépés

A fordító blokkonként, időzítés nélkül dolgozik, ezért nem látja, hogy egy
`♫ … ♫` sor alatt épp valaki beszél. Az ütközés a kész feliratban jelenik meg:
a lejátszó két feliratot rak ki egyszerre (dalbetétes jelenet, belső monológ a
főcímdal alatt). Ez minden olyan sorozatnál előjön, ahol a dalt is feliratozzák.

## Mit csinál

1. **Törlés.** Az a dalszöveg (`♫ … ♫` vagy `♪ … ♪`, több soros is), amely
   legalább `--min-overlap` (0,1) másodpercig átfed egy beszédfelirattal, kikerül.
   - Ha a cue-ban csak dal volt, a cue kiesik.
   - Vegyes cue-ból (dal + beszéd) csak a dalrész kerül ki; ha egy
     párbeszédpár egyik fele maradt, a sor eleji gondolatjel lekerül.
   - A képi kártya (`[Xie-kúria]`) nem beszéd: alatta a dal megmarad. A
     kártya + dal cue-ból törléskor csak a dalrész kerül ki, a kártya marad.
2. **Három pont.** Ha beszéd szakítja meg a dalt, és a dal utána folytatódik
   (akár törölt, akár megmaradt sorral), a megszakítás előtti utolsó megmaradt
   dalsor végére `...` kerül a záró hangjegy elé:
   `♫ Szól a dal a szélben, ♫` → `♫ Szól a dal a szélben... ♫`
   (a záró vessző helyére). Lezárt mondat (`.`, `?`, `!`, `…`) után nem kerül
   három pont. A dal akkor folytatódik, ha a következő dalsor legfeljebb
   `--song-gap` (10) másodperccel később kezdődik; hosszabb, beszéddel teli
   szünet után az már másik dal (pl. a főcímdal után induló betétdal), és a
   főcímdal utolsó sora nem kap három pontot.

Az időzítés nem változik; a kiesett cue-k miatt a fájl **újraszámozódik**.

## Hol a helye a folyamatban

A **legvégén**, a `resegment merge` és a `resegment-post/postmerge.py` után, a
végleges `.merge.srt`-n. Korábban nem: a review, a triage (`apply-auto`) és a
`glossary` a `.hun.srt` 1:1-es sorszámaira épít. A `subtr.py consistency`
időzítés alapján párosít, neki nem árt.

## Használat

```bash
# előbb mindig nézd meg, mit törölne
python addons/song-overlap/song_overlap.py "output/Sorozat - S01E01.hun.merge.srt" --dry-run

# helyben (az első íráskor .bak mentés készül)
python addons/song-overlap/song_overlap.py "output/Sorozat - S01E01.hun.merge.srt"

# egész évad (a mintát a script bontja ki, Windowson is)
python addons/song-overlap/song_overlap.py "output/*.hun.merge.srt"

# új fájlba
python addons/song-overlap/song_overlap.py "output/X.hun.merge.srt" -o "output/X.hun.final.srt"
```

Kapcsolók: `--dry-run`, `-o/--output` (csak egy bemenetnél; a kimenet akkor is
elkészül, ha nincs mit változtatni), `--min-overlap` (mp, alap 0,1 — az ennél
kisebb átfedés csak kerekítési érintkezés), `--song-gap` (mp, alap 10).

Windowson `py addons\song-overlap\song_overlap.py "output\Sorozat - S01E01.hun.merge.srt"`.

## Korlátok

- A dalt a hangjegy jelöli. Ha a fordító teljesen lehagyta a `♫`-t, a sor
  beszédnek számít — ezt a review/`resegment report` hozza elő, nem ez a script.
- A hibásan jelölt dal-cue-t (lezáratlan `♫ Szöveg`, vagy csak záró
  `szöveg ♫`) nem bántja, csak `KÉTES`-ként listázza: a lezáratlan dal a cue
  végéig mindent elnyelne, a beszédsort is. Javítsd kézzel a jelölést, és
  futtasd újra.
- A `.bak` csak az első íráskor készül, utána nem íródik felül (különben egy
  második futás a már feldolgozott fájlt mentené el). Ha a `.merge.srt`-t
  újragenerálod, a régi `.bak`-ot töröld.
- Ha egy beszéd-cue is átfed egy másik beszéd-cue-val, azt nem bántja (két
  beszélő egyszerre: a forrásból örökölt átfedés).
- Az `--dry-run` listáját érdemes a videóval egy pillantással ellenőrizni:
  ritkán a beszéd csak egy rövid felkiáltás, és ott a dalsor is maradhatna — ezt
  kézzel visszateheted a `.bak`-ból.
