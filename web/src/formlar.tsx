import { FileSpreadsheet, Wand2 } from 'lucide-react'
import { useMemo, useRef, useState } from 'react'
import { useBaglam, useKategori } from './baglam'
import { api, ApiHata, yeniKimlik } from './ortak/api'
import { bugun, fark, gun, kutuPara, miktarOku, paraOku, sayi, tl } from './ortak/bicim'
import { Alan, degisti, ParaAlani, Pencere, useBildirim, useForm, useVeri } from './ortak/parcalar'
import type { Firma, Gelir, Harcama, Hareket, Proje } from './tipler'

export type OdemeHali = 'tam' | 'kismi' | 'yok'
const hal = (h?: Hareket): OdemeHali => (!h || h.kalan_kurus === 0 ? 'tam' : h.odenen_kurus ? 'kismi' : 'yok')
export const gecersiz = (alan: string, m: string) => new ApiHata(422, m, 'gecersiz', { [alan]: m })

export function OdemeSecimi({ ad, secenek, h, setH, odenen, setOdenen, vade, setVade, hatalar }: {
  ad: string; secenek: [string, string, string]; h: OdemeHali; setH: (h: OdemeHali) => void; odenen: string; setOdenen: (v: string) => void; vade: string; setVade: (v: string) => void; hatalar: Record<string, string>
}) {
  return (
    <>
      <fieldset className="secim"><legend>{ad}</legend>
        {(['tam', 'kismi', 'yok'] as const).map((x, i) => <label key={x}><input type="radio" name="odeme-hali" checked={h === x} onChange={() => setH(x)} />{secenek[i]}</label>)}
      </fieldset>
      {h !== 'tam' && <div className="iki">
        {h === 'kismi' && <ParaAlani ad="Şimdiye kadar verilen" deger={odenen} degis={setOdenen} hata={hatalar.odenen_kurus ?? hatalar.genel} zorunlu />}
        <Alan ad="Kalanın günü" hata={hatalar.vade} ipucu="Boş bırakabilirsin">{(o) => <input {...o} type="date" value={vade} onChange={(e) => setVade(e.target.value)} />}</Alan>
      </div>}
    </>
  )
}
export function odenenHesapla(h: OdemeHali, tutar: number, odenen: string): number {
  if (h === 'tam') return tutar
  if (h === 'yok') return 0
  const o = paraOku(odenen)
  if (o === null) throw gecersiz('odenen_kurus', 'Verilen tutarı yaz.')
  return o
}

export function HarcamaFormu({ projeId, projeler, kayit, kapat }: { projeId?: number; projeler: Proje[]; kayit?: Harcama; kapat: () => void }) {
  const { s } = useBaglam()
  const kat = useKategori()
  const bildir = useBildirim()
  const kimlik = useRef(yeniKimlik())
  const [f, setF] = useState({
    proje_id: kayit?.proje_id ?? projeId ?? projeler[0]?.id, kategori: kayit?.kategori ?? '', aciklama: kayit?.aciklama ?? '', firma: kayit?.firma ?? '',
    miktar: kayit?.miktar ? sayi(kayit.miktar) : '', birim: kayit?.birim ?? '', tutar: kutuPara(kayit?.tutar_kurus), tarih: kayit?.tarih ?? bugun(),
    odenen: kayit && hal(kayit) === 'kismi' ? kutuPara(kayit.odenen_kurus) : '', vade: kayit?.vade ?? '', odeme_turu: kayit?.odeme_turu ?? 'nakit', notlar: kayit?.notlar ?? '',
  })
  const [birimden, setBirimden] = useState(false)
  const [birimFiyat, setBirimFiyat] = useState('')
  const [oh, setOh] = useState<OdemeHali>(hal(kayit))
  const [hizli, setHizli] = useState('')
  const d = (k: keyof typeof f) => (v: string) => setF((o) => ({ ...o, [k]: v }))
  const firmalar = useVeri<Firma[]>('/firmalar').veri
  const miktar = f.miktar ? miktarOku(f.miktar) : 0
  const bf = paraOku(birimFiyat)
  const tutar = birimden ? (bf && miktar ? Math.round(bf * miktar) : null) : paraOku(f.tutar)

  const gecmis = useVeri<{ id: number; tarih: string; firma: string; proje: string; birim_fiyat_kurus: number }[]>(
    f.kategori && f.birim ? `/fiyat-gecmisi?kategori=${f.kategori}&birim=${encodeURIComponent(f.birim)}` : null).veri?.filter((x) => x.id !== kayit?.id)
  const simdiki = tutar && miktar ? Math.round(tutar / miktar) : null
  const degisim = simdiki && gecmis?.length ? fark(gecmis[0].birim_fiyat_kurus, simdiki) : null

  const coz = useForm(async () => {
    const c = await api.ekle<{ kategori: string | null; miktar: number; birim: string; tutar_kurus: number | null; firma: string; aciklama: string; tarih: string }>('/hizli-coz', { metin: hizli })
    if (!c.kategori && !c.tutar_kurus) throw new ApiHata(422, 'Bunu anlayamadım. Örnek: 5 ton demir 140 bin', 'anlasilmadi', {})
    setBirimden(false)
    setF((o) => ({ ...o, kategori: c.kategori ?? o.kategori, aciklama: c.aciklama || o.aciklama, miktar: c.miktar ? sayi(c.miktar) : o.miktar, birim: c.birim || o.birim, tutar: c.tutar_kurus ? kutuPara(c.tutar_kurus) : o.tutar, firma: c.firma || o.firma, tarih: c.tarih }))
  })
  const { gonder, bekle, hata, alanlar } = useForm(async () => {
    if (!f.kategori) throw gecersiz('kategori', 'Neye harcadığını seç.')
    if (miktar === null) throw gecersiz('miktar', 'Miktarı anlayamadım. Örnek: 2,5')
    if (!tutar) throw gecersiz('tutar_kurus', 'Tutarı yaz.')
    if (miktar && !f.birim) throw gecersiz('birim', 'Birimi seç: ton, m³, adet...')
    const g = {
      proje_id: f.proje_id, kategori: f.kategori, aciklama: f.aciklama, firma: f.firma, miktar, birim: miktar ? f.birim : '', tutar_kurus: tutar,
      odenen_kurus: odenenHesapla(oh, tutar, f.odenen), odeme_turu: f.odeme_turu, tarih: f.tarih, vade: oh === 'tam' ? null : f.vade || null, notlar: f.notlar,
    }
    if (kayit) await api.yaz(`/harcamalar/${kayit.id}`, { ...g, surum: kayit.surum })
    else await api.ekle('/harcamalar', { ...g, istemci_id: kimlik.current })
    degisti(); bildir(kayit ? 'Harcama güncellendi' : 'Harcama eklendi'); kapat()
  })
  return (
    <Pencere baslik={kayit ? 'Harcamayı düzenle' : 'Harcama ekle'} kapat={kapat}>
      {!kayit && <form className="hizli" onSubmit={coz.gonder}>
        <Alan ad="Tek cümleyle yaz" hata={coz.hata} ipucu="Aşağıyı senin için doldurur">{(o) => <input {...o} value={hizli} onChange={(e) => setHizli(e.target.value)} maxLength={200} placeholder="5 ton demir 140 bin Ahmet Yapı'dan" autoFocus />}</Alan>
        <button disabled={hizli.trim().length < 2 || coz.bekle} style={{ marginBottom: '1.65rem' }}><Wand2 size={18} />Doldur</button>
      </form>}
      <form onSubmit={gonder}>
        <div className="iki">
          {projeler.length > 1 && <Alan ad="Hangi inşaat?" hata={alanlar.proje_id}>{(o) => <select {...o} value={f.proje_id} onChange={(e) => setF({ ...f, proje_id: Number(e.target.value) })}>{projeler.map((p) => <option key={p.id} value={p.id}>{p.ad}</option>)}</select>}</Alan>}
          <Alan ad="Neye harcadın?" hata={alanlar.kategori}>{(o) => <select {...o} value={f.kategori} onChange={(e) => d('kategori')(e.target.value)}><option value="">Seç</option>{s.kategoriler.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select>}</Alan>
        </div>
        <div className="iki">
          <Alan ad="Miktar" hata={alanlar.miktar} ipucu="Yoksa boş bırak">{(o) => <input {...o} inputMode="decimal" value={f.miktar} onChange={(e) => d('miktar')(e.target.value)} maxLength={15} />}</Alan>
          <Alan ad="Birim" hata={alanlar.birim}>{(o) => <select {...o} value={f.birim} onChange={(e) => d('birim')(e.target.value)}><option value="">Yok</option>{s.birimler.map((b) => <option key={b}>{b}</option>)}</select>}</Alan>
        </div>
        {birimden ? <ParaAlani ad={`Birim fiyatı${f.birim ? ` (1 ${f.birim})` : ''}`} deger={birimFiyat} degis={setBirimFiyat} hata={alanlar.tutar_kurus} zorunlu ipucu={tutar ? undefined : 'Önce miktarı yaz'} />
          : <ParaAlani ad="Toplam tutar" deger={f.tutar} degis={d('tutar')} hata={alanlar.tutar_kurus} zorunlu />}
        <p className="kucuk">{birimden && tutar ? <b>Toplam {tl(tutar)}. </b> : !birimden && simdiki ? `Birimi ${tl(simdiki)}. ` : ''}<button type="button" className="yazi" onClick={() => setBirimden(!birimden)}>{birimden ? 'Toplam tutarı yazayım' : 'Birim fiyatından hesapla'}</button></p>
        {!!gecmis?.length && <div className="hafiza">
          Son alışın: 1 {f.birim} {kat(f.kategori).ad.toLocaleLowerCase('tr')} <b>{tl(gecmis[0].birim_fiyat_kurus)}</b>, {gun(gecmis[0].tarih)}{gecmis[0].firma && `, ${gecmis[0].firma}`}.{' '}
          {degisim !== null && degisim !== 0 && <b className={degisim > 0 ? 'kotu' : 'iyi'}>Şimdi %{sayi(Math.abs(degisim))} {degisim > 0 ? 'pahalı' : 'ucuz'}.</b>}
        </div>}
        <div className="iki">
          <Alan ad="Kimden aldın?" hata={alanlar.firma}>{(o) => <><input {...o} list="firmalar" value={f.firma} onChange={(e) => d('firma')(e.target.value)} maxLength={120} /><datalist id="firmalar">{firmalar?.map((x) => <option key={x.firma} value={x.firma} />)}</datalist></>}</Alan>
          <Alan ad="Tarih" hata={alanlar.tarih}>{(o) => <input {...o} type="date" required value={f.tarih} onChange={(e) => d('tarih')(e.target.value)} />}</Alan>
        </div>
        <OdemeSecimi ad="Parasını verdin mi?" secenek={['Tamamını verdim', 'Bir kısmını', 'Vermedim']} h={oh} setH={setOh} odenen={f.odenen} setOdenen={d('odenen')} vade={f.vade} setVade={d('vade')} hatalar={alanlar} />
        <div className="iki">
          <Alan ad="Nasıl ödendi?">{(o) => <select {...o} value={f.odeme_turu} onChange={(e) => d('odeme_turu')(e.target.value)}>{s.odeme_turleri.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select>}</Alan>
          <Alan ad="Açıklama" hata={alanlar.aciklama}>{(o) => <input {...o} value={f.aciklama} onChange={(e) => d('aciklama')(e.target.value)} maxLength={160} />}</Alan>
        </div>
        <Alan ad="Not" hata={alanlar.notlar}>{(o) => <textarea {...o} value={f.notlar} onChange={(e) => d('notlar')(e.target.value)} maxLength={500} />}</Alan>
        {kayit?.belge_id && <button type="button" onClick={() => api.indir(`/belgeler/${kayit.belge_id}`, 'fis').catch((h: Error) => bildir(h.message))}>Fişi indir</button>}
        {hata && <p className="uyari kotu" role="alert">{hata}</p>}
        <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="ana" disabled={bekle}>{kayit ? 'Kaydet' : 'Harcamayı ekle'}</button></div>
      </form>
    </Pencere>
  )
}

export function GelirFormu({ projeId, projeler, kayit, kapat }: { projeId?: number; projeler: Proje[]; kayit?: Gelir; kapat: () => void }) {
  const { s } = useBaglam()
  const bildir = useBildirim()
  const kimlik = useRef(yeniKimlik())
  const [f, setF] = useState({ proje_id: kayit?.proje_id ?? projeId ?? projeler[0]?.id, tur: kayit?.tur ?? 'daire', aciklama: kayit?.aciklama ?? '', firma: kayit?.firma ?? '', tutar: kutuPara(kayit?.tutar_kurus), tarih: kayit?.tarih ?? bugun(), odenen: kayit && hal(kayit) === 'kismi' ? kutuPara(kayit.odenen_kurus) : '', vade: kayit?.vade ?? '', notlar: kayit?.notlar ?? '' })
  const [oh, setOh] = useState<OdemeHali>(hal(kayit))
  const d = (k: keyof typeof f) => (v: string) => setF((o) => ({ ...o, [k]: v }))
  const { gonder, bekle, hata, alanlar } = useForm(async () => {
    const tutar = paraOku(f.tutar)
    if (!tutar) throw gecersiz('tutar_kurus', 'Tutarı yaz.')
    const g = { proje_id: f.proje_id, tur: f.tur, aciklama: f.aciklama, firma: f.firma, tutar_kurus: tutar, odenen_kurus: odenenHesapla(oh, tutar, f.odenen), tarih: f.tarih, vade: oh === 'tam' ? null : f.vade || null, notlar: f.notlar }
    if (kayit) await api.yaz(`/gelirler/${kayit.id}`, { ...g, surum: kayit.surum })
    else await api.ekle('/gelirler', { ...g, istemci_id: kimlik.current })
    degisti(); bildir(kayit ? 'Gelir güncellendi' : 'Gelir eklendi'); kapat()
  })
  return (
    <Pencere baslik={kayit ? 'Geliri düzenle' : 'Gelir ekle'} kapat={kapat}>
      <form onSubmit={gonder}>
        <div className="iki">
          {projeler.length > 1 && <Alan ad="Hangi inşaat?">{(o) => <select {...o} value={f.proje_id} onChange={(e) => setF({ ...f, proje_id: Number(e.target.value) })}>{projeler.map((p) => <option key={p.id} value={p.id}>{p.ad}</option>)}</select>}</Alan>}
          <Alan ad="Ne geliri?" hata={alanlar.tur}>{(o) => <select {...o} value={f.tur} onChange={(e) => d('tur')(e.target.value)}>{s.gelir_turleri.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select>}</Alan>
        </div>
        <ParaAlani ad="Toplam tutar" deger={f.tutar} degis={d('tutar')} hata={alanlar.tutar_kurus} zorunlu odak />
        <div className="iki">
          <Alan ad="Açıklama" hata={alanlar.aciklama} ipucu="Örnek: 3 numaralı daire">{(o) => <input {...o} value={f.aciklama} onChange={(e) => d('aciklama')(e.target.value)} maxLength={160} />}</Alan>
          <Alan ad="Kimden?" hata={alanlar.firma}>{(o) => <input {...o} value={f.firma} onChange={(e) => d('firma')(e.target.value)} maxLength={120} />}</Alan>
        </div>
        <Alan ad="Tarih" hata={alanlar.tarih}>{(o) => <input {...o} type="date" required value={f.tarih} onChange={(e) => d('tarih')(e.target.value)} />}</Alan>
        <OdemeSecimi ad="Parasını aldın mı?" secenek={['Tamamını aldım', 'Bir kısmını', 'Almadım']} h={oh} setH={setOh} odenen={f.odenen} setOdenen={d('odenen')} vade={f.vade} setVade={d('vade')} hatalar={alanlar} />
        <Alan ad="Not" hata={alanlar.notlar}>{(o) => <textarea {...o} value={f.notlar} onChange={(e) => d('notlar')(e.target.value)} maxLength={500} />}</Alan>
        {hata && <p className="uyari kotu" role="alert">{hata}</p>}
        <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="ana" disabled={bekle}>{kayit ? 'Kaydet' : 'Geliri ekle'}</button></div>
      </form>
    </Pencere>
  )
}

export function OdemeFormu({ yol, baslik, kalan, kapat }: { yol: string; baslik: string; kalan: number; kapat: () => void }) {
  const bildir = useBildirim()
  const [t, setT] = useState(kutuPara(kalan))
  const { gonder, bekle, hata, alanlar } = useForm(async () => {
    const k = paraOku(t)
    if (!k) throw gecersiz('tutar_kurus', 'Tutarı yaz.')
    await api.ekle(yol, { tutar_kurus: k })
    degisti(); bildir('Ödeme işlendi'); kapat()
  })
  return (
    <Pencere baslik={baslik} kapat={kapat}><form onSubmit={gonder}><p>Kalan: <b>{tl(kalan)}</b></p>
      <ParaAlani ad="Tutar" deger={t} degis={setT} hata={alanlar.tutar_kurus ?? (hata || undefined)} zorunlu odak />
      <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="ana" disabled={bekle}>Ödemeyi işle</button></div></form></Pencere>
  )
}

export function ProjeFormu({ kayit, kapat, eklendi }: { kayit?: Proje; kapat: () => void; eklendi?: (id: number) => void }) {
  const { s } = useBaglam()
  const bildir = useBildirim()
  const [f, setF] = useState({ ad: kayit?.ad ?? '', adres: kayit?.adres ?? '', tur: kayit?.tur ?? 'yap_sat', durum: kayit?.durum ?? 'devam', m2: kayit?.m2 ? String(kayit.m2) : '', butce: kutuPara(kayit?.butce_kurus), baslangic: kayit?.baslangic ?? '' })
  const d = (k: keyof typeof f) => (v: string) => setF((o) => ({ ...o, [k]: v }))
  const { gonder, bekle, hata, alanlar } = useForm(async () => {
    const m2 = f.m2 ? miktarOku(f.m2) : 0
    const butce = f.butce ? paraOku(f.butce) : 0
    if (m2 === null) throw gecersiz('m2', 'Metrekareyi rakamla yaz.')
    if (butce === null) throw gecersiz('butce_kurus', 'Bütçeyi anlayamadım. Örnek: 12 milyon')
    const g = { ad: f.ad, adres: f.adres, tur: f.tur, durum: f.durum, m2: Math.round(m2), butce_kurus: butce, baslangic: f.baslangic || null }
    if (kayit) await api.yaz(`/projeler/${kayit.id}`, { ...g, surum: kayit.surum })
    else { const p = await api.ekle<Proje>('/projeler', g); eklendi?.(p.id) }
    degisti(); bildir(kayit ? 'İnşaat güncellendi' : 'İnşaat eklendi'); kapat()
  })
  return (
    <Pencere baslik={kayit ? 'İnşaatı düzenle' : 'İnşaat ekle'} kapat={kapat}>
      <form onSubmit={gonder}>
        <Alan ad="İnşaatın adı" hata={alanlar.ad}>{(o) => <input {...o} value={f.ad} onChange={(e) => d('ad')(e.target.value)} required minLength={2} maxLength={100} placeholder="Çamlık Apartmanı" autoFocus />}</Alan>
        <div className="iki">
          <Alan ad="Türü" hata={alanlar.tur}>{(o) => <select {...o} value={f.tur} onChange={(e) => d('tur')(e.target.value)}>{s.proje_turleri.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select>}</Alan>
          <Alan ad="Toplam inşaat alanı (m²)" hata={alanlar.m2} ipucu="Metrekare maliyeti için">{(o) => <input {...o} inputMode="numeric" value={f.m2} onChange={(e) => d('m2')(e.target.value)} maxLength={12} />}</Alan>
        </div>
        <ParaAlani ad="Bütçen" deger={f.butce} degis={d('butce')} hata={alanlar.butce_kurus} ipucu="Ne kadara bitirmeyi düşünüyorsun? Boş bırakabilirsin." />
        <div className="iki">
          <Alan ad="Adres" hata={alanlar.adres}>{(o) => <input {...o} value={f.adres} onChange={(e) => d('adres')(e.target.value)} maxLength={200} />}</Alan>
          <Alan ad="Başlangıç" hata={alanlar.baslangic}>{(o) => <input {...o} type="date" value={f.baslangic} onChange={(e) => d('baslangic')(e.target.value)} />}</Alan>
        </div>
        {kayit && <label className="onayla"><input type="checkbox" checked={f.durum === 'bitti'} onChange={(e) => d('durum')(e.target.checked ? 'bitti' : 'devam')} />Bu inşaat bitti</label>}
        {hata && <p className="uyari kotu" role="alert">{hata}</p>}
        <div className="dugmeler"><button type="button" onClick={kapat}>Vazgeç</button><button className="ana" disabled={bekle}>{kayit ? 'Kaydet' : 'İnşaatı ekle'}</button></div>
      </form>
    </Pencere>
  )
}

interface AktarSatir { satir: number; tarih: string; tarih_tahmin: boolean; kategori: string; aciklama: string; firma: string; miktar: number; birim: string; tutar_kurus: number; odenen_kurus: number; vade: string | null }
export function ExcelAktar({ projeId, kapat }: { projeId: number; kapat: () => void }) {
  const { s } = useBaglam()
  const bildir = useBildirim()
  const kimlik = useRef(yeniKimlik().replace(/-/g, '').slice(0, 24))
  const [veri, setVeri] = useState<{ satirlar: AktarSatir[]; atlanan: { satir: number; neden: string }[]; atlanan_sayisi: number } | null>(null)
  const [haric, setHaric] = useState<Set<number>>(new Set())
  const dosya = useRef<File | null>(null)
  const oku = useForm(async () => {
    const g = new FormData()
    g.append('dosya', dosya.current!)
    setVeri(await api.ekle('/ice-aktar', g)); setHaric(new Set())
  })
  const secili = useMemo(() => veri?.satirlar.filter((x) => !haric.has(x.satir)) ?? [], [veri, haric])
  const kaydet = useForm(async () => {
    const c = await api.ekle<{ eklenen: number }>('/harcamalar/toplu', { proje_id: projeId, istemci_id: kimlik.current, satirlar: secili.map(({ satir: _s, tarih_tahmin: _t, ...x }) => x) })
    degisti(); bildir(`${c.eklenen} harcama eklendi`); kapat()
  })
  return (
    <Pencere baslik="Excel'den aktar" kapat={kapat} genis={!!veri}>
      {!veri ? <form onSubmit={(e) => e.preventDefault()}>
        <p>Elindeki tabloyu seç. Tarih, malzeme, firma, tutar gibi sütunları kendisi bulur. Kaydetmeden önce listeyi gösterir.</p>
        <label className="birak"><FileSpreadsheet size={34} /><b>{oku.bekle ? 'Okunuyor...' : 'Excel ya da CSV dosyası seç'}</b><span className="kucuk">En fazla 5 MB ve 1000 satır</span>
          <input className="gizli" type="file" accept=".xlsx,.csv" disabled={oku.bekle} onChange={(e) => { dosya.current = e.target.files?.[0] ?? null; e.target.value = ''; if (dosya.current) oku.gonder() }} /></label>
        {oku.hata && <p className="uyari kotu" role="alert">{oku.hata}</p>}
      </form> : <form onSubmit={kaydet.gonder}>
        <p><b>{secili.length} harcama, toplam {tl(secili.reduce((t, x) => t + x.tutar_kurus, 0))}.</b> Kategoriler tahmindir, yanlış olanı düzelt.
          {veri.atlanan_sayisi > 0 && ` ${veri.atlanan_sayisi} satır alınmadı: ${veri.atlanan.slice(0, 5).map((a) => `${a.satir}. satır (${a.neden.toLocaleLowerCase('tr')})`).join(', ')}.`}</p>
        <div className="tablo-kap" style={{ maxHeight: '50dvh' }}><table>
          <thead><tr><th><span className="gizli">Al</span></th><th>Tarih</th><th>Kategori</th><th>Açıklama</th><th>Firma</th><th className="para-h">Tutar</th><th className="para-h">Kalan</th></tr></thead>
          <tbody>{veri.satirlar.map((x) => <tr key={x.satir}>
            <td><input type="checkbox" aria-label={`${x.satir}. satırı al`} checked={!haric.has(x.satir)} onChange={() => setHaric((h) => { const y = new Set(h); if (!y.delete(x.satir)) y.add(x.satir); return y })} /></td>
            <td className="dar">{gun(x.tarih)}{x.tarih_tahmin && <span className="rozet">tahmin</span>}</td>
            <td><select aria-label="Kategori" style={{ minWidth: 150 }} value={x.kategori} onChange={(e) => setVeri({ ...veri, satirlar: veri.satirlar.map((y) => (y === x ? { ...y, kategori: e.target.value } : y)) })}>{s.kategoriler.map((k) => <option key={k.id} value={k.id}>{k.ad}</option>)}</select></td>
            <td>{x.aciklama}</td><td>{x.firma}</td><td className="para-h">{tl(x.tutar_kurus)}</td><td className="para-h">{x.tutar_kurus > x.odenen_kurus ? tl(x.tutar_kurus - x.odenen_kurus) : ''}</td></tr>)}</tbody></table></div>
        {kaydet.hata && <p className="uyari kotu" role="alert">{kaydet.hata}</p>}
        <div className="dugmeler"><button type="button" onClick={() => setVeri(null)}>Başka dosya seç</button><button className="ana" disabled={kaydet.bekle || !secili.length}>{secili.length} harcamayı ekle</button></div>
      </form>}
    </Pencere>
  )
}
