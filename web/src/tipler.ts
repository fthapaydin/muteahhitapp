export interface Secenek { id: string; ad: string; renk?: string }
export interface PlanBilgi { id: string; ad: string; ay_kurus: number; yil_kurus: number; proje: number | null; pdf: boolean; ozellikler: string[] }
export interface Sabitler { kategoriler: (Secenek & { renk: string })[]; birimler: string[]; proje_turleri: Secenek[]; gelir_turleri: Secenek[]; odeme_turleri: Secenek[]; planlar: PlanBilgi[] }
export interface Proje {
  id: number; ad: string; adres: string; tur: string; durum: 'devam' | 'bitti'; m2: number; butce_kurus: number; baslangic: string | null; surum: number
  gider_kurus: number; odenen_kurus: number; borc_kurus: number; gelir_kurus: number; tahsil_kurus: number; alacak_kurus: number; kar_kurus: number; kasa_kurus: number; m2_kurus: number | null; harcama_sayisi: number
}
export interface Dilim { kategori: string; tutar_kurus: number; adet: number }
export interface Firma { firma: string; tutar_kurus: number; odenen_kurus: number; borc_kurus: number; adet: number; son: string }
export interface ProjeDetay extends Proje { dagilim: Dilim[]; aylik: { ay: string; gider_kurus: number; gelir_kurus: number }[]; firmalar: Firma[] }
export interface Hareket { id: number; proje_id: number; aciklama: string; firma: string; tutar_kurus: number; odenen_kurus: number; kalan_kurus: number; tarih: string; vade: string | null; notlar: string; surum: number }
export interface Harcama extends Hareket { kategori: string; miktar: number; birim: string; odeme_turu: string; belge_id: string | null; birim_fiyat_kurus: number | null }
export interface Belge {
  id: string; tur: 'jpg' | 'pdf' | 'xml'; okundu: boolean; mesaj: string; plan: boolean; tekrar: string
  sonuc: { firma: string; tarih: string; toplam_kurus: number; odeme_turu: string; uyarilar: string[]; kalemler: { aciklama: string; kategori: string; miktar: number; birim: string; tutar_kurus: number }[] } | null
}
export interface Gelir extends Hareket { tur: string }
export interface Liste<T> { satirlar: T[]; adet: number; sayfa: number; sayfa_adet: number; tutar_kurus: number; odenen_kurus: number }
export interface Yaklasan { yon: 'borc' | 'alacak'; id: number; proje_id: number; proje: string; firma: string; aciklama: string; tur: string; vade: string | null; kalan_kurus: number; gecikti: boolean }
export interface Ozet { toplam: Record<'gider_kurus' | 'odenen_kurus' | 'borc_kurus' | 'gelir_kurus' | 'tahsil_kurus' | 'alacak_kurus' | 'kar_kurus' | 'kasa_kurus', number>; projeler: (Proje & { dagilim: Dilim[] })[]; yaklasan: Yaklasan[] }
