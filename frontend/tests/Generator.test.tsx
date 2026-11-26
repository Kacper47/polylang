import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GenerationProvider } from "@/components/Generation";
import { type CurrentSet, Generator } from "@/components/Generator";

import { LANGUAGES, renderWithIntl } from "./render";

const push = vi.fn();
const refresh = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, refresh }) }));

const META = {
  provider: "mock",
  demo_mode: true,
  context_max_length: 100,
  count_min: 2,
  count_max: 20,
  count_default: 10,
  set_max_words: 40,
};

const fetchMock = vi.fn();
beforeEach(() => vi.stubGlobal("fetch", fetchMock));
afterEach(() => {
  vi.unstubAllGlobals();
  fetchMock.mockReset();
  push.mockReset();
  refresh.mockReset();
});

function setup(locale: "pl" | "en" = "pl", current?: CurrentSet) {
  renderWithIntl(
    <GenerationProvider initialCount={META.count_default}>
      <Generator languages={[...LANGUAGES]} meta={META} current={current} />
    </GenerationProvider>,
    locale,
  );
  return userEvent.setup();
}

const SET = {
  id: "abc",
  context: "u lekarza",
  learn_language: "en-GB",
  translation_language: "pl",
  kind: "words",
  demo: false,
  created_at: "2026-01-01T00:00:00Z",
  words: [],
};

describe("Generator", () => {
  it("defaults the translation language to the interface language", () => {
    setup("pl");
    expect(screen.getByRole("button", { name: /Tłumaczenie na polski/ })).toBeInTheDocument();
  });

  it("does not send a request without a context", async () => {
    const user = setup();
    await user.click(screen.getByRole("button", { name: "Generuj słówka" }));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(screen.getByText("Wpisz co najmniej 2 znaki.")).toBeInTheDocument();
    expect(screen.getByLabelText("Sytuacja lub temat")).toHaveFocus();
  });

  it("sends the selected options and opens the new set", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify(SET), { status: 201 }));
    const user = setup();
    await user.click(screen.getByRole("button", { name: "u lekarza" }));
    await user.click(screen.getByRole("radio", { name: "Zwroty" }));
    await user.click(screen.getByRole("button", { name: "Generuj słówka" }));

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/sets");
    expect(JSON.parse(init.body)).toEqual({
      learn_language: "en-GB",
      translation_language: "pl",
      context: "u lekarza",
      kind: "phrases",
      count: 10,
    });
    expect(push).toHaveBeenCalledWith("/zestaw/abc");
  });

  it("picking a variant of the other side's language swaps the pair", async () => {
    const user = setup();
    await user.click(screen.getByRole("button", { name: /Tłumaczenie na/ }));
    await user.keyboard("amery{Enter}");
    expect(
      screen.getByRole("button", { name: /Tłumaczenie na angielski \(amerykański\)/ }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Uczę się polski/ })).toBeInTheDocument();
  });

  it("shows a translated rate-limit error with minutes", async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ error: { code: "RATE_LIMITED", fields: [] } }), {
        status: 429,
        headers: { "retry-after": "170" },
      }),
    );
    const user = setup();
    await user.type(screen.getByLabelText("Sytuacja lub temat"), "kino");
    await user.click(screen.getByRole("button", { name: "Generuj słówka" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Spróbuj ponownie za 3 minuty.");
    expect(screen.queryByRole("button", { name: "Spróbuj ponownie" })).not.toBeInTheDocument();
  });

  it("offers a retry after a model error", async () => {
    fetchMock.mockResolvedValue(
      new Response(JSON.stringify({ error: { code: "LLM_TIMEOUT", fields: [] } }), { status: 504 }),
    );
    const user = setup();
    await user.type(screen.getByLabelText("Sytuacja lub temat"), "kino");
    await user.click(screen.getByRole("button", { name: "Generuj słówka" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Model odpowiadał zbyt długo.");
    await user.click(screen.getByRole("button", { name: "Spróbuj ponownie" }));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

describe("Generator on a set page", () => {
  const current: CurrentSet = {
    id: "abc",
    learn_language: "en-GB",
    translation_language: "pl",
    context: "u lekarza",
    kind: "words",
    wordCount: 34,
  };

  it("only offers enabled languages", async () => {
    const user = setup("pl", current);
    await user.click(screen.getByRole("button", { name: /Uczę się/ }));
    expect(screen.queryByRole("option", { name: /grecki/ })).not.toBeInTheDocument();
  });

  it("with unchanged settings adds words to the set, up to its limit", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify({ ...SET, words: [] }), { status: 200 }));
    const user = setup("pl", current);
    // 40 - 34 = 6 places left, although the slider says 10
    await user.click(screen.getByRole("button", { name: "Dodaj kolejne 6" }));
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/sets/abc/words");
    expect(JSON.parse(init.body)).toEqual({ count: 6 });
    expect(refresh).toHaveBeenCalled();
  });

  it("with a changed topic creates a new set", async () => {
    fetchMock.mockResolvedValue(new Response(JSON.stringify(SET), { status: 201 }));
    const user = setup("pl", current);
    await user.click(screen.getByRole("button", { name: "na lotnisku" }));
    await user.click(screen.getByRole("button", { name: "Generuj słówka" }));
    expect(fetchMock.mock.calls[0][0]).toBe("/api/sets");
  });
});
