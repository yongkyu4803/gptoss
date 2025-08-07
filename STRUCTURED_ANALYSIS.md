# 법률안 분석 구조적 응답 반환 시스템

법률안 분석 결과를 구조화된 JSON 형태로 반환하는 시스템이 구현되었습니다.

## 🎯 주요 기능

### 1. 구조화된 데이터 스키마
- **일관된 데이터 구조**: 7개 분석 섹션을 체계적으로 구조화
- **타입 안전성**: Python 데이터클래스 기반의 엄격한 타입 정의
- **검증 시스템**: 데이터 무결성 자동 검증
- **JSON 호환성**: 완전한 JSON 직렬화/역직렬화 지원

### 2. AI 응답 파싱
- **지능형 텍스트 분석**: AI 응답에서 구조적 정보 자동 추출
- **섹션별 파싱**: 각 분석 섹션을 개별적으로 파싱 및 정제
- **오류 복구**: 파싱 실패 시 fallback 로직 제공
- **메타데이터 추가**: 파싱 성공률 및 처리 정보 포함

### 3. 웹 API 개선
- **기존 호환성**: 원본 텍스트 응답 유지
- **새로운 엔드포인트**: 구조화된 결과 전용 API 추가
- **선택적 반환**: 클라이언트 요구에 따른 유연한 응답 형식

## 📡 API 엔드포인트

### 기존 엔드포인트 (개선됨)
```http
POST /analyze-law
```
- **응답 형식**: 원본 텍스트 + 구조화된 결과
- **호환성**: 기존 클라이언트와 완전 호환
- **추가 필드**: `structured_analysis` 필드 포함

### 새로운 엔드포인트
```http
POST /analyze-law-structured
```
- **응답 형식**: 구조화된 결과만
- **최적화**: 불필요한 원본 텍스트 제거
- **성능**: 더 작은 응답 크기

### API 정보 조회
```http
GET /api/info
```
- **시스템 정보**: 지원 기능 및 엔드포인트 목록
- **버전 정보**: API 버전 2.0

## 🏗️ 데이터 구조

### Executive Summary
```json
{
  "key_issues": ["쟁점1", "쟁점2"],
  "passage_probability": "75%",
  "expected_schedule": "2025년 상반기",
  "status": "심사 중"
}
```

### 법안 기본 정보
```json
{
  "bill_title": "저작권법 일부개정법률안",
  "bill_number": "2123090",
  "bill_date": "2024-01-15",
  "analysis_date": "2025-04-21",
  "bill_status": "계속 심사 중 (22대)",
  "is_expired": false
}
```

### 상세 분석 섹션
- **bill_background**: 법안 제출 배경 및 주요 내용
- **procedure_status**: 현재 절차상 위치 및 향후 일정
- **provision_analysis**: 주요 조항 및 쟁점 분석
- **stakeholder_mapping**: 이해관계자 맵핑 및 심층 분석
- **passage_prediction**: 법률안 통과 가능성 예측
- **expected_effects**: 시행 이후 예상 효과 및 파급력
- **comparative_cases**: 비교 사례 및 시사점 (선택적)

## 💻 사용법 예제

### Python 클라이언트
```python
import requests

# 구조화된 분석 요청
with open('law_document.pdf', 'rb') as f:
    files = {'pdf_file': f}
    data = {
        'analysis_date': '2025-04-21',
        'brief_mode': 'false'
    }
    
    response = requests.post(
        'http://localhost:5000/analyze-law-structured',
        files=files,
        data=data
    )
    
    if response.status_code == 200:
        result = response.json()
        
        # 구조화된 데이터 접근
        analysis = result['structured_analysis']
        summary = analysis['executive_summary']
        
        print(f"법안명: {analysis['bill_title']}")
        print(f"핵심 쟁점: {summary['key_issues']}")
        print(f"통과 가능성: {summary['passage_probability']}")
```

### JavaScript/Node.js 클라이언트
```javascript
const FormData = require('form-data');
const fs = require('fs');
const axios = require('axios');

const form = new FormData();
form.append('pdf_file', fs.createReadStream('law_document.pdf'));
form.append('analysis_date', '2025-04-21');
form.append('brief_mode', 'false');

axios.post('http://localhost:5000/analyze-law-structured', form, {
    headers: form.getHeaders()
}).then(response => {
    const analysis = response.data.structured_analysis;
    const summary = analysis.executive_summary;
    
    console.log(`법안명: ${analysis.bill_title}`);
    console.log(`핵심 쟁점: ${summary.key_issues.join(', ')}`);
    console.log(`통과 가능성: ${summary.passage_probability}`);
});
```

### cURL 예제
```bash
curl -X POST http://localhost:5000/analyze-law-structured \
  -F "pdf_file=@law_document.pdf" \
  -F "analysis_date=2025-04-21" \
  -F "brief_mode=false" \
  | jq '.structured_analysis.executive_summary'
```

## 🔧 고급 사용법

### 구조화된 데이터 객체 사용
```python
from law import get_structured_analysis, analyze_law_pdf

# 전체 분석 실행
result = analyze_law_pdf(pdf_file, '2025-04-21')

# 구조화된 객체 추출
structured = get_structured_analysis(result)

if structured:
    # JSON 변환
    json_data = structured.to_json(indent=2)
    
    # 딕셔너리 변환
    dict_data = structured.to_dict()
    
    # 개별 필드 접근
    issues = structured.executive_summary.key_issues
    probability = structured.executive_summary.passage_probability
    
    print(f"핵심 쟁점: {issues}")
    print(f"통과 가능성: {probability}")
```

### 검증 및 품질 확인
```python
from law_schema import AnalysisValidator

# 데이터 검증
errors = AnalysisValidator.validate_structured_result(structured)

if errors:
    print(f"검증 오류: {errors}")
else:
    print("데이터 검증 통과")

# 메타데이터 확인
metadata = structured.processing_metadata
parsing_success = metadata.get('parsing_success', False)
parsed_sections = metadata.get('parsed_sections', 0)

print(f"파싱 성공: {parsing_success}")
print(f"파싱된 섹션: {parsed_sections}/8")
```

## 📊 응답 예제

### 구조화된 응답 (축약)
```json
{
  "success": true,
  "bill_info": {
    "title": "저작권법 일부개정법률안",
    "number": "2123090",
    "status": "계속 심사 중 (22대)",
    "is_expired": false
  },
  "structured_analysis": {
    "bill_title": "저작권법 일부개정법률안",
    "executive_summary": {
      "key_issues": [
        "디지털 저작권 보호 강화",
        "플랫폼 책임 확대",
        "사용자 권리 제한"
      ],
      "passage_probability": "75%",
      "expected_schedule": "2025년 상반기 위원회 심사"
    },
    "bill_background": {
      "background": "디지털 환경에서의 저작권 침해 증가로 인한 보호 체계 강화",
      "main_content": [
        "플랫폼 사업자 책임 강화",
        "저작권 침해 신고 시스템 개선"
      ],
      "purpose": "디지털 저작권 보호"
    },
    "processing_metadata": {
      "parsing_success": true,
      "parsed_sections": 6,
      "total_sections": 8
    }
  },
  "metadata": {
    "structured_parsing_success": true,
    "response_format": "structured_only",
    "api_version": "2.0"
  }
}
```

## 🚀 향후 개선 계획

### 1. 추가 분석 기능
- 법안 영향도 점수 계산
- 관련 법안 추천 시스템
- 시계열 분석 (법안 진행 과정 추적)

### 2. 데이터 품질 향상
- AI 응답 정확도 개선
- 파싱 알고리즘 고도화
- 추가 검증 규칙 도입

### 3. API 확장
- GraphQL API 지원
- 웹소켓 실시간 분석
- 배치 처리 API

### 4. 통합 기능
- 국회 공개 API 연동
- 언론 보도 분석 추가
- 여론 동향 분석 연계

## 🔗 관련 파일

- `law_schema.py`: 데이터 구조 정의
- `law_parser.py`: AI 응답 파싱 로직
- `law.py`: 분석 엔진 (개선됨)
- `app.py`: 웹 API (개선됨)
- `test_integration.py`: 통합 테스트

구조적 응답 반환 시스템으로 법률안 분석 결과를 더욱 체계적이고 활용하기 쉬운 형태로 제공합니다.