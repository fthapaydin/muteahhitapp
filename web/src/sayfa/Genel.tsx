import { Plus } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useBaglam, useKategori, adi } from '../baglam'
import { HarcamaFormu, OdemeFormu, ProjeFormu } from '../formlar'
import { Kesit } from '../Kesit'
import { tl, vadeYazi } from '../ortak/bicim'
import { Durum, useVeri } from '../ortak/parcalar'
import type { Ozet, Yaklasan } from '../tipler'

export function Genel() {
  const git = useNavigate()
  const { ben } = useBaglam()
  const { veri, hata, yenile } = useVeri<Ozet>('/ozet')
  const duyurular = useVeri<{ id: number; baslik: string; metin: string }[]>('/duyurular').veri
  const [pencere, setPencere] = useState<'insaat' | 'harcama' | Yaklasan | null>(null)
  if (!veri) return <Durum hata={hata} yenile={yenile} />
  const { toplam: t, projeler, yaklasan } = veri
  return (
    <>
      <div className="ust"><h1>Merhaba {ben.ad.split(' ')[0]}</h1>
        <div className="dugmeler"><button onClick={() => setPencere('insaat')}>İnşaat ekle</button>{projeler.length > 0 && <button className="ana" onClick={() => setPencere('harcama')}><Plus size={18} />Harcama ekle</button>}</div></div>
      {duyurular?.map((d) => <p key={d.id} className="uyari"><b>{d.baslik}.</b> {d.metin}</p>)}
      {projeler.length === 0 ? <div className="kart bos"><div style={{ width: 170 }}><Kesit katlar={[]} butce={0} etiket="Boş arsa" /></div><h2>Önce inşaatını ekle</h2><p>Adını yazman yeter. Sonra demiri, betonu, ustayı bu inşaata yazarsın.</p><button className="ana" onClick={() => setPencere('insaat')}>İlk inşaatını ekle</button></div> : <>
        <section className="kart"><div className="serit">
          <div><span>Toplam harcadığın</span><b className="buyuk">{tl(t.gider_kurus)}</b></div>
          <div><span>Vereceğin</span><b className={'orta' + (t.borc_kurus ? ' kotu' : '')}>{tl(t.borc_kurus)}</b></div>
          <div><span>Alacağın</span><b className="orta">{tl(t.alacak_kurus)}</b></div>
          {t.gelir_kurus > 0 && <div><span>{t.kar_kurus < 0 ? 'Şu an ekside' : 'Şu ana kadarki kâr'}</span><b className={'orta ' + (t.kar_kurus < 0 ? 'kotu' : 'iyi')}>{tl(t.kar_kurus)}</b></div>}
        </div></section>
        <section className="izgara">{projeler.map((p) => <InsaatKarti key={p.id} p={p} />)}</section>
        {yaklasan.length > 0 && <section className="kart"><h2>Verecekler ve alacaklar</h2><ul className="satirlar">{yaklasan.map((y) => <YaklasanSatir key={y.yon + y.id} y={y} ode={() => setPencere(y)} />)}</ul></section>}
      </>}
      {pencere === 'insaat' && <ProjeFormu kapat={() => setPencere(null)} eklendi={(id) => git(`/insaat/${id}`)} />}
      {pencere === 'harcama' && <HarcamaFormu projeler={projeler} kapat={() => setPencere(null)} />}
      {pencere && typeof pencere === 'object' && <OdemeFormu yol={pencere.yon === 'borc' ? `/harcamalar/${pencere.id}/odeme` : `/gelirler/${pencere.id}/tahsilat`} baslik={pencere.yon === 'borc' ? 'Ödeme yap' : 'Tahsilat yaz'} kalan={pencere.kalan_kurus} kapat={() => setPencere(null)} />}
    </>
  )
}

function InsaatKarti({ p }: { p: Ozet['projeler'][number] }) {
  const { s } = useBaglam()
  const kat = useKategori()
  const yuzde = p.butce_kurus ? Math.round((p.gider_kurus / p.butce_kurus) * 100) : null
  return (
    <Link to={`/insaat/${p.id}`} className="kart insaat-kart">
      <Kesit katlar={p.dagilim.map((d) => ({ ad: kat(d.kategori).ad, renk: kat(d.kategori).renk, tutar: d.tutar_kurus }))} butce={p.butce_kurus} />
      <div><h3>{p.ad}</h3><p className="kucuk">{adi(s.proje_turleri, p.tur)} {p.durum === 'bitti' && <span className="rozet iyi">Bitti</span>}</p>
        <dl><dt>Harcanan</dt><dd>{tl(p.gider_kurus, true)}</dd>{p.m2_kurus !== null && <><dt>1 m²</dt><dd>{tl(p.m2_kurus)}</dd></>}{p.borc_kurus > 0 && <><dt>Borç</dt><dd className="kotu">{tl(p.borc_kurus, true)}</dd></>}{yuzde !== null && <><dt>Bütçenin</dt><dd className={yuzde > 100 ? 'kotu' : ''}>%{yuzde}</dd></>}</dl></div>
    </Link>
  )
}
function YaklasanSatir({ y, ode }: { y: Yaklasan; ode: () => void }) {
  const kat = useKategori()
  return (
    <li><span className={'rozet ' + (y.gecikti ? 'kotu' : y.yon === 'alacak' ? 'iyi' : '')}>{y.vade ? vadeYazi(y.vade) : 'Günü yok'}</span>
      <div className="orta-kisim"><b>{y.firma || y.aciklama || (y.yon === 'borc' ? kat(y.tur).ad : 'Gelir')}</b><div className="kucuk">{y.yon === 'borc' ? kat(y.tur).ad : 'Alacak'} · {y.proje}</div></div>
      <b className={y.yon === 'alacak' ? 'iyi' : ''}>{y.yon === 'alacak' ? '+' : ''}{tl(y.kalan_kurus)}</b><button onClick={ode}>{y.yon === 'borc' ? 'Öde' : 'Aldım'}</button></li>
  )
}
