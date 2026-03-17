# -*- coding: utf-8 -*-
"""
리뷰 데이터를 alphareview 업로드 양식으로 변환
100개씩 분할하여 저장
"""

import pandas as pd
import os
import re
import random
import string
from datetime import datetime

# 상품코드 매핑
PRODUCT_CODE_MAP = {
    '1그램-선크림-소프트-매트-spf50-pa': 'P00000FX',
    '1그램-선크림-소프트-매트-spf50-pa-50개입': 'P00000FW',
    '1그램-선크림-시카-세븐-spf50-pa': 'P00000FZ',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa': 'P00000FV',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa-50개입': 'P00000FU',
    '1그램-선크림-인텐시브-프로텍션-트래블키트-10개입': 'P00000GF',
    '베이지-비비-톤업-선-spf50-pa': 'P00000GB',
    '베이지-비비-톤업-선-spf50-pa-50개입': 'P00000GA',
    '프라이머-선밤-spf50-pa': 'P00000GH',
    '프라이머-선밤-더블-세트-spf50-pa': 'P00000GH',
    '핑크-비비-톤업-선-spf50-pa': 'P00000GD',
    '핑크-비비-톤업-선-spf50-pa-50개입': 'P00000GC',
}

# 상품옵션 매핑
PRODUCT_OPTION_MAP = {
    '1그램-선크림-소프트-매트-spf50-pa': '대용량 튜브형(50g)',
    '1그램-선크림-소프트-매트-spf50-pa-50개입': '휴대용 스틱형(1g x 50개)',
    '1그램-선크림-시카-세븐-spf50-pa': '대용량 튜브형(50g)',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa': '대용량 튜브형(50g)',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa-50개입': '휴대용 스틱형(1g x 50개)',
    '1그램-선크림-인텐시브-프로텍션-트래블키트-10개입': '인텐시브 프로텍션(1g 스틱형 10개입)',
    '베이지-비비-톤업-선-spf50-pa': '[웜톤 전용] 베이지/대용량(튜브형 50g)',
    '베이지-비비-톤업-선-spf50-pa-50개입': '[웜톤 전용] 베이지/휴대용(1g 스틱형 50개)',
    '프라이머-선밤-spf50-pa': '프라이머 선밤 단품',
    '프라이머-선밤-더블-세트-spf50-pa': '프라이머 선밤 더블세트(본품 2개)',
    '핑크-비비-톤업-선-spf50-pa': '[쿨톤 전용] 핑크/대용량(튜브형 50g)',
    '핑크-비비-톤업-선-spf50-pa-50개입': '[쿨톤 전용] 핑크/휴대용(1g 스틱형 50개)',
}

# 제외할 폴더
EXCLUDE_FOLDERS = ['스스', 'alphareview_converted']

# 한글 성씨
KOREAN_SURNAMES = ['김', '이', '박', '최', '정', '강', '조', '윤', '장', '임', '한', '오', '서', '신', '권', '황', '안', '송', '류', '홍']

# 한글 이름 글자
KOREAN_NAME_CHARS = ['민', '서', '지', '예', '수', '현', '윤', '하', '은', '채', '유', '아', '연', '소', '다', '준', '우', '진', '호', '영', '혜', '미', '정', '희', '나', '린', '율', '원', '경', '주']


def generate_korean_name():
    """3글자 한글 이름 생성"""
    surname = random.choice(KOREAN_SURNAMES)
    name1 = random.choice(KOREAN_NAME_CHARS)
    name2 = random.choice(KOREAN_NAME_CHARS)
    return f"{surname}{name1}{name2}"


def generate_user_id():
    """아이디처럼 보이는 랜덤 ID 생성"""
    patterns = [
        # 영문 + 숫자
        lambda: ''.join(random.choices(string.ascii_lowercase, k=random.randint(4, 6))) + str(random.randint(1, 99)),
        # 영문 + 숫자 + 영문
        lambda: ''.join(random.choices(string.ascii_lowercase, k=3)) + str(random.randint(10, 99)) + ''.join(random.choices(string.ascii_lowercase, k=2)),
        # 이름식 영문
        lambda: random.choice(['happy', 'love', 'pretty', 'cute', 'sunny', 'sweet', 'cool', 'nice', 'good', 'best']) + str(random.randint(1, 999)),
        # 영문소문자
        lambda: ''.join(random.choices(string.ascii_lowercase, k=random.randint(5, 8))) + str(random.randint(1, 9)),
        # 영문_숫자
        lambda: ''.join(random.choices(string.ascii_lowercase, k=4)) + '_' + str(random.randint(10, 99)),
    ]
    return random.choice(patterns)()


def convert_date(date_str):
    """날짜 형식 변환: YY.MM.DD -> YYYYMMDD (정수형 반환)"""
    if pd.isna(date_str):
        return int(datetime.now().strftime('%Y%m%d'))

    date_str = str(date_str).strip()

    # YY.MM.DD. 형식
    match = re.match(r'(\d{2})\.(\d{2})\.(\d{2})\.?', date_str)
    if match:
        year = int(match.group(1))
        year = 2000 + year if year < 50 else 1900 + year
        return int(f"{year}{match.group(2)}{match.group(3)}")

    # YYYY-MM-DD 형식
    match = re.match(r'(\d{4})-(\d{2})-(\d{2})', date_str)
    if match:
        return int(f"{match.group(1)}{match.group(2)}{match.group(3)}")

    return int(datetime.now().strftime('%Y%m%d'))


def split_image_urls(image_url):
    """이미지 URL을 분리하여 리스트로 반환 (최대 6개, 썸네일 제외용)"""
    if pd.isna(image_url) or str(image_url).strip() == '':
        return [None] * 6

    url_str = str(image_url).strip()
    urls = []

    # 여러 구분자로 분리 시도 (줄바꿈 우선)
    if '\n' in url_str:
        urls = [u.strip() for u in url_str.split('\n') if u.strip()]
    elif ',' in url_str:
        urls = [u.strip() for u in url_str.split(',') if u.strip()]
    elif ' ' in url_str and 'http' in url_str:
        urls = [u.strip() for u in url_str.split() if u.strip().startswith('http')]
    else:
        urls = [url_str] if url_str.startswith('http') else []

    # 유효한 URL만 필터링
    urls = [u for u in urls if u and u.startswith('http')]

    # 6개로 맞추기 (썸네일 제외 후 5개 사용)
    while len(urls) < 6:
        urls.append(None)

    return urls[:6]


def clean_review_content(content):
    """리뷰 내용에서 [] 안의 텍스트 제거"""
    if pd.isna(content) or str(content).strip() == '':
        return ''
    content = str(content)
    # [] 안의 내용 제거
    content = re.sub(r'\[.*?\]', '', content)
    # 연속 공백 정리
    content = re.sub(r'\s+', ' ', content).strip()
    return content


def convert_reviews_to_alphareview(input_dir, output_dir):
    """모든 리뷰를 alphareview 양식으로 제품별로 변환"""

    # alphareview 양식 헤더 읽기 (header=None으로 읽어서 컬럼명 자동 변경 방지)
    template_path = r"C:\Users\Gromeet\Desktop\alphareview_review_upload_form.xlsx"
    try:
        df_template = pd.read_excel(template_path, header=None, nrows=1)
        # 첫 번째 행을 리스트로 변환 (nan은 그대로 유지)
        header_row = df_template.iloc[0].tolist()
    except Exception as e:
        print(f"경고: 양식 파일을 읽을 수 없습니다: {e}")
        header_row = None

    # 제품별 리뷰 저장
    product_reviews = {}

    # output 폴더 내 모든 제품 폴더 탐색
    for item in os.listdir(input_dir):
        # 제외 폴더 스킵
        if item in EXCLUDE_FOLDERS:
            continue

        item_path = os.path.join(input_dir, item)
        if not os.path.isdir(item_path):
            continue

        # 상품코드 확인
        product_code = PRODUCT_CODE_MAP.get(item)
        if not product_code:
            print(f"경고: 상품코드 없음 - {item}")
            continue

        product_option = PRODUCT_OPTION_MAP.get(item, '')

        # 제품별 리뷰 리스트 초기화
        if item not in product_reviews:
            product_reviews[item] = []

        # xlsx 파일 찾기
        for f in os.listdir(item_path):
            if f.endswith('.xlsx') and not f.startswith('~'):
                xlsx_path = os.path.join(item_path, f)
                print(f"처리 중: {item}/{f}")

                try:
                    df = pd.read_excel(xlsx_path)

                    for _, row in df.iterrows():
                        # 이미지 URL 분리 (각 셀에 1개씩)
                        images = split_image_urls(row.get('이미지 URL'))

                        # 3글자 이름 생성
                        name = generate_korean_name()

                        # 리뷰 내용에서 [] 제거
                        review_content = clean_review_content(row.get('리뷰 내용'))

                        # images[1]은 썸네일이므로 제외, 나머지 앞으로 당김
                        review = {
                            '번호': 0,  # 나중에 재정렬
                            '리뷰종류': '일반',
                            '상품코드': product_code,
                            '상품옵션': product_option,
                            '작성일': convert_date(row.get('작성일')),
                            '작성자이름': name,
                            '작성자ID': generate_user_id(),
                            'SNSID': '',
                            '만족도': int(row.get('평점', 5)) if pd.notna(row.get('평점')) else 5,
                            '리뷰내용': review_content,
                            '사진첨부1': images[0],
                            '사진첨부2': images[2],
                            '사진첨부3': images[3],
                            '사진첨부4': images[4],
                            '사진첨부5': images[5],
                            '동영상첨부1': None,
                        }
                        product_reviews[item].append(review)

                except Exception as e:
                    print(f"  오류: {e}")
                    continue

    # alphareview 양식 컬럼 순서
    columns = ['번호', '리뷰종류', '상품코드', '상품옵션', '작성일', '작성자이름',
               '작성자ID', 'SNSID', '만족도', '리뷰내용',
               '사진첨부1', '사진첨부2', '사진첨부3', '사진첨부4', '사진첨부5', '동영상첨부1']

    # 출력 폴더 생성
    os.makedirs(output_dir, exist_ok=True)

    # 기존 파일 삭제 (파일이 열려있으면 건너뛰기)
    for f in os.listdir(output_dir):
        if f.startswith('alphareview_') and f.endswith('.xlsx'):
            try:
                os.remove(os.path.join(output_dir, f))
            except PermissionError:
                print(f"경고: {f} 파일이 사용 중입니다. 덮어쓰기합니다.")
                continue

    total_files = 0
    total_reviews = 0

    # 제품별로 100개씩 분할하여 저장
    for product_name, reviews in product_reviews.items():
        if not reviews:
            continue

        print(f"\n[{product_name}] {len(reviews)}개 리뷰")
        total_reviews += len(reviews)

        df_product = pd.DataFrame(reviews)
        product_files = (len(reviews) + 99) // 100

        for i in range(product_files):
            start_idx = i * 100
            end_idx = min((i + 1) * 100, len(reviews))

            df_chunk = df_product.iloc[start_idx:end_idx].copy()

            # 번호 재정렬 (1부터 시작)
            df_chunk['번호'] = range(1, len(df_chunk) + 1)

            # 양식 컬럼만 선택
            df_chunk = df_chunk[columns]

            # 파일명: alphareview_{제품명}_{번호}.xlsx
            filename = f"alphareview_{product_name}_{i+1:03d}.xlsx"
            filepath = os.path.join(output_dir, filename)

            # 헤더가 있으면 설명 행 추가
            if header_row:
                # 설명 헤더 행 생성
                header_df = pd.DataFrame([header_row], columns=columns)
                # 컬럼명 행 생성
                column_df = pd.DataFrame([columns], columns=columns)
                # 데이터와 합치기
                final_df = pd.concat([header_df, column_df, df_chunk], ignore_index=True)
                final_df.to_excel(filepath, index=False, header=False)

                # 폰트를 Noto Sans KR로 변경 및 상품코드 색상 적용
                from openpyxl import load_workbook
                from openpyxl.styles import Font

                wb = load_workbook(filepath)
                ws = wb.active

                # 모든 셀의 폰트를 Noto Sans KR로 설정
                for row_idx, row in enumerate(ws.iter_rows(), start=1):
                    for col_idx, cell in enumerate(row, start=1):
                        # 기본 폰트 설정
                        if row_idx <= 2:
                            # 1-2행: 헤더 (검은색)
                            cell.font = Font(name='Noto Sans KR', size=11)
                        elif col_idx == 3:
                            # 3행 이후 C열(상품코드): 회색
                            cell.font = Font(name='Noto Sans KR', size=11, color='FF838589')
                        else:
                            # 나머지: 기본
                            cell.font = Font(name='Noto Sans KR', size=11)

                wb.save(filepath)
            else:
                df_chunk.to_excel(filepath, index=False)

            print(f"  저장: {filename} ({len(df_chunk)}개 리뷰)")
            total_files += 1

    print(f"\n완료! 총 {total_reviews}개 리뷰, {total_files}개 파일 생성됨")
    print(f"저장 위치: {output_dir}")
    return total_files


if __name__ == "__main__":
    input_dir = r"C:\Users\Gromeet\Desktop\리뷰추출\output"
    output_dir = r"C:\Users\Gromeet\Desktop\리뷰추출\output\alphareview_converted"

    convert_reviews_to_alphareview(input_dir, output_dir)
