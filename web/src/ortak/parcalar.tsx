import { X } from 'lucide-react'
import { createContext, useCallback, useContext, useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { api, ApiHata } from './api'
import { paraOku, tl } from './bicim'

export function Logo({ alt }: { alt?: string }) {
  return (
    <span className="logo">
      <svg viewBox="0 0 34 34" width="30" height="30" aria-hidden="true">
        <rect x="6" y="22" width="22" height="6" fill="var(--logo-1)" /><rect x="6" y="14" width="22" height="7" fill="var(--logo-2)" />
        <rect x="6" y="4" width="22" height="9" fill="var(--turuncu)" /><rect x="2" y="29" width="30" height="2" fill="var(--logo-2)" />
      </svg>
      <span>Kaça Geldi{alt && <small>{alt}</small>}</span>
    </span>
  )
}

export function Alan({ ad, hata, ipucu, children }: { ad: string; hata?: string; ipucu?: ReactNode; children: (o: { id: string; 'aria-invalid'?: true; 'aria-describedby'?: string }) => ReactNode }) {
  const id = useId()
  return (
    <div className={'alan' + (hata ? ' hatali' : '')}>
      <label htmlFor={id}>{ad}</label>
      {children({ id, ...(hata ? { 'aria-invalid': true as const } : {}), ...(hata || ipucu ? { 'aria-describedby': id + 'a' } : {}) })}
      {(hata || ipucu) && <p id={id + 'a'} className={hata ? 'alan-hata' : 'alan-ipucu'}>{hata || ipucu}</p>}
    </div>
  )
}

/** Para kutusu: "140 bin" ya da "140.000,50" yazılabilir; altında ne anlaşıldığı görünür. */
export function ParaAlani({ ad, deger, degis, hata, ipucu, zorunlu, odak }: { ad: string; deger: string; degis: (v: string) => void; hata?: string; ipucu?: ReactNode; zorunlu?: boolean; odak?: boolean }) {
  const k = paraOku(deger)
  const anlasilan = deger.trim() ? (k === null ? 'Bu tutarı anlayamadım. Örnek: 140.000 ya da 140 bin' : `= ${tl(k)}`) : ipucu
  return (
    <Alan ad={ad} hata={hata ?? (deger.trim() && k === null ? String(anlasilan) : undefined)} ipucu={anlasilan}>
      {(o) => <input {...o} inputMode="text" autoComplete="off" value={deger} onChange={(e) => degis(e.target.value)} required={zorunlu} maxLength={24} autoFocus={odak} className="para" />}
    </Alan>
  )
}

export function Pencere({ baslik, kapat, children, genis }: { baslik: string; kapat: () => void; children: ReactNode; genis?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current!
    if (!d.open) d.showModal()
    // İmleç kapatma düğmesinde değil ilk kutuda başlar. Telefonda klavye kendiliğinden açılmasın diye pencerede kalır.
    const ilk = matchMedia('(pointer: fine)').matches ? d.querySelector<HTMLElement>('.pencere-ic input:not([type=file], [type=radio], [type=checkbox]), .pencere-ic select, .pencere-ic button') : null
    ;(ilk ?? d).focus()
    return () => d.close()
  }, [])
  return (
    <dialog ref={ref} tabIndex={-1} className={genis ? 'genis' : ''} onCancel={(e) => { e.preventDefault(); kapat() }} aria-label={baslik}>
      <header><h2>{baslik}</h2><button type="button" className="ikon" onClick={kapat} aria-label="Kapat"><X size={20} /></button></header>
      <div className="pencere-ic">{children}</div>
    </dialog>
  )
}

export function Onay({ baslik, metin, dugme, yap, kapat }: { baslik: string; metin: string; dugme: string; yap: () => Promise<void>; kapat: () => void }) {
  const { gonder, bekle, hata } = useForm(async () => { await yap(); kapat() })
  return (
    <Pencere baslik={baslik} kapat={kapat}>
      <form onSubmit={gonder}><p>{metin}</p>{hata && <p className="uyari kotu">{hata}</p>}
        <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="tehlike" disabled={bekle}>{dugme}</button></div></form>
    </Pencere>
  )
}

const BildirimC = createContext<(m: string) => void>(() => {})
export const useBildirim = () => useContext(BildirimC)
export function Bildirimler({ children }: { children: ReactNode }) {
  const [m, setM] = useState<{ y: string; n: number } | null>(null)
  const goster = useCallback((y: string) => setM({ y, n: Date.now() }), [])
  useEffect(() => { if (m) { const t = setTimeout(() => setM(null), 4000); return () => clearTimeout(t) } }, [m])
  return <BildirimC.Provider value={goster}>{children}<div className="bildirim" role="status">{m && <span key={m.n}>{m.y}</span>}</div></BildirimC.Provider>
}

/** Form gönderme: çift tıklamayı engeller, sunucu hatalarını alanlara dağıtır. */
export function useForm(is: () => Promise<void>) {
  const [bekle, setBekle] = useState(false)
  const [hata, setHata] = useState('')
  const [alanlar, setAlanlar] = useState<Record<string, string>>({})
  const kilit = useRef(false)
  const gonder = async (e?: FormEvent) => {
    e?.preventDefault()
    if (kilit.current) return
    kilit.current = true
    setBekle(true); setHata(''); setAlanlar({})
    try { await is() } catch (h) {
      if (!(h instanceof ApiHata)) throw h
      setHata(h.message); setAlanlar(h.alanlar)
    } finally { kilit.current = false; setBekle(false) }
  }
  return { gonder, bekle, hata, alanlar, setHata }
}

/** Veriyi getirir. Bir kayıt değişince `degisti()` çağrılır, açık sayfalar kendini yeniler. */
const dinleyenler = new Set<() => void>()
export const degisti = () => dinleyenler.forEach((f) => f())
export function useVeri<T>(yol: string | null) {
  const [d, setD] = useState<{ yol: string | null; veri?: T; hata?: ApiHata }>({ yol: null })
  const [n, setN] = useState(0)
  const yenile = useCallback(() => setN((x) => x + 1), [])
  useEffect(() => { dinleyenler.add(yenile); return () => { dinleyenler.delete(yenile) } }, [yenile])
  useEffect(() => {
    if (!yol) return
    let iptal = false
    api.al<T>(yol).then((veri) => { if (!iptal) setD({ yol, veri }) }, (h) => { if (!iptal) setD((o) => ({ yol, veri: o.yol === yol ? o.veri : undefined, hata: h })) })
    return () => { iptal = true }
  }, [yol, n])
  const guncel = d.yol === yol
  return { veri: guncel ? d.veri : undefined, hata: guncel ? d.hata : undefined, yenile }
}
export function Durum({ hata, yenile }: { hata?: ApiHata; yenile: () => void }) {
  if (!hata) return <div className="yukleniyor" role="status"><span className="gizli">Yükleniyor</span></div>
  return <div className="bos"><h3>{hata.message}</h3><button onClick={yenile}>Tekrar dene</button></div>
}
export function Sayfalama({ sayfa, adet, sayfaAdet, git }: { sayfa: number; adet: number; sayfaAdet: number; git: (n: number) => void }) {
  const son = Math.max(1, Math.ceil(adet / sayfaAdet))
  if (son < 2) return null
  return <nav className="sayfalama" aria-label="Sayfalar"><button disabled={sayfa < 2} onClick={() => git(sayfa - 1)}>Önceki</button><span>{sayfa} / {son}</span><button disabled={sayfa >= son} onClick={() => git(sayfa + 1)}>Sonraki</button></nav>
}
