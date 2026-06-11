const BASE_URL = '/api'

async function fetchJSON<T>(url: string): Promise<T> {
  const res = await fetch(url)
  if (!res.ok) {
    throw new Error(`API error ${res.status}: ${res.statusText}`)
  }
  return res.json()
}

export const api = {
  getPairs: () => fetchJSON<{ pairs: string[]; count: number }>(`${BASE_URL}/pairs`),

  getSeasonality: (pair: string, lookback: number) =>
    fetchJSON<any>(`${BASE_URL}/seasonality?pair=${pair}&lookback=${lookback}`),

  getSeasonalityRange: (pair: string, start: string, end: string) =>
    fetchJSON<any>(`${BASE_URL}/seasonality/range?pair=${pair}&start=${start}&end=${end}`),

  getCOT: (currency: string, lookbackWeeks = 52) =>
    fetchJSON<any>(`${BASE_URL}/cot/${currency}?lookback_weeks=${lookbackWeeks}`),

  getCOTOverview: () =>
    fetchJSON<any>(`${BASE_URL}/cot/overview`),

  getRates: () =>
    fetchJSON<any>(`${BASE_URL}/rates`),

  getRatesMatrix: () =>
    fetchJSON<any>(`${BASE_URL}/rates/matrix`),

  getRateHistory: (currency: string) =>
    fetchJSON<any>(`${BASE_URL}/rates/history/${currency}`),

  getStatus: () =>
    fetchJSON<any>(`${BASE_URL}/status`),

  refresh: (module = 'all') =>
    fetch(`${BASE_URL}/refresh?module=${module}`, { method: 'POST' }).then(r => r.json()),
}
