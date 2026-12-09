#!/usr/bin/env python3
"""Dal és beszéd ütközése: a beszéddel átfedő dalszöveg törlése.

A TRANSLATION.md 3. szabálya („Dal és beszéd ütközése”) időzítés alapján:

1. Az a dalszöveg (♫ … ♫ vagy ♪ … ♪), amely időben legalább --min-overlap
   másodpercig átfed egy beszédfelirattal, törlődik. A vegyes cue-ból (dal +
   beszéd egy feliratban) csak a dalrész kerül ki; a képi kártya ([…]) marad.
   Ha a cue-ban se beszéd, se kártya nem marad, a cue kiesik.
2. Ha beszéd szakítja meg a dalt, és a dal utána folytatódik, a megszakítás
   előtti utolsó megmaradt dalsor végére három pont kerül a záró hangjegy elé:
   „♫ Szól a dal a szélben, ♫” → „♫ Szól a dal a szélben... ♫”
   (a záró vessző helyére; lezárt mondat — . ? ! … — után nem).

A dal akkor folytatódik, ha a következő dalsor (akár törölt, akár megmaradt)
legfeljebb --song-gap másodperccel később kezdődik (a törlés előtti időzítés
szerint). Hosszabb, beszéddel kitöltött szünet után a következő dalsor már
másik dalnak számít (pl. a főcímdal vége után induló betétdal).

Beszédnek a nem dal, nem képi kártya szöveg számít. A hibásan jelölt dalsort
(lezáratlan ♫, vagy csak záró ♫ a sor végén) nem bántja, csak KÉTES-ként
listázza: ott a dal és a beszéd határa nem állapítható meg biztosan.

A cue-k számozása a törlés után folytonos lesz; az időzítés nem változik.
Ezért a végleges fájlon futtasd (a resegment és a postmerge után): a review
és a triage 1:1-es sorszámait a .hun.srt-n hagyd érintetlenül.

Használat:
    python addons/song-overlap/song_overlap.py "output/Sorozat - S01E01.hun.merge.srt" --dry-run
    python addons/song-overlap/song_overlap.py "output/Sorozat - S01E0*.hun.merge.srt"
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from subtr.config import expand_patterns, utf8_console
except ImportError as exc:
    sys.exit(f"HIBA: ez az add-on a program `subtr` mappájával együtt működik, "
             f"de az nem tölthető be ({exc}). A teljes program mappájából futtasd.")

TIMING = re.compile(r'^\s*(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)')
TAGS = re.compile(r'<[^>]+>|\{[^}]*\}')
NOTES = tuple('♫♪')
DASH = re.compile(r'^(\s*(?:<[^>]+>|\{[^}]*\})*\s*)[-–—]\s*')
SENTENCE_END = ('.', '?', '!', '…')


def ts(s):
    return sum(float(x) * m for x, m in zip(s.replace(',', '.').split(':'), (3600, 60, 1)))


def load(path):
    """Cue-k: {'start', 'end', 'timing', 'lines'}; időzítés nélküli blokknál
    start = None, változatlanul továbbmegy."""
    text = Path(path).read_text(encoding='utf-8-sig').replace('\r', '')
    out = []
    for block in re.split(r'\n[ \t]*\n', text.strip()):
        lines = block.split('\n')
        if not any(l.strip() for l in lines):
            continue
        i = next((k for k, l in enumerate(lines[:2]) if TIMING.match(l)), None)
        if i is None:
            out.append({'start': None, 'end': None, 'timing': None, 'lines': lines})
            continue
        m = TIMING.match(lines[i])
        out.append({'start': ts(m[1]), 'end': ts(m[2]), 'timing': lines[i].strip(),
                    'lines': [l for l in lines[i + 1:] if l.strip()]})
    return out


def bare(line):
    """A sor tagek és sor eleji párbeszéd-gondolatjel nélkül."""
    return DASH.sub('', TAGS.sub('', line)).strip()


def is_card(line):
    t = bare(line)
    return t.startswith('[') and t.endswith(']')


def classify(lines):
    """Soronként 'song' | 'card' | 'speech'. A dal a nyitó hangjegyes sortól
    a záró hangjegyes sorig tart (több soros dalszöveg)."""
    kinds, in_song = [], False
    for line in lines:
        t = bare(line)
        if in_song:
            kinds.append('song')
            if t.endswith(NOTES):
                in_song = False
        elif t.startswith(NOTES):
            kinds.append('song')
            in_song = not (len(t) > 1 and t.endswith(NOTES))
        elif is_card(line):
            kinds.append('card')
        else:
            kinds.append('speech')
    return kinds


def malformed(lines, kinds):
    """Hibás dal-jelölés: a dalszakasz nem zárul hangjeggyel (a lezáratlan dal
    a cue végéig mindent elnyelne, a beszédet is), vagy egy nem dal sor
    hangjeggyel végződik (a záró ♫ nyitó nélkül)."""
    start = None
    for i, (line, kind) in enumerate(zip(lines, kinds)):
        t = bare(line)
        if kind == 'song' and start is None:
            start = i
        last_of_song = kind == 'song' and (i + 1 == len(kinds) or kinds[i + 1] != 'song')
        if last_of_song:
            # egyetlen „♫” sor önmagában nyitó, nem zár
            if not t.endswith(NOTES) or (i == start and len(t) == 1):
                return True
            start = None
        if kind == 'speech' and t.endswith(NOTES):
            return True
    return False


def add_ellipsis(line):
    """„♫ Szöveg, ♫” → „♫ Szöveg... ♫”; lezárt mondat (. ? ! …) után változatlan."""
    k = max(line.rfind(n) for n in NOTES)
    if k <= 0:
        return line
    head, tail = line[:k].rstrip(), line[k:]
    if not head or head.endswith(SENTENCE_END) or head.endswith(NOTES):
        return line
    return f"{head.rstrip(',;:')}... {tail}"


def overlap(a, b):
    return min(a['end'], b['end']) - max(a['start'], b['start'])


def process(cues, min_overlap=0.1, song_gap=10.0):
    """Visszaad: (új cue-lista, napló-sorok, {'cut', 'dots', 'unsure'} számlálók)."""
    timed = [c for c in cues if c['start'] is not None]
    log, stats = [], {'cut': 0, 'dots': 0, 'unsure': 0}
    for c in timed:
        c['kinds'] = classify(c['lines'])
        c['unsure'] = 'song' in c['kinds'] and malformed(c['lines'], c['kinds'])
        if c['unsure']:
            stats['unsure'] += 1
            log.append(f"  KÉTES    {c['timing']}  hibás ♫ jelölés, nem bántottam: "
                       + ' / '.join(c['lines']))
    speech = [c for c in timed if 'speech' in c['kinds']]
    songs = sorted((c for c in timed if 'song' in c['kinds'] and not c['unsure']),
                   key=lambda c: c['start'])

    # 1. Átfedő dalrész törlése (vegyes cue-ból mindig).
    for c in songs:
        mixed = 'speech' in c['kinds']
        c['cut'] = mixed or any(s is not c and overlap(c, s) >= min_overlap for s in speech)
        if c['cut']:
            stats['cut'] += 1
            log.append(f"  törölve  {c['timing']}  " + ' / '.join(
                l for l, k in zip(c['lines'], c['kinds']) if k == 'song'))

    # 2. Három pont: a megmaradt dalsor, ha a dal song_gap-en belül folytatódik
    #    (n), és közben beszéd jön, vagy n maga is törlődik.
    for a, n in zip(songs, songs[1:]):
        if a['cut'] or n['start'] - a['end'] > song_gap:
            continue
        interrupted = n['cut'] or any(
            a['end'] - min_overlap <= s['start'] < n['start'] for s in speech)
        if interrupted:
            k = max(i for i, kind in enumerate(a['kinds']) if kind == 'song')
            new = add_ellipsis(a['lines'][k])
            if new != a['lines'][k]:
                stats['dots'] += 1
                log.append(f"  ...       {a['timing']}  {a['lines'][k]} → {new}")
                a['lines'][k] = new

    # 3. Új cue-lista.
    out = []
    for c in cues:
        if c['start'] is None or not c.get('cut'):
            out.append(c)
            continue
        kept = [(l, k) for l, k in zip(c['lines'], c['kinds']) if k != 'song']
        if not kept:
            continue          # csak dal volt: a cue kiesik
        lines = [l for l, _ in kept]
        speech_lines = [l for l, k in kept if k == 'speech']
        if len(speech_lines) == 1:   # párbeszéd-pár egyik fele maradt: gondolatjel le
            lines = [DASH.sub(r'\1', l) if l in speech_lines else l for l in lines]
        out.append(dict(c, lines=lines))
    return out, log, stats


def write(cues, path):
    blocks, i = [], 0
    for c in cues:
        if c['start'] is None:
            blocks.append('\n'.join(c['lines']))
        else:
            i += 1
            blocks.append(f"{i}\n{c['timing']}\n" + '\n'.join(c['lines']))
    Path(path).write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')


def main(argv=None):
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('srt', nargs='+', help='a végleges felirat(ok), pl. "output/X.hun.merge.srt"')
    ap.add_argument('-o', '--output', help='kimeneti fájl (csak egy bemenetnél); alapból helyben, .bak mentéssel')
    ap.add_argument('--min-overlap', type=float, default=0.1,
                    help='ennyi mp átfedéstől számít ütközésnek (default: 0.1)')
    ap.add_argument('--song-gap', type=float, default=10.0,
                    help='ennyi mp-en belül kezdődő következő dalsor még ugyanaz a dal (default: 10)')
    ap.add_argument('--dry-run', action='store_true', help='csak listáz, nem ír')
    args = ap.parse_args(argv)

    files = expand_patterns(args.srt)
    if args.output and len(files) != 1:
        sys.exit('HIBA: az -o csak egy bemeneti fájllal használható')
    for f in files:
        if not Path(f).is_file():
            sys.exit(f'HIBA: nincs ilyen fájl: {f}')
    for f in files:
        cues = load(f)
        out, log, stats = process(cues, args.min_overlap, args.song_gap)
        print(f"{f}: {stats['cut']} dalrész törölve ({len(cues) - len(out)} cue kiesett), "
              f"{stats['dots']} három pont, {stats['unsure']} kétes")
        for l in log:
            print(l)
        if args.dry_run:
            continue
        changed = stats['cut'] or stats['dots']
        if args.output:                 # -o: a kimenet akkor is elkészül, ha nincs változás
            write(out, args.output)
        elif changed:
            bak = Path(f + '.bak')
            if not bak.exists():
                shutil.copy2(f, bak)
            write(out, f)
        else:
            continue
        print(f'  → {args.output or f}')
    if args.dry_run:
        print('--dry-run: nem írtam fájlt.')


if __name__ == '__main__':
    main()
