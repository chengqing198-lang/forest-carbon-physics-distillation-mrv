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
    c=yaml.safe_load((ROOT/"CITATION.cff").read_text(encoding="utf8"))
    assert c["cff-version"]=="1.2.0" and c["type"]=="software" and c["license"]=="MIT"
    assert c["version"]=="1.1.0" and c["date-released"]=="2026-12-06"
    author,=c["authors"]
    assert (author["given-names"], author["family-names"])==("Chenchen","Wang")
    assert c["repository-code"]=="https://github.com/chengqing198-lang/forest-carbon-physics-distillation-mrv"
    assert author["email"]=="wangchengzhi22@mails.ucas.ac.cn"
    assert author["orcid"]=="https://orcid.org/0009-0005-4884-3861"


def test_figure_inventory_and_binary_types():
    pdfs, pngs = [], []
    for p in files():
        if p.suffix==".pdf":
            assert p.parent==ROOT/"figures"
            pdfs.append(p)
        elif p.suffix==".png":
            assert p.parent == ROOT / "figures" and p.with_suffix(".pdf").is_file()
            assert p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and p.stat().st_size < 4_000_000
            pngs.append(p)
        else:
            assert "\x00" not in p.read_text(encoding="utf8")
    assert {p.name.split("_")[1] for p in pngs} == {"6", "8", "9", "10", "S1", "S2"}
    assert len(pngs) == 6 and len(pdfs) == 13
    assert {p.name.split("_")[1] for p in pdfs if p.name.startswith("Figure_")} == {
        *(str(i) for i in range(1, 11)), "S1", "S2"}
    assert ROOT / "figures/Graphical_Abstract.pdf" in pdfs


def test_size():
    assert sum(p.stat().st_size for p in files()) < 16 * 1024**2


def test_vector_geometry():
    for p in (ROOT/"figures").glob("*.pdf"):
        with pymupdf.open(p) as doc:
            assert len(doc)==1
            page=doc[0]
            assert page.rect.width*25.4/72==pytest.approx(159.2,abs=0.002)
            assert len(page.get_drawings()) > 0
            expected_images = 18 if p.name == "Figure_S2_GCA20_Spatial_Showcase.pdf" else 0
            assert len(page.get_image_info()) == expected_images
            sizes=[s["size"] for b in page.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
            assert min(sizes)>=8.4999


def test_public_text():
    private=re.compile(r"(?i)(?:\b[CD]:[\\/]|pha[s]e|sta[g]e|v[45]\b|co[d]ex|anti[g]ravity|gol[d]mine|gpt-6\.2-as[t]ra|varian[t][ ]b|pat[h][ ]a)")
    for p in files():
        assert not private.search(str(p.relative_to(ROOT))), p.name
        if p.suffix == ".pdf":
            with pymupdf.open(p) as doc:
                content = str(doc.metadata) + doc.get_xml_metadata() + "".join(page.get_text() for page in doc)
        elif p.suffix == ".png":
            # Search textual PNG chunks. Compressed pixel bytes are image samples.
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
    d=ROOT/"data"
    ref=json.loads((d/"reference_benchmarks.json").read_bytes())
    assert set(ref["sha256"])=={p.name for p in d.iterdir() if p.name != "reference_benchmarks.json"}
    assert all(verifier.text_digest((d/p).read_bytes())==digest for p,digest in ref["sha256"].items())


def test_modified_reference_is_rejected(tmp_path,monkeypatch):
    (tmp_path/"reference_benchmarks.json").write_text("{}",encoding="utf8")
    monkeypatch.setattr(verifier,"DATA",tmp_path)
    with pytest.raises(ValueError,match="reference benchmark"):
        verifier.verify()

def test_windows_checkout_line_endings():
    assert verifier.text_digest(b"a,b\r\n1,2\r\n")==verifier.text_digest(b"a,b\n1,2\n")


def test_earlier_figure_exports():
    expected = {
        "Figure_1_Continental_Scaling.pdf": "1392f33fc952e37d0a8d151fbd56e26c3ba9acd56d1df60058c78fc52e54e89b",
        "Figure_2_Xishuangbanna_Tropical_Litmus.pdf": "ea83dc2b9370a2ff8c64aad445540ecbcc375b9452e4a230786d431dbda61ae8",
        "Figure_3_MultiPrice_MRV_VoI_Pareto.pdf": "b6760b2d9b46f5924fcc47a0493f365c21071b7d3bdacc7be2c5b792baa295ec",
        "Figure_4_Pantropical_Three_Continent_VoI.pdf": "4e87fe96624a6d226e147db5a8123ca8c9c173d4a6a4f2c049154d0948238e76",
        "Figure_5_Global_Deep_Distillation_and_VoI.pdf": "890de0e560cabe943a258d22c1d6d81b709a3df4c29b099d875b6e100a3bd254",
        "Figure_6_MRV_Technology_Cost_Certainty_Pareto.pdf": "dba0dc4dff4df10e6955e0d2c4572ba2beaffa77f9dcdba10b95cc30e3049d17",
        "Figure_6_MRV_Technology_Cost_Certainty_Pareto.png": "20920c4de5f8f2c0db720b6480d1643c663b6405668c06ecb44d8959643060ce",
        "Figure_7_Five_Continent_Conformal_and_Dynamics.pdf": "ee312d64a619a0c6ed72fbe5b36f96d402029adc042213525eb492378cad88f2"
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
