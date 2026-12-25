import { Bell, ClipboardList, LayoutDashboard, LogOut, Receipt, ShieldCheck, Users } from 'lucide-react'
import { StrictMode, useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, ApiHata, kur, yenile, type Kullanici } from '../ortak/api'
import { an, bugun, gun, tl } from '../ortak/bicim'
import { Alan, Bildirimler, degisti, Durum, Logo, Onay, Pencere, Sayfalama, useBildirim, useForm, useVeri } from '../ortak/parcalar'
import '../ortak/stil.css'

const PLAN: Record<string, string> = { ucretsiz: 'Başlangıç', usta: 'Usta', firma: 'Firma' }
const EYLEMLER = ['kayit', 'giris', 'giris_hatali', 'cikis', 'oturum_supheli', 'oturum_kapatildi', 'sifre_degisti', 'sifre_sifirlandi', 'sifre_sifirlama_istendi', 'eposta_dogrulandi', 'iki_adim_acildi', 'insaat_eklendi', 'insaat_silindi', 'harcama_silindi', 'gelir_silindi', 'excel_aktarildi', 'plan_istendi', 'hesap_silindi', 'yonetim_plan', 'yonetim_askida', 'yonetim_aktif', 'yonetim_oturum_kapatti', 'yonetim_talep_onaylandi', 'yonetim_talep_reddedildi', 'yonetim_duyuru']
const yazi = (e: string) => { const y = e.replace(/_/g, ' ').replace('giris', 'giriş').replace('hatali', 'hatalı').replace('cikis', 'çıkış').replace('kayit', 'kayıt').replace('sifre', 'şifre').replace('degisti', 'değişti').replace('sifirlama', 'sıfırlama').replace('sifirlandi', 'sıfırlandı').replace('insaat', 'inşaat').replace('supheli', 'şüpheli').replace('kapatildi', 'kapatıldı').replace('kapatti', 'kapattı').replace('dogrulandi', 'doğrulandı').replace('acildi', 'açıldı').replace('adim', 'adım').replace('aktarildi', 'aktarıldı').replace('onaylandi', 'onaylandı').replace('yonetim', 'yönetim:').replace('askida', 'askıya aldı').replace('aktif', 'açtı'); return y[0].toLocaleUpperCase('tr') + y.slice(1) }

interface Satir { id: number; ad: string; eposta: string; telefon: string; firma: string; rol: string; durum: 'aktif' | 'askida'; dogrulandi: boolean; plan: string; etkin_plan: string; plan_bitis: string | null; deneme: boolean; olusturma: string; son_giris: string | null; insaat: number; kayit: number }
interface Liste<T> { satirlar: T[]; adet: number; sayfa: number; sayfa_adet: number }

const SAYFALAR = [['ozet', 'Özet', LayoutDashboard], ['kullanicilar', 'Kullanıcılar', Users], ['talepler', 'Plan talepleri', Receipt], ['kayitlar', 'İşlem kayıtları', ClipboardList], ['duyurular', 'Duyurular', Bell], ['guvenlik', 'Güvenlik', ShieldCheck]] as const
type Sayfa = (typeof SAYFALAR)[number][0]

function Panel() {
  const [ben, setBen] = useState<Kullanici | null | undefined>(undefined)
  const [hata, setHata] = useState<ApiHata>()
  const [sayfa, setSayfa] = useState<Sayfa>(() => (SAYFALAR.find(([k]) => k === location.hash.slice(1))?.[0] ?? 'ozet'))
  const dene = useCallback(() => { setHata(undefined); yenile().then((o) => setBen(o?.kullanici ?? null), setHata) }, [])
  useEffect(() => { kur('yonetim', () => setBen(null)); dene() }, [dene])
  useEffect(() => { const f = () => setSayfa(SAYFALAR.find(([k]) => k === location.hash.slice(1))?.[0] ?? 'ozet'); addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }, [])
  if (hata) return <main><Durum hata={hata} yenile={dene} /></main>
  if (ben === undefined) return <main><Durum yenile={dene} /></main>
  if (!ben) return <Giris oldu={setBen} />
  return (
    <div className="kabuk"><aside className="yan"><Logo alt="Yönetim" /><nav aria-label="Menü">{SAYFALAR.map(([k, ad, I]) => <a key={k} href={'#' + k} className={sayfa === k ? 'active' : ''}><I size={20} />{ad}</a>)}</nav>
      <nav className="yan-alt"><button onClick={() => api.cikis().catch(() => {}).finally(() => setBen(null))}><LogOut size={20} />Çıkış yap</button></nav></aside>
      <main>{!ben.iki_adim && sayfa !== 'guvenlik' && <p className="uyari">İki adımlı doğrulama kapalı. Bu panel bütün müşterileri yönetir, <a href="#guvenlik">hemen aç</a>.</p>}
        {{ ozet: <Ozet />, kullanicilar: <Kullanicilar />, talepler: <Talepler />, kayitlar: <Kayitlar />, duyurular: <Duyurular />, guvenlik: <Guvenlik ben={ben} setBen={setBen} /> }[sayfa]}</main></div>
  )
}

function Giris({ oldu }: { oldu: (k: Kullanici) => void }) {
  const [f, setF] = useState({ eposta: '', sifre: '', kod: '' })
  const [kodlu, setKodlu] = useState(false)
  const { gonder, bekle, hata } = useForm(async () => {
    try { oldu(await api.oturumAc('/hesap/giris', { eposta: f.eposta, sifre: f.sifre, ...(kodlu ? { kod: f.kod } : {}) })) } catch (h) {
      if (h instanceof ApiHata && h.kod === 'kod_gerekli') setKodlu(true)
      throw h
    }
  })
  return <div className="giris-sag" style={{ minHeight: '100dvh', background: 'var(--beton)' }}><div className="kart"><Logo alt="Yönetim" /><form onSubmit={gonder}>
    <Alan ad="E-posta">{(o) => <input {...o} type="email" autoComplete="username" value={f.eposta} onChange={(e) => setF({ ...f, eposta: e.target.value })} required />}</Alan>
    <Alan ad="Şifre">{(o) => <input {...o} type="password" autoComplete="current-password" value={f.sifre} onChange={(e) => setF({ ...f, sifre: e.target.value })} required maxLength={128} />}</Alan>
    {kodlu && <Alan ad="Doğrulama uygulamasındaki kod">{(o) => <input {...o} inputMode="numeric" autoComplete="one-time-code" value={f.kod} onChange={(e) => setF({ ...f, kod: e.target.value })} pattern="[0-9]{6}" maxLength={6} required autoFocus />}</Alan>}
    {hata && <p className="uyari kotu" role="alert">{hata}</p>}<button className="ana" disabled={bekle}>Giriş yap</button></form></div></div>
}

interface OzetV { kullanici: number; yeni_7: number; aktif_7: number; deneme: number; odeyen: number; aylik_gelir_kurus: number; askida: number; bekleyen_talep: number; insaat: number; harcama: number; hatali_giris_24: number; supheli_24: number; fis: { adet: number; dolar: number; durum: string }; kayit_gunluk: { gun: string; adet: number }[] }
function Ozet() {
  const { veri: o, hata, yenile } = useVeri<OzetV>('/yonetim/ozet')
  if (!o) return <Durum hata={hata} yenile={yenile} />
  const tepe = Math.max(...o.kayit_gunluk.map((g) => g.adet), 1)
  return (
    <><h1>Özet</h1>
      <section className="kart"><div className="serit">
        <div><span>Aylık gelir</span><b className="buyuk">{tl(o.aylik_gelir_kurus)}</b></div><div><span>Ödeyen</span><b className="orta">{o.odeyen}</b></div><div><span>Deneyen</span><b className="orta">{o.deneme}</b></div><div><span>Bekleyen talep</span><b className="orta">{o.bekleyen_talep ? <a href="#talepler">{o.bekleyen_talep}</a> : 0}</b></div></div>
        <p className="kucuk" style={{ marginTop: '.8rem' }}>Yıllık ödeyenler de aylık fiyattan sayılır.</p></section>
      <section className="kart"><h2>Son 30 günde hesap açanlar</h2><div className="aylar" style={{ gridAutoColumns: 'minmax(12px, 1fr)', gap: 3, height: 150 }}>{o.kayit_gunluk.map((g, i) => <div key={g.gun} title={`${gun(g.gun)}: ${g.adet}`}><div className="cubuk"><i style={{ width: '100%', height: `${(g.adet / tepe) * 100}%`, background: 'var(--turuncu)' }} /></div><span style={{ whiteSpace: 'nowrap', overflow: 'visible', width: 0 }}>{i % 7 === 0 ? gun(g.gun) : '\u00a0'}</span></div>)}</div></section>
      <div className="izgara"><section className="kart"><h3>Kullanıcılar</h3><Sayilar l={[['Toplam', o.kullanici], ['Son 7 günde açılan', o.yeni_7], ['Son 7 günde kullanan', o.aktif_7], ['Askıda', o.askida]]} /></section>
        <section className="kart"><h3>Kayıtlar</h3><Sayilar l={[['İnşaat', o.insaat], ['Harcama', o.harcama]]} /></section>
        <section className="kart"><h3>Son 24 saat güvenlik</h3><Sayilar l={[['Hatalı giriş', o.hatali_giris_24], ['Kapatılan şüpheli oturum', o.supheli_24]]} /></section>
        <section className="kart"><h3>Bu ay fiş okuma</h3><Sayilar l={[['Yüklenen fiş', o.fis.adet]]} /><p className="kucuk">Yapay zekâ gideri yaklaşık {o.fis.dolar.toLocaleString('tr-TR')} dolar.{o.fis.durum !== 'acik' && ' Fiş okuma şu an gerçek yapay zekâya bağlı değil.'}</p></section></div></>
  )
}
const Sayilar = ({ l }: { l: [string, number][] }) => <ul className="satirlar">{l.map(([a, n]) => <li key={a}><span className="orta-kisim">{a}</span><b>{n.toLocaleString('tr-TR')}</b></li>)}</ul>

function Kullanicilar() {
  const [ara, setAra] = useState(''), [durum, setDurum] = useState(''), [plan, setPlan] = useState(''), [sayfa, setSayfa] = useState(1), [sec, setSec] = useState<Satir | null>(null)
  const q = new URLSearchParams({ sayfa: String(sayfa), ...(ara.trim() ? { ara: ara.trim() } : {}), ...(durum ? { durum } : {}), ...(plan ? { plan } : {}) })
  const { veri, hata, yenile } = useVeri<Liste<Satir>>(`/yonetim/kullanicilar?${q}`)
  const suz = (f: (v: string) => void) => (e: { target: { value: string } }) => { f(e.target.value); setSayfa(1) }
  return (
    <><h1>Kullanıcılar</h1><section className="kart">
      <div className="suzgec"><input type="search" aria-label="Ara" placeholder="Ad, e-posta, firma, telefon" value={ara} onChange={suz(setAra)} maxLength={80} /><select aria-label="Durum" value={durum} onChange={suz(setDurum)}><option value="">Bütün durumlar</option><option value="aktif">Aktif</option><option value="askida">Askıda</option></select><select aria-label="Plan" value={plan} onChange={suz(setPlan)}><option value="">Bütün planlar</option>{Object.entries(PLAN).map(([k, a]) => <option key={k} value={k}>{a}</option>)}</select></div>
      {!veri ? <Durum hata={hata} yenile={yenile} /> : !veri.adet ? <p className="bos">Bu aramada kullanıcı yok.</p> : <><div className="tablo-kap"><table><thead><tr><th>Kullanıcı</th><th>Plan</th><th>İnşaat</th><th>Kayıt</th><th>Hesap açma</th><th>Son giriş</th><th>Durum</th></tr></thead>
        <tbody>{veri.satirlar.map((k) => <tr key={k.id} className={k.rol === 'yonetici' ? '' : 'tikla'} onClick={() => k.rol !== 'yonetici' && setSec(k)}><td>{k.rol === 'yonetici' ? <b>{k.ad}</b> : <button className="yazi" style={{ color: 'inherit', fontWeight: 600 }}>{k.ad}</button>}<div className="kucuk">{k.eposta}{!k.dogrulandi && ' (doğrulanmamış)'}</div></td><td className="dar">{k.rol === 'yonetici' ? <span className="rozet sicak">Yönetici</span> : <>{PLAN[k.etkin_plan]}{k.deneme && k.etkin_plan !== 'ucretsiz' && <span className="rozet"> deneme</span>}{k.plan_bitis && <div className="kucuk">{gun(k.plan_bitis)}</div>}</>}</td><td>{k.insaat}</td><td>{k.kayit}</td><td className="dar">{gun(k.olusturma)}</td><td className="dar">{k.son_giris ? an(k.son_giris) : ''}</td><td><span className={'rozet ' + (k.durum === 'aktif' ? 'iyi' : 'kotu')}>{k.durum === 'aktif' ? 'Aktif' : 'Askıda'}</span></td></tr>)}</tbody></table></div><Sayfalama sayfa={sayfa} adet={veri.adet} sayfaAdet={veri.sayfa_adet} git={setSayfa} /></>}
    </section>{sec && <KullaniciPenceresi k={sec} kapat={() => setSec(null)} />}</>
  )
}
function KullaniciPenceresi({ k, kapat }: { k: Satir; kapat: () => void }) {
  const bildir = useBildirim()
  const [plan, setPlan] = useState(k.plan), [bitis, setBitis] = useState(k.plan_bitis ?? '')
  const [onay, setOnay] = useState<'durum' | 'oturum' | null>(null)
  const f = useForm(async () => { await api.duzelt(`/yonetim/kullanicilar/${k.id}`, { plan, plan_bitis: plan === 'ucretsiz' ? null : bitis || null }); degisti(); bildir('Plan kaydedildi'); kapat() })
  const askida = k.durum === 'askida'
  if (onay === 'durum') return <Onay baslik={askida ? 'Hesap açılsın mı?' : 'Hesap askıya alınsın mı?'} metin={askida ? `${k.ad} yeniden giriş yapabilir.` : `${k.ad} bütün cihazlarda çıkış yapar ve giriş yapamaz. Kayıtları silinmez.`} dugme={askida ? 'Hesabı aç' : 'Askıya al'} kapat={() => setOnay(null)} yap={async () => { await api.duzelt(`/yonetim/kullanicilar/${k.id}`, { durum: askida ? 'aktif' : 'askida' }); degisti(); bildir(askida ? 'Hesap açıldı' : 'Hesap askıya alındı'); kapat() }} />
  if (onay === 'oturum') return <Onay baslik="Bütün oturumlar kapansın mı?" metin={`${k.ad} her cihazda yeniden giriş yapmak zorunda kalır.`} dugme="Oturumları kapat" kapat={() => setOnay(null)} yap={async () => { await api.ekle(`/yonetim/kullanicilar/${k.id}/oturumlari-kapat`); bildir('Oturumlar kapatıldı') }} />
  return <Pencere baslik={k.ad} kapat={kapat}><Sayilar l={[['İnşaat', k.insaat], ['Harcama ve gelir kaydı', k.kayit]]} /><p>{k.eposta}{k.telefon && `, ${k.telefon}`}{k.firma && `, ${k.firma}`}</p>
    <form onSubmit={f.gonder}><div className="iki"><Alan ad="Plan">{(o) => <select {...o} value={plan} onChange={(e) => setPlan(e.target.value)}>{Object.entries(PLAN).map(([a, b]) => <option key={a} value={a}>{b}</option>)}</select>}</Alan>{plan !== 'ucretsiz' && <Alan ad="Bitiş" ipucu="Boş bırakırsan süresiz olur" hata={f.alanlar.plan_bitis}>{(o) => <input {...o} type="date" min={bugun()} value={bitis} onChange={(e) => setBitis(e.target.value)} />}</Alan>}</div>{f.hata && <p className="uyari kotu">{f.hata}</p>}
      <div className="dugmeler"><button type="button" onClick={() => setOnay('oturum')}>Oturumlarını kapat</button><button type="button" className={askida ? '' : 'tehlike'} onClick={() => setOnay('durum')}>{askida ? 'Hesabı aç' : 'Askıya al'}</button><button className="ana" disabled={f.bekle}>Planı kaydet</button></div></form></Pencere>
}

interface Talep { id: number; plan: string; donem: string; durum: string; notu: string; zaman: string; ad: string; eposta: string; telefon: string }
function Talepler() {
  const { veri, hata, yenile } = useVeri<Talep[]>('/yonetim/talepler')
  const bildir = useBildirim()
  const [sec, setSec] = useState<[Talep, 'onaylandi' | 'reddedildi'] | null>(null)
  const [notu, setNotu] = useState('')
  const f = useForm(async () => { await api.duzelt(`/yonetim/talepler/${sec![0].id}`, { durum: sec![1], notu }); degisti(); bildir('Talep işlendi'); setSec(null); setNotu('') })
  return <><div><h1>Plan talepleri</h1><p className="soluk">Parası hesabına geçen talebi onayla. Plan süresi kendiliğinden başlar.</p></div><section className="kart">{!veri ? <Durum hata={hata} yenile={yenile} /> : !veri.length ? <p className="bos">Henüz talep yok.</p> : <ul className="satirlar">{veri.map((t) => <li key={t.id}><div className="orta-kisim"><b>{t.ad}</b> {PLAN[t.plan]}, {t.donem === 'yil' ? 'yıllık' : 'aylık'}<div className="kucuk">{t.eposta}{t.telefon && `, ${t.telefon}`} · {an(t.zaman)}{t.notu && ` · ${t.notu}`}</div></div>{t.durum === 'bekliyor' ? <><button onClick={() => setSec([t, 'reddedildi'])}>Reddet</button><button className="ana" onClick={() => setSec([t, 'onaylandi'])}>Onayla</button></> : <span className={'rozet ' + (t.durum === 'onaylandi' ? 'iyi' : '')}>{t.durum === 'onaylandi' ? 'Onaylandı' : 'Reddedildi'}</span>}</li>)}</ul>}</section>
    {sec && <Pencere baslik={sec[1] === 'onaylandi' ? 'Talep onaylansın mı?' : 'Talep reddedilsin mi?'} kapat={() => setSec(null)}><form onSubmit={f.gonder}><p>{sec[0].ad}: {PLAN[sec[0].plan]}, {sec[0].donem === 'yil' ? '365' : '30'} gün.</p><Alan ad="Not" ipucu={sec[1] === 'reddedildi' ? 'Müşteri bunu görür' : 'Örnek: havale tarihi'}>{(o) => <input {...o} value={notu} onChange={(e) => setNotu(e.target.value)} maxLength={300} />}</Alan>{f.hata && <p className="uyari kotu">{f.hata}</p>}<div className="dugmeler"><button type="button" onClick={() => setSec(null)}>Vazgeç</button><button className="ana" disabled={f.bekle}>{sec[1] === 'onaylandi' ? 'Onayla' : 'Reddet'}</button></div></form></Pencere>}</>
}

function Kayitlar() {
  const [eylem, setEylem] = useState(''), [sayfa, setSayfa] = useState(1)
  const { veri, hata, yenile } = useVeri<Liste<{ id: number; eposta: string | null; kullanici_id: number | null; eylem: string; ayrinti: string; ip: string; zaman: string; yonetici: boolean }>>(`/yonetim/kayitlar?sayfa=${sayfa}&eylem=${eylem}`)
  return <><h1>İşlem kayıtları</h1><section className="kart"><div className="suzgec"><select aria-label="İşlem" value={eylem} onChange={(e) => { setEylem(e.target.value); setSayfa(1) }}><option value="">Bütün işlemler</option>{EYLEMLER.map((e) => <option key={e} value={e}>{yazi(e)}</option>)}</select></div>
    {!veri ? <Durum hata={hata} yenile={yenile} /> : !veri.adet ? <p className="bos">Bu türde kayıt yok.</p> : <><div className="tablo-kap"><table><thead><tr><th>Zaman</th><th>İşlem</th><th>Kullanıcı</th><th>Ayrıntı</th><th>IP</th></tr></thead><tbody>{veri.satirlar.map((k) => <tr key={k.id}><td className="dar">{an(k.zaman)}</td><td>{yazi(k.eylem)} {k.yonetici && k.kullanici_id && <span className="rozet sicak">yönetici yaptı</span>}</td><td>{k.eposta ?? (k.kullanici_id ? 'Silinmiş hesap' : '')}</td><td>{k.ayrinti}</td><td className="dar">{k.ip}</td></tr>)}</tbody></table></div><Sayfalama sayfa={sayfa} adet={veri.adet} sayfaAdet={veri.sayfa_adet} git={setSayfa} /></>}</section></>
}

interface DuyuruV { id: number; baslik: string; metin: string; yayinda: boolean; zaman: string }
function Duyurular() {
  const { veri, hata, yenile } = useVeri<DuyuruV[]>('/yonetim/duyurular')
  const bildir = useBildirim()
  const [d, setD] = useState({ baslik: '', metin: '' })
  const f = useForm(async () => { await api.ekle('/yonetim/duyurular', { ...d, yayinda: true }); setD({ baslik: '', metin: '' }); yenile(); bildir('Duyuru yayında') })
  return <><h1>Duyurular</h1><div className="sutunlu"><section className="kart"><h2>Yayınlananlar</h2>{!veri ? <Durum hata={hata} yenile={yenile} /> : !veri.length ? <p className="bos">Henüz duyuru yok.</p> : <ul className="satirlar">{veri.map((x) => <li key={x.id}><div className="orta-kisim"><b>{x.baslik}</b><div>{x.metin}</div><div className="kucuk">{an(x.zaman)}</div></div><button onClick={() => api.yaz(`/yonetim/duyurular/${x.id}`, { baslik: x.baslik, metin: x.metin, yayinda: !x.yayinda }).then(yenile, (h) => bildir(h.message))}>{x.yayinda ? 'Yayından kaldır' : 'Yayınla'}</button></li>)}</ul>}</section>
    <section className="kart"><h2>Yeni duyuru</h2><form onSubmit={f.gonder}><Alan ad="Başlık" hata={f.alanlar.baslik}>{(o) => <input {...o} value={d.baslik} onChange={(e) => setD({ ...d, baslik: e.target.value })} required minLength={3} maxLength={100} />}</Alan><Alan ad="Metin" hata={f.alanlar.metin} ipucu="Bütün müşterilerin ilk sayfasında görünür">{(o) => <textarea {...o} value={d.metin} onChange={(e) => setD({ ...d, metin: e.target.value })} required minLength={3} maxLength={1000} />}</Alan>{f.hata && <p className="uyari kotu">{f.hata}</p>}<div className="dugmeler"><button className="ana" disabled={f.bekle}>Yayınla</button></div></form></section></div></>
}

function Guvenlik({ ben, setBen }: { ben: Kullanici; setBen: (k: Kullanici) => void }) {
  const bildir = useBildirim()
  const [gizli, setGizli] = useState(''), [kod, setKod] = useState(''), [s, setS] = useState({ eski: '', yeni: '' })
  const basla = useForm(async () => setGizli((await api.ekle<{ gizli: string }>('/hesap/iki-adim/baslat')).gizli))
  const ac = useForm(async () => { setBen(await api.ekle<Kullanici>('/hesap/iki-adim/ac', { kod })); setGizli(''); bildir('İki adımlı doğrulama açıldı') })
  const sifre = useForm(async () => { await api.ekle('/hesap/sifre', s); setS({ eski: '', yeni: '' }); bildir('Şifre değişti') })
  return <><h1>Güvenlik</h1><div className="izgara"><section className="kart"><h2>İki adımlı doğrulama</h2>{ben.iki_adim ? <p className="iyi"><b>Açık.</b> Girişte telefonundaki kod da istenir.</p> : !gizli ? <><p style={{ marginBottom: '1rem' }}>Şifren çalınsa bile telefonun olmadan kimse giremez. Google Authenticator gibi bir uygulama gerekir.</p>{basla.hata && <p className="uyari kotu">{basla.hata}</p>}<button className="ana" onClick={() => basla.gonder()} disabled={basla.bekle}>Kurulumu başlat</button></> : <form onSubmit={ac.gonder}><p>Uygulamada "Kurulum anahtarı gir" seç ve bunu yaz:</p><p className="hafiza" style={{ fontSize: '1.15rem', letterSpacing: '.06em', overflowWrap: 'anywhere', userSelect: 'all' }}>{gizli.match(/.{4}/g)!.join(' ')}</p><p className="kucuk">Bu anahtarı güvenli bir yere de not et. Telefonunu kaybedersen lazım olur.</p><Alan ad="Uygulamadaki 6 haneli kod" hata={ac.hata}>{(o) => <input {...o} inputMode="numeric" value={kod} onChange={(e) => setKod(e.target.value)} pattern="[0-9]{6}" maxLength={6} required />}</Alan><button className="ana" disabled={ac.bekle}>Aç</button></form>}</section>
    <section className="kart"><h2>Şifre</h2><form onSubmit={sifre.gonder}><Alan ad="Şimdiki şifren" hata={sifre.alanlar.eski}>{(o) => <input {...o} type="password" autoComplete="current-password" value={s.eski} onChange={(e) => setS({ ...s, eski: e.target.value })} required />}</Alan><Alan ad="Yeni şifren" hata={sifre.alanlar.yeni}>{(o) => <input {...o} type="password" autoComplete="new-password" value={s.yeni} onChange={(e) => setS({ ...s, yeni: e.target.value })} required minLength={12} maxLength={128} />}</Alan>{sifre.hata && <p className="uyari kotu">{sifre.hata}</p>}<button className="ana" disabled={sifre.bekle}>Şifreyi değiştir</button></form></section></div></>
}
createRoot(document.getElementById('kok')!).render(<StrictMode><Bildirimler><Panel /></Bildirimler></StrictMode>)
