/** Para her yerde kuruş (tam sayı) dolaşır. Ekranda Türkçe biçimle gösterilir. */
const BOSLUK = /[\s\u00a0]/g

export function tl(kurus: number, kisa = false): string {
  const eksi = kurus < 0 ? '−' : ''
  const m = Math.abs(kurus)
  if (kisa) {
    const l = m / 100
    if (l >= 1_000_000) return `${eksi}${(l / 1_000_000).toLocaleString('tr-TR', { maximumFractionDigits: 2 })} mn TL`
    if (l >= 100_000) return `${eksi}${Math.round(l / 1000).toLocaleString('tr-TR')} bin TL`
  }
  const tam = Math.floor(m / 100)
  const k = m % 100
  return `${eksi}${tam.toLocaleString('tr-TR')}${k ? ',' + String(k).padStart(2, '0') : ''} TL`
}

/** Form kutusunda gösterilecek hâl: 14000050 -> "140.000,50" */
export const kutuPara = (kurus: number | null | undefined) => (kurus ? tl(kurus).replace(' TL', '') : '')

function parcala(yazi: string, hane: number): bigint | null {
  const s = yazi.replace(BOSLUK, '').replace(/₺|tl|lira/gi, '')
  const kat = 10n ** BigInt(hane)
  const carpanli = s.match(/^(\d+)(?:[.,](\d{1,3}))?(bin|milyon)$/i)
  if (carpanli) {
    const c = carpanli[3].toLowerCase() === 'bin' ? 1000n : 1_000_000n
    const k = carpanli[2] ?? ''
    return ((BigInt(carpanli[1] + k) * c) / 10n ** BigInt(k.length)) * kat
  }
  // 140.000,50 | 140000,50 | 140000.50 — noktadan sonra 3 hane varsa binliktir.
  const m = s.match(/^(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?$/) ?? s.match(/^(\d+)\.(\d{1,2})$/)
  if (!m) return null
  const k = m[2] ?? ''
  if (k.length > hane) return null
  return BigInt(m[1].replace(/\./g, '')) * kat + BigInt(k.padEnd(hane, '0') || '0')
}

/** "140 bin", "1,5 milyon", "140.000,50" -> kuruş. Anlaşılmazsa null. */
export function paraOku(yazi: string): number | null {
  const v = parcala(yazi, 2)
  return v === null || v > 10n ** 13n ? null : Number(v)
}
export function miktarOku(yazi: string): number | null {
  const v = parcala(yazi, 3)
  return v === null || v > 10n ** 12n ? null : Number(v) / 1000
}
export const sayi = (n: number) => n.toLocaleString('tr-TR', { maximumFractionDigits: 3 })

export function gun(t: string | null): string {
  if (!t) return ''
  const [y, a, g] = t.slice(0, 10).split('-').map(Number)
  return new Date(y, a - 1, g).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: y === new Date().getFullYear() ? undefined : 'numeric' })
}
/** Sunucu zamanı UTC gönderir. */
export const an = (t: string) => new Date(t + 'Z').toLocaleString('tr-TR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
export function bugun(): string {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
export function vadeYazi(t: string): string {
  const fark = Math.round((Date.parse(t) - Date.parse(bugun())) / 86_400_000)
  if (fark === 0) return 'Bugün'
  if (fark === 1) return 'Yarın'
  if (fark < 0) return `${-fark} gün geçti`
  return fark < 30 ? `${fark} gün kaldı` : gun(t)
}
/** Yüzde fark: 28 -> 30 = 7,1 */
export const fark = (eski: number, yeni: number) => (eski ? Math.round(((yeni - eski) / eski) * 1000) / 10 : 0)

/** Hedef kâr yüzdesine göre m² satış fiyatı. */
export function satisM2(giderKurus: number, satilabilirM2: number, karYuzde: number): number | null {
  return satilabilirM2 > 0 ? Math.round((giderKurus * (100 + karYuzde)) / 100 / satilabilirM2) : null
}

/** Verilen parayı satırlara sırayla dağıtır: önce ilk satırlar tam ödenmiş sayılır. */
export function odemeyiDagit(odenen: number, tutarlar: number[]): number[] {
  return tutarlar.map((t) => { const p = Math.min(odenen, t); odenen -= p; return p })
}
