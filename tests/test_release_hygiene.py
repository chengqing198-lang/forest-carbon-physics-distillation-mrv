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
    assert c["version"]=="1.2.1" and c["date-released"]=="2026-12-07"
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
    assert {p.name.split("_")[1] for p in pngs} == {"6", "7", "8", "9", "10", "S1", "S2", "S3"}
    assert len(pngs) == 8 and len(pdfs) == 14
    assert {p.name.split("_")[1] for p in pdfs if p.name.startswith("Figure_")} == {
        *(str(i) for i in range(1, 11)), "S1", "S2", "S3"}
    assert ROOT / "figures/Graphical_Abstract.pdf" in pdfs


def test_size():
    assert sum(p.stat().st_size for p in files()) < 25 * 1024**2


def test_vector_geometry():
    for p in (ROOT/"figures").glob("*.pdf"):
        with pymupdf.open(p) as doc:
            assert len(doc)==1
            page=doc[0]
            assert page.rect.width*25.4/72==pytest.approx(159.2,abs=0.002)
            assert len(page.get_drawings()) > 0
            expected_images = 18 if p.name == "Figure_S2_GCA20_Spatial_Showcase.pdf" else (7 if p.name == "Figure_S3_Physics_Distillation_Architecture.pdf" else 0)
            assert len(page.get_image_info()) == expected_images
            sizes=[s["size"] for b in page.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
            min_floor = 7.0 if p.name == "Figure_S3_Physics_Distillation_Architecture.pdf" else 8.4999
            assert min(sizes)>=min_floor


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
        "Figure_1_Continental_Scaling.pdf": "870e12a8706f5be1b7fb75ec16e6f59c66b35af4c7ed87278997fdef2abd9988",
        "Figure_2_Xishuangbanna_Tropical_Litmus.pdf": "9bd59fb78b47d31195fae3a183ef553b7326ac704498a5eb8cf0dd5d8de93173",
        "Figure_3_MultiPrice_MRV_VoI_Pareto.pdf": "6be1a636ea24274c3a0ba7101e4505ac3de54a8dce7db6eef47c1e805fac7435",
        "Figure_4_Pantropical_Three_Continent_VoI.pdf": "94d7dca3a66395da8dc97ec842bb8ab98d81fed8ba0a846bb45a4935be09c978",
        "Figure_5_Global_Deep_Distillation_and_VoI.pdf": "08416eeea74c4fcc7f4db99bee1ab4f6f7f9a780a94caae45aba2bd9a8f9e511",
        "Figure_6_MRV_Technology_Cost_Certainty_Pareto.pdf": "0d40a58a8665ef3a87b0dc279a20062106d9e28ee5df008b1c4edb58d07c4858",
        "Figure_6_MRV_Technology_Cost_Certainty_Pareto.png": "290745e4128294b90d702ca0102cad84aa731874e853466d38598b9441e6849f",
        "Figure_7_Five_Continent_Conformal_and_Dynamics.pdf": "17882c8a5350dcf90b79a608ba19f38c123e43a060dc8f449d99b826bbe12643",
        "Figure_S3_Physics_Distillation_Architecture.pdf": "5a0cd143dd27ae9f4fc7553df269c3d31c490421e311f6ad686842082d65b9a6"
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
