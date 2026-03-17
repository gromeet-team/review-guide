# -*- coding: utf-8 -*-
"""생성된 파일의 네트워크 경로 확인"""

import pandas as pd

filepath = r'C:\Users\Gromeet\Desktop\리뷰추출\output\설득용_alphareview\alphareview_설득용_통합_20260114_161628.xlsx'

# header=None으로 읽기
df = pd.read_excel(filepath, header=None)

print('='*80)
print('처음 3개 데이터 행의 사진 경로 확인 (행 인덱스 2부터):')
print('='*80)

# 컬럼 인덱스: 0=번호, 2=상품코드, 10=사진첨부1, 11=사진첨부2, ...
for row_idx in range(2, min(5, len(df))):  # 행 2, 3, 4 (헤더 제외 첫 3개 데이터)
    row = df.iloc[row_idx]
    print(f"\n[리뷰 {row[0]}] {row[2]}")
    # 사진첨부1~5: 컬럼 인덱스 10~14
    for i in range(10, 15):
        if pd.notna(row[i]):
            print(f"  사진첨부{i-9}: {row[i]}")
