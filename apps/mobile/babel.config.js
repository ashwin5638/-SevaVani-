module.exports = function (api) {
  api.cache(true);
  return {
    presets: ["babel-preset-expo"],
    plugins: [
      "react-native-reanimated/plugin",
      ["module-resolver", {
        "root": ["./src"],
        "alias": {
          "@": "./src",
          "@/components": "./src/components",
          "@/features": "./src/features",
          "@/api": "./src/api",
          "@/hooks": "./src/hooks",
          "@/store": "./src/store",
          "@/theme": "./src/theme",
          "@/utils": "./src/utils",
          "@/i18n": "./src/i18n",
        },
      }],
    ],
  };
};