import hashlib
import json
import shutil
import re
from pathlib import Path
import pymupdf
import yaml
import pytest
from scripts import run_benchmark_verification as verifier

ROOT = Path(__file__).resolve().parents[1]


def files():
    return [p for p in ROOT.rglob("*") if p.is_file() and
            not any(part in {".git", ".pytest_cache", "__pycache__", ".venv"} for part in p.relative_to(ROOT).parts)]


def test_citation():
    c = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf8"))
    assert c["cff-version"] == "1.2.0" and c["type"] == "software" and c["license"] == "MIT"
    assert c["version"] == "1.3.0" and c["date-released"] == "2026-12-07"
    author, = c["authors"]
    assert (author["given-names"], author["family-names"]) == ("Chenchen", "Wang")
    assert c["repository-code"] == "https://github.com/chengqing198-lang/forest-carbon-physics-distillation-mrv"
    assert author["email"] == "wangchengzhi22@mails.ucas.ac.cn"
    assert author["orcid"] == "https://orcid.org/0009-0005-4884-3861"


def test_figure_inventory_and_binary_types():
    pdfs, pngs = [], []
    for p in files():
        if p.suffix == ".pdf":
            assert p.parent == ROOT / "figures"
            pdfs.append(p)
        elif p.suffix == ".png":
            assert p.parent == ROOT / "figures" and p.with_suffix(".pdf").is_file()
            assert p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and p.stat().st_size < 4_000_000
            pngs.append(p)
        else:
            assert "\x00" not in p.read_text(encoding="utf8")
    assert {p.name.split("_")[1] for p in pngs} == {"1", "7", "8", "9", "10", "11", "S1", "S2"}
    assert len(pngs) == 8 and len(pdfs) == 14
    assert {p.name.split("_")[1] for p in pdfs if p.name.startswith("Figure_")} == {
        *(str(i) for i in range(1, 12)), "S1", "S2"
    }
    assert ROOT / "figures/Graphical_Abstract.pdf" in pdfs


def test_size():
    assert sum(p.stat().st_size for p in files()) < 25 * 1024**2


def test_vector_geometry():
    for p in (ROOT / "figures").glob("*.pdf"):
        with pymupdf.open(p) as doc:
            assert len(doc) == 1
            page = doc[0]
            assert page.rect.width * 25.4 / 72 == pytest.approx(159.2, abs=0.002)
            assert len(page.get_drawings()) > 0
            expected_images = 18 if p.name == "Figure_S2_GCA20_Spatial_Showcase.pdf" else (
                7 if p.name == "Figure_1_Physics_Distillation_Architecture.pdf" else 0
            )
            assert len(page.get_image_info()) == expected_images
            sizes = [s["size"] for b in page.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
            assert min(sizes) >= 7.0


def test_public_text():
    private = re.compile(r"(?i)(?:\b[CD]:[\\/]|pha[s]e|sta[g]e|v[45]\b|co[d]ex|anti[g]ravity|gol[d]mine|gpt-6\.2-as[t]ra|varian[t][ ]b|pat[h][ ]a|optio[n][ _-]?[abc]\b|v2[_]1)")
    for p in files():
        assert not private.search(str(p.relative_to(ROOT))), p.name
        if p.suffix == ".pdf":
            with pymupdf.open(p) as doc:
                content = str(doc.metadata) + doc.get_xml_metadata() + "".join(page.get_text() for page in doc)
        elif p.suffix == ".png":
            import struct
            import zlib
            data = p.read_bytes()
            pos, chunks = 8, []
            while pos < len(data):
                size = struct.unpack_from(">I", data, pos)[0]
                kind, block = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + size]
                if kind == b"tEXt":
                    chunks.append(block)
                elif kind == b"zTXt":
                    key, value = block.split(b"\0", 1)
                    chunks.extend([key, zlib.decompress(value[1:])])
                elif kind == b"iTXt":
                    key, value = block.split(b"\0", 1)
                    language, translated, message = value[2:].split(b"\0", 2)
                    chunks.extend([key, language, translated, zlib.decompress(message) if value[0] else message])
                pos += 12 + size
            content = b" ".join(chunks).decode("utf8", errors="replace")
        else:
            content = p.read_text(encoding="utf8")
        assert not private.search(content), p.name


def test_data_inventory_matches_manifest():
    d = ROOT / "data"
    ref = json.loads((d / "reference_benchmarks.json").read_bytes())
    assert set(ref["sha256"]) == {p.name for p in d.iterdir() if p.name != "reference_benchmarks.json"}
    assert all(verifier.text_digest((d / p).read_bytes()) == digest for p, digest in ref["sha256"].items())


def test_modified_reference_is_rejected(tmp_path, monkeypatch):
    (tmp_path / "reference_benchmarks.json").write_text("{}", encoding="utf8")
    monkeypatch.setattr(verifier, "DATA", tmp_path)
    with pytest.raises(ValueError, match="reference benchmark"):
        verifier.verify()


def test_windows_checkout_line_endings():
    assert verifier.text_digest(b"a,b\r\n1,2\r\n") == verifier.text_digest(b"a,b\n1,2\n")


def test_figure_exports():
    expected = {
        "Figure_1_Physics_Distillation_Architecture.pdf": "1072775e4e495c953a743f9a32bf5142d2c5d5bb6e307ad7b1f7da07dd6a1e22",
        "Figure_2_Continental_Scaling.pdf": "35560ac9b95ee2fea885f7840bc0f9aa2cf81fcf0b236d4340a4fa69d8c60e0a",
        "Figure_3_Xishuangbanna_Tropical_Litmus.pdf": "0981461ee9fddaa49de6c397f709865f2e5d25e1f0fac365ae9f01f0deb82427",
        "Figure_4_MultiPrice_MRV_VoI_Pareto.pdf": "e7fa86f43f6d14012a0983e863e5e35e19f62421410303784fe1438d1e85652c",
        "Figure_5_Pantropical_Three_Continent_VoI.pdf": "96b23edf9d4ffed210fa18c634b06e92263c6dc7b5143087d6c8ff081f8fa409",
        "Figure_6_Global_Deep_Distillation_and_VoI.pdf": "1b6fae18e6a15a7b30128607a432a405cf12e94b9608ae4d3845a811c86370b1",
        "Figure_7_MRV_Technology_Cost_Certainty_Pareto.pdf": "ab9001a9e7fee68593f8ed83e96cb501c8d14940b970405ae84854c6429e4ce5",
        "Figure_7_MRV_Technology_Cost_Certainty_Pareto.png": "7a122988c8895d49e8df5c107a3bd7eaaf6cf791caab7b90927bf21bda9beaee",
        "Figure_8_Five_Continent_Conformal_and_Dynamics.pdf": "9eccaa4ff3387819b63618af69e21ca0e479019151ef76fd5a9906d9b0dcf462"
}
    for name, digest in expected.items():
        assert hashlib.sha256((ROOT / "figures" / name).read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("name", ["gca20_cross_scale_metrics.csv", "MULTISCALE_AGGREGATION_SUMMARY.json"])
def test_modified_benchmark_inputs_are_rejected(name, tmp_path, monkeypatch):
    data = tmp_path / "data"
    shutil.copytree(ROOT / "data", data)
    with (data / name).open("ab") as target:
        target.write(b" ")
    monkeypatch.setattr(verifier, "DATA", data)
    with pytest.raises(ValueError, match="input differs"):
        verifier.verify()
