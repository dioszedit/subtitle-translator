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
    ("♫ Szól a dal a szélben. ♫", "♫ Szól a dal a szélben. ♫"),   # lezárt mondat
    ("♫ Szól a dal a szélben; ♫", "♫ Szól a dal a szélben... ♫"),
    ("♫ Vége… ♫", "♫ Vége… ♫"),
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


def test_lezart_mondat_utan_nincs_harom_pont(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ Szeretlek. ♫"]),
        (3.5, 4.5, ["Mi?"]),
        (5, 7, ["♫ Örökké ♫"]),
    ])
    so.main([str(f)])
    assert _texts(f)[0] == ["♫ Szeretlek. ♫"]


def test_fociimdal_utan_beszeddel_teli_szunet_mar_masik_dal(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ A főcímdal utolsó sora ♫"]),
        (5, 7, ["Jó reggelt."]),
        (9, 11, ["Neked is."]),
        (15, 17, ["♫ Betétdal első sora ♫"]),   # 12 mp > song-gap (10)
        (16, 17, ["Hallod?"]),                  # átfed: törlődik, de másik dal
    ])
    so.main([str(f)])
    t = _texts(f)
    assert t[0] == ["♫ A főcímdal utolsó sora ♫"]
    assert ["♫ Betétdal első sora ♫"] not in t


def test_kartya_es_dal_cuebol_a_kartya_megmarad(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 4, ["[Hold-kúria]", "♫ Az út hazafelé vezet ♫"]),
        (2, 3, ["Gyere be!"]),
    ])
    so.main([str(f)])
    assert _texts(f) == [["[Hold-kúria]"], ["Gyere be!"]]


@pytest.mark.parametrize("lines", [
    ["♫ Szól a dal", "Ki az?"],          # lezáratlan: a beszédet is elnyelné
    ["♫ Első sor ♫", "második sor ♫"],   # záró hangjegy nyitó nélkül
    ["♫", "dal szöveg"],                 # magányos nyitó hangjegy
])
def test_hibas_jeloles_ketes_es_erintetlen(tmp_path, capsys, lines):
    f = _srt(tmp_path / "a.srt", [(1, 4, lines), (2, 3, ["Valaki."])])
    so.main([str(f)])
    assert _texts(f)[0] == lines
    assert "KÉTES" in capsys.readouterr().out
    assert not Path(str(f) + ".bak").exists()


def test_kulon_sorban_allo_hangjegyek_rendben(tmp_path, capsys):
    lines = ["♫", "Az út hazafelé vezet", "♫"]
    assert not so.malformed(lines, so.classify(lines))


def test_kimenet_o_kapcsoloval_akkor_is_ha_nincs_valtozas(tmp_path):
    f = _srt(tmp_path / "a.srt", [(1, 3, ["♫ Dal ♫"]), (5, 6, ["Szia."])])
    out = tmp_path / "out.srt"
    so.main([str(f), "-o", str(out)])
    assert [c["lines"] for c in so.load(out)] == [["♫ Dal ♫"], ["Szia."]]
    assert not Path(str(f) + ".bak").exists()


def test_masodik_futas_nem_valtoztat(tmp_path):
    f = _srt(tmp_path / "a.srt", [
        (1, 3, ["♫ Első, ♫"]),
        (4, 6, ["♫ Második ♫"]),
        (5, 6, ["Hé!"]),
        (7, 9, ["♫ Harmadik ♫"]),
    ])
    so.main([str(f)])
    first = f.read_text(encoding="utf-8")
    so.main([str(f)])
    assert f.read_text(encoding="utf-8") == first
    assert _texts(f)[0] == ["♫ Első... ♫"]
