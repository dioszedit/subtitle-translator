#!/usr/bin/env python3
"""Dal és beszéd ütközése: a beszéddel átfedő dalszöveg törlése.

A TRANSLATION.md 3. szabálya („Dal és beszéd ütközése”) időzítés alapján:

1. Az a dalszöveg (♫ … ♫ vagy ♪ … ♪), amely időben legalább --min-overlap
   másodpercig átfed egy beszédfelirattal, törlődik. Ha a cue-ban más nem
   marad, a cue kiesik; a vegyes cue-ból (dal + beszéd egy feliratban) csak a
   dalrész kerül ki.
2. Ha beszéd szakítja meg a dalt, és a dal utána folytatódik, a megszakítás
   előtti utolsó megmaradt dalsor végére három pont kerül a záró hangjegy elé:
   „♫ Szól a dal a szélben, ♫” → „♫ Szól a dal a szélben... ♫”
   (a záró vessző/pont helyére; ?, ! és … után nem).

Egy dalhoz tartozónak számítanak azok a dal-cue-k, amelyek között legfeljebb
--song-gap másodperc telik el (a törlés előtti időzítés szerint). Beszédnek a
nem dal, nem képi kártya ([…]) szöveg számít.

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

TIMING = re.compile(r'^\s*(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)')
TAGS = re.compile(r'<[^>]+>|\{[^}]*\}')
NOTES = '♫♪'
DASH = re.compile(r'^(\s*(?:<[^>]+>|\{[^}]*\})*\s*)[-–—]\s*')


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
            if t.endswith(tuple(NOTES)):
                in_song = False
        elif t.startswith(tuple(NOTES)):
            kinds.append('song')
            in_song = not (len(t) > 1 and t.endswith(tuple(NOTES)))
        elif is_card(line):
            kinds.append('card')
        else:
            kinds.append('speech')
    return kinds


def add_ellipsis(line):
    """„♫ Szöveg, ♫” → „♫ Szöveg... ♫”; ?, !, … és ... után változatlan."""
    k = max(line.rfind(n) for n in NOTES)
    if k <= 0:
        return line
    head, tail = line[:k].rstrip(), line[k:]
    if not head or head.endswith(('?', '!', '…', '...')) or head[-1] in NOTES:
        return line
    head = head.rstrip(',.;:')
    return f'{head}... {tail}'


def overlap(a, b):
    return min(a['end'], b['end']) - max(a['start'], b['start'])


def process(cues, min_overlap=0.1, song_gap=30.0):
    """Visszaad: (új cue-lista, napló-sorok)."""
    timed = [c for c in cues if c['start'] is not None]
    for c in timed:
        c['kinds'] = classify(c['lines'])
    speech = [c for c in timed if 'speech' in c['kinds']]
    songs = sorted((c for c in timed if 'song' in c['kinds']), key=lambda c: c['start'])
    log = []

    # 1. Átfedő dalrész törlése (vegyes cue-ból mindig).
    for c in songs:
        mixed = 'speech' in c['kinds']
        hit = mixed or any(s is not c and overlap(c, s) >= min_overlap for s in speech)
        c['cut'] = hit
        if hit:
            log.append(f"  törölve  {c['timing']}  " + ' / '.join(
                l for l, k in zip(c['lines'], c['kinds']) if k == 'song'))

    # 2. Három pont: dalonként (song_gap-nyi résekkel összefüggő dal-cue-k)
    #    a megmaradt dalsor, ha utána beszéd jön, és a dal később folytatódik.
    runs, run = [], []
    for c in songs:
        if run and c['start'] - run[-1]['end'] > song_gap:
            runs.append(run)
            run = []
        run.append(c)
    if run:
        runs.append(run)
    for run in runs:
        for a, n in zip(run, run[1:]):
            if a['cut']:
                continue
            # A dal folytatódik (n), és közben beszéd jön, vagy n maga is törlődik.
            interrupted = n['cut'] or any(
                s['start'] >= a['end'] - min_overlap and s['start'] < n['start']
                for s in speech if s is not a)
            if interrupted:
                k = max(i for i, kind in enumerate(a['kinds']) if kind == 'song')
                new = add_ellipsis(a['lines'][k])
                if new != a['lines'][k]:
                    log.append(f"  ...       {a['timing']}  {a['lines'][k]} → {new}")
                    a['lines'][k] = new

    # 3. Új cue-lista.
    out = []
    for c in cues:
        if c['start'] is None or not c.get('cut'):
            out.append(c)
            continue
        lines = [l for l, k in zip(c['lines'], c['kinds']) if k != 'song']
        if not any(k == 'speech' for l, k in zip(c['lines'], c['kinds']) if k != 'song'):
            continue          # csak dal (és esetleg kártya) volt: a cue kiesik
        speech_lines = [l for l in lines if not is_card(l)]
        if len(speech_lines) == 1:   # párbeszéd-pár egyik fele maradt: gondolatjel le
            lines = [DASH.sub(r'\1', l) if l in speech_lines else l for l in lines]
        out.append(dict(c, lines=lines))
    return out, log


def write(cues, path):
    blocks, i = [], 0
    for c in cues:
        if c['start'] is None:
            blocks.append('\n'.join(c['lines']))
        else:
            i += 1
            blocks.append(f"{i}\n{c['timing']}\n" + '\n'.join(c['lines']))
    Path(path).write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')


def expand(paths):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from subtr.config import expand_patterns
        return expand_patterns(paths)
    except ImportError:
        return paths


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('srt', nargs='+', help='a végleges felirat(ok), pl. "output/X.hun.merge.srt"')
    ap.add_argument('-o', '--output', help='kimeneti fájl (csak egy bemenetnél); alapból helyben, .bak mentéssel')
    ap.add_argument('--min-overlap', type=float, default=0.1,
                    help='ennyi mp átfedéstől számít ütközésnek (default: 0.1)')
    ap.add_argument('--song-gap', type=float, default=30.0,
                    help='ennyi mp résig ugyanaz a dal, pl. közjátékkal (default: 30)')
    ap.add_argument('--dry-run', action='store_true', help='csak listáz, nem ír')
    args = ap.parse_args(argv)

    files = expand(args.srt)
    if args.output and len(files) != 1:
        sys.exit('HIBA: az -o csak egy bemeneti fájllal használható')
    for f in files:
        if not Path(f).is_file():
            sys.exit(f'HIBA: nincs ilyen fájl: {f}')
        cues = load(f)
        out, log = process(cues, args.min_overlap, args.song_gap)
        removed = len(cues) - len(out)
        print(f'{f}: {sum(1 for l in log if "törölve" in l)} dalrész törölve '
              f'({removed} cue kiesett), {sum(1 for l in log if l.startswith("  ..."))} három pont')
        for l in log:
            print(l)
        if args.dry_run or not log:
            continue
        target = args.output or f
        if not args.output:
            bak = Path(f + '.bak')
            if not bak.exists():
                shutil.copy2(f, bak)
        write(out, target)
        print(f'  → {target}')
    if args.dry_run:
        print('--dry-run: nem írtam fájlt.')


if __name__ == '__main__':
    main()
