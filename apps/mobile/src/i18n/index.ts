import "intl-pluralrules";
import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./locales/en.json";
import hi from "./locales/hi.json";
import te from "./locales/te.json";
import mr from "./locales/mr.json";
import ta from "./locales/ta.json";
import * as Localization from "expo-localization";

const resources = {
  en: { translation: en },
  hi: { translation: hi },
  te: { translation: te },
  mr: { translation: mr },
  ta: { translation: ta },
};

const getLanguage = () => {
  const locales = Localization.getLocales();
  const locale = locales[0]?.languageCode || "en";
  if (resources[locale as keyof typeof resources]) {
    return locale;
  }
  return "en";
};

i18n.use(initReactI18next).init({
  resources,
  lng: getLanguage(),
  fallbackLng: "en",
  interpolation: { escapeValue: false },
  react: { useSuspense: false },
});

export default i18n;