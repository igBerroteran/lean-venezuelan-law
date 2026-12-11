import VeLaw.Constitution

set_option maxRecDepth 200000
set_option maxHeartbeats 4000000

namespace VeLaw.ConstitutionProofs
open VeLaw VeLaw.Constitution

/-- Proved by the Lean kernel: all 350 articles (1..350) are present in order with no gaps. -/
theorem constitution_350_complete :
    articlesComplete articles 350 = true := by
  decide

/-- Proved by the Lean kernel: the balanced BST index matches `articles` exactly. -/
theorem constitution_index_matches :
    artTreeMatches articles articleIndex = true := by
  decide

/-- Proved by the Lean kernel: every extracted internal citation resolves as claimed. -/
theorem constitution_internal_refs_verified :
    allInternalRefsChecked articleIndex internalRefs = true := by
  decide

/-- Exact kernel-proved list of dangling internal article citations in the Constitution. -/
theorem constitution_dangling_refs_exact :
    danglingInternalRefs internalRefs = [] := by
  decide

/-- Exact count of extracted internal citations in the Constitution. -/
theorem constitution_internal_refs_count : internalRefs.length = 3 := by
  decide

end VeLaw.ConstitutionProofs
