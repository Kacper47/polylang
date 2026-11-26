import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { LanguagePicker } from "@/components/LanguagePicker";

import { LANGUAGES, renderWithIntl } from "./render";

function setup() {
  const onChange = vi.fn();
  renderWithIntl(
    <LanguagePicker label="Uczę się" value="pl" languages={[...LANGUAGES]} onChange={onChange} />,
  );
  return { onChange, user: userEvent.setup() };
}

describe("LanguagePicker", () => {
  it("shows the selected language name in the interface language", () => {
    setup();
    expect(screen.getByRole("button", { name: /Uczę się polski/ })).toBeInTheDocument();
  });

  it("filters ignoring accents and case and selects with the keyboard", async () => {
    const { onChange, user } = setup();
    await user.click(screen.getByRole("button", { name: /Uczę się/ }));
    await user.keyboard("NIEM");
    expect(screen.getAllByRole("option").map((o) => o.textContent)).toEqual(["niemiecki"]);
    await user.keyboard("{Enter}");
    expect(onChange).toHaveBeenCalledWith("de");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("supports arrow keys and closes on Escape", async () => {
    const { onChange, user } = setup();
    await user.click(screen.getByRole("button", { name: /Uczę się/ }));
    await user.keyboard("{ArrowDown}{Enter}");
    expect(onChange).toHaveBeenCalledWith("en-GB");
    await user.click(screen.getByRole("button", { name: /Uczę się/ }));
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Uczę się/ })).toHaveFocus();
  });

  it("tells when nothing matches", async () => {
    const { user } = setup();
    await user.click(screen.getByRole("button", { name: /Uczę się/ }));
    await user.keyboard("klingoński");
    expect(screen.getByText("Brak takiego języka")).toBeInTheDocument();
  });
});
