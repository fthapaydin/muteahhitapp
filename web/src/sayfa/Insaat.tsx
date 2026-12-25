import { FileDown, FileSpreadsheet, Pencil, Plus, Receipt, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { adi, useBaglam, useKategori } from '../baglam'
import { ExcelAktar, GelirFormu, HarcamaFormu, OdemeFormu, ProjeFormu } from '../formlar'
import { FisEkle } from '../Fis'
import { Kesit } from '../Kesit'
import { api } from '../ortak/api'
import { gun, miktarOku, satisM2, sayi, tl, vadeYazi } from '../ortak/bicim'
import { Alan, degisti, Durum, Onay, Sayfalama, useBildirim, useForm, useVeri } from '../ortak/parcalar'
import type { Gelir, Harcama, Hareket, Liste, ProjeDetay } from '../tipler'

type Acik = { t: 'harcama'; k?: Harcama } | { t: 'gelir'; k?: Gelir } | { t: 'ode'; yol: string; baslik: string; kalan: number } | { t: 'sil'; yol: string; ad: string } | { t: 'duzenle' | 'excel' | 'fis' | 'insaat-sil' }
const SEKMELER = [['harcama', 'Harcamalar'], ['gelir', 'Gelirler'], ['firma', 'Firmalar'], ['ay', 'Aylar']] as const

export function Insaat() {
  const { id } = useParams()
  const git = useNavigate()
  const kat = useKategori()
  const { ben } = useBaglam()
  const bildir = useBildirim()
  const { veri: p, hata, yenile } = useVeri<ProjeDetay>(`/projeler/${Number(id) || 0}`)
  const [acik, setAcik] = useState<Acik | null>(null)
  const [sekme, setSekme] = useState<(typeof SEKMELER)[number][0]>('harcama')
  const kapat = () => setAcik(null)
  const rapor = useForm(async () => { await api.indir(`/projeler/${id}/rapor.xlsx`, `${p!.ad} - rapor.xlsx`) })
  const pdf = useForm(async () => { await api.indir(`/projeler/${id}/rapor.pdf`, `${p!.ad} - rapor.pdf`) })
  if (!p) return <Durum hata={hata} yenile={yenile} />
  const asim = p.butce_kurus ? p.gider_kurus - p.butce_kurus : 0
  return (
    <>
      <div className="ust"><div><h1>{p.ad}</h1>{p.adres && <p className="soluk">{p.adres}</p>}</div>
        <div className="dugmeler"><button className="ikon" aria-label="İnşaatı düzenle" title="İnşaatı düzenle" onClick={() => setAcik({ t: 'duzenle' })}><Pencil size={18} /></button><button className="ikon" aria-label="İnşaatı sil" title="İnşaatı sil" onClick={() => setAcik({ t: 'insaat-sil' })}><Trash2 size={18} /></button>
          <button onClick={() => setAcik({ t: 'gelir' })}>Gelir ekle</button><button onClick={() => setAcik({ t: 'fis' })}><Receipt size={18} />Fiş yükle</button><button className="ana" onClick={() => setAcik({ t: 'harcama' })}><Plus size={18} />Harcama ekle</button></div></div>

      <section className="kart hero">
        <Kesit katlar={p.dagilim.map((d) => ({ ad: kat(d.kategori).ad, renk: kat(d.kategori).renk, tutar: d.tutar_kurus }))} butce={p.butce_kurus} />
        <div style={{ display: 'grid', gap: '1.4rem' }}>
          <div><span className="soluk">Bu inşaat sana şimdiye kadar</span><div className="buyuk">{tl(p.gider_kurus)}</div>
            <span className="soluk">{p.m2_kurus !== null ? <>geldi. 1 metrekaresi <b style={{ color: 'var(--murekkep)' }}>{tl(p.m2_kurus)}</b>.</> : 'geldi.'}{p.butce_kurus > 0 && (asim > 0 ? <b className="kotu"> Bütçeyi {tl(asim)} aştın.</b> : <> Bütçenden {tl(-asim)} kaldı.</>)}</span></div>
          <div className="serit">
            <div><span>Ödediğin</span><b className="orta">{tl(p.odenen_kurus)}</b></div><div><span>Borcun</span><b className={'orta' + (p.borc_kurus ? ' kotu' : '')}>{tl(p.borc_kurus)}</b></div>
            <div><span>Gelir</span><b className="orta">{tl(p.gelir_kurus)}</b></div>{p.gelir_kurus > 0 && <div><span>{p.kar_kurus < 0 ? 'Zarar' : 'Kâr'}</span><b className={'orta ' + (p.kar_kurus < 0 ? 'kotu' : 'iyi')}>{tl(p.kar_kurus)}</b></div>}
          </div>
          <div className="dugmeler sol"><button onClick={() => setAcik({ t: 'excel' })}><FileSpreadsheet size={18} />Excel'den aktar</button><button onClick={() => rapor.gonder()} disabled={rapor.bekle}><FileDown size={18} />Excel raporu</button><button onClick={() => (ben.plan.pdf ? pdf.gonder() : git('/hesap#plan'))} disabled={pdf.bekle}><FileDown size={18} />PDF rapor</button></div>
          {(rapor.hata || pdf.hata) && <p className="uyari kotu">{rapor.hata || pdf.hata}</p>}
        </div>
      </section>

      {p.dagilim.length > 0 && <div className="sutunlu">
        <section className="kart"><h2>Para nereye gitti?</h2><ul className="kat-liste">{p.dagilim.map((d) => <li key={d.kategori}><i style={{ background: kat(d.kategori).renk }} />{kat(d.kategori).ad}<span>%{sayi(Math.round((d.tutar_kurus / p.gider_kurus) * 1000) / 10)}</span><b>{tl(d.tutar_kurus)}</b></li>)}</ul></section>
        <SatisHesabi gider={p.gider_kurus} m2={p.m2} />
      </div>}

      <section className="kart">
        <div className="sekme" role="tablist">{SEKMELER.map(([k, ad]) => <button key={k} role="tab" aria-selected={sekme === k} onClick={() => setSekme(k)}>{ad}</button>)}</div>
        <div style={{ paddingTop: '1rem' }}>
          {(sekme === 'harcama' || sekme === 'gelir') && <Hareketler key={sekme} tur={sekme} proje={p.id} ac={setAcik} />}
          {sekme === 'firma' && (p.firmalar.length ? <div className="tablo-kap"><table className="yigin"><thead><tr><th>Firma</th><th className="para-h">Alışveriş</th><th className="para-h">Ödenen</th><th className="para-h">Borcun</th></tr></thead><tbody>{p.firmalar.map((f) => <tr key={f.firma}><td><b>{f.firma}</b><div className="kucuk">{f.adet} kayıt</div></td><td className="para-h genis-h">{tl(f.tutar_kurus)}</td><td className="para-h genis-h">{tl(f.odenen_kurus)}</td><td className={'para-h' + (f.borc_kurus ? ' kotu' : '')}><b>{tl(f.borc_kurus)}</b></td></tr>)}</tbody></table></div> : <p className="bos">Harcama eklerken "Kimden aldın?" kutusunu doldurursan firmalar burada toplanır.</p>)}
          {sekme === 'ay' && <Aylar veri={p.aylik} />}
        </div>
      </section>

      {acik?.t === 'harcama' && <HarcamaFormu projeId={p.id} projeler={[p]} kayit={acik.k} kapat={kapat} />}
      {acik?.t === 'gelir' && <GelirFormu projeId={p.id} projeler={[p]} kayit={acik.k} kapat={kapat} />}
      {acik?.t === 'ode' && <OdemeFormu yol={acik.yol} baslik={acik.baslik} kalan={acik.kalan} kapat={kapat} />}
      {acik?.t === 'duzenle' && <ProjeFormu kayit={p} kapat={kapat} />}
      {acik?.t === 'excel' && <ExcelAktar projeId={p.id} kapat={kapat} />}
      {acik?.t === 'fis' && <FisEkle projeId={p.id} kapat={kapat} />}
      {acik?.t === 'sil' && <Onay baslik="Silinsin mi?" metin={`"${acik.ad}" çöp kutusuna gider. 30 gün içinde geri alabilirsin.`} dugme="Sil" kapat={kapat} yap={async () => { await api.sil(acik.yol); degisti(); bildir('Çöp kutusuna taşındı') }} />}
      {acik?.t === 'insaat-sil' && <Onay baslik={`${p.ad} silinsin mi?`} metin={`İçindeki ${p.harcama_sayisi} harcama da gizlenir. 30 gün içinde çöp kutusundan geri alabilirsin.`} dugme="İnşaatı sil" kapat={kapat} yap={async () => { await api.sil(`/projeler/${p.id}`); git('/'); degisti(); bildir('İnşaat çöp kutusuna taşındı') }} />}
    </>
  )
}

function SatisHesabi({ gider, m2 }: { gider: number; m2: number }) {
  const [alan, setAlan] = useState(m2 ? String(m2) : '')
  const [kar, setKar] = useState('30')
  const [daire, setDaire] = useState('100')
  const a = miktarOku(alan) ?? 0, k = miktarOku(kar), d = miktarOku(daire) ?? 0
  const f = k === null ? null : satisM2(gider, a, k)
  return (
    <section className="kart"><h2>Kaça satmalıyım?</h2><form onSubmit={(e) => e.preventDefault()}>
      <Alan ad="Satacağın toplam alan (m²)">{(o) => <input {...o} inputMode="numeric" value={alan} onChange={(e) => setAlan(e.target.value)} maxLength={9} />}</Alan>
      <div className="iki" style={{ gridTemplateColumns: '1fr 1fr' }}><Alan ad="İstediğin kâr (%)">{(o) => <input {...o} inputMode="decimal" value={kar} onChange={(e) => setKar(e.target.value)} maxLength={5} />}</Alan><Alan ad="Daire (m²)">{(o) => <input {...o} inputMode="numeric" value={daire} onChange={(e) => setDaire(e.target.value)} maxLength={6} />}</Alan></div>
      {f !== null ? <p>Metrekaresini en az <b>{tl(Math.ceil(f / 100) * 100)}</b>, {sayi(d)} m² daireyi <b className="orta" style={{ display: 'block' }}>{tl(Math.ceil((f * d) / 100) * 100)}</b> satmalısın.</p> : <p className="soluk">Satacağın alanı yaz.</p>}
      <p className="kucuk">Şimdiye kadarki harcamaya göre. İnşaat ilerledikçe değişir. Vergi dahil değil.</p>
    </form></section>
  )
}

function Hareketler({ tur, proje, ac }: { tur: 'harcama' | 'gelir'; proje: number; ac: (a: Acik) => void }) {
  const { s } = useBaglam()
  const kat = useKategori()
  const [ara, setAra] = useState(''), [k, setK] = useState(''), [durum, setDurum] = useState(''), [sayfa, setSayfa] = useState(1)
  const h = tur === 'harcama'
  const q = new URLSearchParams({ proje_id: String(proje), sayfa: String(sayfa), ...(ara.trim() ? { ara: ara.trim() } : {}), ...(k ? { [h ? 'kategori' : 'tur']: k } : {}), ...(durum ? { durum } : {}) })
  const { veri, hata, yenile } = useVeri<Liste<Harcama | Gelir>>(`/${h ? 'harcamalar' : 'gelirler'}?${q}`)
  const suz = (f: (v: string) => void) => (e: { target: { value: string } }) => { f(e.target.value); setSayfa(1) }
  const ad = (x: Hareket) => x.aciklama || (h ? kat((x as Harcama).kategori).ad : adi(s.gelir_turleri, (x as Gelir).tur))
  const suzgecli = ara || k || durum
  return (
    <>
      <div className="suzgec"><input type="search" aria-label="Ara" placeholder="Ara" value={ara} onChange={suz(setAra)} maxLength={60} />
        <select aria-label="Tür" value={k} onChange={suz(setK)}><option value="">Hepsi</option>{(h ? s.kategoriler : s.gelir_turleri).map((x) => <option key={x.id} value={x.id}>{x.ad}</option>)}</select>
        <select aria-label="Ödeme durumu" value={durum} onChange={suz(setDurum)}><option value="">Ödenmiş ve ödenmemiş</option><option value="borclu">{h ? 'Borcu kalan' : 'Alacağı kalan'}</option><option value="odendi">{h ? 'Ödenmiş' : 'Alınmış'}</option></select></div>
      {!veri ? <Durum hata={hata} yenile={yenile} /> : !veri.adet ? <div className="bos"><h3>{suzgecli ? 'Bu aramada kayıt yok' : h ? 'Henüz harcama yok' : 'Henüz gelir yok'}</h3>{!suzgecli && <button className="ana" onClick={() => ac({ t: tur })}>{h ? 'İlk harcamayı ekle' : 'İlk geliri ekle'}</button>}</div> : <>
        <div className="tablo-kap"><table className="yigin"><thead><tr><th>Tarih</th><th>{h ? 'Ne alındı' : 'Ne geliri'}</th><th>{h ? 'Firma' : 'Kimden'}</th>{h && <th className="para-h">Miktar</th>}<th className="para-h">Tutar</th><th className="para-h">Kalan</th><th><span className="gizli">İşlem</span></th></tr></thead>
          <tbody>{veri.satirlar.map((x) => { const y = x as Harcama; return (
            <tr key={x.id} className="tikla" onClick={() => ac(h ? { t: 'harcama', k: y } : { t: 'gelir', k: x as Gelir })}>
              <td className="dar genis-h">{gun(x.tarih)}</td>
              <td><button className="yazi" style={{ color: 'inherit', textDecoration: 'none', fontWeight: 600 }}>{ad(x)}</button><div className="kucuk">{h ? kat(y.kategori).ad : adi(s.gelir_turleri, (x as Gelir).tur)}{x.vade && <> · {vadeYazi(x.vade)}</>}</div></td>
              <td className="genis-h">{x.firma}</td>
              {h && <td className="para-h genis-h">{y.miktar ? <>{sayi(y.miktar)} {y.birim}<div className="kucuk">{tl(y.birim_fiyat_kurus!)}</div></> : ''}</td>}
              <td className="para-h"><b>{tl(x.tutar_kurus)}</b></td>
              <td className="para-h">{x.kalan_kurus > 0 && <button className="yazi kotu" onClick={(e) => { e.stopPropagation(); ac({ t: 'ode', yol: h ? `/harcamalar/${x.id}/odeme` : `/gelirler/${x.id}/tahsilat`, baslik: h ? 'Ödeme yap' : 'Tahsilat yaz', kalan: x.kalan_kurus }) }}>{tl(x.kalan_kurus)}</button>}</td>
              <td className="genis-h" style={{ padding: 0 }}><button className="ikon" aria-label={`${ad(x)} sil`} onClick={(e) => { e.stopPropagation(); ac({ t: 'sil', yol: `/${h ? 'harcamalar' : 'gelirler'}/${x.id}`, ad: ad(x) }) }}><Trash2 size={17} /></button></td>
            </tr>) })}</tbody>
          <tfoot><tr><td colSpan={h ? 4 : 3}>{veri.adet} kayıt</td><td className="para-h">{tl(veri.tutar_kurus)}</td><td className="para-h">{tl(veri.tutar_kurus - veri.odenen_kurus)}</td><td className="genis-h" /></tr></tfoot></table></div>
        <Sayfalama sayfa={sayfa} adet={veri.adet} sayfaAdet={veri.sayfa_adet} git={setSayfa} /></>}
    </>
  )
}

function Aylar({ veri }: { veri: ProjeDetay['aylik'] }) {
  if (!veri.length) return <p className="bos">Kayıt ekledikçe aylar burada görünür.</p>
  const tepe = Math.max(...veri.flatMap((a) => [a.gider_kurus, a.gelir_kurus]), 1)
  const ad = (a: string) => new Date(a + '-15').toLocaleDateString('tr-TR', { month: 'short', year: '2-digit' })
  return (
    <><p className="kucuk" style={{ marginBottom: '.8rem' }}><span style={{ color: 'var(--celik)' }}>■</span> Harcama <span className="iyi" style={{ marginLeft: '1rem' }}>■</span> Gelir</p>
      <div className="aylar">{veri.map((a) => <div key={a.ay} title={`${ad(a.ay)}: harcama ${tl(a.gider_kurus)}, gelir ${tl(a.gelir_kurus)}`}><div className="cubuk"><i style={{ height: `${(a.gider_kurus / tepe) * 100}%` }} /><i className="gelir" style={{ height: `${(a.gelir_kurus / tepe) * 100}%` }} /></div>{ad(a.ay)}</div>)}</div>
      <table style={{ marginTop: '1rem' }}><thead><tr><th>Ay</th><th className="para-h">Harcama</th><th className="para-h">Gelir</th></tr></thead><tbody>{[...veri].reverse().map((a) => <tr key={a.ay}><td>{ad(a.ay)}</td><td className="para-h">{tl(a.gider_kurus)}</td><td className="para-h">{tl(a.gelir_kurus)}</td></tr>)}</tbody></table></>
  )
}
