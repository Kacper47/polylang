import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WordList } from "@/components/WordList";

import { LANGUAGES, renderWithIntl } from "./render";

const words = [{ position: 1, term: "вода", translation: "woda", transliteration: "voda" }];

describe("WordList", () => {
  it("shows term, transliteration and translation", () => {
    renderWithIntl(<WordList words={words} learn={LANGUAGES[4]} translation={LANGUAGES[0]} />);
    expect(screen.getByText("вода")).toHaveAttribute("lang", "ru-RU");
    expect(screen.getByText("voda")).toBeInTheDocument();
    expect(screen.getByText("woda")).toBeInTheDocument();
  });

  it("disables listening with an explanation when the browser cannot speak", () => {
    // jsdom has no speechSynthesis
    renderWithIntl(<WordList words={words} learn={LANGUAGES[4]} translation={LANGUAGES[0]} />);
    const button = screen.getByRole("button", { name: /Odsłuchaj: вода/ });
    expect(button).toBeDisabled();
    expect(button).toHaveAccessibleName(/nie obsługuje odczytu na głos/);
  });
});
