import { Receipt } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useBaglam } from './baglam'
import { gecersiz, OdemeSecimi, odenenHesapla, type OdemeHali } from './formlar'
import { api, yeniKimlik } from './ortak/api'
import { bugun, kutuPara, odemeyiDagit, paraOku, sayi, tl } from './ortak/bicim'
import { Alan, degisti, Pencere, useBildirim, useForm } from './ortak/parcalar'
import type { Belge } from './tipler'

interface Kalem { no: number; al: boolean; aciklama: string; kategori: string; miktar: number; birim: string; tutar: string }

/** Fiş ya da fatura yüklenir, okunan bilgi gösterilir, kullanıcı onaylayınca kaydedilir. */
export function FisEkle({ projeId, kapat }: { projeId: number; kapat: () => void }) {
  const { s } = useBaglam()
  const bildir = useBildirim()
  const kimlik = useRef(yeniKimlik().replace(/-/g, '').slice(0, 24))
  const dosya = useRef<File | null>(null)
  const bekleyen = useRef<string | null>(null)
  const [belge, setBelge] = useState<Belge | null>(null)
  const [resim, setResim] = useState('')
  const [kalemler, setKalemler] = useState<Kalem[]>([])
  const [f, setF] = useState({ firma: '', tarih: bugun(), odeme_turu: 'nakit', odenen: '', vade: '' })
  const [oh, setOh] = useState<OdemeHali>('tam')
  const d = (k: keyof typeof f) => (v: string) => setF((o) => ({ ...o, [k]: v }))
  // Kaydetmeden kapatılırsa yüklenen dosya sunucudan silinir.
  useEffect(() => () => { if (bekleyen.current) api.sil(`/belgeler/${bekleyen.current}`).catch(() => {}) }, [])
  useEffect(() => () => URL.revokeObjectURL(resim), [resim])

  const oku = useForm(async () => {
    const g = new FormData()
    g.append('dosya', dosya.current!)
    const b = await api.ekle<Belge>('/belgeler', g)
    bekleyen.current = b.id
    if (b.tur === 'jpg') setResim(URL.createObjectURL(dosya.current!))
    if (b.sonuc) setF((o) => ({ ...o, firma: b.sonuc!.firma, tarih: b.sonuc!.tarih, odeme_turu: b.sonuc!.odeme_turu || o.odeme_turu }))
    setKalemler(b.sonuc ? b.sonuc.kalemler.map((k, no) => ({ ...k, no, al: true, tutar: kutuPara(k.tutar_kurus) })) : [{ no: 0, al: true, aciklama: '', kategori: '', miktar: 0, birim: '', tutar: '' }])
    setBelge(b)
  })
  const secili = kalemler.filter((k) => k.al)
  const toplam = secili.reduce((t, k) => t + (paraOku(k.tutar) ?? 0), 0)
  const kaydet = useForm(async () => {
    const tutarlar = secili.map((k) => paraOku(k.tutar) ?? 0)
    if (secili.some((k) => !k.kategori)) throw gecersiz('kategori', 'Her satırda neye harcadığını seç.')
    if (tutarlar.some((t) => !t)) throw gecersiz('tutar', 'Her satıra tutar yaz.')
    const odenen = odemeyiDagit(odenenHesapla(oh, toplam, f.odenen), tutarlar)
    await api.ekle('/harcamalar/toplu', {
      proje_id: projeId, istemci_id: kimlik.current, belge_id: belge!.id,
      satirlar: secili.map((k, i) => ({ kategori: k.kategori, aciklama: k.aciklama, miktar: k.miktar, birim: k.birim, tutar_kurus: tutarlar[i], odenen_kurus: odenen[i], firma: f.firma, tarih: f.tarih, odeme_turu: f.odeme_turu, vade: odenen[i] === tutarlar[i] ? null : f.vade || null })),
    })
    bekleyen.current = null
    degisti(); bildir(`Fişteki ${secili.length} harcama eklendi`); kapat()
  })
  const degis = (no: number, y: Partial<Kalem>) => setKalemler((l) => l.map((k) => (k.no === no ? { ...k, ...y } : k)))
  const uyarilar = belge ? [belge.mesaj, belge.tekrar, ...(belge.sonuc?.uyarilar ?? [])].filter(Boolean) : []

  if (!belge) return (
    <Pencere baslik="Fiş ya da fatura yükle" kapat={kapat}><form onSubmit={(e) => e.preventDefault()}>
      <p>Ne aldığını, kimden aldığını ve tutarı kendisi yazar. Kaydetmeden önce sana gösterir.</p>
      <label className="birak"><Receipt size={34} /><b>{oku.bekle ? 'Okunuyor, yarım dakika sürebilir...' : 'Fotoğraf, PDF ya da e-Fatura seç'}</b><span className="kucuk">En fazla 10 MB</span>
        <input className="gizli" type="file" accept="image/jpeg,image/png,image/webp,.pdf,.xml" disabled={oku.bekle} onChange={(e) => { dosya.current = e.target.files?.[0] ?? null; e.target.value = ''; if (dosya.current) oku.gonder() }} /></label>
      <p className="kucuk">Fotoğraf ve PDF, okunması için yurt dışındaki bir yapay zekâ hizmetine gönderilir.</p>
      {oku.hata && <p className="uyari kotu" role="alert">{oku.hata}</p>}
    </form></Pencere>
  )
  return (
    <Pencere baslik={belge.okundu ? 'Okunanı kontrol et' : 'Fişi elle yaz'} kapat={kapat} genis><form onSubmit={kaydet.gonder}>
      {resim && <a href={resim} target="_blank" rel="noreferrer"><img src={resim} alt="Yüklediğin fiş. Büyütmek için tıkla." style={{ width: '100%', maxHeight: 180, objectFit: 'cover', objectPosition: 'top', borderRadius: 8 }} /></a>}
      {uyarilar.map((u) => <p key={u} className="uyari">{u}</p>)}
      <div className="iki"><Alan ad="Kimden aldın?" hata={kaydet.alanlar.firma}>{(o) => <input {...o} value={f.firma} onChange={(e) => d('firma')(e.target.value)} maxLength={120} />}</Alan>
        <Alan ad="Tarih" hata={kaydet.alanlar.tarih}>{(o) => <input {...o} type="date" required value={f.tarih} onChange={(e) => d('tarih')(e.target.value)} />}</Alan></div>
      <div className="tablo-kap"><table><thead><tr><th><span className="gizli">Al</span></th><th>Ne aldın?</th><th>Kategori</th><th>Miktar</th><th className="para-h">Tutar</th></tr></thead>
        <tbody>{kalemler.map((k) => <tr key={k.no}>
          <td><input type="checkbox" aria-label={`${k.aciklama || 'Satırı'} ekle`} checked={k.al} onChange={(e) => degis(k.no, { al: e.target.checked })} /></td>
          <td><input aria-label="Ne aldın?" style={{ minWidth: 170 }} value={k.aciklama} maxLength={160} onChange={(e) => degis(k.no, { aciklama: e.target.value })} /></td>
          <td><select aria-label="Kategori" style={{ minWidth: 150 }} value={k.kategori} onChange={(e) => degis(k.no, { kategori: e.target.value })}><option value="">Seç</option>{s.kategoriler.map((x) => <option key={x.id} value={x.id}>{x.ad}</option>)}</select></td>
          <td className="dar">{k.miktar ? `${sayi(k.miktar)} ${k.birim}` : ''}</td>
          <td><input aria-label="Tutar (TL)" style={{ minWidth: 110, textAlign: 'right' }} value={k.tutar} maxLength={20} onChange={(e) => degis(k.no, { tutar: e.target.value })} /></td></tr>)}</tbody></table></div>
      <button type="button" className="yazi" onClick={() => setKalemler((l) => [...l, { no: Math.max(-1, ...l.map((k) => k.no)) + 1, al: true, aciklama: '', kategori: '', miktar: 0, birim: '', tutar: '' }])}>Satır ekle</button>
      <OdemeSecimi ad="Parasını verdin mi?" secenek={['Tamamını verdim', 'Bir kısmını', 'Vermedim']} h={oh} setH={setOh} odenen={f.odenen} setOdenen={d('odenen')} vade={f.vade} setVade={d('vade')} hatalar={kaydet.alanlar} />
      <Alan ad="Nasıl ödendi?">{(o) => <select {...o} value={f.odeme_turu} onChange={(e) => d('odeme_turu')(e.target.value)}>{s.odeme_turleri.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select>}</Alan>
      {kaydet.hata && <p className="uyari kotu" role="alert">{kaydet.hata}</p>}
      <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="ana" disabled={kaydet.bekle || !secili.length}>{tl(toplam)} harcamayı ekle</button></div>
    </form></Pencere>
  )
}
