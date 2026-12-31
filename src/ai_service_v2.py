"""Offline inspection only. Never serialize the returned packet to public logs."""
from src.ai_service import integrated_service, output_check, PROMOTED, read_json

POLICY = read_json("config/week7_review.json")


def review(result, crop):
    """Project validated crop-local proposals into the original frame."""
    def packet(route, regions=()):
        if (route not in POLICY["routes"] or POLICY["variant"] != PROMOTED
                or POLICY["occupancy"] != "UNKNOWN" or POLICY["guidance_allowed"] is not False):
            raise ValueError("Unsafe review policy")
        return dict(version=POLICY["version"], route=route, instruction=POLICY["routes"][route],
                    coordinates=POLICY["coordinates"], occupancy="UNKNOWN",
                    guidance_allowed=False, frame_xyxy=list(regions))

    if result["action"] != "ALLOW":
        return packet("STOP" if result["action"] == "REFUSE" else "RECHECK_INPUT")
    x, y, right, bottom = crop
    if result["config"] != PROMOTED or not output_check(result, right-x, bottom-y):
        raise ValueError("Invalid detector contract")
    if result["reason"] == "SHORT_WINDOW":
        if result["detections"]:
            raise ValueError("Unexpected proposal in an unscannable crop")
        return packet("RECAPTURE")
    if not result["detections"]:
        return packet("CHECK_WHOLE_CROP")
    regions = [[x+a, y+b, x+c, y+d] for a, b, c, d in
               (item["box"] for item in result["detections"])]
    return packet("INSPECT_REGIONS", regions)


def enhanced_service(payload):
    """Call V1 once. Denied inputs never enter the coordinate transform."""
    result = integrated_service(payload)
    crop = payload["crop_xyxy"] if result["action"] == "ALLOW" else None
    return {"detector": result, "review": review(result, crop)}


def inspection_map(packet, width, height):
    """Return a local schematic. Supply original frame dimensions from the catalog."""
    import numpy as np
    import cv2
    from src.ai_service import in_frame, INPUT
    if type(width) is not int or type(height) is not int or min(width, height) < 1 or width*height > INPUT["max_pixels"]:
        raise ValueError("Invalid canvas")
    info = packet["review"]
    if info["route"] != "INSPECT_REGIONS" or info["guidance_allowed"] is not False or info["occupancy"] != "UNKNOWN":
        raise ValueError("No inspection map available")
    canvas = np.full((height, width, 3), (52, 36, 21), np.uint8)
    for box in info["frame_xyxy"]:
        if not in_frame(box, width, height):
            raise ValueError("Invalid review region")
        a, b, c, d = box
        cv2.rectangle(canvas, (a, b), (c-1, d-1), (43, 185, 255), 1)
    return canvas
