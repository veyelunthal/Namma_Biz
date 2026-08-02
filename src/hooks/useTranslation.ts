import { useSyncExternalStore } from 'react'
import en from '../locales/en.json'
import ta from '../locales/ta.json'
import hi from '../locales/hi.json'
import te from '../locales/te.json'
import kn from '../locales/kn.json'
import ml from '../locales/ml.json'
const dictionaries = { en, ta, hi, te, kn, ml } as const
type Language = keyof typeof dictionaries
const listeners = new Set<() => void>()
const getLanguage = (): Language => (localStorage.getItem('namma_biz_language') as Language) || 'en'
export const setLanguage = (language: Language) => { localStorage.setItem('namma_biz_language', language); listeners.forEach(listener => listener()) }
export function useTranslation(){ const language = useSyncExternalStore<Language>(listener => { listeners.add(listener); return () => listeners.delete(listener) }, getLanguage, () => 'en'); return { language, t: (key: keyof typeof en) => dictionaries[language][key] || en[key] } }
