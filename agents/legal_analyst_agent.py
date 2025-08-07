#!/usr/bin/env python3
"""
법률 분석 전담 에이전트 (LegalAnalystAgent)
- 법률안 내용을 체계적으로 분석
- 일관된 마크다운 형식으로 출력
- 임기만료폐기 상태에 따른 적응적 분석
"""

import os
import re
import logging
from typing import Dict, Any, Optional
from .base_agent import BaseAgent, AgentError

logger = logging.getLogger(__name__)


class LegalAnalystAgent(BaseAgent):
    """법률안 분석 전담 에이전트"""
    
    def __init__(self, **kwargs):
        super().__init__(
            name="LegalAnalyst",
            temperature=0.2,  # 일관성을 위해 낮은 temperature
            **kwargs
        )
        
        self.prompt_template = self._load_prompt_template()
        
        # 출력 섹션 정의
        self.required_sections = {
            'executive_summary': '### 📌 Executive Summary',
            'section1': '### 1. 법안 제출 배경 및 주요 내용',
            'section2': '### 2. 현재 절차상 위치 및 향후 일정',
            'section3': '### 3. 주요 조항 및 쟁점 분석',
            'section4': '### 4. 이해관계자 맵핑 및 심층 분석',
            'section5': '### 5. 법률안 통과 가능성 예측',
            'section6': '### 6. 시행 이후 예상 효과 및 파급력',
            'section7': '### 7. 비교 사례 및 시사점'
        }
    
    def _load_prompt_template(self) -> str:
        """프롬프트 템플릿 로드"""
        try:
            template_path = os.path.join(
                os.path.dirname(__file__), 
                '..', 'prompts', 'legal_analyst_template.md'
            )
            with open(template_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("프롬프트 템플릿 파일을 찾을 수 없습니다. 기본 템플릿을 사용합니다.")
            return self._get_default_template()
    
    def _get_default_template(self) -> str:
        """기본 프롬프트 템플릿"""
        return """
당신은 법률안 분석 전문가입니다. 다음 법률안을 분석하여 표준화된 형식으로 보고서를 작성하세요.

법안 정보:
- 법안명: {bill_title}
- 의안번호: {bill_number}
- 상태: {bill_status}

법안 내용:
{bill_text}

다음 형식으로 분석하세요:
{analysis_format}
"""
    
    def validate_input(self, **kwargs) -> bool:
        """입력 데이터 검증"""
        required_fields = ['bill_title', 'bill_text', 'bill_status', 'is_expired']
        
        for field in required_fields:
            if field not in kwargs:
                logger.error(f"필수 입력 필드 누락: {field}")
                return False
            
            if not kwargs[field] and field != 'is_expired':  # is_expired는 boolean이므로 제외
                logger.error(f"입력 필드가 비어있음: {field}")
                return False
        
        # 법안 텍스트 길이 검증
        bill_text = kwargs.get('bill_text', '')
        if len(bill_text.strip()) < 100:
            logger.error("법안 텍스트가 너무 짧습니다")
            return False
        
        return True
    
    def create_prompt(self, **kwargs) -> str:
        """분석용 프롬프트 생성"""
        
        # 기본 정보 추출
        bill_title = kwargs.get('bill_title', '제목 미상')
        bill_number = kwargs.get('bill_number', '번호 미상')
        bill_date = kwargs.get('bill_date', '날짜 미상')
        analysis_date = kwargs.get('analysis_date', '')
        bill_status = kwargs.get('bill_status', '상태 미상')
        is_expired = kwargs.get('is_expired', False)
        brief_mode = kwargs.get('brief_mode', False)
        bill_text = kwargs.get('bill_text', '')
        
        # 텍스트 길이 제한 (토큰 제한 고려)
        if len(bill_text) > 8000:
            bill_text = bill_text[:8000] + "\n\n[텍스트가 길어 일부만 표시됨]"
        
        # Brief mode 지침 생성
        brief_instructions = self._create_brief_instructions(is_expired)
        
        # Full analysis 템플릿 생성
        full_analysis_template = self._create_full_template(is_expired, brief_mode)
        
        # 프롬프트 템플릿에 데이터 삽입
        prompt = self.prompt_template.format(
            bill_title=bill_title,
            bill_number=bill_number,
            bill_date=bill_date,
            analysis_date=analysis_date,
            bill_status=bill_status,
            is_expired="예" if is_expired else "아니오",
            brief_mode="예" if brief_mode else "아니오",
            bill_text=bill_text,
            brief_instructions=brief_instructions,
            full_analysis_template=full_analysis_template
        )
        
        return prompt
    
    def _create_brief_instructions(self, is_expired: bool) -> str:
        """Brief mode 지침 생성"""
        if is_expired:
            return """
**Brief Mode - 임기만료폐기 상태**
다음 형식으로 Executive Summary만 작성하세요:

### 📌 Executive Summary
- **핵심 쟁점**: (3-5개 주요 쟁점을 불릿 포인트로)
- **통과 가능성**: **폐기 상태** (임기만료로 자동 폐기됨)
- **예상 일정**: 해당 없음 (이미 폐기됨)
- **주요 영향**: (폐기로 인한 영향 간략히)
"""
        else:
            return """
**Brief Mode - 계속 심사 중**
다음 형식으로 Executive Summary만 작성하세요:

### 📌 Executive Summary  
- **핵심 쟁점**: (3-5개 주요 쟁점을 불릿 포인트로)
- **통과 가능성**: **XX%** (구체적 근거와 함께)
- **예상 일정**: (위원회 심사 → 본회의 일정 예상)
- **주요 영향**: (통과 시 예상되는 주요 변화)
"""
    
    def _create_full_template(self, is_expired: bool, brief_mode: bool) -> str:
        """전체 분석 템플릿 생성"""
        
        if brief_mode:
            return self._create_brief_instructions(is_expired)
        
        if is_expired:
            return """
**Full Analysis - 임기만료폐기 상태**
섹션 2, 5는 생략하고 다음 섹션들을 작성하세요:

### 📌 Executive Summary
- **핵심 쟁점**: 
- **통과 가능성**: **폐기 상태**
- **예상 일정**: 해당 없음
- **주요 영향**: 

### 1. 법안 제출 배경 및 주요 내용
- **제출 배경**: (법안이 필요했던 사회적/정책적 배경)
- **주요 내용**: (핵심 개정사항을 불릿 포인트로)
- **개정 범위**: (전부개정/일부개정, 영향받는 조항)

### 3. 주요 조항 및 쟁점 분석
- **핵심 조항**: (중요한 조항별 내용과 의미)
- **주요 쟁점**: (찬반 논리, 우려사항)
- **법적 쟁점**: (기존 법령과의 충돌, 해석 문제)

### 4. 이해관계자 맵핑 및 심층 분석
- **찬성 측**: (지지 그룹과 근거)
- **반대 측**: (반대 그룹과 우려사항) 
- **중립/관망**: (입장 미정 또는 조건부 지지)
- **영향받는 집단**: (직접적 영향을 받을 국민/기업)

### 6. 시행 이후 예상 효과 및 파급력  
- **즉시 효과**: (법 시행 직후 예상되는 변화)
- **중장기 효과**: (1-3년 후 예상되는 구조적 변화)
- **부작용 가능성**: (예상되는 부정적 효과)

### 7. 비교 사례 및 시사점
- **국내 유사 사례**: (과거 비슷한 법안의 경험)
- **해외 사례**: (다른 나라의 관련 제도)
- **시사점**: (이 법안에 주는 교훈)
"""
        else:
            return """
**Full Analysis - 계속 심사 중**
모든 섹션을 작성하세요:

### 📌 Executive Summary
- **핵심 쟁점**: 
- **통과 가능성**: **XX%**
- **예상 일정**: 
- **주요 영향**: 

### 1. 법안 제출 배경 및 주요 내용
- **제출 배경**: 
- **주요 내용**: 
- **개정 범위**: 

### 2. 현재 절차상 위치 및 향후 일정
- **현재 위치**: (소관 위원회, 심사 단계)
- **심사 일정**: (위원회 일정, 예상 소요 기간)
- **주요 변수**: (일정에 영향을 줄 수 있는 요인들)

### 3. 주요 조항 및 쟁점 분석
- **핵심 조항**: 
- **주요 쟁점**: 
- **법적 쟁점**: 

### 4. 이해관계자 맵핑 및 심층 분석
- **찬성 측**: 
- **반대 측**: 
- **중립/관망**: 
- **영향받는 집단**: 

### 5. 법률안 통과 가능성 예측
- **정치적 요인**: (여야 입장, 대선/총선 고려사항)
- **사회적 요인**: (여론, 이익집단 압력)
- **제도적 요인**: (법제 정합성, 예산 소요)
- **종합 평가**: (백분율과 구체적 근거)

### 6. 시행 이후 예상 효과 및 파급력
- **즉시 효과**: 
- **중장기 효과**: 
- **부작용 가능성**: 

### 7. 비교 사례 및 시사점  
- **국내 유사 사례**: 
- **해외 사례**: 
- **시사점**: 
"""
    
    def parse_response(self, raw_response: str) -> Dict[str, Any]:
        """AI 응답 파싱 및 검증"""
        
        try:
            # 기본 정리
            cleaned_response = raw_response.strip()
            
            # 섹션 추출
            sections = self._extract_sections(cleaned_response)
            
            # 품질 검증
            quality_score = self._assess_quality(cleaned_response, sections)
            
            return {
                'analysis_text': cleaned_response,
                'sections': sections,
                'quality_score': quality_score,
                'section_count': len(sections),
                'word_count': len(cleaned_response.split()),
                'has_executive_summary': 'executive_summary' in sections,
                'parsing_success': True
            }
            
        except Exception as e:
            logger.error(f"응답 파싱 오류: {str(e)}")
            return {
                'analysis_text': raw_response,
                'sections': {},
                'quality_score': 0.0,
                'parsing_success': False,
                'error': str(e)
            }
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """텍스트에서 섹션 추출"""
        sections = {}
        
        # Executive Summary 추출
        exec_pattern = r'###\s*📌\s*Executive Summary(.*?)(?=###|\Z)'
        exec_match = re.search(exec_pattern, text, re.DOTALL | re.IGNORECASE)
        if exec_match:
            sections['executive_summary'] = exec_match.group(1).strip()
        
        # 번호별 섹션 추출
        for i in range(1, 8):
            pattern = f'###\\s*{i}\\.(.*?)(?=###\\s*\\d+\\.|\\Z)'
            match = re.search(pattern, text, re.DOTALL)
            if match:
                sections[f'section{i}'] = match.group(1).strip()
        
        return sections
    
    def _assess_quality(self, text: str, sections: Dict[str, str]) -> float:
        """분석 품질 평가"""
        score = 0.0
        max_score = 100.0
        
        # Executive Summary 존재 (20점)
        if 'executive_summary' in sections and len(sections['executive_summary']) > 100:
            score += 20
        
        # 섹션 완성도 (60점 - 섹션당 10점)
        required_items = ['핵심 쟁점', '통과 가능성', '주요 내용', '찬성', '반대']
        for item in required_items:
            if item in text:
                score += 10
        
        # 텍스트 품질 (20점)
        if len(text) > 1000:  # 최소 길이
            score += 5
        if '구체적' in text or '근거' in text:  # 구체성
            score += 5
        if '불릿' in text or '•' in text or '-' in text:  # 구조화
            score += 5
        if len(sections) >= 4:  # 섹션 개수
            score += 5
        
        return min(score, max_score)


if __name__ == "__main__":
    # 테스트 코드
    agent = LegalAnalystAgent()
    
    test_input = {
        'bill_title': '저작권법 일부개정법률안',
        'bill_number': '2123090',
        'bill_date': '2024-01-15',
        'analysis_date': '2025-04-21',
        'bill_status': '계속 심사 중 (22대)',
        'is_expired': False,
        'brief_mode': False,
        'bill_text': '이 법률안은 디지털 환경에서의 저작권 보호를 강화하기 위하여...' * 20
    }
    
    print(f"Agent: {agent}")
    print(f"입력 검증: {agent.validate_input(**test_input)}")
    print("프롬프트 생성 완료")