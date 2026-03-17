"""
엑셀 내보내기 모듈
추출된 리뷰를 엑셀 파일로 저장합니다.
"""

import os
from datetime import datetime
from typing import List

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


class ExcelExporter:
    """리뷰 데이터 엑셀 내보내기 클래스"""

    # 컬럼 정의
    COLUMNS = [
        ('번호', 8),
        ('작성자', 15),
        ('작성일', 20),
        ('별점', 8),
        ('리뷰 내용', 60),
        ('구매 옵션', 25),
        ('구매 경로', 15),
        ('도움이 됐어요', 12),
        ('이미지 URL', 50),
        ('로컬 이미지 경로', 50)
    ]

    def __init__(self):
        """내보내기 초기화"""
        self.header_font = Font(bold=True, color='FFFFFF')
        self.header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        self.header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

        self.cell_alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
        self.center_alignment = Alignment(horizontal='center', vertical='center')

        self.border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

    def _setup_header(self, ws):
        """헤더 행 설정"""
        for col_idx, (col_name, col_width) in enumerate(self.COLUMNS, 1):
            cell = ws.cell(row=1, column=col_idx, value=col_name)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.header_alignment
            cell.border = self.border

            # 컬럼 너비 설정
            ws.column_dimensions[get_column_letter(col_idx)].width = col_width

        # 헤더 행 높이
        ws.row_dimensions[1].height = 25

    def _write_review_row(self, ws, row_idx: int, review):
        """
        리뷰 데이터 행 작성

        Args:
            ws: 워크시트
            row_idx: 행 번호
            review: Review 객체
        """
        # 이미지 URL들을 줄바꿈으로 연결
        image_urls = '\n'.join(review.image_urls) if review.image_urls else ''
        local_paths = '\n'.join(review.local_image_paths) if review.local_image_paths else ''

        row_data = [
            review.review_number,
            review.author,
            review.date,
            review.rating,
            review.content,
            review.purchase_option,
            review.purchase_source,
            review.helpful_count,
            image_urls,
            local_paths
        ]

        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.border = self.border

            # 정렬 설정
            if col_idx in [1, 4, 8]:  # 번호, 별점, 도움이 됐어요
                cell.alignment = self.center_alignment
            else:
                cell.alignment = self.cell_alignment

    def export_reviews(
        self,
        reviews: List,
        output_dir: str,
        product_name: str
    ) -> str:
        """
        리뷰를 엑셀 파일로 내보내기

        Args:
            reviews: Review 객체 리스트
            output_dir: 출력 디렉토리
            product_name: 제품명

        Returns:
            저장된 파일 경로
        """
        # 워크북 생성
        wb = Workbook()
        ws = wb.active
        ws.title = "리뷰"

        # 헤더 설정
        self._setup_header(ws)

        # 리뷰 데이터 작성
        for idx, review in enumerate(reviews, 2):
            self._write_review_row(ws, idx, review)

        # 행 높이 자동 조절 (최소 높이 설정)
        for row_idx in range(2, len(reviews) + 2):
            ws.row_dimensions[row_idx].height = 50

        # 파일명 생성
        date_str = datetime.now().strftime('%Y%m%d')
        # 파일명에서 특수문자 제거
        safe_product_name = ''.join(c for c in product_name if c.isalnum() or c in ('-', '_', ' ', 'ㄱ-ㅎ', 'ㅏ-ㅣ', '가-힣'))
        if not safe_product_name:
            safe_product_name = 'product'

        filename = f"reviews_{safe_product_name}_{date_str}.xlsx"
        filepath = os.path.join(output_dir, filename)

        # 디렉토리 생성
        os.makedirs(output_dir, exist_ok=True)

        # 파일 저장
        wb.save(filepath)

        return filepath

    def export_summary(
        self,
        all_results: List[dict],
        output_dir: str
    ) -> str:
        """
        전체 추출 결과 요약 파일 생성

        Args:
            all_results: 각 제품별 결과 딕셔너리 리스트
                        [{'product_name': str, 'review_count': int, 'image_count': int, 'file_path': str}]
            output_dir: 출력 디렉토리

        Returns:
            저장된 파일 경로
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "추출 요약"

        # 헤더
        headers = ['제품명', '리뷰 수', '이미지 수', '저장 경로']
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = self.header_font
            cell.fill = self.header_fill
            cell.alignment = self.header_alignment
            cell.border = self.border

        # 컬럼 너비
        widths = [30, 12, 12, 60]
        for col_idx, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = width

        # 데이터 작성
        for row_idx, result in enumerate(all_results, 2):
            data = [
                result.get('product_name', ''),
                result.get('review_count', 0),
                result.get('image_count', 0),
                result.get('file_path', '')
            ]
            for col_idx, value in enumerate(data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = self.border
                cell.alignment = self.cell_alignment

        # 파일 저장
        date_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"추출요약_{date_str}.xlsx"
        filepath = os.path.join(output_dir, filename)

        os.makedirs(output_dir, exist_ok=True)
        wb.save(filepath)

        return filepath


if __name__ == "__main__":
    # 테스트
    from scraper import Review

    exporter = ExcelExporter()

    # 테스트 리뷰 생성
    test_reviews = [
        Review(
            review_number=1,
            author="테스트유저1",
            date="2025-01-01 10:00:00",
            rating=5,
            content="정말 좋은 제품입니다. 추천합니다!",
            purchase_option="50ml",
            purchase_source="네이버 페이",
            helpful_count=10,
            image_urls=["https://example.com/img1.jpg"],
            local_image_paths=["./images/review_1_1.jpg"]
        ),
        Review(
            review_number=2,
            author="테스트유저2",
            date="2025-01-02 15:30:00",
            rating=4,
            content="괜찮아요",
            purchase_option="100ml",
            purchase_source="직접 구매",
            helpful_count=5
        )
    ]

    filepath = exporter.export_reviews(test_reviews, "./test_output", "테스트제품")
    print(f"저장됨: {filepath}")
