#!/usr/bin/env python3
"""Summarize saved native comparisons without equating disappearance with repair.

Consumes frame_saved_native_spatial_compare output and the fixed-target report.
It performs no geometry, slicing, tolerance filtering, or approval. Original
raw geometry references remain attached to every finding for expert review.
"""
import argparse
import hashlib
import json
from pathlib import Path


def binding(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def member_facts(row):
    rooted = row["counterpart_rooted_overlap_mm2"] > 0
    unrooted = row["counterpart_unrooted_overlap_mm2"] > 0
    missing = not row["complete_target_not_in_counterpart_empty"]
    if not rooted and not unrooted:
        disposition = "NO_SAME_COURSE_COUNTERPART_NOT_A_REPAIR"
    elif missing:
        disposition = "PARTIAL_COUNTERPART_REQUIRES_FIDELITY_REVIEW"
    elif unrooted:
        disposition = "UNROOTED_COUNTERPART_REMAINS"
    else:
        disposition = "COMPLETE_NOMINAL_COUNTERPART_ROOTED"
    keys = ("side", "family_id", "component_id", "TOP", "geometry_ref",
            "target_bounds_nativeXY", "target_area_mm2",
            "counterpart_rooted_overlap_mm2", "counterpart_unrooted_overlap_mm2",
            "complete_target_not_in_counterpart_area_mm2",
            "complete_target_not_in_counterpart_empty",
            "complete_target_not_in_counterpart_geometry_ref")
    return dict({k: row[k] for k in keys}, disposition=disposition)


def triage(spatial, fixed):
    members = [member_facts(row) for row in spatial["all_family_member_comparisons"]]
    for side in ("old", "current"):
        expected = {(family["id"], component)
                    for family in spatial["family_reports"][side]
                    for component in family["all_member_ids"]}
        actual = [(row["family_id"], row["component_id"])
                  for row in members if row["side"] == side]
        if len(actual) != len(set(actual)) or set(actual) != expected:
            raise ValueError("Incomplete or duplicate " + side + " member cohort")
    if any(row["side"] not in {"old", "current"} for row in members):
        raise ValueError("Unknown comparison side")
    old_rows = [row for row in members if row["side"] == "old"]
    gains = []
    for family in spatial["family_reports"]["old"]:
        rows = [row for row in old_rows if row["family_id"] == family["id"]]
        if not rows:
            raise ValueError("Missing complete member cohort for family " + str(family["id"]))
        if any(row["counterpart_rooted_overlap_mm2"] > 0 for row in rows):
            gains.append({"family_id": family["id"], "member_count": len(rows),
                          "all_members_completely_rooted": all(
                              row["disposition"] == "COMPLETE_NOMINAL_COUNTERPART_ROOTED"
                              for row in rows),
                          "remaining_unrooted_members": sum(
                              row["counterpart_unrooted_overlap_mm2"] > 0 for row in rows),
                          "missing_or_partial_members": sum(
                              not row["complete_target_not_in_counterpart_empty"] for row in rows)})
    fixed_changes = []
    for row in fixed["every_target_comparison"]:
        # Keep all literal changes; small residuals are not silently waived.
        if (row["new_missing_area_mm2"] != 0 or
                row["previously_rooted_part_not_currently_rooted_area_mm2"] != 0):
            fixed_changes.append(row)
    return {
        "status": "COMPLETE_SAVED_COMPARISON_TRIAGE_NOT_APPROVAL",
        "all_member_facts": members,
        "old_members_without_same_course_material": [
            row for row in old_rows if row["disposition"] == "NO_SAME_COURSE_COUNTERPART_NOT_A_REPAIR"],
        "old_members_with_any_missing_counterpart": [
            row for row in old_rows if not row["complete_target_not_in_counterpart_empty"]],
        "families_with_some_rooted_counterpart": gains,
        "every_changed_fixed_target": fixed_changes,
        "fixed_target_count": len(fixed["every_target_comparison"]),
        "spatial_counts_descriptive_only": spatial["summary"],
        "limits": [
            "Family-count reduction and positive partial overlap do not prove repair.",
            "A changed nominal bead footprint is a finding, not automatically lost visible sculpture.",
            "Source morphology, actual WIDTH/HEIGHT, ancestry, fit and independent reviews remain required.",
            "No new geometry, native stage, render, print or publication is performed."],
        "manufacturing_approved": False,
        "print_authorized": False,
        "publication_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spatial", required=True, type=Path)
    parser.add_argument("--fixed", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("Preserve previous output")
    result = triage(json.loads(args.spatial.read_text()), json.loads(args.fixed.read_text()))
    result["inputs"] = {"spatial": binding(args.spatial), "fixed": binding(args.fixed)}
    result["producer"] = binding(__file__)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"output": str(args.out),
                      "old_members_without_same_course_material": len(result["old_members_without_same_course_material"]),
                      "changed_fixed_targets": len(result["every_changed_fixed_target"])}))


if __name__ == "__main__":
    main()
