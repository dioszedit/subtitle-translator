"""addons/song-overlap/song_overlap.py — a beszéddel átfedő dalszöveg törlése
és a megszakított dalsor három pontja. Valós tmp fájlokon, hálózat nélkül."""

import importlib.util
from pathlib import Path

import pytest

ADDON = Path(__file__).resolve().parent.parent / "addons" / "song-overlap" / "song_overlap.py"
_spec = importlib.util.spec_from_file_location("song_overlap", ADDON)
so = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(so)


def _t(a, b):
    def f(x):
        return f"00:00:{int(x):02d},{round((x % 1) * 1000):03d}"
    return f"{f(a)} --> {f(b)}"


def _srt(path, cues):
    path.write_text("\n\n".join(f"{i}\n{_t(a, b)}\n" + "\n".join(lines)
                                for i, (a, b, lines) in enumerate(cues, 1)) + "\n", encoding="utf-8")
    return path


def _texts(path):
    return [c["lines"] for c in so.load(path)]


@pytest.mark.parametrize("line, out", [
    ("♫ Szól a dal a szélben, ♫", "♫ Szól a dal a szélben... ♫"),
    ("♫ Szól a dal a szélben. ♫", "♫ Szól a dal a szélben... ♫"),
    ("♫ Szól a dal a szélben ♫", "♫ Szól a dal a szélben... ♫"),
    ("♫ Hol vagy? ♫", "♫ Hol vagy? ♫"),
    ("♫ Gyere! ♫", "♫ Gyere! ♫"),
    ("♫ Már megvolt... ♫", "♫ Már megvolt... ♫"),
    ("♪ Régi jel ♪", "♪ Régi jel... ♪"),
])
def test_add_ellipsis(line, out):
    assert so.add_ellipsis(line) == out


def test_classify_tobbsoros_dal_kartya_beszed():
    assert so.classify(["[Hold-kúria]", "♫ Az út hazafelé", "vezet ♫"]) == ["card", "song", "song"]
    assert so.classify(["- ♫ Dal ♫", "- Beszéd."]) == ["song", "speech"]
    assert so.classify(["Csak beszéd."]) == ["speech"]


def test_atfedo_dalsor_torlodik_es_elozo_harom_pontot_kap(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ Első dalsor ♫"]),
        (4, 6, ["♫ Második dalsor, ♫"]),
        (7, 9, ["♫ Harmadik dalsor ♫"]),      # átfed a beszéddel
        (7.5, 8.5, ["Anyám!"]),
        (10, 12, ["♫ Negyedik dalsor ♫"]),
    ])
    so.main([str(f)])
    assert _texts(f) == [["♫ Első dalsor ♫"], ["♫ Második dalsor... ♫"],
                         ["Anyám!"], ["♫ Negyedik dalsor ♫"]]
    assert Path(str(f) + ".bak").exists()
    assert [c["timing"].split(" ")[0] for c in so.load(f)] == [
        "00:00:01,000", "00:00:04,000", "00:00:07,500", "00:00:10,000"]


def test_beszed_a_dalsorok_kozott_atfedes_nelkul_is_harom_pont(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ Első dalsor ♫"]),
        (3.5, 4.5, ["Hé!"]),
        (5, 7, ["♫ Második dalsor ♫"]),
    ])
    so.main([str(f)])
    assert _texts(f) == [["♫ Első dalsor... ♫"], ["Hé!"], ["♫ Második dalsor ♫"]]


def test_dal_vegen_nincs_harom_pont(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ Utolsó dalsor ♫"]),
        (4, 5, ["Vége a dalnak."]),
        (60, 62, ["♫ Másik dal ♫"]),          # > song-gap: már másik dal
    ])
    so.main([str(f)])
    assert _texts(f)[0] == ["♫ Utolsó dalsor ♫"]


def test_vegyes_cuebol_csak_a_dalresz_kerul_ki(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["- ♫ Dal sor ♫", "- Ki az?"]),
        (4, 6, ["[Hold-kúria]", "♫ Az út", "hazafelé vezet ♫", "Gyere be!"]),
    ])
    so.main([str(f)])
    assert _texts(f) == [["Ki az?"], ["[Hold-kúria]", "Gyere be!"]]


def test_kartyaval_atfedo_dal_marad_es_kis_atfedes_nem_szamit(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 4, ["♫ Dal a kártya alatt ♫"]),
        (2, 3, ["[Xie-kúria]"]),
        (5, 7.05, ["♫ Érintkező dal ♫"]),
        (7, 8, ["Beszéd."]),                 # 0,05 mp < min-overlap
    ])
    so.main([str(f), "--dry-run"])
    so.main([str(f)])
    assert _texts(f)[0] == ["♫ Dal a kártya alatt ♫"]
    assert _texts(f)[2] == ["♫ Érintkező dal ♫"]      # nem törlődik; a dal itt véget ér
