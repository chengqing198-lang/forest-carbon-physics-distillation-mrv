import json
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
    assert c["version"]=="1.0.1" and c["date-released"]=="2026-12-05"
    author,=c["authors"]
    assert (author["given-names"], author["family-names"])==("Chenchen","Wang")
    assert author["orcid"]=="https://orcid.org/0009-0005-4884-3861"


def test_only_pdf_binaries():
    pdfs, pngs = [], []
    for p in files():
        if p.suffix==".pdf":
            assert p.parent==ROOT/"figures"
            pdfs.append(p)
        elif p.suffix==".png":
            assert p==ROOT/"figures/Figure_6_MRV_Technology_Cost_Certainty_Pareto.png"
            assert p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and p.stat().st_size < 1_000_000
            pngs.append(p)
        else:
            assert "\x00" not in p.read_text(encoding="utf8")
    assert len(pdfs)==9 and len(pngs)==1


def test_size():
    assert sum(p.stat().st_size for p in files()) < 15_000_000


def test_vector_geometry():
    for p in (ROOT/"figures").glob("*.pdf"):
        with pymupdf.open(p) as doc:
            assert len(doc)==1
            page=doc[0]
            assert page.rect.width*25.4/72==pytest.approx(159.2,abs=0.002)
            assert len(page.get_drawings())>0 and not page.get_image_info()
            sizes=[s["size"] for b in page.get_text("dict")["blocks"] if "lines" in b for l in b["lines"] for s in l["spans"]]
            assert min(sizes)>=8.4999


def test_public_text():
    private=re.compile(r"(?i)(?:\b[CD]:[\\/]|pha[s]e|sta[g]e|v[45]\b|co[d]ex|anti[g]ravity|gol[d]mine)")
    for p in files():
        assert not private.search(str(p.relative_to(ROOT))), p.name
        if p.suffix in {".md",".py",".csv",".json"}:
            assert not private.search(p.read_text(encoding="utf8")), p.name


def test_data_inventory_matches_manifest():
    d=ROOT/"data"
    ref=json.loads((d/"reference_benchmarks.json").read_bytes())
    assert set(ref["sha256"])=={p.name for p in d.glob("*.csv")}
    assert all(verifier.text_digest((d/p).read_bytes())==digest for p,digest in ref["sha256"].items())


def test_modified_reference_is_rejected(tmp_path,monkeypatch):
    (tmp_path/"reference_benchmarks.json").write_text("{}",encoding="utf8")
    monkeypatch.setattr(verifier,"DATA",tmp_path)
    with pytest.raises(ValueError,match="reference benchmark"):
        verifier.verify()

def test_windows_checkout_line_endings():
    assert verifier.text_digest(b"a,b\r\n1,2\r\n")==verifier.text_digest(b"a,b\n1,2\n")
