# -*- coding: utf-8 -*-
"""
스마트스토어 리뷰 추출기 xlsb 파일을 알파리뷰 형식으로 변환
제품별로 분리하여 저장 (새 양식 적용)
"""

import pandas as pd
import os
import random
import string
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.styles import Font

# 스마트스토어 제품명 → 알파리뷰 상품코드/옵션 매핑 (정확한 제품명)
PRODUCT_MAPPING = {
    # 프라이머 선밤 50ml
    '피에이치하비 프라이머 선밤 50ml': {
        'code': 'P00000GH',
        'option': '프라이머 선밤 단품',
        'name': '프라이머-선밤-spf50-pa'
    },
    # 프라이머 선밤 베스트셀러
    '[베스트셀러] 피에이치하비 프라이머 선밤 모공프라이머 촉촉한 자외선차단': {
        'code': 'P00000GH',
        'option': '프라이머 선밤 단품',
        'name': '프라이머-선밤-spf50-pa'
    },
    # 1그램 선크림 시카세븐 인텐시브 50g
    '피에이치하비 1그램 선크림 시카세븐 인텐시브 50g 무자극 선블록 자외선': {
        'code': 'P00000FZ',
        'option': '대용량 튜브형(50g)',
        'name': '1그램-선크림-시카-세븐-spf50-pa'
    },
    # 1그램 선크림 시카세븐 인텐시브 스틱
    '피에이치하비 1그램 선크림 시카세븐 인텐시브 1g X 50매입 스틱 무자극 선블록 자외선': {
        'code': 'P00000FZ',
        'option': '휴대용 파우치형(1g*50매)',
        'name': '1그램-선크림-시카-세븐-spf50-pa'
    },
    # 핑크 비비 50g
    '피에이치하비 핑크 비비 선크림 50g 미백+주름 선블록 자외선': {
        'code': 'P00000GD',
        'option': '[쿨톤 전용] 핑크/대용량(튜브형 50g)',
        'name': '핑크-비비-톤업-선-spf50-pa'
    },
    # 핑크 비비 스틱
    '피에이치하비 핑크 비비 선크림 1gX50매입 스틱 미백+주름 선블록 자외선': {
        'code': 'P00000GD',
        'option': '[쿨톤 전용] 핑크/휴대용(1g*50매)',
        'name': '핑크-비비-톤업-선-spf50-pa'
    },
    # 1그램 선크림 소프트 매트 50g
    '피에이치하비 1그램 선크림 소프트 매트 50g 피지 무자극 선블록': {
        'code': 'P00000FX',
        'option': '대용량 튜브형(50g)',
        'name': '1그램-선크림-소프트-매트-spf50-pa'
    },
    # 1그램 선크림 소프트 매트 스틱
    '피에이치하비 1그램 선크림 소프트 매트 1gX50매입 스틱 피지 무자극 선블록': {
        'code': 'P00000FX',
        'option': '휴대용 파우치형(1g*50매)',
        'name': '1그램-선크림-소프트-매트-spf50-pa'
    },
    # 1그램 선크림 시카세븐 무기자차
    '피에이치하비 1그램 선크림 시카세븐 무기자차 피지 자외선 무자극': {
        'code': 'P00000FV',
        'option': '대용량 튜브형(50g)',
        'name': '1그램-선크림-인텐시브-프로텍션-spf50-pa'
    },
    # UV 에센셜 쉴드
    'UV 에센셜 쉴드': {
        'code': 'P00000GE',
        'option': 'UV 에센셜 쉴드 SPF50+ PA++++',
        'name': 'UV-에센셜-쉴드-SPF50-PA'
    },
}

# 한글 이름 생성용 데이터
FIRST_NAMES = ['김', '이', '박', '최', '정', '강', '조', '윤', '장', '임', '한', '오', '서', '신', '권', '황', '안', '송', '류', '전']
LAST_NAMES = ['민준', '서준', '예준', '도윤', '시우', '주원', '하준', '지호', '지후', '준서', '준우', '현우', '도현', '지훈', '건우',
              '우진', '선우', '서진', '민재', '현준', '연우', '유준', '정우', '승우', '승현', '시윤', '준혁', '은우', '지환', '승민',
              '서연', '서윤', '지우', '서현', '민서', '하은', '하윤', '윤서', '지유', '채원', '수아', '지민', '지아', '다은', '은서',
              '예은', '수빈', '소율', '예린', '아린', '예나', '소윤', '하린', '다인', '유나', '유진', '채은', '서아', '나윤', '시은']


def generate_korean_name():
    """랜덤 한글 이름 생성"""
    return random.choice(FIRST_NAMES) + random.choice(LAST_NAMES)


def generate_user_id():
    """랜덤 사용자 ID 생성 (영문+숫자)"""
    letters = random.choices(string.ascii_lowercase, k=random.randint(4, 6))
    numbers = random.choices(string.digits, k=random.randint(2, 4))
    return ''.join(letters) + ''.join(numbers)


def convert_date(excel_date):
    """엑셀 날짜 숫자를 YYYYMMDD 정수로 변환"""
    if pd.isna(excel_date):
        return int(datetime.now().strftime('%Y%m%d'))

    try:
        if isinstance(excel_date, (int, float)):
            # 엑셀 날짜 숫자 (1900년 1월 1일 기준)
            from datetime import timedelta
            base_date = datetime(1899, 12, 30)  # 엑셀 기준일
            actual_date = base_date + timedelta(days=int(excel_date))
            return int(actual_date.strftime('%Y%m%d'))
        elif isinstance(excel_date, str):
            # 문자열 날짜
            for fmt in ['%Y-%m-%d', '%Y.%m.%d', '%y.%m.%d']:
                try:
                    dt = datetime.strptime(excel_date, fmt)
                    return int(dt.strftime('%Y%m%d'))
                except:
                    continue
        elif isinstance(excel_date, datetime):
            return int(excel_date.strftime('%Y%m%d'))
    except Exception as e:
        print(f'날짜 변환 오류: {excel_date} - {e}')

    return int(datetime.now().strftime('%Y%m%d'))


def convert_rating(rating):
    """별점 변환 (1-5 범위로)"""
    if pd.isna(rating):
        return 5
    try:
        r = int(rating)
        if r > 5:
            r = 5
        elif r < 1:
            r = 1
        return r
    except:
        return 5


def get_header_template():
    """알파리뷰 헤더 템플릿 로드 (새 양식)"""
    template_path = r'C:\Users\Gromeet\Desktop\alphareview_review_upload_form.xlsx'

    if os.path.exists(template_path):
        df = pd.read_excel(template_path, header=None, nrows=2)
        return df.iloc[0].tolist(), df.iloc[1].tolist()

    # 새 양식 기본 헤더 (16컬럼)
    header_row1 = [
        '[필수] 일괄 업로드 시 최대 100건 제한',
        "[필수]'일반', 'SNS' 중 택 하나",
        '[필수]cafe24상에서 사용하는 상품코드',
        None,
        '[필수]YYYYMMDD 형식',
        '[필수]',
        '[필수]',
        "리뷰유형이 'SNS'인 경우 필수",
        '[필수]1~5점 사이',
        '[필수]',
        '이미지파일 URL주소',
        None, None, None, None,
        '동영상 URL주소'
    ]
    header_row2 = [
        '번호', '리뷰유형', '상품코드', '상품옵션', '작성일', '작성자이름', '작성자ID', 'SNSID',
        '리뷰평점', '리뷰내용', '사진첨부1', '사진첨부2', '사진첨부3', '사진첨부4', '사진첨부5', '동영상첨부1'
    ]
    return header_row1, header_row2


def get_product_info(product_name):
    """제품명으로 상품코드와 옵션 찾기"""
    # 정확히 매칭
    if product_name in PRODUCT_MAPPING:
        return PRODUCT_MAPPING[product_name]

    # 부분 매칭
    for key, value in PRODUCT_MAPPING.items():
        if key in product_name or product_name in key:
            return value

    # 키워드로 매칭 (여러 변형 체크)
    is_stick = '스틱' in product_name or '1g' in product_name or '매입' in product_name or '1gX' in product_name

    # 프라이머/선밤 (모든 변형)
    if any(kw in product_name for kw in ['프라이머', '선밤', '모공']):
        return {
            'code': 'P00000GH',
            'option': '프라이머 선밤 단품',
            'name': '프라이머-선밤-spf50-pa'
        }

    # 시카세븐 인텐시브 (무기자차 제외)
    if any(kw in product_name for kw in ['시카세븐', '시카 세븐', '인텐시브']):
        if '무기자차' in product_name:
            return {
                'code': 'P00000FV',
                'option': '대용량 튜브형(50g)',
                'name': '1그램-선크림-인텐시브-프로텍션-spf50-pa'
            }
        elif is_stick:
            return {
                'code': 'P00000FZ',
                'option': '휴대용 파우치형(1g*50매)',
                'name': '1그램-선크림-시카-세븐-spf50-pa'
            }
        else:
            return {
                'code': 'P00000FZ',
                'option': '대용량 튜브형(50g)',
                'name': '1그램-선크림-시카-세븐-spf50-pa'
            }

    # 핑크 비비
    if '핑크' in product_name and '비비' in product_name:
        if is_stick:
            return {
                'code': 'P00000GD',
                'option': '[쿨톤 전용] 핑크/휴대용(1g*50매)',
                'name': '핑크-비비-톤업-선-spf50-pa'
            }
        else:
            return {
                'code': 'P00000GD',
                'option': '[쿨톤 전용] 핑크/대용량(튜브형 50g)',
                'name': '핑크-비비-톤업-선-spf50-pa'
            }

    # 소프트 매트
    if '소프트' in product_name or '매트' in product_name:
        if is_stick:
            return {
                'code': 'P00000FX',
                'option': '휴대용 파우치형(1g*50매)',
                'name': '1그램-선크림-소프트-매트-spf50-pa'
            }
        else:
            return {
                'code': 'P00000FX',
                'option': '대용량 튜브형(50g)',
                'name': '1그램-선크림-소프트-매트-spf50-pa'
            }

    # 무기자차
    if '무기자차' in product_name:
        return {
            'code': 'P00000FV',
            'option': '대용량 튜브형(50g)',
            'name': '1그램-선크림-인텐시브-프로텍션-spf50-pa'
        }

    # UV 에센셜 쉴드
    if any(kw in product_name for kw in ['UV', '에센셜', '쉴드']):
        return {
            'code': 'P00000GE',
            'option': 'UV 에센셜 쉴드 SPF50+ PA++++',
            'name': 'UV-에센셜-쉴드-SPF50-PA'
        }

    # 매칭 안됨
    return None


def convert_smartstore_to_alphareview():
    """스마트스토어 리뷰를 알파리뷰 형식으로 변환 (새 양식)"""

    input_file = r'C:\Users\Gromeet\Desktop\스마트스토어 리뷰 추출기 (1)1.xlsb'
    output_dir = r'C:\Users\Gromeet\Desktop\리뷰추출\output\smartstore_alphareview'

    # 기존 파일 삭제 (열려있는 파일은 건너뜀)
    if os.path.exists(output_dir):
        for f in os.listdir(output_dir):
            if f.endswith('.xlsx') and not f.startswith('~$'):
                try:
                    os.remove(os.path.join(output_dir, f))
                except PermissionError:
                    print(f'  [경고] 파일 삭제 불가 (사용 중): {f}')

    os.makedirs(output_dir, exist_ok=True)

    # xlsb 파일 읽기 (시트 3, 헤더 행 6)
    print('스마트스토어 리뷰 파일 읽는 중...')
    df = pd.read_excel(input_file, engine='pyxlsb', sheet_name=3, header=None)

    # 헤더 행 찾기 (행 6)
    header_row_idx = 6
    headers = df.iloc[header_row_idx].tolist()

    # 데이터만 추출 (행 7부터)
    data_df = df.iloc[header_row_idx + 1:].copy()
    data_df.columns = range(len(headers))

    # 빈 행 제거
    data_df = data_df.dropna(subset=[5], how='all')  # 상품명이 있는 행만
    data_df = data_df[data_df[5].notna()]

    print(f'총 {len(data_df)}개 리뷰 발견')

    # 컬럼 인덱스 매핑
    # 5: 상품명, 6: 옵션, 7: 날짜, 8: 작성자, 11: 평점, 14: 이미지, 15: 리뷰내용

    # 헤더 템플릿 로드
    header_row1, header_row2 = get_header_template()

    # 새 양식 컬럼 (16컬럼)
    columns = ['번호', '리뷰유형', '상품코드', '상품옵션', '작성일', '작성자이름', '작성자ID', 'SNSID',
               '리뷰평점', '리뷰내용', '사진첨부1', '사진첨부2', '사진첨부3', '사진첨부4', '사진첨부5', '동영상첨부1']

    # 제품 코드별로 그룹화
    product_reviews = {}  # {제품코드: [리뷰들]}

    for _, row in data_df.iterrows():
        product_name = row[5]
        if pd.isna(product_name):
            continue

        # 제품 정보 찾기
        product_info = get_product_info(product_name)
        if not product_info:
            print(f'  [경고] 매핑 없음: {product_name}')
            continue

        product_code = product_info['code']
        product_option = product_info['option']
        product_short_name = product_info['name']

        # 이미지 URL 파싱 (|로 구분된 여러 이미지)
        photos = ['', '', '', '', '']
        if pd.notna(row[14]):
            img_urls = str(row[14]).split('|')
            for i, url in enumerate(img_urls[:5]):  # 최대 5개
                photos[i] = url.strip()

        # 리뷰 데이터 생성 (새 양식)
        review = {
            '번호': 0,  # 나중에 재정렬
            '리뷰유형': '일반',
            '상품코드': product_code,
            '상품옵션': product_option,
            '작성일': convert_date(row[7]),
            '작성자이름': generate_korean_name(),
            '작성자ID': generate_user_id(),
            'SNSID': '',
            '리뷰평점': convert_rating(row[11]),
            '리뷰내용': str(row[15]) if pd.notna(row[15]) else '',
            '사진첨부1': photos[0],
            '사진첨부2': photos[1],
            '사진첨부3': photos[2],
            '사진첨부4': photos[3],
            '사진첨부5': photos[4],
            '동영상첨부1': ''
        }

        if product_short_name not in product_reviews:
            product_reviews[product_short_name] = []
        product_reviews[product_short_name].append(review)

    print(f'\n{len(product_reviews)}개 제품으로 분류됨')

    total_files = 0

    for product_name, reviews in product_reviews.items():
        print(f'\n[{product_name}] {len(reviews)}개 리뷰')

        # 파일 저장 (100개씩)
        file_idx = 1
        for i in range(0, len(reviews), 100):
            batch = reviews[i:i+100]

            # 번호 재정렬
            for j, r in enumerate(batch, 1):
                r['번호'] = j

            df_out = pd.DataFrame(batch, columns=columns)

            # 헤더 행 추가
            header_df = pd.DataFrame([header_row1, header_row2], columns=columns)
            final_df = pd.concat([header_df, df_out], ignore_index=True)

            filename = f'alphareview_{product_name}_{file_idx:03d}.xlsx'
            filepath = os.path.join(output_dir, filename)

            # 저장
            final_df.to_excel(filepath, index=False, header=False)

            # 스타일 적용
            apply_styles(filepath)

            print(f'  저장: {filename} ({len(batch)}개 리뷰)')
            file_idx += 1
            total_files += 1

    print(f'\n완료! 총 {total_files}개 파일 생성')
    print(f'저장 위치: {output_dir}')


def apply_styles(filepath):
    """알파리뷰 형식에 맞는 스타일 적용"""
    wb = load_workbook(filepath)
    ws = wb.active

    # Noto Sans KR 폰트 적용
    font_normal = Font(name='Noto Sans KR', size=11)
    font_gray = Font(name='Noto Sans KR', size=11, color='838589')

    for row in ws.iter_rows():
        for cell in row:
            cell.font = font_normal

    # C열 (상품코드) 3행부터 회색 적용
    for row_idx in range(3, ws.max_row + 1):
        cell = ws.cell(row=row_idx, column=3)
        cell.font = font_gray

    wb.save(filepath)


if __name__ == "__main__":
    convert_smartstore_to_alphareview()
