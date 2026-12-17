# Wpdf 리더

Windows에서 로컬 PDF를 한 페이지씩 읽는 프로그램입니다. 완성된 Wpdf.exe를 두 번 클릭한 다음 PDF를 끌어 놓거나 Ctrl+O로 엽니다. 원본 파일을 수정하지 않습니다.

| 기능 | 조작 |
|---|---|
| 페이지 이동 | 좌우 방향키, PgUp / PgDn, 마우스 휠 또는 페이지 번호 입력 후 Enter |
| 확대 및 축소 | Ctrl + 마우스 휠 또는 상단의 – / + |
| 화면에 맞추기 | Ctrl+0 |
| 오른쪽으로 90° 회전 | Ctrl+R |
| 본문 검색 | Ctrl+F로 검색어를 입력하고 Enter로 다음 결과 확인, Esc로 닫기 |
| 문서 닫기 | Ctrl+W |

텍스트가 포함된 PDF를 검색합니다. 사진만 있는 스캔 문서의 글자 인식은 지원하지 않습니다. 확대하거나 회전해도 원본은 바뀌지 않습니다.

## VS Code에서 소스 실행

Windows용 Python 3.12 기준입니다. 실행 파일은 Git에서 제외합니다.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe reader.py
~~~

## Windows 실행 파일 만들기

~~~powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -m PyInstaller --onefile --windowed --name Wpdf --icon Wpdf.ico --collect-all pypdfium2_raw --distpath . reader.py
~~~

PySide6로 화면을 구성하고 pypdfium2로 페이지를 표시합니다. 맑은 고딕과 파란색 강조를 사용하며, 도구 모음은 본문 공간을 확보하기 위해 파일을 연 뒤에 표시합니다.
