import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useState } from "react"
import { describe, expect, it } from "vitest"
import { Checkbox, Switch, TextField } from "@/shared/ui"

function SwitchProbe() {
  const [checked, setChecked] = useState(false)
  return (
    <Switch
      label="Enabled"
      checked={checked}
      onChange={(event) => setChecked(event.target.checked)}
    />
  )
}

describe("form controls", () => {
  it("connects a field label, hint and actionable inline error", async () => {
    render(<TextField label="Contact" hint="Use an email" error="Enter an email" />)
    const field = screen.getByRole("textbox", { name: "Contact" })
    expect(field.getAttribute("aria-invalid")).toBe("true")
    const descriptions = field
      .getAttribute("aria-describedby")
      ?.split(" ")
      .map((id) => document.getElementById(id)?.textContent)
    expect(descriptions).toEqual(["Use an email", "Enter an email"])
    await userEvent.type(field, "a@example.test")
    expect((field as HTMLInputElement).value).toBe("a@example.test")
  })

  it("keeps duplicate field labels associated with unique inputs", () => {
    render(
      <>
        <TextField label="Contact" />
        <TextField label="Contact" />
      </>,
    )
    const fields = screen.getAllByRole("textbox", { name: "Contact" })
    expect(fields[0]?.id).not.toBe(fields[1]?.id)
  })

  it("toggles a checkbox from the keyboard and respects disabled", async () => {
    render(
      <>
        <Checkbox label="Accept" />
        <Checkbox label="Unavailable" disabled />
      </>,
    )
    await userEvent.tab()
    await userEvent.keyboard(" ")
    expect((screen.getByRole("checkbox", { name: "Accept" }) as HTMLInputElement).checked).toBe(
      true,
    )
    await userEvent.click(screen.getByRole("checkbox", { name: "Unavailable" }))
    expect(
      (screen.getByRole("checkbox", { name: "Unavailable" }) as HTMLInputElement).checked,
    ).toBe(false)
  })

  it("announces the controlled switch state after a keyboard toggle", async () => {
    render(<SwitchProbe />)
    const control = screen.getByRole("switch", { name: "Enabled" })
    await userEvent.tab()
    await userEvent.keyboard(" ")
    expect(control.getAttribute("aria-checked")).toBe("true")
  })
})
