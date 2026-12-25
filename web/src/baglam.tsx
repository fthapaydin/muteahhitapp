import { createContext, useContext } from 'react'
import type { Kullanici } from './ortak/api'
import type { Sabitler } from './tipler'

export interface Baglam { ben: Kullanici; setBen: (k: Kullanici | null) => void; s: Sabitler }
export const BaglamC = createContext<Baglam>(null!)
export const useBaglam = () => useContext(BaglamC)
export const useKategori = () => {
  const { s } = useBaglam()
  return (id: string) => s.kategoriler.find((k) => k.id === id) ?? { id, ad: id, renk: '#59656F' }
}
export const adi = (l: { id: string; ad: string }[], id: string) => l.find((x) => x.id === id)?.ad ?? id
