# -*- coding: utf-8 -*-
"""
설득용 리뷰 정리 스크립트
네트워크 경로의 리뷰와 이미지를 하나의 엑셀로 통합
"""

import pandas as pd
import os
from collections import defaultdict

def organize_persuasive_reviews():
    """설득용 리뷰를 정리하여 하나의 엑셀로 통합"""

    # 입력 경로
    input_path = r'//gromeet/11. 유비드/피에이치하비/05. 마케팅/02. 리뷰/리뷰/설득용 리뷰'
    excel_file = os.path.join(input_path, '설득용 리뷰.xlsx')

    # 출력 경로
    output_file = r'C:\Users\Gromeet\Desktop\리뷰추출\설득용_리뷰_통합.xlsx'

    # 엑셀 파일 읽기
    print('엑셀 파일 읽는 중...')
    df = pd.read_excel(excel_file)
    print(f'총 {len(df)}개 리뷰 로드됨')

    # 제품별 폴더의 이미지 파일 수집
    print('\n이미지 파일 수집 중...')
    image_map = defaultdict(list)

    folders = [d for d in os.listdir(input_path) if os.path.isdir(os.path.join(input_path, d))]

    for folder in folders:
        folder_path = os.path.join(input_path, folder)
        files = [f for f in os.listdir(folder_path)
                if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]

        for file in files:
            # review_번호_사진번호 형식 추출
            if file.startswith('review_'):
                parts = file.split('_')
                if len(parts) >= 3:
                    review_num = int(parts[1])
                    photo_num = parts[2].split('.')[0]
                    image_map[review_num].append((int(photo_num), file))

        print(f'  [{folder}] {len(files)}개 이미지')

    # 각 리뷰에 이미지 파일명 추가
    max_photos = 5  # 최대 사진 개수
    photo_columns = [f'사진{i+1}' for i in range(max_photos)]

    for col in photo_columns:
        df[col] = None

    for idx, row in df.iterrows():
        review_num = row['리뷰 번호']

        if review_num in image_map:
            # 사진 번호 순으로 정렬
            photos = sorted(image_map[review_num], key=lambda x: x[0])

            for i, (photo_num, filename) in enumerate(photos[:max_photos]):
                df.at[idx, f'사진{i+1}'] = filename

    # 결과 저장
    print(f'\n엑셀 파일 저장 중: {output_file}')
    df.to_excel(output_file, index=False)

    # 통계 출력
    print(f'\n완료!')
    print(f'총 리뷰: {len(df)}개')
    print(f'사진 있는 리뷰: {df["사진1"].notna().sum()}개')
    print(f'저장 위치: {output_file}')

    # 제품별 통계
    print('\n제품별 리뷰 개수:')
    for product, count in df['제품명'].value_counts().items():
        print(f'  {product}: {count}개')

if __name__ == "__main__":
    organize_persuasive_reviews()
