// Response của API LLM (/api/llm/chat) — khớp ChatOutput/QueryUnderstandResult ở backend.

export type QuestionType =
  | 'news'
  | 'economy_knowledge'
  | 'business_financial'
  | 'irrelevant'
  | 'greeting'

// Kết quả query understand do LLM trả về.
export type QueryUnderstandResult = {
  question_type: QuestionType
  stocks_mention: string[]
  person_mention: string[]
  vietnamese_with_diacritics: string
}

// Payload trả về của endpoint chat.
export type ChatOutput = {
  answer: string | null
  result: QueryUnderstandResult
}
