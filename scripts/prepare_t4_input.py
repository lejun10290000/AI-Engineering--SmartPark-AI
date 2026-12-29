"""Extract only the five authorised Week 5 source JPEGs for the Colab screen."""
import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def prepare(path, output):
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("Choose a private destination outside the checkout")
    spec = (ROOT / "evaluation/week5_private_eval.json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(spec).hexdigest() != "1435fd80f2ce23ec3b4b847fafc99d2cdb8653afb1b5d5f692b9781ff305f5a5":
        raise ValueError("Evaluation set changed")
    linked = json.loads((ROOT / "evaluation/week5_source_lineage.json").read_text(encoding="utf8"))
    refs = {r["record_id"]: r for r in linked["entries"]}
    cases, frames = [], {}
    with ZipFile(path) as source:
        mb = source.read("manifest.json")
        if hashlib.sha256(mb).hexdigest() != linked["private_manifest_sha256"]:
            raise ValueError("Wrong private archive")
        records = {r["record_id"]: r for r in json.loads(mb)["records"]}
        for case in json.loads(spec):
            key = case["source_record_id"]
            member = case["input_reference"]
            data = source.read(member)
            digest = hashlib.sha256(data).hexdigest()
            for row in (refs[key], records[key]):
                if row["image_path"] != member or row["sha256"] != digest:
                    raise ValueError("Image mismatch")
            frames[digest] = data
            cases.append(dict(id=case["id"], image=digest, crop=case["crop_xyxy"]))
    if len(frames) != 5 or len(cases) != 10:
        raise ValueError("Incomplete input")
    with ZipFile(output, "x") as package:
        for digest, data in frames.items():
            package.writestr(digest + ".jpg", data)
        package.writestr("cases.json", json.dumps(cases, separators=(",", ":")))
    print("Case digest", hashlib.sha256(json.dumps(cases, separators=(",", ":")).encode()).hexdigest())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    prepare(os.environ["SMARTPARK_FYP_INPUT_ZIP"], parser.parse_args().output)
