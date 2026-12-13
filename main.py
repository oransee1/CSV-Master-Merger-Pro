from __future__ import annotations

import ctypes
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

ENCODINGS = ("utf-8-sig", "utf-8", "cp949")
MERGED_SUFFIX = "_통합본.csv"
INVALID_FILENAME_CHARS_RE = re.compile(r'[\\/:*?"<>|]')
APP_USER_MODEL_ID = "st.csv_master_merger_pro.app"
ICON_RELATIVE_PATH = Path("images") / "icon.png"


def resolve_resource_path(relative_path: Path) -> Path:
    """실행 환경(일반 Python 및 PyInstaller)에 맞는 리소스 절대 경로를 반환한다."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_dir / relative_path


def set_windows_app_user_model_id(app_id: str) -> None:
    """Windows 작업 표시줄에서 Python 기본 아이콘 대신 앱 아이콘이 표시되도록 AppUserModelID를 설정한다."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except (AttributeError, OSError):
        pass


@dataclass(frozen=True)
class CsvFileInfo:
    """폴더에서 발견된 개별 CSV 파일 메타데이터."""

    path: Path
    filename: str
    row_count: int


def natural_sort_key(text: str) -> list[int | str]:
    """파일명 내 숫자를 수치 기준으로 정렬하기 위한 키를 생성한다."""
    parts = re.split(r"(\d+)", text.lower())
    return [int(part) if part.isdigit() else part for part in parts]


def read_csv_safe(file_path: Path) -> pd.DataFrame:
    """utf-8-sig -> utf-8 -> cp949 순으로 인코딩을 감지해 원본 문자열 그대로 읽는다."""
    last_error: UnicodeDecodeError | None = None
    for encoding in ENCODINGS:
        try:
            return pd.read_csv(
                file_path,
                encoding=encoding,
                dtype=str,
                keep_default_na=False,
            )
        except UnicodeDecodeError as exc:
            last_error = exc

    raise ValueError(
        f"지원되는 인코딩({', '.join(ENCODINGS)})으로 파일을 읽을 수 없습니다: {file_path.name}"
    ) from last_error


def scan_csv_files(folder_path: Path) -> list[CsvFileInfo]:
    """대상 폴더에서 *_통합본.csv를 제외한 CSV 파일을 오름차순으로 스캔한다."""
    csv_paths = sorted(
        (
            p
            for p in folder_path.iterdir()
            if p.is_file()
            and p.suffix.lower() == ".csv"
            and not p.name.endswith(MERGED_SUFFIX)
        ),
        key=lambda p: natural_sort_key(p.name),
    )

    results: list[CsvFileInfo] = []
    for path in csv_paths:
        df = read_csv_safe(path)
        results.append(
            CsvFileInfo(
                path=path,
                filename=path.name,
                row_count=len(df),
            )
        )
    return results


def merge_csv_files(file_infos: list[CsvFileInfo]) -> pd.DataFrame:
    """CSV 파일들을 순서대로 읽어 첫 번째 파일의 헤더 기준으로 단순 병합한다."""
    if not file_infos:
        raise ValueError("병합할 CSV 파일이 없습니다.")

    dataframes = [read_csv_safe(info.path) for info in file_infos]
    base_columns = list(dataframes[0].columns)

    merged_df = pd.concat(dataframes, ignore_index=True)

    # 첫 번째 파일의 컬럼 순서를 우선 유지하고, 추가 컬럼이 있으면 뒤에 배치한다.
    extra_columns = [col for col in merged_df.columns if col not in base_columns]
    if extra_columns:
        merged_df = merged_df[base_columns + extra_columns]
    else:
        merged_df = merged_df[base_columns]

    return merged_df


def sanitize_filename_part(value: str) -> str:
    """Windows 파일명에 사용할 수 없는 문자를 안전한 문자로 치환한다."""
    return INVALID_FILENAME_CHARS_RE.sub("_", value.strip())


def build_output_filename(merged_df: pd.DataFrame, folder_path: Path) -> str:
    """대분류 컬럼의 고유 값 조합 또는 폴더명을 기반으로 *_통합본.csv 파일명을 생성한다."""
    if "대분류" in merged_df.columns:
        unique_categories: list[str] = []
        seen: set[str] = set()
        for raw_val in merged_df["대분류"].tolist():
            cleaned = str(raw_val).strip()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                unique_categories.append(sanitize_filename_part(cleaned))

        if unique_categories:
            return f"{'+'.join(unique_categories)}{MERGED_SUFFIX}"

    fallback_name = sanitize_filename_part(folder_path.name) or "merged"
    return f"{fallback_name}{MERGED_SUFFIX}"


class MainWindow(QMainWindow):
    """CSV Master Merger Pro 메인 윈도우."""

    def __init__(self) -> None:
        super().__init__()
        self.current_folder: Path | None = None
        self.csv_files: list[CsvFileInfo] = []

        self.setWindowTitle("CSV Master Merger Pro")
        self.setMinimumSize(720, 520)
        self._init_ui()
        self._apply_styles()

    def _init_ui(self) -> None:
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # 상단 영역: 폴더 경로 표시 라벨 + [폴더 선택] 버튼
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        self.folder_label = QLabel("선택된 폴더가 없습니다. 병합할 CSV 폴더를 선택해 주세요.")
        self.folder_label.setObjectName("folderLabel")
        self.folder_label.setWordWrap(True)

        self.select_folder_btn = QPushButton("폴더 선택")
        self.select_folder_btn.setObjectName("selectFolderBtn")
        self.select_folder_btn.setFixedWidth(120)
        self.select_folder_btn.setFixedHeight(38)
        self.select_folder_btn.clicked.connect(self.on_select_folder)

        top_layout.addWidget(self.folder_label, stretch=1)
        top_layout.addWidget(self.select_folder_btn)
        main_layout.addLayout(top_layout)

        # 중앙 영역: CSV 파일 목록 테이블 ([순번] | [파일명] | [행 수])
        self.file_table = QTableWidget(0, 3, self)
        self.file_table.setHorizontalHeaderLabels(["순번", "파일명", "행 수"])
        self.file_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.file_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.file_table.setAlternatingRowColors(True)
        self.file_table.verticalHeader().setVisible(False)

        header = self.file_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.file_table.setColumnWidth(0, 70)
        self.file_table.setColumnWidth(2, 120)

        main_layout.addWidget(self.file_table, stretch=1)

        # 중앙 하단: 총합 요약 라벨
        self.summary_label = QLabel("총 0개 파일 / 전체 0행 병합 대기")
        self.summary_label.setObjectName("summaryLabel")
        self.summary_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        main_layout.addWidget(self.summary_label)

        # 하단 실행 버튼: [단순 병합 후 CSV 저장]
        self.merge_save_btn = QPushButton("단순 병합 후 CSV 저장")
        self.merge_save_btn.setObjectName("mergeSaveBtn")
        self.merge_save_btn.setFixedHeight(50)
        self.merge_save_btn.setEnabled(False)
        self.merge_save_btn.clicked.connect(self.on_merge_and_save)
        main_layout.addWidget(self.merge_save_btn)

    def _apply_styles(self) -> None:
        self.setFont(QFont("Malgun Gothic", 10))
        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #f8fafc;
            }
            #folderLabel {
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 8px 12px;
                color: #334155;
            }
            #selectFolderBtn {
                background-color: #ffffff;
                border: 1px solid #94a3b8;
                border-radius: 6px;
                font-weight: bold;
                color: #1e293b;
            }
            #selectFolderBtn:hover {
                background-color: #f1f5f9;
            }
            QTableWidget {
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                gridline-color: #e2e8f0;
            }
            QHeaderView::section {
                background-color: #f1f5f9;
                border: none;
                border-bottom: 1px solid #cbd5e1;
                padding: 8px;
                font-weight: bold;
                color: #1e293b;
            }
            #summaryLabel {
                font-weight: bold;
                color: #0f172a;
                padding: 2px 4px;
            }
            #mergeSaveBtn {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            #mergeSaveBtn:hover:enabled {
                background-color: #1d4ed8;
            }
            #mergeSaveBtn:disabled {
                background-color: #94a3b8;
                color: #e2e8f0;
            }
            """
        )

    def on_select_folder(self) -> None:
        start_dir = str(self.current_folder) if self.current_folder else ""
        selected_dir = QFileDialog.getExistingDirectory(
            self,
            "병합할 CSV 파일이 있는 폴더 선택",
            start_dir,
        )
        if not selected_dir:
            return

        folder_path = Path(selected_dir)
        try:
            files = scan_csv_files(folder_path)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "폴더 읽기 오류",
                f"CSV 파일을 읽는 중 오류가 발생했습니다.\n\n{exc}",
            )
            return

        self.current_folder = folder_path
        self.csv_files = files
        self.folder_label.setText(str(folder_path))
        self._populate_table()

    def _populate_table(self) -> None:
        self.file_table.setRowCount(len(self.csv_files))
        total_rows = 0

        for idx, info in enumerate(self.csv_files, start=1):
            total_rows += info.row_count

            seq_item = QTableWidgetItem(str(idx))
            seq_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            name_item = QTableWidgetItem(info.filename)
            name_item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

            count_item = QTableWidgetItem(f"{info.row_count:,}")
            count_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

            row_idx = idx - 1
            self.file_table.setItem(row_idx, 0, seq_item)
            self.file_table.setItem(row_idx, 1, name_item)
            self.file_table.setItem(row_idx, 2, count_item)

        file_count = len(self.csv_files)
        self.summary_label.setText(f"총 {file_count}개 파일 / 전체 {total_rows:,}행 병합 대기")
        self.merge_save_btn.setEnabled(file_count > 0)

    def on_merge_and_save(self) -> None:
        if not self.csv_files or self.current_folder is None:
            return

        try:
            merged_df = merge_csv_files(self.csv_files)
            suggested_name = build_output_filename(merged_df, self.current_folder)
            default_save_path = str(self.current_folder / suggested_name)

            save_path_str, _ = QFileDialog.getSaveFileName(
                self,
                "통합 CSV 저장",
                default_save_path,
                "CSV Files (*.csv);;All Files (*)",
            )
            if not save_path_str:
                return

            save_path = Path(save_path_str)
            if save_path.suffix.lower() != ".csv":
                save_path = save_path.with_suffix(".csv")

            merged_df.to_csv(save_path, index=False, encoding="utf-8-sig")

            QMessageBox.information(
                self,
                "병합 완료",
                (
                    f"CSV 단순 병합이 완료되었습니다.\n\n"
                    f"저장 경로: {save_path}\n"
                    f"총 병합 파일 수: {len(self.csv_files)}개\n"
                    f"총 병합 행 수: {len(merged_df):,}행"
                ),
            )
        except Exception as exc:
            QMessageBox.critical(
                self,
                "병합 오류",
                f"CSV 병합 및 저장 중 오류가 발생했습니다.\n\n{exc}",
            )


def main() -> int:
    set_windows_app_user_model_id(APP_USER_MODEL_ID)
    app = QApplication(sys.argv)

    icon_path = resolve_resource_path(ICON_RELATIVE_PATH)
    app_icon = QIcon(str(icon_path)) if icon_path.is_file() else QIcon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    window = MainWindow()
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
