# -*- coding: utf-8 -*-
"""
Excel 파일에서 이미지 URL 제거 스크립트
"""

import pandas as pd
import os

def clean_image_urls(input_dir):
    """output 폴더 내 모든 Excel 파일에서 이미지 URL 제거"""

    exclude_folders = ['스스', 'alphareview_converted']

    total_cleaned = 0

    for folder in os.listdir(input_dir):
        folder_path = os.path.join(input_dir, folder)
        if not os.path.isdir(folder_path):
            continue
        if folder in exclude_folders:
            continue

        for f in os.listdir(folder_path):
            if f.endswith('.xlsx') and not f.startswith('~'):
                filepath = os.path.join(folder_path, f)

                try:
                    df = pd.read_excel(filepath)

                    if '이미지 URL' in df.columns:
                        # 이미지 URL이 있는 행 수
                        has_images = df['이미지 URL'].notna().sum()

                        if has_images > 0:
                            # 이미지 URL 컬럼 비우기
                            df['이미지 URL'] = None
                            df.to_excel(filepath, index=False)
                            total_cleaned += has_images
                            print(f"정리: {folder}/{f} - {has_images}개 이미지 URL 제거")

                except Exception as e:
                    print(f"오류: {folder}/{f} - {e}")

    print(f"\n완료! 총 {total_cleaned}개 이미지 URL 제거됨")
    return total_cleaned


if __name__ == "__main__":
    input_dir = r"C:\Users\Gromeet\Desktop\리뷰추출\output"

    print("=" * 50)
    print("이미지 URL 제거 스크립트")
    print("=" * 50)
    print(f"대상 폴더: {input_dir}")
    print()

    confirm = input("모든 Excel 파일에서 이미지 URL을 제거하시겠습니까? (y/n): ")

    if confirm.lower() == 'y':
        clean_image_urls(input_dir)
    else:
        print("취소되었습니다.")
