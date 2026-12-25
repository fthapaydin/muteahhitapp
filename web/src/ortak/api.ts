/** Sunucuyla konuşur. Erişim anahtarı yalnız bellekte durur; yenileme anahtarını JavaScript hiç görmez (httpOnly çerez). */
export type Istemci = 'web' | 'yonetim'
let istemci: Istemci = 'web'
let erisim: string | null = null
let yenileniyor: Promise<Oturum | null> | null = null
let dusunce: () => void = () => {}

export interface Plan { id: string; ad: string; bitis: string | null; deneme: boolean; proje: number | null; pdf: boolean }
export interface Kullanici { id: number; ad: string; eposta: string; telefon: string; firma: string; rol: string; dogrulandi: boolean; iki_adim: boolean; plan: Plan }
interface Oturum { erisim: string; kullanici: Kullanici }

export class ApiHata extends Error {
  constructor(public durum: number, mesaj: string, public kod: string, public alanlar: Record<string, string>) { super(mesaj) }
}
export function kur(i: Istemci, oturumDustu: () => void) { istemci = i; dusunce = oturumDustu }

async function ham(yontem: string, yol: string, govde?: unknown): Promise<Response> {
  const dosya = govde instanceof FormData
  try {
    return await fetch('/api' + yol, {
      method: yontem, credentials: 'same-origin',
      headers: {
        'X-Istemci': istemci, ...(erisim ? { Authorization: `Bearer ${erisim}` } : {}),
        ...(govde !== undefined && !dosya ? { 'Content-Type': 'application/json' } : {}),
      },
      body: govde === undefined ? undefined : dosya ? govde : JSON.stringify(govde),
    })
  } catch {
    throw new ApiHata(0, 'Sunucuya ulaşılamadı. İnternetini kontrol et.', 'baglanti', {})
  }
}
async function hataYap(c: Response): Promise<never> {
  const v = await c.json().catch(() => null)
  throw new ApiHata(c.status, v?.hata ?? 'Sunucu cevap vermedi. Birazdan tekrar dene.', v?.kod ?? 'http', v?.alanlar ?? {})
}

/** Aynı anda gelen istekler tek yenilemeyi bekler. Bağlantı hatasında oturum düşürülmez. */
export function yenile(): Promise<Oturum | null> {
  yenileniyor ??= (async () => {
    const c = await ham('POST', '/hesap/yenile', {})
    if (c.status === 401) { erisim = null; return null }
    if (!c.ok) return hataYap(c)
    const o: Oturum = await c.json()
    erisim = o.erisim
    return o
  })().finally(() => { yenileniyor = null })
  return yenileniyor
}

async function gonder(yontem: string, yol: string, govde?: unknown): Promise<Response> {
  let c = await ham(yontem, yol, govde)
  if (c.status === 401 && erisim) {
    if (await yenile()) c = await ham(yontem, yol, govde)
    else { dusunce(); return hataYap(c) }
  }
  return c.ok ? c : hataYap(c)
}
async function json<T>(yontem: string, yol: string, govde?: unknown): Promise<T> {
  const c = await gonder(yontem, yol, govde)
  return (c.status === 204 ? undefined : await c.json()) as T
}
export const api = {
  al: <T>(yol: string) => json<T>('GET', yol),
  ekle: <T = void>(yol: string, g?: unknown) => json<T>('POST', yol, g),
  yaz: <T = void>(yol: string, g: unknown) => json<T>('PUT', yol, g),
  duzelt: <T = void>(yol: string, g: unknown) => json<T>('PATCH', yol, g),
  sil: (yol: string) => json<void>('DELETE', yol),
  async indir(yol: string, ad: string) {
    const b = await (await gonder('GET', yol)).blob()
    if (!ad.includes('.')) ad += { 'image/jpeg': '.jpg', 'application/pdf': '.pdf' }[b.type] ?? '.xml'
    const url = URL.createObjectURL(b)
    const a = Object.assign(document.createElement('a'), { href: url, download: ad })
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
  },
  async oturumAc(yol: '/hesap/giris' | '/hesap/kayit', g: unknown) {
    const o = await json<Oturum>('POST', yol, g)
    erisim = o.erisim
    return o.kullanici
  },
  async cikis() { try { await json('POST', '/hesap/cikis') } finally { erisim = null } },
}
export const yeniKimlik = () => crypto.randomUUID?.() ?? Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('')
