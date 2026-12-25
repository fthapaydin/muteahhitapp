import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Kesit } from '../Kesit'
import { api, type Kullanici } from '../ortak/api'
import { Alan, Logo, useForm } from '../ortak/parcalar'

const ORNEK = [
  { ad: 'Arsa ve ruhsat', renk: '#7A8691', tutar: 16 }, { ad: 'Demir', renk: '#5b7f9f', tutar: 20 }, { ad: 'Beton', renk: '#9BA5AD', tutar: 16 },
  { ad: 'İşçilik', renk: '#FF5A1F', tutar: 26 }, { ad: 'Seramik, alçı, boya', renk: '#5FA8A0', tutar: 12 },
]
type Kip = 'giris' | 'kayit' | 'unuttum' | 'sifirla'

export function Giris({ kip: ilk, oldu }: { kip: Kip; oldu: (k: Kullanici) => void }) {
  const git = useNavigate()
  const [kip, setKip] = useState<Kip>(ilk)
  const [f, setF] = useState({ ad: '', eposta: '', sifre: '', kod: '', kosullar: false })
  const [mesaj, setMesaj] = useState('')
  const d = (k: 'ad' | 'eposta' | 'sifre' | 'kod') => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })
  const { gonder, bekle, hata, alanlar } = useForm(async () => {
    setMesaj('')
    const { ad, eposta, sifre, kod } = f
    if (kip === 'giris') oldu(await api.oturumAc('/hesap/giris', { eposta, sifre }))
    else if (kip === 'kayit') { const k = await api.oturumAc('/hesap/kayit', { ad, eposta, sifre, kosullar: f.kosullar }); git('/'); oldu(k) }
    else if (kip === 'unuttum') { setMesaj((await api.ekle<{ mesaj: string }>('/hesap/sifre-unuttum', { eposta })).mesaj); setF({ ...f, sifre: '' }); setKip('sifirla') }
    else { await api.ekle('/hesap/sifre-sifirla', { eposta, kod, yeni: sifre }); setMesaj('Şifren değişti. Yeni şifrenle giriş yap.'); setF({ ...f, sifre: '', kod: '' }); setKip('giris') }
  })
  const baslik = { giris: 'Giriş yap', kayit: 'Hesap aç', unuttum: 'Şifreni sıfırla', sifirla: 'Yeni şifre belirle' }[kip]
  return (
    <div className="giris">
      <section className="giris-sol">
        <Logo />
        <div style={{ display: 'grid', gap: '1rem' }}><h1>Bu inşaat sana kaça geldi?</h1><p>Demiri, betonu, ustayı yaz. Ne kadar harcadığını, kime borcun kaldığını ve ne kazandığını gör.</p></div>
        <Kesit katlar={ORNEK} butce={100} etiket="Örnek inşaat kesiti: her kat bir harcama kalemi" />
        <p className="ek kucuk">Her kat bir harcama kalemi. Kesikli çizgi senin bütçen.</p>
      </section>
      <section className="giris-sag"><div>
        <h2>{baslik}</h2>
        {mesaj && <p className="uyari" role="status">{mesaj}</p>}
        <form onSubmit={gonder}>
          {kip === 'kayit' && <Alan ad="Adın soyadın" hata={alanlar.ad}>{(o) => <input {...o} value={f.ad} onChange={d('ad')} autoComplete="name" required minLength={2} maxLength={80} />}</Alan>}
          {kip !== 'sifirla' && <Alan ad="E-posta" hata={alanlar.eposta}>{(o) => <input {...o} type="email" value={f.eposta} onChange={d('eposta')} autoComplete="email" required maxLength={254} />}</Alan>}
          {kip === 'sifirla' && <Alan ad="E-postana gelen 6 haneli kod" hata={alanlar.kod}>{(o) => <input {...o} inputMode="numeric" autoComplete="one-time-code" value={f.kod} onChange={d('kod')} required maxLength={6} pattern="[0-9]{6}" />}</Alan>}
          {kip !== 'unuttum' && <Alan ad={kip === 'sifirla' ? 'Yeni şifre' : 'Şifre'} hata={alanlar.sifre ?? alanlar.yeni} ipucu={kip === 'giris' ? undefined : 'En az 8 karakter, harf ve rakam'}>{(o) => <input {...o} type="password" value={f.sifre} onChange={d('sifre')} autoComplete={kip === 'giris' ? 'current-password' : 'new-password'} required maxLength={128} />}</Alan>}
          {kip === 'kayit' && <label className="onayla"><input type="checkbox" checked={f.kosullar} onChange={(e) => setF({ ...f, kosullar: e.target.checked })} required /><span><a href="/kosullar" target="_blank" rel="noreferrer">Kullanım koşullarını</a> ve <a href="/gizlilik" target="_blank" rel="noreferrer">gizlilik metnini</a> okudum, kabul ediyorum.</span></label>}
          {hata && <p className="uyari kotu" role="alert">{hata}</p>}
          <button className="ana" disabled={bekle}>{{ giris: 'Giriş yap', kayit: '30 gün ücretsiz başla', unuttum: 'Kod gönder', sifirla: 'Şifreyi değiştir' }[kip]}</button>
        </form>
        {kip === 'giris' && <><button className="yazi" onClick={() => setKip('unuttum')}>Şifremi unuttum</button><p>Hesabın yok mu? <Link to="/kayit" onClick={() => setKip('kayit')}>Hesap aç</Link></p></>}
        {kip === 'kayit' && <p>Hesabın var mı? <Link to="/giris" onClick={() => setKip('giris')}>Giriş yap</Link></p>}
        {(kip === 'unuttum' || kip === 'sifirla') && <button className="yazi" onClick={() => setKip('giris')}>Girişe dön</button>}
      </div></section>
    </div>
  )
}
