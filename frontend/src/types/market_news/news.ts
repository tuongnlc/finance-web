// Mô tả dữ liệu của một bài báo — khớp với DTO NewspaperSummaryResponse của backend.
export type NewspaperSummary = {
  newspaper_url: string
  newspaper_title: string | null
  publish_date: string | null
  stocks_mention: string[] | null
  main_topic: string[] | null
  person_mention: string[] | null
  funds_mention: string[] | null
  stock_analysis_type: string | null
  newspaper_summary: string | null
  sentiment_analysis: string | null
}
