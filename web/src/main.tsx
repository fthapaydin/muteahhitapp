import { Building2, HandCoins, Home, Trash2, UserRound } from 'lucide-react'
import { StrictMode, useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { BaglamC } from './baglam'
import { api, ApiHata, kur, yenile, type Kullanici } from './ortak/api'
import { Bildirimler, Durum, Logo, useVeri } from './ortak/parcalar'
import './ortak/stil.css'
import { Cop, Firmalar, Metin } from './sayfa/Diger'
import { Genel } from './sayfa/Genel'
import { Giris } from './sayfa/Giris'
import { Hesap } from './sayfa/Hesap'
import { Insaat } from './sayfa/Insaat'
import type { Ozet, Sabitler } from './tipler'

function Uygulama() {
  const yer = useLocation()
  const [ben, setBen] = useState<Kullanici | null | undefined>(undefined)
  const [hata, setHata] = useState<ApiHata>()
  const sabit = useVeri<Sabitler>('/sabitler')
  const dene = useCallback(() => { setHata(undefined); yenile().then((o) => setBen(o?.kullanici ?? null), setHata) }, [])
  useEffect(() => { kur('web', () => setBen(null)); dene() }, [dene])
  useEffect(() => { window.scrollTo(0, 0) }, [yer.pathname])
  if (yer.pathname === '/kosullar' || yer.pathname === '/gizlilik') return <Metin tur={yer.pathname.slice(1) as 'kosullar'} />
  if (hata || sabit.hata) return <main><Durum hata={hata ?? sabit.hata} yenile={() => { dene(); sabit.yenile() }} /></main>
  if (ben === undefined || !sabit.veri) return <main><Durum yenile={dene} /></main>
  if (!ben) return <Giris key={yer.pathname === '/kayit' ? 'k' : 'g'} kip={yer.pathname === '/kayit' ? 'kayit' : 'giris'} oldu={setBen} />
  const cikis = () => { api.cikis().catch(() => {}).finally(() => setBen(null)) }
  return (
    <BaglamC.Provider value={{ ben, setBen, s: sabit.veri }}>
      <div className="kabuk"><Yan /><main>
        <Routes><Route path="/" element={<Genel />} /><Route path="/insaat/:id" element={<Insaat key={yer.pathname} />} /><Route path="/firmalar" element={<Firmalar />} /><Route path="/cop" element={<Cop />} /><Route path="/hesap" element={<Hesap cikis={cikis} />} /><Route path="*" element={<Genel />} /></Routes>
      </main></div>
    </BaglamC.Provider>
  )
}
function Yan() {
  const { veri } = useVeri<Ozet>('/ozet')
  return (
    <aside className="yan"><Logo /><nav aria-label="Menü">
      <NavLink to="/" end><Home size={20} />Genel</NavLink>
      {veri?.projeler.map((p) => <NavLink key={p.id} to={`/insaat/${p.id}`} className={({ isActive }) => 'yalniz-genis' + (isActive ? ' active' : '')}><Building2 size={20} />{p.ad}</NavLink>)}
      <NavLink to="/firmalar"><HandCoins size={20} />Firmalar</NavLink><NavLink to="/cop"><Trash2 size={20} />Çöp</NavLink><NavLink to="/hesap"><UserRound size={20} />Hesabım</NavLink>
    </nav></aside>
  )
}
createRoot(document.getElementById('kok')!).render(<StrictMode><BrowserRouter><Bildirimler><Uygulama /></Bildirimler></BrowserRouter></StrictMode>)
