import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { AnalysisSteps } from "@/features/search-analytics/proposal-queue/analysis-steps"
import { Diagnosis } from "@/features/search-analytics/proposal-queue/diagnosis"
import ru from "@/shared/i18n/locales/ru/staff.json"

describe("analyst diagnosis", () => {
  it("shows recorded provenance for earlier proposals and preserves missing evidence", () => {
    const { rerender } = render(<Diagnosis value={{ source: "model", cached: true }} />)
    expect(screen.getByText(ru.diagnosis.cached)).toBeTruthy()
    rerender(<Diagnosis value={{ source: "model", cached: false }} />)
    expect(screen.getByText(ru.diagnosis.live)).toBeTruthy()
    rerender(<Diagnosis value={{ source: "observed_reformulation" }} />)
    expect(screen.getByText(ru.diagnosis.rules)).toBeTruthy()
    rerender(<Diagnosis value={undefined} />)
    expect(screen.getByText(ru.diagnosis.unknown)).toBeTruthy()
  })

  it("keeps model attempts, the decision source and verification distinct", () => {
    render(
      <AnalysisSteps
        steps={[
          {
            query: "query",
            source: "rules",
            mode: "rules",
            reason: "timeout",
            model_calls: 1,
            verified: true,
          },
          {
            query: "query two",
            source: "rules",
            reason: "ungrounded",
            cached: true,
            verified: false,
          },
        ]}
      />,
    )
    expect(screen.getByText(ru.diagnosis.current)).toBeTruthy()
    expect(screen.getByText(ru.diagnosis.timeout)).toBeTruthy()
    expect(screen.getByText(ru.diagnosis.cachedAttempt)).toBeTruthy()
    expect(screen.getByText(ru.diagnosis.ungrounded)).toBeTruthy()
    expect(screen.getByText(ru.diagnosis.verified)).toBeTruthy()
    expect(screen.getByText(ru.diagnosis.rejected)).toBeTruthy()
  })
})
