"""Validate the real review workflow without exporting pixels, labels or regions."""
import csv
from collections import Counter
from src.ai_service import ROOT, get_detector
from src.ai_service_v2 import enhanced_service, inspection_map
from scripts.week6_integration import cases, check


def verify_maps():
    detector = get_detector()
    with (ROOT / "evaluation/week7_v2_results.csv").open(encoding="utf8") as stream:
        expected = {r["item_id"]: r["route"] for r in csv.DictReader(stream)}
    routes = Counter()
    rendered = 0
    for key, _, payload, _ in cases(detector.path):
        packet = enhanced_service(payload)
        review = packet["review"]
        route = review["route"]
        check(route == expected[key] and review["occupancy"] == "UNKNOWN"
              and review["guidance_allowed"] is False, "Review regression")
        routes[route] += 1
        row = detector.catalog[payload["record_id"]]
        width, height = int(row["width"]), int(row["height"])
        if route == "INSPECT_REGIONS":
            image = inspection_map(packet, width, height)
            check(image.shape == (height, width, 3), "Frame mismatch")
            x, y = payload["crop_xyxy"][:2]
            detections = packet["detector"]["detections"]
            check(bool(detections), "Empty map")
            for item in detections:
                a, b, c, d = item["box"]
                for px, py in ((x+a, y+b), (x+c-1, y+d-1)):
                    check(tuple(image[py, px]) == (43, 185, 255), "Missing outline")
            rendered += 1
            del image
        else:
            check(not review["frame_xyxy"], "Unexpected coordinates")
            try:
                inspection_map(packet, width, height)
            except ValueError:
                continue
            raise RuntimeError("Unexpected map")
    check(sum(routes.values()) == 10 and rendered == 8, "Unexpected coverage")
    return dict(routes=routes, rendered=rendered, suppressed=10-rendered)


if __name__ == "__main__":
    print(verify_maps())
