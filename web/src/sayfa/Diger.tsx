import { useRef, useState } from 'react'
import { api } from '../ortak/api'
import { an, tl } from '../ortak/bicim'
import { degisti, Durum, useBildirim, useForm, useVeri } from '../ortak/parcalar'
import type { Firma } from '../tipler'

export function Firmalar() {
  const { veri, hata, yenile } = useVeri<Firma[]>('/firmalar')
  const [ara, setAra] = useState('')
  if (!veri) return <Durum hata={hata} yenile={yenile} />
  const l = veri.filter((f) => f.firma.toLocaleLowerCase('tr').includes(ara.trim().toLocaleLowerCase('tr')))
  const borc = veri.reduce((t, f) => t + f.borc_kurus, 0)
  return (
    <><div className="ust"><div><h1>Firmalar ve ustalar</h1><p className="soluk">Bütün inşaatlarda toplam borcun {tl(borc)}</p></div></div>
      <section className="kart">{!veri.length ? <div className="bos"><h3>Henüz firma yok</h3><p>Harcama eklerken "Kimden aldın?" kutusuna yazdığın isimler burada toplanır.</p></div> : <>
        <div className="suzgec"><input type="search" aria-label="Firma ara" placeholder="Firma ara" value={ara} onChange={(e) => setAra(e.target.value)} /></div>
        <div className="tablo-kap"><table className="yigin"><thead><tr><th>Firma</th><th className="para-h">Alışveriş</th><th className="para-h">Ödenen</th><th className="para-h">Borcun</th></tr></thead><tbody>{l.map((f) => <tr key={f.firma}><td><b>{f.firma}</b><div className="kucuk">{f.adet} kayıt</div></td><td className="para-h genis-h">{tl(f.tutar_kurus)}</td><td className="para-h genis-h">{tl(f.odenen_kurus)}</td><td className={'para-h' + (f.borc_kurus ? ' kotu' : '')}><b>{tl(f.borc_kurus)}</b></td></tr>)}</tbody></table></div></>}</section></>
  )
}

interface CopSatir { tur: string; id: number; ad: string; tutar_kurus: number | null; silindi: string }
export function Cop() {
  const { veri, hata, yenile } = useVeri<CopSatir[]>('/cop')
  const bildir = useBildirim()
  const secilen = useRef<CopSatir | null>(null)
  const al = useForm(async () => { const c = secilen.current!; await api.ekle(`/cop/${c.tur}/${c.id}/geri-al`); degisti(); bildir('Geri alındı') })
  if (!veri) return <Durum hata={hata} yenile={yenile} />
  return (
    <><div><h1>Çöp kutusu</h1><p className="soluk">Sildiklerin 30 gün burada durur, sonra tamamen silinir.</p></div>
      {al.hata && <p className="uyari kotu" role="alert">{al.hata}</p>}
      <section className="kart">{!veri.length ? <div className="bos"><h3>Çöp kutusu boş</h3></div> : <ul className="satirlar">{veri.map((c) => <li key={c.tur + c.id}><span className="rozet">{{ insaat: 'İnşaat', harcama: 'Harcama', gelir: 'Gelir' }[c.tur]}</span><div className="orta-kisim"><b>{c.ad}</b><div className="kucuk">{an(c.silindi)}</div></div>{c.tutar_kurus !== null && tl(c.tutar_kurus)}<button disabled={al.bekle} onClick={() => { secilen.current = c; al.gonder() }}>Geri al</button></li>)}</ul>}</section></>
  )
}

export function Metin({ tur }: { tur: 'kosullar' | 'gizlilik' }) {
  return (
    <main className="metin" style={{ margin: 'auto' }}>
      {tur === 'kosullar' ? <>
        <h1>Kullanım koşulları</h1><p className="uyari">Taslaktır. Yayına çıkmadan önce şirket bilgileri eklenmeli ve bir avukat okumalıdır.</p>
        <p>Kaça Geldi, inşaat harcamalarını ve gelirlerini kendi takibin için tuttuğun bir defterdir. Resmî muhasebe, fatura ya da vergi beyanı yerine geçmez.</p>
        <p>Yazdığın bilgilerin doğruluğundan sen sorumlusun. Kaydettiğin veriler sana aittir; istediğin zaman Excel olarak indirebilir, hesabını silebilirsin.</p>
        <p>Yeni hesaplarda 30 gün boyunca Usta planı açıktır. Süre bitince ödeme alınmaz, hesap Başlangıç planına geçer. Kayıtların silinmez.</p>
        <p>Hesabını başkasına kullandırma ve şifreni paylaşma. Hizmeti bozmaya çalışan hesaplar askıya alınabilir.</p>
      </> : <>
        <h1>Gizlilik metni</h1><p className="uyari">Taslaktır. KVKK aydınlatma metni için veri sorumlusu bilgileri ve hukuki kontrol gerekir.</p>
        <p><b>Ne tutuyoruz:</b> adın, e-postan, eklersen telefonun ve firman; inşaat, harcama ve gelir kayıtların; giriş yaptığın cihaz, IP adresi ve zamanı.</p>
        <p><b>Neden:</b> defterini saklamak, hesabını korumak ve sana ulaşmak için. Verini satmıyor, reklam için kullanmıyoruz.</p>
        <p><b>Kim görür:</b> tutarlarını yalnız sen görürsün. Yönetim panelimizde kaç kaydın olduğu görünür, tutarların görünmez.</p>
        <p><b>Fiş okuma:</b> yüklediğin fiş ya da faturanın fotoğrafı ve PDF'si, okunması için yurt dışındaki bir yapay zekâ hizmetine (Anthropic) gönderilir. e-Fatura XML dosyası gönderilmez. Fişin yalnız senin hesabında görünür; istemezsen harcamayı elle yazabilirsin.</p>
        <p><b>Ne kadar:</b> sildiğin kayıtlar 30 gün sonra tamamen silinir. Hesabını silersen inşaat, harcama ve gelir kayıtların hemen silinir; güvenlik için işlem kayıtları kalır.</p>
      </>}
    </main>
  )
}
