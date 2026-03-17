"""
리뷰 스크래퍼 모듈
카페24 기반 쇼핑몰 및 네이버 스마트 스토어에서 제품 리뷰를 추출합니다.
"""

import re
import time
from dataclasses import dataclass, field
from typing import List, Optional, Callable
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse, unquote

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# 네이버 봇 탐지 우회용
try:
    import undetected_chromedriver as uc
    HAS_UNDETECTED = True
except ImportError:
    HAS_UNDETECTED = False


@dataclass
class Review:
    """리뷰 데이터 클래스"""
    review_number: int
    author: str
    date: str
    rating: int
    content: str
    purchase_option: str = ""
    purchase_source: str = ""
    helpful_count: int = 0
    image_urls: List[str] = field(default_factory=list)
    local_image_paths: List[str] = field(default_factory=list)


class ReviewScraper:
    """PHHubby 리뷰 스크래퍼 클래스"""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        self.wait = None

    def _init_driver(self):
        """Chrome WebDriver 초기화"""
        chrome_options = Options()
        if self.headless:
            chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        chrome_options.add_argument("--lang=ko-KR")
        chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, 15)

    def _close_driver(self):
        """WebDriver 종료"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            self.wait = None

    def extract_product_name(self, url: str) -> str:
        """URL에서 제품명 추출"""
        match = re.search(r'/product/([^/]+)/\d+/', url)
        if match:
            return unquote(match.group(1))
        return "unknown_product"

    def _get_review_page_url(self, base_url: str, page: int) -> str:
        """리뷰 페이지 URL 생성"""
        parsed = urlparse(base_url)
        query = parse_qs(parsed.query)
        query['page_4'] = [str(page)]

        new_query = urlencode(query, doseq=True)
        new_url = urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            new_query,
            'use_review'
        ))
        return new_url

    def _scroll_to_review_section(self):
        """리뷰 섹션으로 스크롤"""
        try:
            review_section = self.driver.find_element(By.ID, "prdReview")
            self.driver.execute_script("arguments[0].scrollIntoView(true);", review_section)
            time.sleep(0.5)
        except NoSuchElementException:
            try:
                review_section = self.driver.find_element(By.ID, "use_review")
                self.driver.execute_script("arguments[0].scrollIntoView(true);", review_section)
            except NoSuchElementException:
                pass

    def _get_total_pages(self) -> int:
        """총 리뷰 페이지 수 확인"""
        try:
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            # 마지막 페이지 링크 찾기 (class="last")
            last_link = soup.select_one('a.last[href*="page_4"]')
            if last_link:
                href = last_link.get('href', '')
                match = re.search(r'page_4=(\d+)', href)
                if match:
                    return int(match.group(1))

            # 페이지네이션에서 최대 페이지 번호 찾기
            page_links = soup.select('a[href*="page_4=#use_review"], a[href*="page_4="][href*="#use_review"]')
            max_page = 1
            for link in page_links:
                href = link.get('href', '')
                match = re.search(r'page_4=(\d+)', href)
                if match:
                    page_num = int(match.group(1))
                    max_page = max(max_page, page_num)

            if max_page > 1:
                return max_page

            # 리뷰 개수에서 페이지 수 추정
            review_count_elem = soup.select_one("a[href='#prdReview'] span")
            if review_count_elem:
                count_text = review_count_elem.get_text(strip=True)
                match = re.search(r'(\d+)', count_text)
                if match:
                    total_reviews = int(match.group(1))
                    return (total_reviews + 7) // 8  # 페이지당 8개

        except Exception as e:
            print(f"페이지 수 확인 오류: {e}")

        return 1

    def _parse_reviews_from_page(self, start_number: int) -> List[Review]:
        """현재 페이지에서 리뷰 파싱"""
        reviews = []
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')

        # 리뷰 행들 찾기 (tr.rvlist 클래스)
        review_rows = soup.select('tr.rvlist')

        if not review_rows:
            print("리뷰 행을 찾을 수 없습니다. 대체 선택자 시도...")
            # 대체 선택자
            review_rows = soup.select('.prd_review tbody tr')

        review_number = start_number

        for row in review_rows:
            try:
                review = self._parse_single_review(row, review_number)
                if review:
                    reviews.append(review)
                    review_number += 1
            except Exception as e:
                print(f"리뷰 파싱 오류: {e}")
                continue

        return reviews

    def _parse_single_review(self, row, review_number: int) -> Optional[Review]:
        """단일 리뷰 행 파싱"""

        # 작성자 (span.rvname)
        author_elem = row.select_one('span.rvname')
        author = author_elem.get_text(strip=True) if author_elem else ""

        # 날짜 (span.date)
        date_elem = row.select_one('span.date')
        date = date_elem.get_text(strip=True) if date_elem else ""

        # 별점 (img src에서 추출)
        rating = 5
        rating_img = row.select_one('img[src*="ico_point"]')
        if rating_img:
            src = rating_img.get('src', '')
            match = re.search(r'ico_point_(\d)', src)
            if match:
                rating = int(match.group(1))

        # 리뷰 내용 (div.rvcont)
        content_elem = row.select_one('div.rvcont')
        content = ""
        if content_elem:
            # HTML 태그를 줄바꿈으로 변환
            content = content_elem.get_text(separator='\n', strip=True)
            # 네이버 페이 구매 정보 분리
            content = re.sub(r'\(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+에.*?구매평?\)', '', content)
            content = content.strip()

        # 제목 (div.rvsbj)
        title_elem = row.select_one('div.rvsbj')
        title = ""
        if title_elem:
            # badge 숫자 제외
            title = title_elem.get_text(strip=True)
            title = re.sub(r'^\d+', '', title).strip()

        # 제목과 내용 합치기
        if title and title != "만족" and title != content:
            if content:
                content = f"[{title}] {content}"
            else:
                content = title

        # 구매 경로 확인
        purchase_source = ""
        full_text = row.get_text()
        if '네이버' in full_text or 'NAVER' in full_text:
            purchase_source = "네이버 페이"

        # 이미지 URL 추출 (div.imgbox와 div.attach에서)
        image_urls = []
        all_images = []

        # imgbox에서 이미지 수집
        imgbox = row.select_one('div.imgbox')
        if imgbox:
            images = imgbox.select('img[src*="file_data"], img[src*="phhubby"]')
            all_images.extend(images)

        # attach에서 이미지 수집
        attach = row.select_one('div.attach')
        if attach:
            images = attach.select('img')
            all_images.extend(images)

        # 이미지 URL 정규화 및 중복 제거 (썸네일 필터링)
        seen_base_urls = set()
        for img in all_images:
            src = img.get('src', '') or img.get('data-src', '')
            if src and 'ico_' not in src and 'captcha' not in src:
                if src.startswith('//'):
                    src = 'https:' + src
                elif src.startswith('/'):
                    src = 'https://phhubby.com' + src

                # 썸네일 URL 패턴 필터링 (thumb, _s, _t, small 등)
                if any(pattern in src.lower() for pattern in ['thumb', '_s.', '_t.', '/s/', '/small/', 'thumbnail']):
                    continue

                # 같은 파일명의 중복 제거 (크기만 다른 경우)
                # URL에서 파일명 추출하여 기준으로 사용
                base_filename = re.sub(r'_\d+x\d+', '', src)  # 크기 정보 제거
                base_filename = re.sub(r'\?\S+$', '', base_filename)  # 쿼리스트링 제거

                if base_filename not in seen_base_urls:
                    seen_base_urls.add(base_filename)
                    image_urls.append(src)

        # 유효한 리뷰인지 확인
        if author or content:
            return Review(
                review_number=review_number,
                author=author,
                date=date,
                rating=rating,
                content=content,
                purchase_option="",
                purchase_source=purchase_source,
                helpful_count=0,
                image_urls=image_urls
            )

        return None

    def scrape_reviews(
        self,
        url: str,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> List[Review]:
        """제품 URL에서 모든 리뷰 추출"""
        all_reviews = []

        try:
            self._init_driver()

            if progress_callback:
                progress_callback(0, 0, "페이지 로딩 중...")

            self.driver.get(url)
            time.sleep(3)

            # 리뷰 섹션으로 스크롤
            self._scroll_to_review_section()
            time.sleep(1)

            # 총 페이지 수 확인
            total_pages = self._get_total_pages()

            if progress_callback:
                progress_callback(0, total_pages, f"총 {total_pages} 페이지 발견")

            review_number = 1

            for page in range(1, total_pages + 1):
                if progress_callback:
                    progress_callback(page, total_pages, f"페이지 {page}/{total_pages} 처리 중...")

                if page > 1:
                    page_url = self._get_review_page_url(url, page)
                    self.driver.get(page_url)
                    time.sleep(2)
                    self._scroll_to_review_section()
                    time.sleep(1)

                # 현재 페이지 리뷰 파싱
                page_reviews = self._parse_reviews_from_page(review_number)

                if progress_callback:
                    progress_callback(page, total_pages, f"페이지 {page}: {len(page_reviews)}개 리뷰 추출")

                all_reviews.extend(page_reviews)
                review_number += len(page_reviews)

                # 요청 간 딜레이
                time.sleep(0.5)

            if progress_callback:
                progress_callback(total_pages, total_pages, f"완료! 총 {len(all_reviews)}개 리뷰 추출")

        except Exception as e:
            if progress_callback:
                progress_callback(0, 0, f"오류 발생: {str(e)}")
            raise
        finally:
            self._close_driver()

        return all_reviews


class SmartStoreScraper:
    """네이버 스마트 스토어 리뷰 스크래퍼 클래스"""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        self.wait = None

    def _init_driver(self):
        """Chrome WebDriver 초기화 (undetected_chromedriver 사용)"""
        if HAS_UNDETECTED:
            # undetected_chromedriver 사용 (네이버 봇 탐지 우회)
            options = uc.ChromeOptions()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--lang=ko-KR")

            self.driver = uc.Chrome(options=options, use_subprocess=True)
            self.wait = WebDriverWait(self.driver, 15)
        else:
            # 일반 selenium 사용 (탐지될 수 있음)
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            chrome_options.add_argument("--lang=ko-KR")
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            # 자동화 탐지 우회 시도
            chrome_options.add_experimental_option('excludeSwitches', ['enable-automation'])
            chrome_options.add_experimental_option('useAutomationExtension', False)

            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            # navigator.webdriver 숨기기
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': 'Object.defineProperty(navigator, "webdriver", {get: () => undefined})'
            })
            self.wait = WebDriverWait(self.driver, 15)

    def _close_driver(self):
        """WebDriver 종료"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            self.wait = None

    def extract_product_name(self, url: str) -> str:
        """URL에서 제품명 추출 (스마트 스토어)"""
        # URL 패턴: /products/숫자 또는 스토어명/products/숫자
        match = re.search(r'/([^/]+)/products/(\d+)', url)
        if match:
            store_name = match.group(1)
            product_id = match.group(2)
            return f"smartstore_{store_name}_{product_id}"
        return "smartstore_unknown"

    def _click_review_tab(self):
        """리뷰 탭 클릭"""
        # 여러 선택자 시도
        selectors = [
            'a[data-name="REVIEW"]',
            'a[href="#REVIEW"]',
            'a[role="menuitem"][aria-current="true"]',
            'button[data-name="REVIEW"]',
            '[class*="vSmFrV7Ffx"]',  # 사용자 제공 클래스
        ]

        for selector in selectors:
            try:
                review_tab = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                )
                self.driver.execute_script("arguments[0].click();", review_tab)
                time.sleep(2)
                return True
            except (TimeoutException, NoSuchElementException):
                continue

        # 텍스트로 찾기 시도
        try:
            review_tab = self.driver.find_element(By.XPATH, "//a[contains(text(), '리뷰')]")
            self.driver.execute_script("arguments[0].click();", review_tab)
            time.sleep(2)
            return True
        except NoSuchElementException:
            pass

        # 이미 리뷰 섹션에 있는지 확인
        try:
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            if soup.select('[class*="review"]') or soup.select('[class*="Review"]'):
                return True  # 이미 리뷰 섹션이 로딩됨
        except:
            pass

        print("리뷰 탭을 찾을 수 없습니다.")
        return False

    def _get_total_review_count(self) -> int:
        """총 리뷰 개수 확인"""
        try:
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            # 리뷰 탭의 숫자 찾기
            review_tab = soup.select_one('a[data-name="REVIEW"] span')
            if review_tab:
                count_text = review_tab.get_text(strip=True)
                count_text = re.sub(r'[^\d]', '', count_text)
                if count_text:
                    return int(count_text)

            # 대체: 리뷰 개수 표시 영역에서 찾기
            count_elem = soup.select_one('[class*="reviewCount"], [class*="review_count"]')
            if count_elem:
                count_text = count_elem.get_text(strip=True)
                match = re.search(r'(\d+)', count_text)
                if match:
                    return int(match.group(1))

        except Exception as e:
            print(f"리뷰 개수 확인 오류: {e}")

        return 0

    def _get_total_pages(self) -> int:
        """총 페이지 수 확인"""
        try:
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            # 페이지네이션 버튼들 찾기 (data-shp-area="revlist.pgn" 속성 사용)
            page_buttons = soup.select('a[data-shp-area="revlist.pgn"]')
            if page_buttons:
                max_page = 1
                for btn in page_buttons:
                    text = btn.get_text(strip=True)
                    if text.isdigit():
                        max_page = max(max_page, int(text))
                return max_page

            # 대체: 마지막 페이지 버튼 찾기
            last_btn = soup.select_one('a[class*="next"], a[class*="last"]')
            if last_btn:
                # 마지막 페이지로 이동 시도
                return 1

        except Exception as e:
            print(f"페이지 수 확인 오류: {e}")

        return 1

    def _click_page(self, page_num: int) -> bool:
        """특정 페이지 버튼 클릭"""
        try:
            # 먼저 페이지 버튼 영역으로 스크롤
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight - 500);")
            time.sleep(0.5)

            # 페이지 버튼 찾기 (data-shp-area="revlist.pgn" 속성 사용)
            page_btn = self.driver.find_element(
                By.XPATH,
                f'//a[@data-shp-area="revlist.pgn" and normalize-space(text())="{page_num}"]'
            )
            self.driver.execute_script("arguments[0].click();", page_btn)
            time.sleep(2)
            return True
        except NoSuchElementException:
            # 현재 보이는 페이지에 없으면 다음 페이지 그룹으로 이동
            try:
                next_btn = self.driver.find_element(
                    By.CSS_SELECTOR,
                    'a[class*="next"], a[class*="arrow"][class*="right"]'
                )
                self.driver.execute_script("arguments[0].click();", next_btn)
                time.sleep(1)
                return self._click_page(page_num)  # 재시도
            except NoSuchElementException:
                return False
        except Exception as e:
            print(f"페이지 {page_num} 클릭 오류: {e}")
            return False

    def _scroll_and_load_reviews(self, target_count: int, progress_callback=None):
        """스크롤하여 모든 리뷰 로딩 (더보기 방식용 - 페이지네이션 대체)"""
        loaded_count = 0
        scroll_attempts = 0
        max_scroll_attempts = 100  # 무한 스크롤 방지

        while scroll_attempts < max_scroll_attempts:
            # 현재 로딩된 리뷰 수 확인
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            review_items = soup.select('[class*="YzoPmthSiB"]')  # 리뷰 컨테이너

            # 더 나은 선택자로 리뷰 아이템 찾기
            if not review_items:
                review_items = soup.select('li[class*="review"], div[class*="reviewItem"], article[class*="review"]')

            current_count = len(review_items)

            if progress_callback and current_count != loaded_count:
                progress_callback(current_count, target_count, f"리뷰 로딩 중... {current_count}/{target_count}")

            loaded_count = current_count

            # 충분히 로딩되었으면 종료
            if loaded_count >= target_count:
                break

            # "더보기" 버튼 찾아서 클릭
            try:
                more_btn = self.driver.find_element(
                    By.CSS_SELECTOR,
                    'a[class*="fvBzRs5tmk"], button[class*="more"], a[class*="more"]'
                )
                self.driver.execute_script("arguments[0].click();", more_btn)
                time.sleep(1.5)
            except NoSuchElementException:
                # 더보기 버튼 없으면 스크롤
                self.driver.execute_script(
                    "window.scrollTo(0, document.body.scrollHeight);"
                )
                time.sleep(1)

            scroll_attempts += 1

            # 변화 없으면 종료
            new_soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            new_items = new_soup.select('li[class*="review"], div[class*="reviewItem"], article[class*="review"], [class*="YzoPmthSiB"]')
            if len(new_items) == loaded_count and scroll_attempts > 5:
                break

    def _parse_reviews(self, start_number: int = 1) -> List[Review]:
        """페이지에서 리뷰 파싱"""
        reviews = []
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')

        # 스마트 스토어 리뷰 컨테이너 찾기 - 2025년 최신 구조
        # 리뷰 본문(K0kwJOXP06)을 포함하는 li 요소 찾기
        review_containers = []

        # 방법 1: 리뷰 본문 span을 찾아서 부모 li 추출
        review_spans = soup.select('div.vhlVUsCtw3 span.K0kwJOXP06, span.MX91DFZo2F')
        seen_containers = set()
        for span in review_spans:
            # 부모 li 찾기
            parent = span
            for _ in range(10):
                parent = parent.parent
                if parent and parent.name == 'li' and parent.get('class'):
                    # 판매자 답글 li 제외 (PxsZltB5tV 클래스 또는 AlfkEF45qI div 포함)
                    parent_classes = ' '.join(parent.get('class', []))
                    if 'PxsZltB5tV' in parent_classes:
                        break  # 판매자 답글은 제외
                    if parent.select_one('div.AlfkEF45qI, strong.zi5UNys_9u'):
                        break  # 판매자 답글 요소가 있으면 제외

                    container_id = id(parent)
                    if container_id not in seen_containers:
                        seen_containers.add(container_id)
                        review_containers.append(parent)
                    break

        # 방법 2: 직접 li 선택자로 찾기 (백업)
        if not review_containers:
            review_containers = soup.select('li.V5XROudBPi, li[class*="_1AIOE8gFb_"]')

        # 방법 3: 더 일반적인 선택자
        if not review_containers:
            review_containers = soup.select('ul[class*="review"] > li, div[class*="reviewList"] > div')

        review_number = start_number

        for container in review_containers:
            try:
                review = self._parse_single_smartstore_review(container, review_number)
                if review:
                    reviews.append(review)
                    review_number += 1
            except Exception as e:
                print(f"리뷰 파싱 오류: {e}")
                continue

        return reviews

    def _parse_single_smartstore_review(self, container, review_number: int) -> Optional[Review]:
        """단일 스마트 스토어 리뷰 파싱 - 2025년 최신 구조"""

        # 작성자 - strong.K0kwJOXP06 또는 기존 선택자
        author = ""
        author_selectors = [
            'strong.K0kwJOXP06',  # 2025년 최신 클래스
            'div.YfYso7QHys strong',  # 작성자 영역 내 strong
            '[class*="YBkXYWie0l"]',
            '[class*="nickname"]',
            'strong[class]',
        ]
        for selector in author_selectors:
            author_elem = container.select_one(selector)
            if author_elem:
                text = author_elem.get_text(strip=True)
                # 날짜 패턴이 아닌 경우에만 작성자로 인식
                if text and not re.match(r'^\d{2}\.\d{2}\.\d{2}', text):
                    author = text
                    break

        # 날짜 - div.YfYso7QHys 내의 span.K0kwJOXP06 (작성자 다음)
        date = ""
        # 작성자 영역에서 날짜 찾기
        author_area = container.select_one('div.YfYso7QHys')
        if author_area:
            date_spans = author_area.select('span.K0kwJOXP06')
            for span in date_spans:
                text = span.get_text(strip=True)
                # 날짜 패턴 확인 (YY.MM.DD 형식)
                if re.match(r'^\d{2}\.\d{2}\.\d{2}', text):
                    date = text
                    break

        # 날짜를 못 찾은 경우 대체 선택자
        if not date:
            date_selectors = [
                '[class*="ROnaxyzlYV"]',
                '[class*="date"]',
                '[class*="Date"]',
            ]
            for selector in date_selectors:
                date_elem = container.select_one(selector)
                if date_elem:
                    date = date_elem.get_text(strip=True)
                    if date:
                        break

        # 별점 - em.n6zq2yy0KA
        rating = 5
        rating_selectors = [
            'em.n6zq2yy0KA',  # 2025년 최신 클래스
            '[class*="nWiTv3jnKa"]',
            'em[class]',  # em 태그에 숫자
            '[class*="star"]',
            '[class*="rating"]',
        ]
        for selector in rating_selectors:
            rating_elem = container.select_one(selector)
            if rating_elem:
                rating_text = rating_elem.get_text(strip=True)
                match = re.search(r'(\d)', rating_text)
                if match:
                    rating = int(match.group(1))
                    break

        # 리뷰 태그 (한달사용, 재구매 등) - span.gVXhdyElsQ
        tags = []
        tag_selectors = [
            'span.gVXhdyElsQ',  # 2025년 최신 클래스
            '[class*="W1IZsaUmnu"]',
            '[class*="fvbap1STSE"]',
            'span[class*="tag"]',
        ]
        for selector in tag_selectors:
            tag_elems = container.select(selector)
            for tag_elem in tag_elems:
                tag_text = tag_elem.get_text(strip=True)
                if tag_text and tag_text not in tags:
                    tags.append(tag_text)
            if tags:
                break

        # 리뷰 내용 - div.vhlVUsCtw3 내의 span.K0kwJOXP06
        content = ""
        # 방법 1: 리뷰 내용 영역에서 찾기
        content_area = container.select_one('div.vhlVUsCtw3')
        if content_area:
            content_span = content_area.select_one('span.K0kwJOXP06')
            if content_span:
                content = content_span.get_text(strip=True)

        # 방법 2: MX91DFZo2F 클래스 (다른 버전)
        if not content:
            content_elem = container.select_one('span.MX91DFZo2F')
            if content_elem:
                content = content_elem.get_text(strip=True)

        # 방법 3: 대체 선택자
        if not content:
            content_selectors = [
                '[class*="YEtwtZFLDz"]',
                '[class*="reviewContent"]',
                '[class*="_2FXNMst_ak"]',
            ]
            for selector in content_selectors:
                content_elem = container.select_one(selector)
                if content_elem:
                    text = content_elem.get_text(strip=True)
                    if text and len(text) > len(content):
                        content = text

        # 태그가 있으면 내용 앞에 추가
        if tags:
            tag_str = ", ".join(tags)
            if content:
                content = f"[{tag_str}] {content}"
            else:
                content = f"[{tag_str}]"

        # 구매 옵션
        purchase_option = ""
        option_elem = container.select_one('[class*="option"], [class*="productOption"]')
        if option_elem:
            purchase_option = option_elem.get_text(strip=True)

        # 이미지 URL 추출 (프로필 사진 및 판매자 프로필 제외)
        image_urls = []

        # 방법 1: 리뷰 이미지 영역에서 직접 찾기 (NXwbdiybnm 클래스)
        review_img_area = container.select('div.NXwbdiybnm img, a.K2LxFLdcEE img')
        for img in review_img_area:
            src = img.get('src', '') or img.get('data-src', '')
            if src and 'pstatic' in src:
                # 썸네일을 원본 크기로 변환
                src = re.sub(r'\?type=\w+', '', src)
                if src not in image_urls:
                    image_urls.append(src)

        # 방법 2: 일반 이미지 선택자 (백업)
        if not image_urls:
            img_elems = container.select('img[src*="pstatic"]')
            for img in img_elems:
                src = img.get('src', '') or img.get('data-src', '')
                if not src:
                    continue

                src_lower = src.lower()

                # 프로필/아바타/아이콘 이미지 제외
                if any(skip in src_lower for skip in ['profile', 'icon', 'avatar', 'member', 'user', '/maskprofile/', '/profileimg/']):
                    continue

                # 작은 이미지 제외 (프로필/썸네일)
                # f200, f300 이상만 허용
                if 'type=f' in src_lower:
                    # f200, f300_300 등은 허용
                    if not any(size in src_lower for size in ['type=f200', 'type=f300', 'type=f400', 'type=f500']):
                        continue

                # 부모 요소 확인 - 판매자 답글 영역 이미지 제외
                parent = img.parent
                if parent:
                    parent_classes = ' '.join(parent.get('class', []))
                    if any(cls in parent_classes for cls in ['uyBAhJxDVs', 'pCG_kj27_c', 'zi5UNys_9u']):
                        continue

                # 썸네일을 원본 크기로 변환
                src = re.sub(r'\?type=\w+', '', src)
                if src not in image_urls:
                    image_urls.append(src)

        # 유효한 리뷰인지 확인
        if author or content:
            return Review(
                review_number=review_number,
                author=author,
                date=date,
                rating=rating,
                content=content,
                purchase_option=purchase_option,
                purchase_source="네이버 스마트스토어",
                helpful_count=0,
                image_urls=image_urls
            )

        return None

    def _close_popup(self):
        """팝업 닫기"""
        try:
            # 일반적인 팝업 닫기 버튼들
            popup_selectors = [
                'button[class*="close"]',
                'button[class*="Close"]',
                'a[class*="close"]',
                '[class*="modal"] button',
                '[class*="popup"] button',
            ]
            for selector in popup_selectors:
                try:
                    close_btn = self.driver.find_element(By.CSS_SELECTOR, selector)
                    close_btn.click()
                    time.sleep(0.5)
                except:
                    continue
        except:
            pass

    def _expand_all_reviews(self):
        """모든 리뷰의 '더보기' 버튼 클릭하여 전체 내용 펼치기"""
        try:
            # 리뷰 더보기 버튼들 찾기 (DpXj3MxW8W 클래스, aria-expanded="false")
            more_buttons = self.driver.find_elements(
                By.CSS_SELECTOR,
                'a.DpXj3MxW8W[aria-expanded="false"], a[class*="more"][aria-expanded="false"]'
            )

            for btn in more_buttons:
                try:
                    self.driver.execute_script("arguments[0].click();", btn)
                    time.sleep(0.3)
                except:
                    continue

            time.sleep(0.5)
        except Exception as e:
            print(f"리뷰 더보기 클릭 오류: {e}")

    def scrape_reviews(
        self,
        url: str,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> List[Review]:
        """스마트 스토어에서 모든 리뷰 추출"""
        all_reviews = []

        try:
            self._init_driver()

            if progress_callback:
                progress_callback(0, 0, "페이지 로딩 중...")

            # URL 정리 (쿼리 파라미터 제거하고 #REVIEW 추가)
            base_url = url.split('?')[0].split('#')[0]
            url = base_url

            self.driver.get(url)
            time.sleep(4)  # 페이지 로딩 대기 시간 증가

            # 팝업 닫기
            self._close_popup()

            # 페이지 스크롤 (동적 컨텐츠 로딩 유도)
            self.driver.execute_script("window.scrollTo(0, 500);")
            time.sleep(1)

            # 리뷰 탭 클릭
            if not self._click_review_tab():
                if progress_callback:
                    progress_callback(0, 0, "리뷰 탭을 찾을 수 없습니다.")
                return all_reviews

            time.sleep(2)

            # 총 리뷰 개수 확인
            total_reviews = self._get_total_review_count()

            if progress_callback:
                progress_callback(0, total_reviews, f"총 {total_reviews}개 리뷰 발견")

            if total_reviews == 0:
                if progress_callback:
                    progress_callback(0, 0, "리뷰가 없습니다.")
                return all_reviews

            # 총 페이지 수 확인
            total_pages = self._get_total_pages()

            if progress_callback:
                progress_callback(0, total_pages, f"총 {total_pages} 페이지 발견")

            review_number = 1

            # 페이지네이션 방식으로 리뷰 추출
            for page in range(1, total_pages + 1):
                if progress_callback:
                    progress_callback(page, total_pages, f"페이지 {page}/{total_pages} 처리 중...")

                if page > 1:
                    # 다음 페이지로 이동
                    if not self._click_page(page):
                        if progress_callback:
                            progress_callback(page, total_pages, f"페이지 {page} 이동 실패, 다음 시도...")
                        # 다음 페이지 버튼 클릭 시도
                        try:
                            next_btn = self.driver.find_element(
                                By.CSS_SELECTOR,
                                'a[class*="next"], button[class*="next"]'
                            )
                            self.driver.execute_script("arguments[0].click();", next_btn)
                            time.sleep(2)
                        except NoSuchElementException:
                            break

                # 리뷰 더보기 버튼 클릭 (전체 내용 및 이미지 표시)
                self._expand_all_reviews()

                # 현재 페이지 리뷰 파싱
                page_reviews = self._parse_reviews(review_number)

                if progress_callback:
                    progress_callback(page, total_pages, f"페이지 {page}: {len(page_reviews)}개 리뷰 추출")

                all_reviews.extend(page_reviews)
                review_number += len(page_reviews)

                # 리뷰가 없으면 마지막 페이지로 간주
                if not page_reviews:
                    break

                # 요청 간 딜레이
                time.sleep(1)

            if progress_callback:
                progress_callback(total_pages, total_pages, f"완료! 총 {len(all_reviews)}개 리뷰 추출")

        except Exception as e:
            if progress_callback:
                progress_callback(0, 0, f"오류 발생: {str(e)}")
            raise
        finally:
            self._close_driver()

        return all_reviews


def get_scraper_for_url(url: str, headless: bool = True):
    """URL에 맞는 스크래퍼 반환"""
    if 'smartstore.naver.com' in url:
        # 스마트 스토어는 headless 모드에서 문제가 있을 수 있으므로 기본 False
        return SmartStoreScraper(headless=False)
    elif 'phhubby.com' in url:
        return ReviewScraper(headless=headless)
    else:
        # 기본값으로 ReviewScraper 반환
        return ReviewScraper(headless=headless)


if __name__ == "__main__":
    # 테스트
    scraper = ReviewScraper(headless=True)
    url = "https://phhubby.com/product/핑크-비비-톤업-선-spf50-pa/30/category/1/display/4/"

    def progress(current, total, msg):
        print(f"[{current}/{total}] {msg}")

    reviews = scraper.scrape_reviews(url, progress)
    print(f"\n총 {len(reviews)}개 리뷰 추출됨")
    for r in reviews[:5]:
        print(f"#{r.review_number} {r.author} ({r.date}) 별점:{r.rating}")
        print(f"  내용: {r.content[:100]}..." if len(r.content) > 100 else f"  내용: {r.content}")
        print(f"  이미지: {len(r.image_urls)}개")
        print()
