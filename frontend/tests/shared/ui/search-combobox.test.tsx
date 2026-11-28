import { render, screen, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useRef, useState } from "react"
import { expect, it, vi } from "vitest"
import copy from "@/shared/i18n/locales/en/search.json"
import {
  SearchCombobox,
  type SearchComboboxHandle,
} from "@/shared/ui/forms/search-combobox/search-combobox"

function Probe({ submit, voice = false }: { submit: (value: string) => void; voice?: boolean }) {
  const handle = useRef<SearchComboboxHandle>(null)
  const [open, setOpen] = useState(false)
  const [value, setValue] = useState("ast")
  return (
    <SearchCombobox
      ref={handle}
      endSlot={
        voice && (
          <button type="button" onClick={() => handle.current?.submitQuery("astra linux")}>
            {copy.voice.label}
          </button>
        )
      }
      label={copy.label}
      placeholder={copy.placeholder}
      submitLabel={copy.submit}
      listLabel={copy.suggestions}
      maxLength={256}
      value={value}
      open={open}
      onOpen={setOpen}
      onChange={setValue}
      onSearch={submit}
      pending={false}
      options={[
        { id: 1, name: "Astra A", vendor: "Astra Group", detail: "100" },
        { id: 2, name: "Astra B", vendor: "Astra Group", detail: "200" },
      ]}
    />
  )
}
it("keeps focus in the field and commits only the keyboard-selected catalogue suggestion", async () => {
  const submit = vi.fn()
  render(<Probe submit={submit} />)
  const field = screen.getByRole("combobox")
  await userEvent.click(field)
  await userEvent.keyboard("{ArrowDown}{End}")
  expect(field.getAttribute("aria-activedescendant")).toBe(
    screen.getByRole("option", { name: /Astra B/ }).id,
  )
  await userEvent.keyboard("{Escape}")
  expect(screen.queryByRole("listbox")).toBeNull()
  await userEvent.keyboard("{ArrowDown}{Enter}")
  expect(submit).toHaveBeenCalledExactlyOnceWith("Astra A")
  expect(document.activeElement).toBe(field)
})
it("submits the typed query when no suggestion is selected", async () => {
  const submit = vi.fn()
  render(<Probe submit={submit} />)
  await userEvent.click(screen.getByRole("combobox"))
  await userEvent.keyboard("{Enter}")
  expect(submit).toHaveBeenCalledExactlyOnceWith("ast")
})

it("includes the vendor and price with each suggestion", async () => {
  render(<Probe submit={vi.fn()} />)
  await userEvent.click(screen.getByRole("combobox"))
  const suggestion = within(screen.getByRole("option", { name: /Astra A/ }))
  expect(suggestion.getByText("Astra Group")).toBeTruthy()
  expect(suggestion.getByText("100")).toBeTruthy()
})

it("submits text from the end slot and returns focus to the field with suggestions closed", async () => {
  const submit = vi.fn()
  render(<Probe submit={submit} voice />)
  const field = screen.getByRole("combobox")
  await userEvent.click(screen.getByRole("button", { name: copy.voice.label }))

  expect(submit).toHaveBeenCalledExactlyOnceWith("astra linux")
  expect((field as HTMLInputElement).value).toBe("astra linux")
  expect(document.activeElement).toBe(field)
  expect(screen.queryByRole("listbox")).toBeNull()
})
