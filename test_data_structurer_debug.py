#!/usr/bin/env python3
"""
DataStructurer 디버깅 테스트 스크립트
"""

import json
import logging
from agents.data_structurer_agent import DataStructurerAgent

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')

def test_executive_summary_parsing():
    """Executive Summary 파싱 테스트"""
    
    agent = DataStructurerAgent()
    
    # 테스트용 분석 텍스트 (Executive Summary 포함)
    test_analysis = """
### 📌 Executive Summary
- **핵심 쟁점**: 디지털 저작권 보호 강화, 플랫폼 책임 확대
- **통과 가능성**: **75%** (여야 합의 가능성 높음)
- **예상 일정**: 2025년 상반기 위원회 심사 완료 예상

### 1. 법안 제출 배경 및 주요 내용
디지털 환경에서의 저작권 침해가 급증하고 있어 보호 체계 강화가 필요함.

### 3. 주요 조항 및 쟁점 분석
주요 쟁점은 플랫폼의 책임 범위와 저작권자의 권리 강화 방안임.
"""
    
    test_bill_info = {
        'title': '저작권법 일부개정법률안',
        'number': '2123090',
        'date': '2024-01-15',
        'analysis_date': '2025-08-07',
        'status': '계속 심사 중 (22대)',
        'is_expired': False,
        'brief_mode': False
    }
    
    print("=== DataStructurer 디버깅 테스트 ===")
    print(f"Agent: {agent.name}")
    
    # 입력 검증
    inputs = {
        'analysis_text': test_analysis,
        'bill_info': test_bill_info
    }
    
    if agent.validate_input(**inputs):
        print("✅ 입력 검증 통과")
        
        # 프롬프트 생성
        prompt = agent.create_prompt(**inputs)
        print(f"📝 프롬프트 길이: {len(prompt)}자")
        
        # 빈 executive_summary 문제를 재현한 테스트 (실제 문제 상황)
        mock_ai_response = """
```json
{
  "bill_title": "저작권법 일부개정법률안",
  "executive_summary": {},
  "bill_background": {
    "background": "디지털 환경에서의 저작권 침해가 급증",
    "main_content": ["저작권 보호 체계 강화"]
  },
  "provision_analysis": {
    "major_issues": ["플랫폼 책임 범위", "저작권자 권리 강화"],
    "legal_implications": "디지털 플랫폼의 법적 의무 강화"
  },
  "stakeholder_mapping": {
    "supporters": [{"name": "저작권단체", "position": "강력 지지"}],
    "opponents": [{"name": "플랫폼업체", "position": "책임 범위 우려"}]
  },
  "expected_effects": {
    "immediate_effects": ["저작권 침해 감소"],
    "long_term_effects": ["디지털 콘텐츠 시장 건전화"]
  },
  "processing_metadata": {
    "parsing_success": true,
    "structurer_version": "1.0"
  },
  "raw_analysis_text": "### 📌 Executive Summary\n- **핵심 쟁점**: 디지털 저작권 보호 강화, 플랫폼 책임 확대\n- **통과 가능성**: **75%** (여야 합의 가능성 높음)\n- **예상 일정**: 2025년 상반기 위원회 심사 완료 예상"
}
```
"""
        
        print("\n=== Mock AI 응답 파싱 테스트 ===")
        result = agent.parse_response(mock_ai_response)
        
        print(f"📊 파싱 결과:")
        print(f"  - 성공: {result.get('parsing_success')}")
        print(f"  - 검증: {result.get('validation_result', {})}")
        
        structured_data = result.get('structured_data', {})
        if structured_data:
            exec_summary = structured_data.get('executive_summary', {})
            print(f"\n🎯 Executive Summary 최종 결과:")
            print(f"  - key_issues: {exec_summary.get('key_issues', 'MISSING')}")
            print(f"  - passage_probability: '{exec_summary.get('passage_probability', 'MISSING')}'")
            print(f"  - expected_schedule: '{exec_summary.get('expected_schedule', 'MISSING')}'")
            print(f"  - status: '{exec_summary.get('status', 'MISSING')}'")
            
            # 빈 값 확인
            empty_fields = []
            for field in ['key_issues', 'passage_probability', 'expected_schedule', 'status']:
                value = exec_summary.get(field)
                if not value or (isinstance(value, list) and len(value) == 0):
                    empty_fields.append(field)
            
            if empty_fields:
                print(f"⚠️  빈 필드 발견: {empty_fields}")
            else:
                print("✅ 모든 Executive Summary 필드에 값 존재")
        else:
            print("❌ structured_data가 생성되지 않음")
    else:
        print("❌ 입력 검증 실패")


if __name__ == "__main__":
    test_executive_summary_parsing()