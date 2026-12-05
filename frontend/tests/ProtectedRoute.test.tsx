// @vitest-environment jsdom

import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ProtectedRoute } from "../src/components/layout/ProtectedRoute";

const session = vi.hoisted(() => ({ loading: false, token: null as string | null }));
vi.mock("../src/context/AuthContext", () => ({ useAuth: () => session }));

function renderWorkspace() {
  return render(
    <MemoryRouter initialEntries={["/workspace"]}>
      <Routes>
        <Route path="/login" element={<h1>Sign in</h1>} />
        <Route path="/workspace" element={<ProtectedRoute><h1>Workspace</h1></ProtectedRoute>} />
      </Routes>
    </MemoryRouter>,
  );
}

afterEach(() => {
  cleanup();
  session.loading = false;
  session.token = null;
});

describe("ProtectedRoute", () => {
  it("keeps private content hidden until the session resolves", () => {
    session.loading = true;
    renderWorkspace();
    expect(screen.getByText(/verifying veriflow session/i)).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Workspace" })).toBeNull();
  });

  it("redirects a signed-out visitor", async () => {
    renderWorkspace();
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
  });

  it("renders private content with a resolved session", () => {
    session.token = "unit-test-token";
    renderWorkspace();
    expect(screen.getByRole("heading", { name: "Workspace" })).toBeTruthy();
  });
});
