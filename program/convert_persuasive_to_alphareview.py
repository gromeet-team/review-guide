# -*- coding: utf-8 -*-
"""
설득용 리뷰를 alphareview 업로드 양식으로 변환
"""

import pandas as pd
import os
import random
import string
from datetime import datetime

# 상품코드 매핑
PRODUCT_CODE_MAP = {
    '1그램-선크림-소프트-매트-spf50-pa': 'P00000FX',
    '1그램-선크림-시카-세븐-spf50-pa': 'P00000FZ',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa': 'P00000FV',
    '베이지-비비-톤업-선-spf50-pa': 'P00000GB',
    '핑크-비비-톤업-선-spf50-pa': 'P00000GD',
    '프라이머-선밤-spf50-pa': 'P00000GH',
}

# 상품옵션 매핑
PRODUCT_OPTION_MAP = {
    '1그램-선크림-소프트-매트-spf50-pa': '대용량 튜브형(50g)',
    '1그램-선크림-시카-세븐-spf50-pa': '대용량 튜브형(50g)',
    '1그램-선크림-인텐시브-프로텍션-spf50-pa': '대용량 튜브형(50g)',
    '베이지-비비-톤업-선-spf50-pa': '[웜톤 전용] 베이지/대용량(튜브형 50g)',
    '핑크-비비-톤업-선-spf50-pa': '[쿨톤 전용] 핑크/대용량(튜브형 50g)',
    '프라이머-선밤-spf50-pa': '프라이머 선밤 단품',
}

# 제품명 정규화
PRODUCT_NAME_MAP = {
    '1그램 선크림 소프트 매트': '1그램-선크림-소프트-매트-spf50-pa',
    '1그램 선크림 시카 세븐': '1그램-선크림-시카-세븐-spf50-pa',
    '1그램 선크림 인텐시브 프로텍션': '1그램-선크림-인텐시브-프로텍션-spf50-pa',
    '베이지 비비 톤업 선': '베이지-비비-톤업-선-spf50-pa',
    '핑크 비비 톤업 선': '핑크-비비-톤업-선-spf50-pa',
    '프라이머 선밤': '프라이머-선밤-spf50-pa',
}

# 제품명과 폴더명 매핑
PRODUCT_FOLDER_MAP = {
    '1그램 선크림 소프트 매트': '(1-5) 1그램-선크림-소프트-매트',
    '1그램 선크림 시카 세븐': '(6-10) 1그램-선크림-시카-세븐',
    '1그램 선크림 인텐시브 프로텍션': '(11-15) 1그램-선크림-인텐시브-프로텍션',
    '베이지 비비 톤업 선': '(16-20) 베이지-비비-톤업-선',
    '핑크 비비 톤업 선': '(21-25) 핑크-비비-톤업-선',
    '프라이머 선밤': '(26-30) 프라이머-선밤',
}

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
        lambda: ''.join(random.choices(string.ascii_lowercase, k=random.randint(4, 6))) + str(random.randint(1, 99)),
        lambda: ''.join(random.choices(string.ascii_lowercase, k=3)) + str(random.randint(10, 99)) + ''.join(random.choices(string.ascii_lowercase, k=2)),
        lambda: random.choice(['happy', 'love', 'pretty', 'cute', 'sunny', 'sweet', 'cool', 'nice', 'good', 'best']) + str(random.randint(1, 999)),
        lambda: ''.join(random.choices(string.ascii_lowercase, k=random.randint(5, 8))) + str(random.randint(1, 9)),
        lambda: ''.join(random.choices(string.ascii_lowercase, k=4)) + '_' + str(random.randint(10, 99)),
    ]
    return random.choice(patterns)()


def convert_to_network_path(filename, product_name_orig, image_base_path):
    """파일명을 네트워크 경로로 변환"""
    if not filename or pd.isna(filename):
        return None

    # 제품명으로 폴더명 찾기
    folder_name = PRODUCT_FOLDER_MAP.get(product_name_orig)
    if not folder_name:
        return None

    # 네트워크 경로 생성 (슬래시를 백슬래시로 변경)
    network_path = f"{image_base_path}\\{folder_name}\\{filename}"

    return network_path


def convert_persuasive_to_alphareview():
    """설득용 리뷰를 alphareview 양식으로 변환"""

    # alphareview 양식 헤더 읽기 (기존 생성된 파일에서 가져오기)
    header_row = None
    template_dir = r"C:\Users\Gromeet\Desktop\리뷰추출\output\alphareview_converted"

    try:
        if os.path.exists(template_dir):
            files = [f for f in os.listdir(template_dir) if f.endswith('.xlsx')]
            if files:
                template_path = os.path.join(template_dir, files[0])
                df_template = pd.read_excel(template_path, header=None, nrows=1)
                header_row = df_template.iloc[0].tolist()
                print(f"헤더 로드 성공: {files[0]}")
    except Exception as e:
        print(f"헤더 로드 실패: {e}")

    if not header_row:
        print("경고: 양식 파일을 찾을 수 없습니다. 헤더 없이 진행합니다.")

    # 설득용 리뷰 파일 읽기
    input_file = r'C:\Users\Gromeet\Desktop\리뷰추출\설득용_리뷰_통합.xlsx'
    print(f'리뷰 파일 읽는 중: {input_file}')
    df = pd.read_excel(input_file)
    print(f'총 {len(df)}개 리뷰 로드됨')

    # 이미지 경로
    image_base_path = r'//gromeet/11. 유비드/피에이치하비/05. 마케팅/02. 리뷰/리뷰/설득용 리뷰'

    # 제품별 리뷰 저장
    product_reviews = {}

    for idx, row in df.iterrows():
        product_name_orig = row['제품명']

        # 제품명 정규화
        product_name = PRODUCT_NAME_MAP.get(product_name_orig)
        if not product_name:
            print(f"경고: 매핑되지 않은 제품명 - {product_name_orig}")
            continue

        # 상품코드 및 옵션
        product_code = PRODUCT_CODE_MAP.get(product_name)
        product_option = PRODUCT_OPTION_MAP.get(product_name, '')

        if not product_code:
            print(f"경고: 상품코드 없음 - {product_name}")
            continue

        # 제품별 리뷰 리스트 초기화
        if product_name not in product_reviews:
            product_reviews[product_name] = []

        # 사진 파일명 수집 및 네트워크 경로로 변환
        photos = []
        for i in range(1, 6):
            photo_col = f'사진{i}'
            if pd.notna(row.get(photo_col)):
                filename = row[photo_col]
                # 네트워크 경로로 변환
                network_path = convert_to_network_path(filename, product_name_orig, image_base_path)
                photos.append(network_path)

        # 리뷰 데이터 생성
        review = {
            '번호': 0,  # 나중에 재정렬
            '리뷰종류': '일반',
            '상품코드': product_code,
            '상품옵션': product_option,
            '작성일': int(datetime.now().strftime('%Y%m%d')),  # 오늘 날짜
            '작성자이름': generate_korean_name(),
            '작성자ID': generate_user_id(),
            'SNSID': '',
            '만족도': 5,  # 설득용 리뷰는 모두 5점
            '리뷰내용': str(row['내용']),
            '사진첨부1': photos[0] if len(photos) > 0 else None,
            '사진첨부2': photos[1] if len(photos) > 1 else None,
            '사진첨부3': photos[2] if len(photos) > 2 else None,
            '사진첨부4': photos[3] if len(photos) > 3 else None,
            '사진첨부5': photos[4] if len(photos) > 4 else None,
            '동영상첨부1': None,
        }

        product_reviews[product_name].append(review)

    # alphareview 양식 컬럼 순서
    columns = ['번호', '리뷰종류', '상품코드', '상품옵션', '작성일', '작성자이름',
               '작성자ID', 'SNSID', '만족도', '리뷰내용',
               '사진첨부1', '사진첨부2', '사진첨부3', '사진첨부4', '사진첨부5', '동영상첨부1']

    # 출력 폴더 생성
    output_dir = r"C:\Users\Gromeet\Desktop\리뷰추출\output\설득용_alphareview"
    os.makedirs(output_dir, exist_ok=True)

    # 기존 파일 삭제
    for f in os.listdir(output_dir):
        if f.startswith('alphareview_') and f.endswith('.xlsx'):
            try:
                os.remove(os.path.join(output_dir, f))
            except PermissionError:
                print(f"경고: {f} 파일이 사용 중입니다. 덮어쓰기합니다.")
                continue

    # 모든 리뷰를 하나로 통합
    all_reviews = []
    for product_name, reviews in product_reviews.items():
        if reviews:
            print(f"[{product_name}] {len(reviews)}개 리뷰")
            all_reviews.extend(reviews)

    if not all_reviews:
        print("리뷰가 없습니다.")
        return 0

    print(f"\n총 {len(all_reviews)}개 리뷰를 하나의 파일로 통합")

    # 데이터프레임 생성
    df_all = pd.DataFrame(all_reviews)

    # 번호 재정렬 (1부터 시작)
    df_all['번호'] = range(1, len(df_all) + 1)

    # 양식 컬럼만 선택
    df_all = df_all[columns]

    # 파일명 (타임스탬프 추가하여 덮어쓰기 방지)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"alphareview_설득용_통합_{timestamp}.xlsx"
    filepath = os.path.join(output_dir, filename)

    # 헤더가 있으면 설명 행 추가
    if header_row:
        # 설명 헤더 행 생성
        header_df = pd.DataFrame([header_row], columns=columns)
        # 컬럼명 행 생성
        column_df = pd.DataFrame([columns], columns=columns)
        # 데이터와 합치기
        final_df = pd.concat([header_df, column_df, df_all], ignore_index=True)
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
        df_all.to_excel(filepath, index=False)

    print(f"\n완료! {filename} 저장됨 ({len(df_all)}개 리뷰)")
    print(f"저장 위치: {output_dir}")

    return 1


if __name__ == "__main__":
    convert_persuasive_to_alphareview()
