<div align="center">

<img src="images/icon.png" alt="CSV Master Merger Pro Icon" width="96" />

# CSV Master Merger Pro

**폴더 내 여러 CSV 파일을 자연 정렬 순서대로 안전하게 병합해 하나의 통합 CSV로 저장하는 Windows 데스크톱 유틸리티**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)](https://pypi.org/project/PyQt6/)
[![pandas](https://img.shields.io/badge/Data-pandas-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)](#)

</div>

---

## 실행 예시

![실행 예시](images/실행예시.png)

---

## 주요 기능

- **폴더 단위 CSV 자동 스캔**
  - 선택한 폴더 안의 `.csv` 파일을 자동으로 탐색합니다.
  - 기존 병합 결과물인 `*_통합본.csv` 파일은 스캔 대상에서 자동으로 제외해 중복 병합을 방지합니다.
- **자연 정렬 (Natural Sort)**
  - 파일명에 포함된 숫자를 문자열이 아닌 수치 기준으로 정렬합니다. (예: `file_2.csv` → `file_10.csv`)
- **다중 인코딩 자동 감지 및 원본 보존**
  - `utf-8-sig` → `utf-8` → `cp949` 순서로 인코딩을 자동 감지합니다.
  - 모든 데이터를 문자열(`dtype=str`, `keep_default_na=False`) 그대로 읽어 우편번호·코드 앞자리 `0`이 사라지거나 빈 값이 변형되는 문제를 방지합니다.
- **미리보기 테이블 & 총합 요약**
  - 병합 대상 파일의 **순번 / 파일명 / 행 수**를 테이블로 한눈에 확인하고, 전체 파일 수와 총 행 수를 즉시 확인할 수 있습니다.
- **스마트 출력 파일명 추천 및 Excel 호환 저장**
  - 병합 데이터에 `대분류` 컬럼이 있으면 고유 값들을 `+`로 조합해 `<대분류조합>_통합본.csv` 파일명을 자동 제안하고, 없으면 폴더명을 기반으로 제안합니다.
  - 최종 결과는 `utf-8-sig` (UTF-8 BOM) 인코딩으로 저장되어 Microsoft Excel에서 바로 열어도 한글이 깨지지 않습니다.

---

## 빠른 시작

### 1. 배포용 실행 파일(`.exe`)로 바로 실행하기

Python 설치 없이 바로 실행할 수 있습니다.

1. [`dist/CSV Master Merger Pro.exe`](dist/CSV%20Master%20Merger%20Pro.exe) 파일을 다운로드합니다.
2. 파일을 더블 클릭해 실행합니다.
3. **[폴더 선택]** 버튼을 눌러 CSV 파일이 모여 있는 폴더를 선택합니다.
4. 목록과 총 행 수를 확인한 뒤 **[단순 병합 후 CSV 저장]** 버튼을 눌러 저장합니다.

### 2. 소스 코드로 실행하기

```bash
# 1. 저장소 클론
git clone https://github.com/oransee1/CSV-Master-Merger-Pro.git
cd CSV-Master-Merger-Pro

# 2. 가상환경 생성 및 활성화 (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. 의존성 설치
pip install -r requirements.txt

# 4. 프로그램 실행
python main.py
```

---

## 배포용 EXE 직접 빌드하기

PyInstaller를 사용해 단일 실행 파일(`.exe`)로 패키징할 수 있습니다.

```bash
pip install pyinstaller pillow
pyinstaller --noconfirm --clean --onefile --windowed --name "CSV Master Merger Pro" --icon "images\icon.png" --add-data "images\icon.png;images" main.py
```

빌드가 완료되면 `dist/CSV Master Merger Pro.exe` 경로에 실행 파일이 생성됩니다.

---

## 프로젝트 구조

```text
CSV Master Merger Pro/
├── images/
│   ├── icon.png                 # 프로그램 및 작업 표시줄 아이콘
│   └── 실행예시.png              # 프로그램 실행 화면 예시
├── dist/
│   └── CSV Master Merger Pro.exe # Windows 단일 실행 파일
├── main.py                      # PyQt6 GUI 및 CSV 병합 로직
├── requirements.txt             # 필수 패키지 목록 (PyQt6, pandas)
├── CSV Master Merger Pro.spec   # PyInstaller 빌드 설정
└── README.md                    # 프로젝트 문서
```
