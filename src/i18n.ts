import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import en from './locales/en.json'
import ta from './locales/ta.json'
import hi from './locales/hi.json'
import te from './locales/te.json'
import kn from './locales/kn.json'
import ml from './locales/ml.json'

const resources = {
  en: { translation: en },
  ta: { translation: ta },
  hi: { translation: hi },
  te: { translation: te },
  kn: { translation: kn },
  ml: { translation: ml },
}

const savedLanguage = typeof window !== 'undefined' ? localStorage.getItem('namma_biz_language') : null

void i18n.use(initReactI18next).init({
  resources,
  lng: savedLanguage || 'en',
  fallbackLng: 'en',
  interpolation: { escapeValue: false },
})

export default i18n
