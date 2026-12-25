import { tl } from './ortak/bicim'

export interface Kat { ad: string; renk: string; tutar: number }
const G = 200, Y = 250, SOL = 28, GEN = 144, ZEMIN = 232, TAVAN = 20

/** İnşaatın bina kesiti. Her harcama kalemi bir kat, kesikli çizgi bütçe. Bina çizgiyi aşarsa bütçe aşılmıştır. */
export function Kesit({ katlar, butce, etiket }: { katlar: Kat[]; butce: number; etiket?: string }) {
  const toplam = katlar.reduce((t, k) => t + k.tutar, 0)
  const tepe = Math.max(toplam, butce, 1)
  const olcek = (ZEMIN - TAVAN) * (butce ? 1 : 0.82)
  const butceY = ZEMIN - (butce / tepe) * olcek
  let y = ZEMIN
  return (
    <svg className="kesit" viewBox={`0 0 ${G} ${Y}`} role="img" aria-label={etiket ?? `Harcama ${tl(toplam)}${butce ? `, bütçe ${tl(butce)}` : ''}`}>
      {toplam === 0 && !butce && <rect x={SOL} y={ZEMIN - 120} width={GEN} height={120} fill="none" stroke="var(--soluk)" strokeDasharray="6 5" />}
      {katlar.map((k, i) => {
        const h = (k.tutar / tepe) * olcek
        y -= h
        const pencere = h >= 20
        return (
          <g key={k.ad} className="kat" style={{ animationDelay: `${i * 45}ms` }}>
            <title>{`${k.ad}: ${tl(k.tutar)}`}</title>
            <rect x={SOL} y={y} width={GEN} height={Math.max(h - 1.5, 0.8)} fill={k.renk} />
            {pencere && [0, 1, 2, 3].map((p) => <rect key={p} x={SOL + 15 + p * 32} y={y + h / 2 - Math.min(h * 0.26, 11)} width="18" height={Math.min(h * 0.52, 22)} fill="#fff" opacity=".28" />)}
          </g>
        )
      })}
      {butce > 0 && <path d={`M${SOL - 9} ${ZEMIN}V${butceY}H${SOL + GEN + 9}V${ZEMIN}`} fill="none" stroke={toplam > butce ? 'var(--kirmizi)' : 'var(--soluk)'} strokeWidth="2" strokeDasharray="7 5" />}
      <path d={`M6 ${ZEMIN + 2}H194`} stroke="currentColor" strokeWidth="4" />
      {[14, 44, 74, 104, 134, 164].map((x) => <path key={x} d={`M${x + 12} ${ZEMIN + 5}l-9 9`} stroke="currentColor" strokeWidth="1.5" opacity=".5" />)}
    </svg>
  )
}
