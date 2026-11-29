module.exports = {
  preset: "jest-expo",
  transformIgnorePatterns: [
    "node_modules/(?!\\.pnpm/|jest-|@react-native|@expo|react-native|expo|@testing-library|test-renderer|uuid)",
  ],
  moduleNameMapper: {
    "^@/(.*)$": "<rootDir>/src/$1",
  },
  testMatch: ["**/__tests__/**/*.test.{ts,tsx}"],
  testPathIgnorePatterns: [
    "node_modules",
    "android",
    ".expo",
    "eas.json",
    "jest.config.js",
    "src/app",
    "src/components",
    "src/hooks",
    "src/api",
    "src/utils",
    "src/theme",
    "src/i18n",
    "src/providers.tsx",
  ],
  collectCoverageFrom: [
    "src/**/*.{ts,tsx}",
    "!src/**/*.d.ts",
    "!src/**/*.stories.tsx",
  ],
};