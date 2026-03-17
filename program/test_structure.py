"""스마트스토어 리뷰 페이지 HTML 구조 분석"""

import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

try:
    import undetected_chromedriver as uc
    HAS_UNDETECTED = True
except ImportError:
    HAS_UNDETECTED = False

def analyze_smartstore_structure(url: str):
    """스마트스토어 리뷰 HTML 구조 분석"""

    if HAS_UNDETECTED:
        options = uc.ChromeOptions()
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--lang=ko-KR")
        driver = uc.Chrome(options=options, use_subprocess=True)
    else:
        chrome_options = Options()
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--lang=ko-KR")
        driver = webdriver.Chrome(options=chrome_options)

    try:
        print(f"페이지 로딩 중: {url}")
        driver.get(url)
        time.sleep(5)

        # 리뷰 탭 클릭
        print("리뷰 탭 찾는 중...")
        try:
            review_tab = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "//a[contains(text(), '리뷰')]"))
            )
            driver.execute_script("arguments[0].click();", review_tab)
            time.sleep(3)
            print("리뷰 탭 클릭 완료")
        except Exception as e:
            print(f"리뷰 탭 클릭 실패: {e}")

        # 페이지 소스 분석
        soup = BeautifulSoup(driver.page_source, 'html.parser')

        print("\n" + "="*60)
        print("HTML 구조 분석 결과")
        print("="*60)

        # 1. 리뷰 리스트 컨테이너 찾기
        print("\n[1] 리뷰 리스트 컨테이너:")
        review_lists = soup.select('ul[class]')
        for ul in review_lists[:10]:
            classes = ul.get('class', [])
            if classes:
                li_count = len(ul.select('li'))
                if li_count > 0:
                    print(f"  - ul.{' '.join(classes)} (li: {li_count}개)")

        # 2. 리뷰 아이템 찾기
        print("\n[2] 리뷰 아이템 (li 태그):")
        all_li = soup.select('li[class]')
        for li in all_li[:20]:
            classes = li.get('class', [])
            text_preview = li.get_text(strip=True)[:50]
            if classes and len(text_preview) > 20:
                print(f"  - li.{' '.join(classes)}")
                print(f"    내용: {text_preview}...")

        # 3. 리뷰 본문 텍스트 찾기
        print("\n[3] 리뷰 본문 후보 (p, div, span with long text):")
        for tag in ['p', 'div', 'span']:
            elems = soup.select(f'{tag}[class]')
            for elem in elems:
                text = elem.get_text(strip=True)
                if 30 < len(text) < 500 and elem.get('class'):
                    classes = elem.get('class', [])
                    print(f"  - {tag}.{' '.join(classes)}")
                    print(f"    내용: {text[:80]}...")
                    break

        # 4. 이미지 태그 분석
        print("\n[4] 이미지 태그:")
        imgs = soup.select('img[src*="pstatic"], img[src*="shop"]')
        for img in imgs[:10]:
            src = img.get('src', '')
            classes = img.get('class', [])
            parent_classes = img.parent.get('class', []) if img.parent else []
            print(f"  - img.{' '.join(classes) if classes else '(no class)'}")
            print(f"    parent: {' '.join(parent_classes) if parent_classes else '(no class)'}")
            print(f"    src: {src[:80]}...")

        # 5. 페이지네이션 버튼
        print("\n[5] 페이지네이션:")
        page_btns = soup.select('a[data-shp-area*="pgn"], a[class*="page"], button[class*="page"]')
        for btn in page_btns[:10]:
            classes = btn.get('class', [])
            data_attrs = {k: v for k, v in btn.attrs.items() if k.startswith('data-')}
            text = btn.get_text(strip=True)
            print(f"  - a.{' '.join(classes) if classes else '(no class)'} text='{text}'")
            if data_attrs:
                print(f"    data 속성: {data_attrs}")

        # 6. 별점 관련 요소
        print("\n[6] 별점 요소:")
        stars = soup.select('[class*="star"], [class*="rating"], [class*="score"], [aria-label*="별점"]')
        for star in stars[:10]:
            tag = star.name
            classes = star.get('class', [])
            aria = star.get('aria-label', '')
            text = star.get_text(strip=True)[:30]
            print(f"  - {tag}.{' '.join(classes) if classes else '(no class)'}")
            if aria:
                print(f"    aria-label: {aria}")
            if text:
                print(f"    text: {text}")

        # 7. 날짜 요소
        print("\n[7] 날짜 요소:")
        dates = soup.select('[class*="date"], [class*="time"], [class*="Date"]')
        for d in dates[:10]:
            tag = d.name
            classes = d.get('class', [])
            text = d.get_text(strip=True)
            if text:
                print(f"  - {tag}.{' '.join(classes) if classes else '(no class)'} = '{text}'")

        # 8. 전체 HTML 일부 저장
        print("\n[8] 리뷰 섹션 HTML 저장 중...")
        with open('review_section.html', 'w', encoding='utf-8') as f:
            f.write(driver.page_source)
        print("  -> review_section.html 저장 완료")

    finally:
        driver.quit()

if __name__ == "__main__":
    # 테스트할 스마트스토어 URL (실제 URL로 변경)
    test_url = input("스마트스토어 상품 URL을 입력하세요: ").strip()
    if not test_url:
        test_url = "https://smartstore.naver.com/minishop_darlibaba/products/5588498498"

    analyze_smartstore_structure(test_url)
