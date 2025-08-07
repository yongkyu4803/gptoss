#!/usr/bin/env python3
"""
법률안 분석 AI 응답 파서
- AI 텍스트 응답을 구조화된 객체로 변환
- 섹션별 텍스트 추출 및 정제
- 오류 처리 및 fallback 로직
"""

import re
import logging
from typing import Dict, List, Optional, Tuple, Any
from law_schema import (
    StructuredAnalysisResult, ExecutiveSummary, BillBackground, 
    ProcedureStatus, ProvisionAnalysis, StakeholderMapping, 
    PassagePrediction, ExpectedEffects, ComparativeCases,
    create_empty_structured_result, AnalysisValidator
)

logger = logging.getLogger(__name__)


class TextProcessor:
    """텍스트 처리 유틸리티"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """텍스트 정제"""
        if not text:
            return ""
        
        # 불필요한 공백 제거
        text = re.sub(r'\s+', ' ', text.strip())
        
        # 마크다운 헤더 제거
        text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
        
        # 불완전한 문장 처리
        text = re.sub(r'\.\.\.$', '.', text)
        
        return text
    
    @staticmethod
    def extract_list_items(text: str) -> List[str]:
        """텍스트에서 리스트 항목 추출"""
        if not text:
            return []
        
        # 다양한 리스트 패턴 매칭
        patterns = [
            r'[-*•]\s*(.+?)(?=[-*•]|\n\n|\n$|$)',  # 불릿 포인트
            r'\d+\.\s*(.+?)(?=\d+\.|\n\n|\n$|$)',   # 숫자 리스트
            r'(?:^|\n)\s*(.+?)(?=\n|$)'             # 일반 라인
        ]
        
        items = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.MULTILINE | re.DOTALL)
            if matches:
                items.extend([TextProcessor.clean_text(match) for match in matches if match.strip()])
                break
        
        # 중복 제거 및 빈 항목 필터링
        unique_items = []
        for item in items:
            cleaned = TextProcessor.clean_text(item)
            if cleaned and cleaned not in unique_items:
                unique_items.append(cleaned)
        
        return unique_items[:10]  # 최대 10개 항목만
    
    @staticmethod
    def extract_percentage(text: str) -> Optional[int]:
        """텍스트에서 백분율 추출"""
        if not text:
            return None
        
        # 백분율 패턴 매칭
        patterns = [
            r'(\d{1,3})\s*%',
            r'(\d{1,3})퍼센트',
            r'(\d{1,3})프로'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                percentage = int(match.group(1))
                if 0 <= percentage <= 100:
                    return percentage
        
        return None


class AnalysisResponseParser:
    """법률안 분석 응답 파서"""
    
    def __init__(self):
        self.text_processor = TextProcessor()
        
        # 섹션 패턴 정의
        self.section_patterns = {
            'executive_summary': r'(?:###?\s*)?Executive Summary(?:\s*###?)?(.+?)(?=###?\s*\d+\.|$)',
            'section1': r'###?\s*1\.?\s*법안\s*제출\s*배경\s*및\s*주요\s*내용(.+?)(?=###?\s*\d+\.|$)',
            'section2': r'###?\s*2\.?\s*현재\s*절차상\s*위치\s*및\s*향후\s*일정(.+?)(?=###?\s*\d+\.|$)',
            'section3': r'###?\s*3\.?\s*주요\s*조항\s*및\s*쟁점\s*분석(.+?)(?=###?\s*\d+\.|$)',
            'section4': r'###?\s*4\.?\s*이해관계자\s*맵핑\s*및\s*심층\s*분석(.+?)(?=###?\s*\d+\.|$)',
            'section5': r'###?\s*5\.?\s*법률안\s*통과\s*가능성\s*예측(.+?)(?=###?\s*\d+\.|$)',
            'section6': r'###?\s*6\.?\s*시행\s*이후\s*예상\s*효과\s*및\s*파급력(.+?)(?=###?\s*\d+\.|$)',
            'section7': r'###?\s*7\.?\s*비교\s*사례\s*및\s*시사점(.+?)(?=###?\s*\d+\.|$)'
        }
    
    def extract_sections(self, text: str) -> Dict[str, str]:
        """텍스트에서 섹션별 내용 추출"""
        sections = {}
        
        for section_name, pattern in self.section_patterns.items():
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                content = match.group(1).strip()
                sections[section_name] = self.text_processor.clean_text(content)
            else:
                sections[section_name] = ""
        
        return sections
    
    def parse_executive_summary(self, text: str) -> ExecutiveSummary:
        """Executive Summary 파싱"""
        summary = ExecutiveSummary()
        
        if not text:
            return summary
        
        # 핵심 쟁점 추출
        issues_patterns = [
            r'핵심\s*쟁점\s*[:：]\s*(.+?)(?=\n.*?[:：]|\n\n|$)',
            r'주요\s*쟁점\s*[:：]\s*(.+?)(?=\n.*?[:：]|\n\n|$)',
            r'쟁점\s*[:：]\s*(.+?)(?=\n.*?[:：]|\n\n|$)'
        ]
        
        for pattern in issues_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                issues_text = match.group(1)
                summary.key_issues = self.text_processor.extract_list_items(issues_text)
                break
        
        # 통과 가능성 추출
        probability_patterns = [
            r'통과\s*가능성\s*[:：]\s*([^\n]+)',
            r'가능성\s*[:：]\s*([^\n]+)',
            r'passage\s*probability\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in probability_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                summary.passage_probability = self.text_processor.clean_text(match.group(1))
                break
        
        # 예상 일정 추출
        schedule_patterns = [
            r'예상\s*일정\s*[:：]\s*([^\n]+)',
            r'일정\s*[:：]\s*([^\n]+)',
            r'향후\s*일정\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in schedule_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                summary.expected_schedule = self.text_processor.clean_text(match.group(1))
                break
        
        return summary
    
    def parse_bill_background(self, text: str) -> BillBackground:
        """법안 제출 배경 및 주요 내용 파싱"""
        background = BillBackground()
        
        if not text:
            return background
        
        # 전체 텍스트를 배경으로 설정
        background.background = self.text_processor.clean_text(text)
        
        # 주요 내용 추출 시도
        content_patterns = [
            r'주요\s*내용\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'핵심\s*내용\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'개정\s*내용\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in content_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                content_text = match.group(1)
                background.main_content = self.text_processor.extract_list_items(content_text)
                break
        
        # 목적 추출
        purpose_patterns = [
            r'목적\s*[:：]\s*([^\n]+)',
            r'취지\s*[:：]\s*([^\n]+)',
            r'제정\s*이유\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in purpose_patterns:
            match = re.search(pattern, text)
            if match:
                background.purpose = self.text_processor.clean_text(match.group(1))
                break
        
        return background
    
    def parse_procedure_status(self, text: str) -> ProcedureStatus:
        """현재 절차상 위치 및 향후 일정 파싱"""
        status = ProcedureStatus()
        
        if not text:
            return status
        
        status.procedural_notes = self.text_processor.clean_text(text)
        
        # 현재 상태 추출
        status_patterns = [
            r'현재\s*상태\s*[:：]\s*([^\n]+)',
            r'절차상\s*위치\s*[:：]\s*([^\n]+)',
            r'진행\s*상황\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in status_patterns:
            match = re.search(pattern, text)
            if match:
                status.current_status = self.text_processor.clean_text(match.group(1))
                break
        
        # 위원회 정보 추출
        committee_patterns = [
            r'위원회\s*[:：]\s*([^\n]+)',
            r'소관\s*위원회\s*[:：]\s*([^\n]+)',
            r'([가-힣]+위원회)',
        ]
        
        for pattern in committee_patterns:
            match = re.search(pattern, text)
            if match:
                status.committee = self.text_processor.clean_text(match.group(1))
                break
        
        return status
    
    def parse_provision_analysis(self, text: str) -> ProvisionAnalysis:
        """주요 조항 및 쟁점 분석 파싱"""
        analysis = ProvisionAnalysis()
        
        if not text:
            return analysis
        
        analysis.legal_implications = self.text_processor.clean_text(text)
        
        # 주요 쟁점 추출
        issues_patterns = [
            r'주요\s*쟁점\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'쟁점\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'논란\s*포인트\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in issues_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                issues_text = match.group(1)
                analysis.major_issues = self.text_processor.extract_list_items(issues_text)
                break
        
        # 논란이 되는 부분 추출
        controversy_patterns = [
            r'논란\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'반대\s*의견\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'우려\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in controversy_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                controversy_text = match.group(1)
                analysis.controversial_points = self.text_processor.extract_list_items(controversy_text)
                break
        
        return analysis
    
    def parse_stakeholder_mapping(self, text: str) -> StakeholderMapping:
        """이해관계자 맵핑 및 심층 분석 파싱"""
        mapping = StakeholderMapping()
        
        if not text:
            return mapping
        
        # 찬성 측 추출
        supporter_patterns = [
            r'찬성\s*[:：]\s*(.+?)(?=반대|중립|\n\n|$)',
            r'지지\s*[:：]\s*(.+?)(?=반대|중립|\n\n|$)',
            r'지원\s*[:：]\s*(.+?)(?=반대|중립|\n\n|$)'
        ]
        
        for pattern in supporter_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                supporters_text = match.group(1)
                supporter_items = self.text_processor.extract_list_items(supporters_text)
                mapping.supporters = [{'name': item, 'position': '찬성'} for item in supporter_items]
                break
        
        # 반대 측 추출
        opponent_patterns = [
            r'반대\s*[:：]\s*(.+?)(?=찬성|중립|\n\n|$)',
            r'우려\s*[:：]\s*(.+?)(?=찬성|중립|\n\n|$)',
            r'반발\s*[:：]\s*(.+?)(?=찬성|중립|\n\n|$)'
        ]
        
        for pattern in opponent_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                opponents_text = match.group(1)
                opponent_items = self.text_processor.extract_list_items(opponents_text)
                mapping.opponents = [{'name': item, 'position': '반대'} for item in opponent_items]
                break
        
        # 산업 영향 추출
        impact_patterns = [
            r'산업\s*영향\s*[:：]\s*([^\n]+)',
            r'경제\s*영향\s*[:：]\s*([^\n]+)',
            r'업계\s*영향\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in impact_patterns:
            match = re.search(pattern, text)
            if match:
                mapping.industry_impact = self.text_processor.clean_text(match.group(1))
                break
        
        return mapping
    
    def parse_passage_prediction(self, text: str) -> PassagePrediction:
        """법률안 통과 가능성 예측 파싱"""
        prediction = PassagePrediction()
        
        if not text:
            return prediction
        
        prediction.political_dynamics = self.text_processor.clean_text(text)
        
        # 백분율 추출
        prediction.probability_percentage = self.text_processor.extract_percentage(text)
        
        # 주요 요인 추출
        factors_patterns = [
            r'주요\s*요인\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'결정\s*요인\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'핵심\s*변수\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in factors_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                factors_text = match.group(1)
                prediction.key_factors = self.text_processor.extract_list_items(factors_text)
                break
        
        # 장애요소 추출
        obstacles_patterns = [
            r'장애\s*요소\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'걸림돌\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'우려\s*사항\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in obstacles_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                obstacles_text = match.group(1)
                prediction.potential_obstacles = self.text_processor.extract_list_items(obstacles_text)
                break
        
        return prediction
    
    def parse_expected_effects(self, text: str) -> ExpectedEffects:
        """시행 이후 예상 효과 및 파급력 파싱"""
        effects = ExpectedEffects()
        
        if not text:
            return effects
        
        # 즉시 효과 추출
        immediate_patterns = [
            r'즉시\s*효과\s*[:：]\s*(.+?)(?=장기|경제|사회|\n\n|$)',
            r'단기\s*효과\s*[:：]\s*(.+?)(?=장기|경제|사회|\n\n|$)',
            r'즉각\s*적\s*[:：]\s*(.+?)(?=장기|경제|사회|\n\n|$)'
        ]
        
        for pattern in immediate_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                immediate_text = match.group(1)
                effects.immediate_effects = self.text_processor.extract_list_items(immediate_text)
                break
        
        # 장기 효과 추출
        longterm_patterns = [
            r'장기\s*효과\s*[:：]\s*(.+?)(?=즉시|경제|사회|\n\n|$)',
            r'중장기\s*[:：]\s*(.+?)(?=즉시|경제|사회|\n\n|$)',
            r'향후\s*영향\s*[:：]\s*(.+?)(?=즉시|경제|사회|\n\n|$)'
        ]
        
        for pattern in longterm_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                longterm_text = match.group(1)
                effects.long_term_effects = self.text_processor.extract_list_items(longterm_text)
                break
        
        # 경제적 영향 추출
        economic_patterns = [
            r'경제\s*영향\s*[:：]\s*([^\n]+)',
            r'경제적\s*효과\s*[:：]\s*([^\n]+)',
            r'재정\s*영향\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in economic_patterns:
            match = re.search(pattern, text)
            if match:
                effects.economic_impact = self.text_processor.clean_text(match.group(1))
                break
        
        # 사회적 영향 추출
        social_patterns = [
            r'사회\s*영향\s*[:：]\s*([^\n]+)',
            r'사회적\s*효과\s*[:：]\s*([^\n]+)',
            r'국민\s*생활\s*[:：]\s*([^\n]+)'
        ]
        
        for pattern in social_patterns:
            match = re.search(pattern, text)
            if match:
                effects.social_impact = self.text_processor.clean_text(match.group(1))
                break
        
        return effects
    
    def parse_comparative_cases(self, text: str) -> ComparativeCases:
        """비교 사례 및 시사점 파싱"""
        cases = ComparativeCases()
        
        if not text:
            return cases
        
        # 유사 사례 추출
        similar_patterns = [
            r'유사\s*사례\s*[:：]\s*(.+?)(?=해외|시사점|\n\n|$)',
            r'국내\s*사례\s*[:：]\s*(.+?)(?=해외|시사점|\n\n|$)',
            r'과거\s*사례\s*[:：]\s*(.+?)(?=해외|시사점|\n\n|$)'
        ]
        
        for pattern in similar_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                similar_text = match.group(1)
                similar_items = self.text_processor.extract_list_items(similar_text)
                cases.similar_cases = [{'case': item, 'type': '국내'} for item in similar_items]
                break
        
        # 해외 사례 추출
        international_patterns = [
            r'해외\s*사례\s*[:：]\s*(.+?)(?=유사|시사점|\n\n|$)',
            r'국제\s*사례\s*[:：]\s*(.+?)(?=유사|시사점|\n\n|$)',
            r'외국\s*사례\s*[:：]\s*(.+?)(?=유사|시사점|\n\n|$)'
        ]
        
        for pattern in international_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                international_text = match.group(1)
                international_items = self.text_processor.extract_list_items(international_text)
                cases.international_examples = [{'case': item, 'type': '해외'} for item in international_items]
                break
        
        # 시사점 추출
        lessons_patterns = [
            r'시사점\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'교훈\s*[:：]\s*(.+?)(?=\n\n|$)',
            r'결론\s*[:：]\s*(.+?)(?=\n\n|$)'
        ]
        
        for pattern in lessons_patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                lessons_text = match.group(1)
                cases.lessons_learned = self.text_processor.extract_list_items(lessons_text)
                break
        
        return cases
    
    def parse_analysis_response(self, raw_text: str, bill_info: Dict[str, Any]) -> StructuredAnalysisResult:
        """AI 분석 응답을 구조화된 결과로 파싱"""
        
        logger.info("AI 응답 구조화 파싱 시작")
        
        # 기본 결과 객체 생성
        result = create_empty_structured_result(
            bill_title=bill_info.get('title', ''),
            bill_number=bill_info.get('number', ''),
            analysis_date=bill_info.get('analysis_date', ''),
            is_expired=bill_info.get('is_expired', False)
        )
        
        result.raw_analysis_text = raw_text
        result.brief_mode = bill_info.get('brief_mode', False)
        result.bill_date = bill_info.get('date', '')
        result.bill_status = bill_info.get('status', '')
        
        try:
            # 섹션 추출
            sections = self.extract_sections(raw_text)
            
            # Executive Summary 파싱
            if sections['executive_summary']:
                result.executive_summary = self.parse_executive_summary(sections['executive_summary'])
            
            # Brief 모드가 아닌 경우에만 상세 섹션 파싱
            if not result.brief_mode:
                # 1. 법안 제출 배경 및 주요 내용
                if sections['section1']:
                    result.bill_background = self.parse_bill_background(sections['section1'])
                
                # 2. 현재 절차상 위치 및 향후 일정 (임기만료폐기시 제외)
                if not result.is_expired and sections['section2']:
                    result.procedure_status = self.parse_procedure_status(sections['section2'])
                
                # 3. 주요 조항 및 쟁점 분석
                if sections['section3']:
                    result.provision_analysis = self.parse_provision_analysis(sections['section3'])
                
                # 4. 이해관계자 맵핑 및 심층 분석
                if sections['section4']:
                    result.stakeholder_mapping = self.parse_stakeholder_mapping(sections['section4'])
                
                # 5. 법률안 통과 가능성 예측 (임기만료폐기시 제외)
                if not result.is_expired and sections['section5']:
                    result.passage_prediction = self.parse_passage_prediction(sections['section5'])
                
                # 6. 시행 이후 예상 효과 및 파급력
                if sections['section6']:
                    result.expected_effects = self.parse_expected_effects(sections['section6'])
                
                # 7. 비교 사례 및 시사점 (선택적)
                if sections['section7']:
                    result.comparative_cases = self.parse_comparative_cases(sections['section7'])
            
            # 검증 및 수정
            result = AnalysisValidator.validate_and_fix(result)
            
            # 메타데이터 설정
            result.processing_metadata = {
                'parsed_sections': len([s for s in sections.values() if s]),
                'total_sections': len(sections),
                'parsing_success': True,
                'parser_version': '1.0'
            }
            
            logger.info(f"파싱 완료: {len([s for s in sections.values() if s])}/{len(sections)} 섹션 추출")
            
        except Exception as e:
            logger.error(f"파싱 중 오류 발생: {str(e)}")
            result.processing_metadata = {
                'parsing_success': False,
                'error': str(e),
                'parser_version': '1.0'
            }
        
        return result


def parse_law_analysis_response(raw_text: str, bill_info: Dict[str, Any]) -> StructuredAnalysisResult:
    """법률안 분석 응답 파싱 편의 함수"""
    parser = AnalysisResponseParser()
    return parser.parse_analysis_response(raw_text, bill_info)


if __name__ == "__main__":
    # 테스트 코드
    print("법률안 분석 응답 파서 테스트")
    
    # 샘플 AI 응답
    sample_response = """
    ### Executive Summary
    - 핵심 쟁점: 디지털 저작권 보호 강화, 플랫폼 책임 확대, 사용자 권리 제한
    - 통과 가능성: **75%**
    - 예상 일정: 2025년 상반기 위원회 심사 → 하반기 본회의 통과
    
    ### 1. 법안 제출 배경 및 주요 내용
    디지털 환경에서의 저작권 침해가 증가함에 따라 보호 체계를 강화하고자 함.
    주요 내용:
    - 플랫폼 사업자의 책임 강화
    - 저작권 침해 신고 시스템 개선
    - 벌칙 조항 신설
    """
    
    # 테스트 정보
    test_bill_info = {
        'title': '저작권법 일부개정법률안',
        'number': '2123090',
        'date': '2024-01-15',
        'analysis_date': '2025-04-21',
        'status': '계속 심사 중 (22대)',
        'is_expired': False,
        'brief_mode': False
    }
    
    # 파싱 실행
    result = parse_law_analysis_response(sample_response, test_bill_info)
    
    print(f"파싱 결과:")
    print(f"- 제목: {result.bill_title}")
    print(f"- 핵심 쟁점: {result.executive_summary.key_issues}")
    print(f"- 통과 가능성: {result.executive_summary.passage_probability}")
    print(f"- JSON 변환: {len(result.to_json())}자")