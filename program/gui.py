"""
PyQt5 GUI 모듈
리뷰 추출기 그래픽 사용자 인터페이스
"""

import os
import sys
from datetime import datetime
from typing import List

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTextEdit, QPushButton, QProgressBar, QFileDialog,
    QLineEdit, QMessageBox, QGroupBox, QSplitter
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QIcon

from scraper import ReviewScraper, SmartStoreScraper, get_scraper_for_url
from image_downloader import ImageDownloader
from excel_exporter import ExcelExporter


class WorkerThread(QThread):
    """백그라운드 작업 스레드"""

    # 시그널 정의
    progress = pyqtSignal(int, int, str)  # current, total, message
    log = pyqtSignal(str)  # log message
    finished = pyqtSignal(list)  # results
    error = pyqtSignal(str)  # error message

    def __init__(self, urls: List[str], output_dir: str):
        super().__init__()
        self.urls = urls
        self.output_dir = output_dir
        self.is_running = True

    def run(self):
        """작업 실행"""
        results = []
        total_urls = len(self.urls)

        downloader = ImageDownloader()
        exporter = ExcelExporter()

        for url_idx, url in enumerate(self.urls, 1):
            if not self.is_running:
                break

            try:
                # URL에 맞는 스크래퍼 선택
                scraper = get_scraper_for_url(url, headless=True)

                # 제품명 추출
                product_name = scraper.extract_product_name(url)
                self.log.emit(f"\n[{url_idx}/{total_urls}] {product_name} 처리 시작...")
                self.log.emit(f"URL: {url}")

                # 제품별 출력 디렉토리 생성
                product_dir = os.path.join(self.output_dir, product_name)
                os.makedirs(product_dir, exist_ok=True)

                # 리뷰 추출
                def scrape_progress(current, total, msg):
                    self.progress.emit(
                        int((url_idx - 1) / total_urls * 100 + current / max(total, 1) / total_urls * 50),
                        100,
                        msg
                    )
                    self.log.emit(f"  [스크래핑] {msg}")

                reviews = scraper.scrape_reviews(url, scrape_progress)
                self.log.emit(f"  리뷰 {len(reviews)}개 추출 완료")

                if not self.is_running:
                    break

                # 이미지 다운로드
                def download_progress(current, total, msg):
                    self.progress.emit(
                        int((url_idx - 1) / total_urls * 100 + 50 / total_urls + current / max(total, 1) / total_urls * 25),
                        100,
                        msg
                    )
                    if current % 5 == 0 or current == total:  # 5개마다 또는 완료시 로그
                        self.log.emit(f"  [이미지] {msg}")

                reviews = downloader.download_review_images(reviews, product_dir, download_progress)

                image_count = sum(len(r.local_image_paths) for r in reviews)
                self.log.emit(f"  이미지 {image_count}개 다운로드 완료")

                if not self.is_running:
                    break

                # 엑셀 저장
                self.progress.emit(
                    int((url_idx - 1) / total_urls * 100 + 75 / total_urls),
                    100,
                    "엑셀 파일 저장 중..."
                )

                excel_path = exporter.export_reviews(reviews, product_dir, product_name)
                self.log.emit(f"  엑셀 저장: {excel_path}")

                # 결과 저장
                results.append({
                    'product_name': product_name,
                    'review_count': len(reviews),
                    'image_count': image_count,
                    'file_path': excel_path
                })

                self.progress.emit(
                    int(url_idx / total_urls * 100),
                    100,
                    f"{product_name} 완료!"
                )

            except Exception as e:
                self.log.emit(f"  오류 발생: {str(e)}")
                self.error.emit(f"{url}: {str(e)}")

        # 전체 요약 저장
        if results:
            summary_path = exporter.export_summary(results, self.output_dir)
            self.log.emit(f"\n전체 요약 저장: {summary_path}")

        self.finished.emit(results)

    def stop(self):
        """작업 중지"""
        self.is_running = False


class MainWindow(QMainWindow):
    """메인 윈도우"""

    def __init__(self):
        super().__init__()
        self.worker = None
        self.init_ui()

    def init_ui(self):
        """UI 초기화"""
        self.setWindowTitle("리뷰 추출기 (PHHubby / 스마트 스토어)")
        self.setMinimumSize(700, 600)
        self.resize(800, 700)

        # 중앙 위젯
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 메인 레이아웃
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # 타이틀
        title_label = QLabel("리뷰 추출기")
        title_label.setFont(QFont("맑은 고딕", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # URL 입력 그룹
        url_group = QGroupBox("제품 URL 입력 (한 줄에 하나씩)")
        url_layout = QVBoxLayout(url_group)

        self.url_input = QTextEdit()
        self.url_input.setPlaceholderText(
            "https://phhubby.com/product/핑크-비비-톤업-선-spf50-pa/30/category/1/display/4/\n"
            "https://smartstore.naver.com/phhubby/products/10244650544"
        )
        self.url_input.setMinimumHeight(100)
        url_layout.addWidget(self.url_input)

        layout.addWidget(url_group)

        # 저장 위치 그룹
        save_group = QGroupBox("저장 위치")
        save_layout = QHBoxLayout(save_group)

        self.path_input = QLineEdit()
        default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
        self.path_input.setText(default_path)
        self.path_input.setReadOnly(True)
        save_layout.addWidget(self.path_input)

        browse_btn = QPushButton("찾아보기")
        browse_btn.setFixedWidth(100)
        browse_btn.clicked.connect(self.browse_folder)
        save_layout.addWidget(browse_btn)

        layout.addWidget(save_group)

        # 버튼 영역
        btn_layout = QHBoxLayout()

        self.start_btn = QPushButton("추출 시작")
        self.start_btn.setFixedHeight(40)
        self.start_btn.setFont(QFont("맑은 고딕", 11, QFont.Bold))
        self.start_btn.clicked.connect(self.start_extraction)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4472C4;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #3461B3;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        btn_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("중지")
        self.stop_btn.setFixedHeight(40)
        self.stop_btn.setFixedWidth(100)
        self.stop_btn.clicked.connect(self.stop_extraction)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #C44444;
                color: white;
                border: none;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #B33333;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        btn_layout.addWidget(self.stop_btn)

        layout.addLayout(btn_layout)

        # 진행 상황 그룹
        progress_group = QGroupBox("진행 상황")
        progress_layout = QVBoxLayout(progress_group)

        # 프로그레스바
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setFixedHeight(25)
        progress_layout.addWidget(self.progress_bar)

        # 상태 레이블
        self.status_label = QLabel("대기 중...")
        self.status_label.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.status_label)

        # 로그 영역
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(150)
        self.log_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: Consolas, "맑은 고딕";
                font-size: 10pt;
            }
        """)
        progress_layout.addWidget(self.log_output)

        layout.addWidget(progress_group)

    def browse_folder(self):
        """저장 폴더 선택"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "저장 위치 선택",
            self.path_input.text()
        )
        if folder:
            self.path_input.setText(folder)

    def start_extraction(self):
        """추출 시작"""
        # URL 파싱
        text = self.url_input.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "경고", "제품 URL을 입력해주세요.")
            return

        urls = [url.strip() for url in text.split('\n') if url.strip()]

        # URL 유효성 검사
        valid_urls = []
        for url in urls:
            if 'phhubby.com/product/' in url or 'smartstore.naver.com' in url:
                valid_urls.append(url)
            else:
                self.log(f"[경고] 유효하지 않은 URL 무시: {url}")

        if not valid_urls:
            QMessageBox.warning(self, "경고", "유효한 제품 URL이 없습니다.\n(PHHubby 또는 스마트 스토어 URL)")
            return

        output_dir = self.path_input.text()
        if not output_dir:
            QMessageBox.warning(self, "경고", "저장 위치를 선택해주세요.")
            return

        # UI 상태 변경
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.url_input.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_output.clear()

        self.log(f"추출 시작: {len(valid_urls)}개 제품")
        self.log(f"저장 위치: {output_dir}")

        # 워커 스레드 시작
        self.worker = WorkerThread(valid_urls, output_dir)
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.log)
        self.worker.finished.connect(self.on_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()

    def stop_extraction(self):
        """추출 중지"""
        if self.worker:
            self.worker.stop()
            self.log("\n[사용자에 의해 중지됨]")

    def on_progress(self, current: int, total: int, message: str):
        """진행 상황 업데이트"""
        self.progress_bar.setValue(current)
        self.status_label.setText(message)

    def log(self, message: str):
        """로그 메시지 추가"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_output.append(f"[{timestamp}] {message}")
        # 스크롤을 맨 아래로
        scrollbar = self.log_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def on_finished(self, results: list):
        """작업 완료"""
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.url_input.setEnabled(True)

        if results:
            total_reviews = sum(r['review_count'] for r in results)
            total_images = sum(r['image_count'] for r in results)

            self.log(f"\n{'='*50}")
            self.log(f"추출 완료!")
            self.log(f"처리된 제품: {len(results)}개")
            self.log(f"총 리뷰 수: {total_reviews}개")
            self.log(f"총 이미지 수: {total_images}개")
            self.log(f"{'='*50}")

            self.progress_bar.setValue(100)
            self.status_label.setText("완료!")

            QMessageBox.information(
                self,
                "완료",
                f"리뷰 추출이 완료되었습니다!\n\n"
                f"처리된 제품: {len(results)}개\n"
                f"총 리뷰: {total_reviews}개\n"
                f"총 이미지: {total_images}개"
            )
        else:
            self.log("\n추출된 리뷰가 없습니다.")
            self.status_label.setText("완료 (결과 없음)")

    def on_error(self, error_msg: str):
        """에러 발생"""
        self.log(f"[에러] {error_msg}")

    def closeEvent(self, event):
        """윈도우 닫기 이벤트"""
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(
                self,
                "확인",
                "작업이 진행 중입니다. 종료하시겠습니까?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.worker.stop()
                self.worker.wait()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def run_gui():
    """GUI 실행"""
    app = QApplication(sys.argv)

    # 스타일 설정
    app.setStyle('Fusion')

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    run_gui()
