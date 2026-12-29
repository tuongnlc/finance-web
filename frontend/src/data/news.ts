import type { NewsSummary } from '../types/market_news/news'

// Dữ liệu mẫu để hiển thị giao diện.
// Sau này khi có API thật thì chỉ cần thay mảng này.
export const newsArticles: NewsSummary[] = [
  {
    title: 'VN-Index tăng điểm nhờ nhóm cổ phiếu ngân hàng',
    newspaper_summary:
      'Thị trường mở cửa tích cực khi dòng tiền tập trung vào nhóm ngân hàng, giúp chỉ số chung duy trì sắc xanh trong phần lớn phiên giao dịch.',
    url: 'https://example.com/tin-tuc/vn-index-tang-diem',
  },
  {
    title: 'Khối ngoại mua ròng phiên thứ ba liên tiếp',
    newspaper_summary:
      'Nhà đầu tư nước ngoài tiếp tục mua ròng ở nhiều cổ phiếu vốn hóa lớn, tập trung vào lĩnh vực thép và bất động sản khu công nghiệp.',
    url: 'https://example.com/tin-tuc/khoi-ngoai-mua-rong',
  },
  {
    title: 'Giá vàng trong nước biến động nhẹ theo thế giới',
    newspaper_summary:
      'Giá vàng miếng trong nước điều chỉnh không đáng kể khi giá vàng thế giới giằng co quanh vùng đỉnh gần đây.',
    url: 'https://example.com/tin-tuc/gia-vang-bien-dong',
  },
  {
    title: 'Lợi suất trái phiếu chính phủ giảm ở kỳ hạn ngắn',
    newspaper_summary:
      'Thanh khoản hệ thống dồi dào giúp lợi suất trái phiếu chính phủ kỳ hạn ngắn hạ nhiệt, phản ánh kỳ vọng mặt bằng lãi suất ổn định.',
    url: 'https://example.com/tin-tuc/loi-suat-trai-phieu',
  },
]
