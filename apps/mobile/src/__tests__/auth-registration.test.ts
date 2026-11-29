jest.mock("@/api/client", () => ({
  api: { post: jest.fn() },
  setAuthHandlers: jest.fn(),
}));
jest.mock("@react-native-async-storage/async-storage", () =>
  require("@react-native-async-storage/async-storage/jest/async-storage-mock")
);

import { api } from "@/api/client";
import { useAuthStore } from "@/hooks/useAuth";

describe("account registration", () => {
  beforeEach(() => {
    jest.clearAllMocks();
    jest.mocked(api.post).mockResolvedValue({} as never);
    useAuthStore.setState({
      worker: {
        id: "worker-1",
        name: "Asha",
        role: "ASHA",
        language: "en",
      },
      accessToken: "old-access-token",
      refreshToken: "old-refresh-token",
      isAuthenticated: true,
    });
  });

  it("creates the account without signing the worker in", async () => {
    await useAuthStore.getState().register({
      name: "New Worker",
      email: "worker@example.com",
      password: "password123",
      role: "ASHA",
      language: "en",
    });

    expect(api.post).toHaveBeenCalledWith("/v1/auth/register", {
      name: "New Worker",
      email: "worker@example.com",
      password: "password123",
      role: "ASHA",
      language: "en",
    });
    expect(useAuthStore.getState()).toMatchObject({
      worker: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
    });
  });
});
