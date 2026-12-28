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
    assert c["version"] == "1.6.0" and c["date-released"] == "2026-12-28"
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
    assert {p.name.split("_")[1] for p in pngs} == {"1", "2", "7", "8", "9", "10", "11", "S1", "S2", "S3", "S4"}
    assert len(pngs) == 11 and len(pdfs) == 16
    assert {p.name.split("_")[1] for p in pdfs if p.name.startswith(("Figure_", "Fig_"))} == {
        *(str(i) for i in range(1, 12)), "S1", "S2", "S3", "S4"
    }
    assert ROOT / "figures/Graphical_Abstract.pdf" in pdfs


def test_size():
    assert sum(p.stat().st_size for p in files()) < 32_000_000


def test_vector_geometry():
    for p in (ROOT / "figures").glob("*.pdf"):
        with pymupdf.open(p) as doc:
            assert len(doc) == 1
            page = doc[0]
            assert page.rect.width * 25.4 / 72 == pytest.approx(159.2, abs=0.002)
            assert len(page.get_drawings()) > 0
            expected_images = 18 if p.name == "Figure_S3_GCA20_Spatial_Showcase.pdf" else (
                7 if p.name == "Figure_1_Sampling_Map_and_Physics_Architecture.pdf" else 0
            )
            assert len(page.get_image_info()) == expected_images
            sizes = [s["size"] for b in page.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
            assert min(sizes) >= 7.0


def test_public_text():
    private = re.compile(r"(?i)(?:\b[CD]:[\\/]|pha[s]e|sta[g]e|v[45]\b|co[d]ex|anti[g]ravity|gol[d]mine|gp[t]-6\.2-as[t]ra|gp[t]-6|\bas[t]ra\b|holo[c]adence|prose[s]hield|varian[t][ ]b|pat[h][ ]a|optio[n][ _-]?[abc]\b|v2[_]1)")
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
        "Figure_10_GCA20_CrossScale_Benchmark.pdf": "8e0b2e3a5e9793296ec9a9c04fca21e77d2957af2bf047d5508a5df87a97055b",
        "Figure_10_GCA20_CrossScale_Benchmark.png": "7965a8caa09c8246c01e337d5080708f53d6fef713f7762ea4c5ce6b66f9a3da",
        "Figure_11_Multiscale_Aggregation_Pareto.pdf": "0ce7c8a3f2fa5b474b0a0bb9ca2de86b59018a3133b2a181b2e4f5a24b480928",
        "Figure_11_Multiscale_Aggregation_Pareto.png": "505c974b5aff7672b11160ac5f6a71cba883f6054b674dc9b0c619a93badd4c3",
        "Figure_1_Sampling_Map_and_Physics_Architecture.pdf": "b4b1083490ea71add37f1553f21130f1d6358bd4205188af1abb3a07004889e8",
        "Figure_1_Sampling_Map_and_Physics_Architecture.png": "350a4ca56744d1cca94658ce2af93bcd3150946da2822f158533670a6d43ff75",
        "Figure_2_Continental_Transfer_Clean.pdf": "0b1657e1f80879c0ebda5cdf094fb4dbacb767d2054a62709b6e6670676779b3",
        "Figure_2_Continental_Transfer_Clean.png": "93381ec1f3a2c5de226158d6601936b1032aea2f7fa4217555d5aa06d2aa10e6",
        "Figure_3_Xishuangbanna_Tropical_Litmus.pdf": "0981461ee9fddaa49de6c397f709865f2e5d25e1f0fac365ae9f01f0deb82427",
        "Figure_4_MultiPrice_MRV_VoI_Pareto.pdf": "e7fa86f43f6d14012a0983e863e5e35e19f62421410303784fe1438d1e85652c",
        "Figure_5_Pantropical_Three_Continent_VoI.pdf": "8a3787ed85a121944c12214bf470cb764111345bf5e477d5974047a587ec7ede",
        "Figure_6_Global_Deep_Distillation_and_VoI.pdf": "1b6fae18e6a15a7b30128607a432a405cf12e94b9608ae4d3845a811c86370b1",
        "Figure_7_MRV_Technology_Cost_Certainty_Pareto.pdf": "e52f1b9c983c86b24394ceed92061d28ea0561521a84c9d74c127716bfd27230",
        "Figure_7_MRV_Technology_Cost_Certainty_Pareto.png": "f63389badb5862d36a0135e711772e6ebf3de5b675f9da5b95f1af3f9d3a3e04",
        "Figure_8_Five_Continent_Conformal_and_Dynamics.pdf": "830a5b8fe54f9e83dc48c02af922e0c51ccdbfcc4afb6e41d45165420a7e14f3",
        "Figure_8_Five_Continent_Conformal_and_Dynamics.png": "055c8a07617ca1eed085dc4a41a7841af138630552da4188f68c81734a627391",
        "Figure_9_Global_Demography_NoiseFloor_and_REDD.pdf": "1ac1a2814f0a9527cf70179beee03046685085da1825071b53b61071eb0498ce",
        "Figure_9_Global_Demography_NoiseFloor_and_REDD.png": "71f0bc858b979e6e5ad3753999a92c328b6a350f0baec5abed961178cb70ba74",
        "Figure_S1_Global_Mollweide_Sampling_and_Space.pdf": "fa5427ab0eed2c228d60e0eab6180d1b973ea09f0094bc25e2a231ca5d962736",
        "Figure_S1_Global_Mollweide_Sampling_and_Space.png": "c33bd9fb74cf5a62a377d03c28314eff89718f346bdf745ab2ac16ab10cf0fc1",
        "Figure_S2_Gain_Source_Ablation_and_Shapley.pdf": "4d98fd13a7f6cf38b61bc38a090285d609f9782c8bc288c899c73c99b6854bc1",
        "Figure_S2_Gain_Source_Ablation_and_Shapley.png": "1f48c76c55baecde94e10ead0c0ddde1c9dd5e604f2d03550e27e158a6db584f",
        "Figure_S3_GCA20_Spatial_Showcase.pdf": "5b5dd5170b59300a2af630122223fc63e84b61837391eadbb6fee1faff2164bb",
        "Figure_S3_GCA20_Spatial_Showcase.png": "31afe9e58f452bde5653686433edfd67e2f519da04175b425a80846b343f65e4",
        "Figure_S4_Unit_LOSO_and_Admission_Gate.pdf": "a7ce7cd0cd4163715794e53e88045195ea23a025dea9f83bcfbf856d5d34a382",
        "Figure_S4_Unit_LOSO_and_Admission_Gate.png": "2139d8ab014ec468438ba95eebf0deae46e86809bd03da808a25d525e94b78a1",
        "Graphical_Abstract.pdf": "3bcc7a8d1fc85466bcfb3f75421b7faec2d74d61302e56426b32bf1c724b89b2",
    }
    assert set(expected) == {p.name for p in (ROOT / "figures").iterdir()}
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
