"""
이미지 다운로더 모듈
리뷰에 첨부된 이미지를 다운로드합니다.
"""

import os
import re
from typing import List, Optional, Callable
from urllib.parse import urlparse

import requests


class ImageDownloader:
    """리뷰 이미지 다운로더 클래스"""

    def __init__(self, timeout: int = 30):
        """
        다운로더 초기화

        Args:
            timeout: 요청 타임아웃 (초)
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7',
            'Referer': 'https://phhubby.com/'
        })

    def _sanitize_filename(self, filename: str) -> str:
        """
        파일명에서 특수문자 제거

        Args:
            filename: 원본 파일명

        Returns:
            정리된 파일명
        """
        # 윈도우에서 사용 불가능한 문자 제거
        return re.sub(r'[<>:"/\\|?*]', '_', filename)

    def _get_file_extension(self, url: str, content_type: str = None) -> str:
        """
        URL 또는 Content-Type에서 파일 확장자 추출

        Args:
            url: 이미지 URL
            content_type: HTTP Content-Type 헤더

        Returns:
            파일 확장자
        """
        # URL에서 확장자 추출 시도
        parsed = urlparse(url)
        path = parsed.path.lower()

        for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
            if ext in path:
                return ext

        # Content-Type에서 확장자 추출
        if content_type:
            content_type = content_type.lower()
            if 'jpeg' in content_type or 'jpg' in content_type:
                return '.jpg'
            elif 'png' in content_type:
                return '.png'
            elif 'gif' in content_type:
                return '.gif'
            elif 'webp' in content_type:
                return '.webp'
            elif 'bmp' in content_type:
                return '.bmp'

        return '.jpg'  # 기본값

    def download_image(self, url: str, save_path: str) -> bool:
        """
        단일 이미지 다운로드

        Args:
            url: 이미지 URL
            save_path: 저장 경로 (확장자 제외)

        Returns:
            다운로드 성공 여부
        """
        try:
            # URL이 //로 시작하면 https: 추가
            if url.startswith('//'):
                url = 'https:' + url

            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            # 파일 확장자 결정
            content_type = response.headers.get('Content-Type', '')
            ext = self._get_file_extension(url, content_type)

            # 저장 경로에 확장자 추가
            full_path = save_path + ext

            # 디렉토리 생성
            os.makedirs(os.path.dirname(full_path), exist_ok=True)

            # 파일 저장
            with open(full_path, 'wb') as f:
                f.write(response.content)

            return True

        except requests.RequestException as e:
            print(f"이미지 다운로드 실패 ({url}): {e}")
            return False
        except IOError as e:
            print(f"이미지 저장 실패 ({save_path}): {e}")
            return False

    def download_review_images(
        self,
        reviews: List,
        output_dir: str,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> List:
        """
        리뷰 목록의 모든 이미지 다운로드

        Args:
            reviews: Review 객체 리스트
            output_dir: 이미지 저장 기본 디렉토리
            progress_callback: 진행 상황 콜백 함수 (현재, 총개수, 메시지)

        Returns:
            이미지 경로가 업데이트된 Review 리스트
        """
        # 이미지가 있는 리뷰만 필터링
        reviews_with_images = [(i, r) for i, r in enumerate(reviews) if r.image_urls]

        total_images = sum(len(r.image_urls) for _, r in reviews_with_images)

        if total_images == 0:
            if progress_callback:
                progress_callback(0, 0, "다운로드할 이미지가 없습니다.")
            return reviews

        images_dir = os.path.join(output_dir, 'images')
        os.makedirs(images_dir, exist_ok=True)

        downloaded = 0

        for idx, review in reviews_with_images:
            local_paths = []

            for img_idx, img_url in enumerate(review.image_urls, 1):
                if progress_callback:
                    progress_callback(
                        downloaded + 1,
                        total_images,
                        f"이미지 다운로드 중... ({downloaded + 1}/{total_images})"
                    )

                # 파일명: review_{리뷰번호}_{이미지순번}
                filename = f"review_{review.review_number}_{img_idx}"
                save_path = os.path.join(images_dir, filename)

                if self.download_image(img_url, save_path):
                    # 실제 저장된 파일 찾기
                    for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
                        full_path = save_path + ext
                        if os.path.exists(full_path):
                            local_paths.append(full_path)
                            break

                downloaded += 1

            # 리뷰 객체에 로컬 경로 추가
            reviews[idx].local_image_paths = local_paths

        if progress_callback:
            progress_callback(
                total_images,
                total_images,
                f"이미지 다운로드 완료! ({downloaded}개)"
            )

        return reviews


if __name__ == "__main__":
    # 테스트
    from scraper import Review

    downloader = ImageDownloader()

    # 테스트 리뷰 생성
    test_review = Review(
        review_number=1,
        author="테스트",
        date="2025-01-01",
        rating=5,
        content="테스트 리뷰",
        image_urls=["https://phhubby.com/file_data/phhubby/2024/12/28/test.jpg"]
    )

    def progress(current, total, msg):
        print(f"[{current}/{total}] {msg}")

    reviews = downloader.download_review_images(
        [test_review],
        "./test_output",
        progress
    )
    print(f"다운로드된 이미지: {reviews[0].local_image_paths}")
