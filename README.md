# GPT-OSS 통합 웹 애플리케이션

이 애플리케이션은 Ollama AI 챗봇, PDF 파싱, 법률안 분석 기능을 제공하는 통합 웹 인터페이스입니다.

## 🎯 핵심 기능

1. **💬 AI 챗봇**: Ollama GPT-OSS 20B 모델을 사용한 대화형 챗봇
2. **📄 PDF 파싱**: 여러 라이브러리를 사용한 PDF 텍스트 추출
   - PyPDF2
   - pdfplumber  
   - PyMuPDF (fitz)
3. **⚖️ 법률안 분석**: AI 기반 법률안 다층 분석 시스템
   - 임기만료폐기 여부 자동 판정
   - 7개 섹션 구조화된 분석
   - Executive Summary 모드

## 설치 및 실행

### 1. 의존성 설치

```bash
# 가상환경 활성화 (선택사항)
source venv/bin/activate

# 필요한 라이브러리 설치
pip install -r requirements.txt
```

### 2. Ollama 설정

챗봇 기능을 사용하려면 Ollama가 실행 중이어야 합니다:

```bash
# Ollama 모델 다운로드 (필요시)
ollama pull gpt-oss:20b

# Ollama 서버 실행
ollama serve
```

### 3. 웹 애플리케이션 실행

```bash
python3 app.py
```

또는 직접 실행:
```bash
chmod +x app.py
./app.py
```

브라우저에서 `http://localhost:5000`에 접속하세요.

## 사용법

### 채팅 기능
- 첫 번째 탭에서 AI 챗봇과 대화할 수 있습니다.
- 마크다운 형식을 지원합니다.

### 📄 PDF 파싱 기능
- 두 번째 탭에서 PDF 파일을 업로드할 수 있습니다.
- 파싱 방법을 선택할 수 있습니다:
  - **자동 (권장)**: 여러 방법을 시도하여 최적의 결과를 제공
  - **pdfplumber**: 표와 레이아웃 보존에 우수
  - **PyMuPDF**: 빠른 처리와 메타데이터 추출
  - **PyPDF2**: 기본적인 텍스트 추출

### ⚖️ 법률안 분석 기능
- 세 번째 탭에서 법률안 PDF 파일을 업로드할 수 있습니다.
- **분석 기준일** 입력으로 임기만료폐기 여부를 자동 판정합니다.
- **간단 분석 모드**: Executive Summary만 제공
- **상세 분석 모드**: 7개 섹션 전체 분석
  1. 법안 제출 배경 및 주요 내용
  2. 현재 절차상 위치 및 향후 일정 *(폐기시 생략)*
  3. 주요 조항 및 쟁점 분석
  4. 이해관계자 맵핑 및 심층 분석
  5. 법률안 통과 가능성 예측 *(폐기시 생략)*
  6. 시행 이후 예상 효과 및 파급력
  7. 비교 사례 및 시사점

## 파일 구조

```
├── app.py             # 🎯 메인 Flask 애플리케이션 (통합 라우터)
├── law.py             # ⚖️ 법률안 분석 모듈
├── pdf.py             # 📄 PDF 파싱 모듈  
├── law_promt.md       # 법률안 분석 프롬프트 템플릿
├── chatbot.py         # 레거시 챗봇 파일 (선택사항)
├── requirements.txt   # Python 의존성
├── templates/
│   └── index.html    # 웹 인터페이스 (3개 탭)
├── uploads/          # PDF 업로드 폴더 (자동 생성)
└── venv/             # 가상환경 (선택사항)
```

## 주요 기능

### 🎯 **app.py** - 메인 라우터
- 모든 백엔드 기능을 통합한 메인 애플리케이션
- 환경변수를 통한 설정 관리
- 헬스 체크 엔드포인트
- 상세한 로깅 및 에러 처리

### 💬 **채팅 기능** (`/chat`)
- Ollama API 통합
- 타임아웃 처리 및 연결 상태 확인

### 📄 **PDF 파싱** (`/parse-pdf`)
- 파일 크기 제한 (16MB)
- 다중 파싱 방법 지원
- 상세한 에러 메시지

### ⚖️ **법률안 분석** (`/analyze-law`)
- PDF → 텍스트 추출 → AI 분석 파이프라인
- 임기만료폐기 여부 자동 판정 (22대 국회 기준)
- law_promt.md 프롬프트 템플릿 활용
- 간단/상세 분석 모드 지원

## 환경 변수 설정

`.env` 파일을 생성하여 설정을 커스터마이징할 수 있습니다:

```bash
# Ollama 설정
OLLAMA_URL=http://localhost:11434/api/generate
OLLAMA_MODEL=gpt-oss:20b

# 서버 설정
DEBUG=true
HOST=0.0.0.0
PORT=8080

# 파일 업로드
UPLOAD_FOLDER=uploads
```

## 문제해결

### PDF 파싱 라이브러리 설치 오류
일부 시스템에서는 추가 시스템 패키지가 필요할 수 있습니다:

```bash
# Ubuntu/Debian
sudo apt-get install python3-dev

# macOS (Homebrew)
brew install python3
```

### Ollama 연결 오류
- Ollama 서버가 실행 중인지 확인하세요: `ollama serve`
- 모델이 설치되어 있는지 확인하세요: `ollama list`

## 라이선스

이 프로젝트는 오픈소스로 제공됩니다.