import { describe, expect, it } from 'vitest'
import { fark, miktarOku, odemeyiDagit, paraOku, satisM2, tl } from './bicim'

describe('para okuma', () => {
  it.each([
    ['140.000', 14000000], ['140000', 14000000], ['140.000,50', 14000050], ['140000,5', 14000050], ['1500.50', 150050],
    ['140 bin', 14000000], ['1,5 milyon', 150000000], ['1.25 milyon', 125000000], ['12.500 TL', 1250000], ['₺99,99', 9999], ['0', 0],
  ])('%s', (y, k) => expect(paraOku(y)).toBe(k))
  it.each(['', 'abc', '-5', '1,000,000', '12,345', '1.50.000', '5e3', '99999999999999'])('reddeder: %s', (y) => expect(paraOku(y)).toBeNull())
})
it('miktar', () => {
  expect(miktarOku('2,5')).toBe(2.5)
  expect(miktarOku('2.5')).toBe(2.5)
  expect(miktarOku('1.250')).toBe(1250)
  expect(miktarOku('0,125')).toBe(0.125)
})
it('gösterim', () => {
  expect(tl(14000050)).toBe('140.000,50 TL')
  expect(tl(-500)).toBe('−5 TL')
  expect(tl(125000000, true)).toBe('1,25 mn TL')
})
it('hesaplar', () => {
  expect(fark(2800000, 3000000)).toBe(7.1)
  expect(satisM2(100_000_00, 100, 25)).toBe(1_250_00)
  expect(satisM2(100, 0, 25)).toBeNull()
})

it('ödemeyi satırlara dağıtır', () => {
  expect(odemeyiDagit(150, [100, 80])).toEqual([100, 50])
  expect(odemeyiDagit(0, [100, 80])).toEqual([0, 0])
})
