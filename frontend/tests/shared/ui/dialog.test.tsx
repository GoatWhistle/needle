import { act, fireEvent, render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useState } from "react"
import { beforeAll, describe, expect, it } from "vitest"
import { Button, Dialog, Sheet } from "@/shared/ui"

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "")
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open")
  }
})

function Probe({ sheet = false }: { readonly sheet?: boolean }) {
  const [open, setOpen] = useState(false)
  const Overlay = sheet ? Sheet : Dialog
  return (
    <>
      <Button onClick={() => setOpen(true)}>Open</Button>
      <Overlay
        open={open}
        onOpenChange={setOpen}
        title="Settings"
        description="Change preferences"
        closeLabel="Close"
      >
        <input aria-label="Value" />
      </Overlay>
    </>
  )
}

describe("modal overlays", () => {
  it("names the dialog, focuses its heading and returns focus after closing", async () => {
    render(<Probe />)
    const trigger = screen.getByRole("button", { name: "Open" })
    await userEvent.click(trigger)
    const dialog = screen.getByRole("dialog", { name: "Settings" })
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Settings" }))
    expect(dialog.getAttribute("aria-describedby")).toBe(screen.getByText("Change preferences").id)
    await userEvent.click(screen.getByRole("button", { name: "Close" }))
    act(() => fireEvent.animationEnd(dialog))
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
    expect(document.activeElement).toBe(trigger)
  })

  it("handles the browser cancel event for sheets without losing focus", async () => {
    render(<Probe sheet />)
    const trigger = screen.getByRole("button", { name: "Open" })
    await userEvent.click(trigger)
    const dialog = screen.getByRole("dialog", { name: "Settings" })
    fireEvent(dialog, new Event("cancel", { bubbles: false, cancelable: true }))
    act(() => fireEvent.animationEnd(dialog))
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull())
    expect(document.activeElement).toBe(trigger)
  })
})
