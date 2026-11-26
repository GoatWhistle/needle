import { render, screen } from "@testing-library/react"
import { expect, it } from "vitest"
import { ProposalEvidence } from "@/features/search-analytics/proposal-queue/proposal-evidence"

it("renders signed measured deltas and the stored before and after products", () => {
  render(
    <ProposalEvidence
      evidence={{
        reference_first: { before: 51, after: 52, total: 58 },
        preview: { query: "skaner-vs", before: ["Prior"], after: ["Scanner"] },
        regressions: [],
      }}
    />,
  )
  expect(screen.getByRole("cell", { name: "+1" })).toBeTruthy()
  expect(screen.getByText("Prior")).toBeTruthy()
  expect(screen.getByText("Scanner")).toBeTruthy()
})
