export type Contract = {
  id: string
  title: string
  filename: string
  parties: string
  effective_date: string
  pages: number
  clauses: number
}

export type Citation = {
  ref: string
  clause_id: number
  contract_id: string
  contract_title: string
  clause_num: string
  heading: string
  page: number
  text: string
  relevance: number
}

export type RetrievedClause = Omit<Citation, 'ref'> & {
  dense_rank: number | null
  sparse_rank: number | null
  rerank_score: number
}

export type AskResponse = {
  question: string
  status: 'answered' | 'insufficient_context'
  answer: string | null
  reason: string | null
  citations: Citation[]
  confidence: { level: 'high' | 'medium' | 'low' | 'none'; score: number }
  timings: Record<string, number>
  retrieved: RetrievedClause[]
}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText
    try {
      detail = (await res.json()).detail ?? detail
    } catch {
      /* not JSON */
    }
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }
  return res.json() as Promise<T>
}

export const api = {
  contracts: () => fetch('/api/contracts').then((r) => json<Contract[]>(r)),
  health: () => fetch('/api/health').then((r) => json<Record<string, string | boolean>>(r)),
  ask: (question: string, contract_ids: string[]) =>
    fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, contract_ids }),
    }).then((r) => json<AskResponse>(r)),
  upload: (file: File) => {
    const body = new FormData()
    body.append('file', file)
    return fetch('/api/upload', { method: 'POST', body }).then((r) =>
      json<{ contract_id: string; title: string; clauses: number }>(r),
    )
  },
  pdfUrl: (contractId: string, page: number) =>
    `/api/contracts/${encodeURIComponent(contractId)}/pdf#page=${page}`,
}
