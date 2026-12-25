import { useState } from 'react'
import { useBaglam } from '../baglam'
import { api, type Kullanici } from '../ortak/api'
import { an, gun, tl } from '../ortak/bicim'
import { Alan, Pencere, useBildirim, useForm, useVeri } from '../ortak/parcalar'

const EYLEM: Record<string, string> = {
  kayit: 'Hesap açıldı', giris: 'Giriş yapıldı', giris_hatali: 'Hatalı giriş denemesi', cikis: 'Çıkış yapıldı', sifre_degisti: 'Şifre değişti', sifre_sifirlandi: 'Şifre sıfırlandı', sifre_sifirlama_istendi: 'Şifre sıfırlama istendi',
  eposta_dogrulandi: 'E-posta doğrulandı', oturum_kapatildi: 'Bir cihazın oturumu kapatıldı', oturum_supheli: 'Şüpheli oturum kapatıldı', insaat_eklendi: 'İnşaat eklendi', insaat_silindi: 'İnşaat silindi', insaat_geri_alindi: 'İnşaat geri alındı',
  harcama_silindi: 'Harcama silindi', harcama_geri_alindi: 'Harcama geri alındı', gelir_silindi: 'Gelir silindi', gelir_geri_alindi: 'Gelir geri alındı', excel_aktarildi: "Excel'den aktarıldı", plan_istendi: 'Plan istendi',
  yonetim_plan: 'Planın güncellendi', yonetim_talep_onaylandi: 'Plan talebin onaylandı', yonetim_talep_reddedildi: 'Plan talebin reddedildi', yonetim_oturum_kapatti: 'Oturumların kapatıldı', yonetim_aktif: 'Hesap açıldı', yonetim_askida: 'Hesap askıya alındı', iki_adim_acildi: 'İki adımlı doğrulama açıldı',
}
const CIHAZ: Record<string, string> = { web: 'Web sitesi', mobil: 'Telefon uygulaması', masaustu: 'Masaüstü uygulaması', yonetim: 'Yönetim paneli' }

export function Hesap({ cikis }: { cikis: () => void }) {
  return <><h1>Hesabım</h1><Dogrulama /><Planlar /><div className="sutunlu" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(min(100%, 340px), 1fr))' }}><Profil /><SifreKarti /></div><Oturumlar /><Gecmis /><Kapanis cikis={cikis} /></>
}
function Dogrulama() {
  const { ben, setBen } = useBaglam()
  const bildir = useBildirim()
  const [kod, setKod] = useState('')
  const yolla = useForm(async () => { await api.ekle('/hesap/dogrulama-gonder'); bildir('Kod e-postana gönderildi') })
  const f = useForm(async () => { setBen(await api.ekle<Kullanici>('/hesap/dogrula', { kod })); bildir('E-postan doğrulandı') })
  if (ben.dogrulandi) return null
  return <section className="kart"><h2>E-postanı doğrula</h2><p style={{ marginBottom: '1rem' }}>{ben.eposta} adresine 6 haneli kod gönderdik. Şifreni unutursan hesabını bu adresle geri alırsın.</p>
    <form className="hizli" onSubmit={f.gonder}><Alan ad="Kod" hata={f.hata || yolla.hata}>{(o) => <input {...o} inputMode="numeric" autoComplete="one-time-code" value={kod} onChange={(e) => setKod(e.target.value)} maxLength={6} pattern="[0-9]{6}" required />}</Alan><button className="ana" disabled={f.bekle}>Doğrula</button><button type="button" onClick={() => yolla.gonder()} disabled={yolla.bekle}>Yeni kod</button></form></section>
}
function Planlar() {
  const { ben, s } = useBaglam()
  const bildir = useBildirim()
  const [yil, setYil] = useState(true)
  const talep = useVeri<{ plan: string; donem: string; durum: string; notu: string } | null>('/plan-talebi')
  const [sec, setSec] = useState('')
  const f = useForm(async () => { const c = await api.ekle<{ mesaj: string }>('/plan-talebi', { plan: sec, donem: yil ? 'yil' : 'ay' }); talep.yenile(); bildir(c.mesaj); setSec('') })
  const secilen = s.planlar.find((p) => p.id === sec)
  const t = talep.veri
  return (
    <section className="kart" id="plan"><h2>Planın</h2>
      <p style={{ marginBottom: '1rem' }}>Şu an <b>{ben.plan.ad}</b> planındasın.{ben.plan.bitis && ` ${gun(ben.plan.bitis)} tarihine kadar${ben.plan.deneme ? ' ücretsiz deniyorsun.' : ' geçerli.'}`}{ben.plan.deneme && ' Süre bitince para alınmaz, kayıtların silinmez.'}</p>
      {t?.durum === 'bekliyor' && <p className="uyari" style={{ marginBottom: '1rem' }}>{s.planlar.find((p) => p.id === t.plan)?.ad} planı talebin bize ulaştı. Ödeme bilgisini e-posta ile göndereceğiz.</p>}
      {t?.durum === 'reddedildi' && t.notu && <p className="uyari" style={{ marginBottom: '1rem' }}>Son talebin onaylanmadı: {t.notu}</p>}
      <fieldset className="secim" style={{ marginBottom: '1rem' }}><legend>Ödeme</legend><label><input type="radio" name="donem" checked={yil} onChange={() => setYil(true)} />Yıllık, 2 ay bedava</label><label><input type="radio" name="donem" checked={!yil} onChange={() => setYil(false)} />Aylık</label></fieldset>
      <div className="planlar">{s.planlar.map((p) => <div key={p.id} className={'plan' + (p.id === ben.plan.id ? ' secili' : '')}><h3>{p.ad}</h3><div className="orta">{p.ay_kurus ? tl(yil ? p.yil_kurus : p.ay_kurus) : 'Ücretsiz'}{p.ay_kurus > 0 && <span className="kucuk"> / {yil ? 'yıl' : 'ay'}</span>}</div><ul>{p.ozellikler.map((o) => <li key={o}>{o}</li>)}</ul>{p.ay_kurus > 0 && (p.id !== ben.plan.id || ben.plan.deneme) && <button className="ana" onClick={() => setSec(p.id)}>{p.ad} planını iste</button>}</div>)}</div>
      {secilen && <Pencere baslik={`${secilen.ad} planı`} kapat={() => setSec('')}><form onSubmit={f.gonder}><p>{yil ? 'Yıllık' : 'Aylık'} {tl(yil ? secilen.yil_kurus : secilen.ay_kurus)}. Şimdi ödeme alınmaz. Talebin bize gelir, ödeme bilgisini {ben.eposta} adresine göndeririz.</p>{f.hata && <p className="uyari kotu">{f.hata}</p>}<div className="dugmeler"><button type="button" onClick={() => setSec('')}>Vazgeç</button><button className="ana" disabled={f.bekle}>Talep gönder</button></div></form></Pencere>}
    </section>
  )
}
function Profil() {
  const { ben, setBen } = useBaglam()
  const bildir = useBildirim()
  const [f, setF] = useState({ ad: ben.ad, firma: ben.firma, telefon: ben.telefon })
  const { gonder, bekle, hata, alanlar } = useForm(async () => { setBen(await api.duzelt<Kullanici>('/hesap/ben', f)); bildir('Bilgilerin kaydedildi') })
  return <section className="kart"><h2>Bilgilerin</h2><form onSubmit={gonder}>
    <Alan ad="Adın soyadın" hata={alanlar.ad}>{(o) => <input {...o} value={f.ad} onChange={(e) => setF({ ...f, ad: e.target.value })} required minLength={2} maxLength={80} />}</Alan>
    <Alan ad="Firma adın" hata={alanlar.firma} ipucu="PDF raporda görünür">{(o) => <input {...o} value={f.firma} onChange={(e) => setF({ ...f, firma: e.target.value })} maxLength={120} />}</Alan>
    <Alan ad="Telefon" hata={alanlar.telefon}>{(o) => <input {...o} type="tel" value={f.telefon} onChange={(e) => setF({ ...f, telefon: e.target.value })} maxLength={20} />}</Alan>
    {hata && <p className="uyari kotu" role="alert">{hata}</p>}<div className="dugmeler"><button className="ana" disabled={bekle}>Kaydet</button></div></form></section>
}
function SifreKarti() {
  const bildir = useBildirim()
  const [f, setF] = useState({ eski: '', yeni: '' })
  const { gonder, bekle, hata, alanlar } = useForm(async () => { await api.ekle('/hesap/sifre', f); setF({ eski: '', yeni: '' }); bildir('Şifren değişti, diğer cihazlar çıkış yaptı') })
  return <section className="kart"><h2>Şifre</h2><form onSubmit={gonder}>
    <Alan ad="Şimdiki şifren" hata={alanlar.eski}>{(o) => <input {...o} type="password" autoComplete="current-password" value={f.eski} onChange={(e) => setF({ ...f, eski: e.target.value })} required maxLength={128} />}</Alan>
    <Alan ad="Yeni şifren" hata={alanlar.yeni} ipucu="En az 8 karakter, harf ve rakam">{(o) => <input {...o} type="password" autoComplete="new-password" value={f.yeni} onChange={(e) => setF({ ...f, yeni: e.target.value })} required maxLength={128} />}</Alan>
    {hata && <p className="uyari kotu" role="alert">{hata}</p>}<div className="dugmeler"><button className="ana" disabled={bekle}>Şifreyi değiştir</button></div></form></section>
}
function Oturumlar() {
  const v = useVeri<{ id: string; istemci: string; cihaz: string; ip: string; son_kullanim: string; bu: boolean }[]>('/hesap/oturumlar')
  const bildir = useBildirim()
  return <section className="kart"><h2>Giriş yaptığın cihazlar</h2><ul className="satirlar">{v.veri?.map((o) => <li key={o.id}><div className="orta-kisim"><b>{CIHAZ[o.istemci]}</b> {o.bu && <span className="rozet iyi">Bu cihaz</span>}<div className="kucuk">{tarayici(o.cihaz)} · {o.ip} · {an(o.son_kullanim)}</div></div>{!o.bu && <button onClick={() => api.sil(`/hesap/oturumlar/${o.id}`).then(() => { v.yenile(); bildir('Oturum kapatıldı') }, (h) => bildir(h.message))}>Çıkış yaptır</button>}</li>)}</ul></section>
}
function tarayici(u: string) {
  const t = u.match(/(Edg|OPR|Firefox|Chrome|Safari)\//)?.[1], s = u.match(/Windows|Android|iPhone|iPad|Mac OS X|Linux/)?.[0]
  return t ? `${{ Edg: 'Edge', OPR: 'Opera' }[t] ?? t}${s ? ', ' + s : ''}` : u.slice(0, 40) || 'Bilinmeyen cihaz'
}
function Gecmis() {
  const [acik, setAcik] = useState(false)
  const { veri } = useVeri<{ id: number; eylem: string; ayrinti: string; ip: string; zaman: string }[]>(acik ? '/gecmis' : null)
  return <section className="kart"><div className="ust"><h2>İşlem geçmişi</h2><button onClick={() => setAcik(!acik)}>{acik ? 'Gizle' : 'Göster'}</button></div>{veri && <ul className="satirlar" style={{ marginTop: '.6rem' }}>{veri.map((g) => <li key={g.id}><div className="orta-kisim"><b>{EYLEM[g.eylem] ?? g.eylem}</b>{g.ayrinti && !['web', 'mobil', 'masaustu'].includes(g.ayrinti) && `: ${g.ayrinti}`}</div><span className="kucuk">{an(g.zaman)}</span></li>)}</ul>}</section>
}
function Kapanis({ cikis }: { cikis: () => void }) {
  const { setBen } = useBaglam()
  const [ac, setAc] = useState(false)
  const [sifre, setSifre] = useState('')
  const f = useForm(async () => { await api.ekle('/hesap/sil', { sifre }); setBen(null) })
  return <section className="dugmeler sol"><button onClick={cikis}>Çıkış yap</button><button className="yazi kotu" onClick={() => setAc(true)}>Hesabımı sil</button>
    {ac && <Pencere baslik="Hesabın silinsin mi?" kapat={() => setAc(false)}><form onSubmit={f.gonder}><p>Bütün inşaatların, harcamaların ve gelirlerin hemen silinir. <b>Geri alınamaz.</b> İstersen önce Excel raporunu indir.</p><Alan ad="Onaylamak için şifreni yaz" hata={f.hata}>{(o) => <input {...o} type="password" autoComplete="current-password" value={sifre} onChange={(e) => setSifre(e.target.value)} required maxLength={128} />}</Alan><div className="dugmeler"><button type="button" onClick={() => setAc(false)}>Vazgeç</button><button className="tehlike" disabled={f.bekle}>Hesabımı sil</button></div></form></Pencere>}</section>
}
