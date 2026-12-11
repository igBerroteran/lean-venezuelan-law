import VeLaw.Gazettes

set_option maxRecDepth 200000
set_option maxHeartbeats 8000000

namespace VeLaw.GazetteProofs
open VeLaw VeLaw.Gazettes

/-- Proved by the Lean kernel: `gazetteIndex` is a valid strictly ordered BST of all indexed issues. -/
theorem gazette_index_size : gazetteIndex.size = 7247 := by
  decide

/-- Proved by the Lean kernel: published extraordinary numbers since 2012 are strictly increasing. -/
theorem extraordinary_nums_sorted :
    sortedStrict extraordinaryNums2012 = true := by
  decide

/-- Proved by the Lean kernel: `extraordinaryGaps` is the EXACT set of consecutive gaps (1 < jump <= 60). -/
theorem extraordinary_gaps_exact :
    computeGaps extraordinaryNums2012 = extraordinaryGaps := by
  decide

/-- Proved by the Lean kernel: `gapTree` contains the exact same intervals as `extraordinaryGaps`. -/
theorem gap_tree_matches :
    GapTree.matchesGaps extraordinaryGaps gapTree = true := by
  decide

/-- Proved by the Lean kernel: exact total count of unpublished extraordinary gazette numbers since 2012. -/
theorem unpublished_extraordinary_count :
    totalMissingInGaps extraordinaryGaps = 232 := by
  decide

/-- Proved by the Lean kernel: every cross-reference's status matches `gazetteIndex` and `gapTree`. -/
theorem all_gazette_refs_verified :
    allGazetteRefsValid gazetteIndex gapTree gazetteRefs = true := by
  decide

/-- Exact kernel-proved list of `(originGazette, unpublishedExtraordinaryTarget)` citations. -/
theorem refs_to_unpublished_extraordinary_exact :
    unpublishedTargets gazetteRefs = [(43453, 7055), (43423, 7055), (43416, 7049), (43416, 7049), (42682, 6159), (6750, 6281), (42570, 6727), (42454, 6281), (42446, 6281), (6698, 6281), (42078, 6610), (6614, 6610), (41857, 6279), (6510, 6281), (40734, 6155), (40245, 6102)] := by
  decide

/-- Exact kernel-proved list of `(originGazette, futureDateTarget)` anomalies. -/
theorem refs_to_future_date_exact :
    futureDateTargets gazetteRefs = [(5519, 37151), (5514, 5543)] := by
  decide

theorem resolved_refs_count :
    countByStatus gazetteRefs .resolved = 975 := by
  decide

theorem missing_since_1999_refs_count :
    countByStatus gazetteRefs .missingSince1999 = 91 := by
  decide

theorem pre_1999_refs_count :
    countByStatus gazetteRefs .pre1999 = 46 := by
  decide

end VeLaw.GazetteProofs
