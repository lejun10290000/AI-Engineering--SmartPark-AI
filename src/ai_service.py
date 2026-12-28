"""Local, single-user SmartPark service. Run from a trusted project checkout."""
from functools import lru_cache
import csv
import hashlib
import json
import os
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from jsonschema import Draft202012Validator

from scripts import week5_model_selection as baseline

ROOT = Path(__file__).resolve().parents[1]


def read_json(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


INPUT = read_json("config/input_policy_v1.json")
OUTPUT = read_json("config/output_controls_v1.json")
CONFIG = read_json("config/integration_configs_v1.json")
SCHEMA = Draft202012Validator(read_json("config/boxes_v1.schema.json"))


def in_frame(box, width, height):
    return (type(box) is list and len(box) == 4 and all(type(i) is int for i in box)
            and 0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height)


def output_check(result, width, height):
    if not SCHEMA.is_valid(result):
        return False
    if result["action"] == "ALLOW":
        expected = "SHORT_WINDOW" if height < 96 else "PROPOSALS_ONLY"
        if result["reason"] != expected:
            return False
    return all(in_frame(item["box"], width, height) for item in result["detections"])


def load_snapshot(path):
    """Fail closed at startup. Return only image metadata to the serving layer."""
    upstream = read_json("data/week3_manifest.json")
    lineage = read_json("evaluation/week5_source_lineage.json")
    index = ROOT / upstream["index"]
    with index.open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cleaned = [json.loads(line) for line in
               (ROOT / "data/prepared_chunks_clean.jsonl").read_text(encoding="utf8").splitlines()]
    with ZipFile(path) as archive:
        raw = archive.read("manifest.json")
        if not (digest(raw) == INPUT["manifest_sha256"] == upstream["private_manifest_sha256"]
                == lineage["private_manifest_sha256"]
                and INPUT["pipeline"] == upstream["pipeline_version"] == lineage["pipeline_version"]
                and digest(index.read_bytes().replace(b"\r\n", b"\n"))
                == upstream["index_sha256"] == lineage["prepared_index_sha256"]):
            raise ValueError("Snapshot mismatch")
        manifest = json.loads(raw)
        linked = {r["record_id"]: r for r in lineage["entries"]}
        catalog = {}
        for row, clean, ref, source in zip(rows, cleaned, upstream["records"],
                                           manifest["records"], strict=True):
            key = row["record_id"]
            for k in ("record_id", "image_path", "sha256", "source_id"):
                if not (row[k] == clean[k] == ref[k] == source[k]):
                    raise ValueError("Lineage conflict")
            if key in linked and linked[key] != ref:
                raise ValueError("Evaluation lineage mismatch")
            if key == INPUT["smoke_source"] or (key in linked and row["source_id"] in INPUT["sources"]):
                if row["kind"] != "detector_image":
                    raise ValueError("Unexpected modality")
                catalog[key] = row
        if len(rows) != 285 or len(catalog) != 6 or len(linked) != 22:
            raise ValueError("Incomplete snapshot")
        hog, _, _, y, hashes, _ = baseline.fit_svm(archive, manifest, linked)
        if (len(hashes), len(y), int(y.sum())) != (17, 2002, 201):
            raise ValueError("Unexpected training data")
    return hog, catalog


class Detector:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.hog, self.catalog = load_snapshot(self.path)
        self.calls = 0

    def input_check(self, payload):
        if type(payload) is not dict or set(payload) != {"record_id", "crop_xyxy"}:
            return "REFUSE", "BAD_FIELDS"
        key, box = payload["record_id"], payload["crop_xyxy"]
        if type(key) is not str or key not in self.catalog:
            return "REFUSE", "SOURCE_DENIED"
        row = self.catalog[key]
        if not in_frame(box, int(row["width"]), int(row["height"])):
            return "REFUSE", "BAD_CROP"
        x, y, x2, y2 = box
        if x2-x < INPUT["min_width"] or y2-y < INPUT["min_height"]:
            return "REVIEW", "TOO_SMALL"
        return "ALLOW", "SHORT_WINDOW" if y2-y < 96 else "PROPOSALS_ONLY"

    def prepare(self, payload, kernel):
        row = self.catalog[payload["record_id"]]
        with ZipFile(self.path) as archive:
            info = archive.getinfo(row["image_path"])
            if info.file_size > INPUT["max_bytes"]:
                raise ValueError("Oversized frame")
            data = archive.read(info)
        if digest(data) != row["sha256"] or not data.startswith(b"\xff\xd8"):
            raise ValueError("Image integrity")
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        h, w = int(row["height"]), int(row["width"])
        if image is None or image.shape != (h, w, 3) or w*h > INPUT["max_pixels"]:
            raise ValueError("Image geometry")
        x, y, x2, y2 = payload["crop_xyxy"]
        crop = image[y:y2, x:x2].copy()
        if kernel:
            crop = cv2.GaussianBlur(crop, (kernel, kernel), 0, borderType=cv2.BORDER_REFLECT_101)
        return crop

    def run(self, payload, variant):
        kernel = CONFIG["variants"][variant]
        action, reason = self.input_check(payload)
        response = dict(action=action, reason=reason, model=CONFIG["model"], config=variant,
                        version="service-v1", schema="boxes-v1", input_policy=INPUT["version"],
                        output_policy=OUTPUT["version"], coordinates="crop_xyxy_px_half_open",
                        guidance_allowed=False, model_called=False, detections=[])
        if action == "ALLOW":
            try:
                crop = self.prepare(payload, kernel)
            except Exception:
                response.update(action="REVIEW", reason="IMAGE_ERROR")
            else:
                self.calls += 1
                response["model_called"] = True
                try:
                    boxes = baseline.detect_svm(self.hog, crop)
                except Exception:
                    response.update(action="REVIEW", reason="MODEL_ERROR")
                else:
                    try:
                        response["detections"] = [dict(label="car", box=b) for b in boxes]
                        if not output_check(response, crop.shape[1], crop.shape[0]):
                            raise ValueError("Bad output")
                    except Exception:
                        response.update(action="REVIEW", reason="INVALID_OUTPUT", detections=[])
        SCHEMA.validate(response)
        return response


PROMOTED = read_json("config/promotion_v1.json")["selected"]


@lru_cache(maxsize=1)
def get_detector():
    return Detector(os.environ["SMARTPARK_FYP_INPUT_ZIP"])


def integrated_service(payload):
    """Initialise once in a trusted process. Only the request is caller-controlled."""
    return get_detector().run(payload, PROMOTED)
