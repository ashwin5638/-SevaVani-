// Simple test to verify test setup works
describe("Basic test setup", () => {
  it("passes", () => {
    expect(1 + 1).toBe(2);
  });

  it("handles async", async () => {
    await Promise.resolve();
    expect(true).toBe(true);
  });
});