#!/usr/bin/env python3
"""
법률안 분석 모듈 (law.py)
- 법률안 PDF 파싱 후 AI 기반 다층 분석
- law_prompt.md 프롬프트 템플릿 활용
- 임기만료폐기 여부 자동 판정
- 7개 섹션 구조화된 분석 제공
"""

import os
import re
import logging
from datetime import datetime
from typing import Dict, Any, Optional, Tuple
import requests
from pdf import parse_pdf_file
from law_parser import parse_law_analysis_response
from law_schema import StructuredAnalysisResult

# 로깅 설정
logger = logging.getLogger(__name__)

# Multi-Agent 시스템 import
try:
    from agents import AgentPipeline
    MULTI_AGENT_AVAILABLE = True
    logger.info("Multi-Agent 시스템 로드 성공")
except ImportError as e:
    MULTI_AGENT_AVAILABLE = False
    logger.warning(f"Multi-Agent 시스템을 로드할 수 없습니다: {e}")
    logger.info("기존 단일 AI 방식을 사용합니다")

class LawAnalyzer:
    """법률안 분석 클래스"""
    
    def __init__(self, ollama_url: str = "http://localhost:11434/api/generate", 
                 ollama_model: str = "gpt-oss:20b",
                 use_multi_agent: bool = True):
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.use_multi_agent = use_multi_agent and MULTI_AGENT_AVAILABLE
        
        # Multi-Agent 시스템 초기화
        if self.use_multi_agent:
            try:
                self.agent_pipeline = AgentPipeline(
                    ollama_url=ollama_url,
                    ollama_model=ollama_model
                )
                logger.info("Multi-Agent 파이프라인 초기화 성공")
            except Exception as e:
                logger.error(f"Multi-Agent 파이프라인 초기화 실패: {e}")
                self.use_multi_agent = False
        
        if not self.use_multi_agent:
            logger.info("단일 AI 방식으로 초기화")
            self.prompt_template = self._load_prompt_template()
        
        # 국회 회기 정보
        self.assembly_terms = {
            22: {"start": "2024-05-30", "end": "2028-05-29"},
            21: {"start": "2020-05-30", "end": "2024-05-29"},
            20: {"start": "2016-05-30", "end": "2020-05-29"}
        }
    
    def _load_prompt_template(self) -> str:
        """law_prompt.md 파일에서 프롬프트 템플릿 로드"""
        try:
            prompt_path = os.path.join(os.path.dirname(__file__), 'law_promt.md')
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.error("law_promt.md 파일을 찾을 수 없습니다.")
            return self._get_default_prompt()
    
    def _get_default_prompt(self) -> str:
        """기본 프롬프트 템플릿"""
        return """
## 대한민국 법률안 다층 분석기

### Executive Summary
- 핵심 쟁점: 
- 통과 가능성: 
- 예상 일정: 

### 1. 법안 제출 배경 및 주요 내용
### 2. 현재 절차상 위치 및 향후 일정  
### 3. 주요 조항 및 쟁점 분석
### 4. 이해관계자 맵핑 및 심층 분석
### 5. 법률안 통과 가능성 예측
### 6. 시행 이후 예상 효과 및 파급력
### 7. 비교 사례 및 시사점 (선택)
"""
    
    def _extract_bill_date(self, text: str) -> Optional[str]:
        """법안 텍스트에서 발의일 추출"""
        patterns = [
            r'발의일[:\s]*(\d{4})[.\-년]\s*(\d{1,2})[.\-월]\s*(\d{1,2})[일]?',
            r'(\d{4})[.\-년]\s*(\d{1,2})[.\-월]\s*(\d{1,2})일\s*발의',
            r'제출일[:\s]*(\d{4})[.\-년]\s*(\d{1,2})[.\-월]\s*(\d{1,2})[일]?'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                year, month, day = match.groups()
                try:
                    date_str = f"{year}-{int(month):02d}-{int(day):02d}"
                    datetime.strptime(date_str, "%Y-%m-%d")
                    return date_str
                except ValueError:
                    continue
        
        return None
    
    def _extract_bill_number(self, text: str) -> Optional[str]:
        """법안 텍스트에서 의안번호 추출"""
        patterns = [
            r'의안번호[:\s]*(\d+)',
            r'법률안.*?(\d{7,})',
            r'안건번호[:\s]*(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        
        return None
    
    def _extract_bill_title(self, text: str) -> str:
        """법안 제목 추출"""
        patterns = [
            r'(.*?법\s*일부개정법률안)',
            r'(.*?법\s*전부개정법률안)',
            r'(.*?법률안)',
            r'제\s*목[:\s]*(.*?)(?:\n|$)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                title = match.group(1).strip()
                title = re.sub(r'^[0-9.\s]*', '', title)
                if len(title) > 5:
                    return title
        
        return "제목 미상"
    
    def _get_assembly_term(self, date_str: str) -> Optional[int]:
        """날짜로부터 국회 회기 계산"""
        try:
            target_date = datetime.strptime(date_str, "%Y-%m-%d")
            
            for term, period in self.assembly_terms.items():
                start_date = datetime.strptime(period["start"], "%Y-%m-%d")
                end_date = datetime.strptime(period["end"], "%Y-%m-%d")
                
                if start_date <= target_date <= end_date:
                    return term
                    
        except ValueError:
            logger.error(f"날짜 형식 오류: {date_str}")
        
        return None
    
    def _determine_bill_status(self, bill_date: str, analysis_date: str) -> Tuple[str, bool]:
        """법안 상태 판정 (임기만료폐기 여부)"""
        bill_term = self._get_assembly_term(bill_date)
        analysis_term = self._get_assembly_term(analysis_date)
        
        if bill_term is None or analysis_term is None:
            return "회기 정보 부족", False
        
        if bill_term != analysis_term:
            return f"임기만료폐기 ({bill_term}대 → {analysis_term}대 전환)", True
        else:
            return f"계속 심사 중 ({analysis_term}대)", False
    
    def _call_ai_api(self, prompt: str, timeout: int = 180) -> str:
        """AI API 호출"""
        try:
            payload = {
                "model": self.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "num_ctx": 8192,
                    "num_predict": 2048
                }
            }
            
            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '응답을 받을 수 없습니다.')
            else:
                logger.error(f"AI API 오류: {response.status_code}")
                return f"AI API 오류: {response.status_code}"
                
        except requests.exceptions.Timeout:
            logger.error("AI API 타임아웃")
            return "AI 응답 시간 초과"
        except Exception as e:
            logger.error(f"AI API 호출 오류: {str(e)}")
            return f"AI API 오류: {str(e)}"
    
    def _create_analysis_prompt(self, bill_text: str, bill_title: str, 
                              bill_number: str, analysis_date: str, 
                              bill_status: str, is_expired: bool, 
                              brief_mode: bool = False) -> str:
        """분석용 프롬프트 생성"""
        
        base_prompt = f"""
다음 법률안을 분석해주세요:

@TARGET_BILL: {bill_title}(의안번호 {bill_number})
@INPUT_DATE: {analysis_date}
@STATUS: {bill_status}

법안 전문:
{bill_text[:8000]}

분석 요청:
"""
        
        if brief_mode:
            base_prompt += """
--brief 옵션: Executive Summary만 작성해주세요.

### Executive Summary
- 핵심 쟁점: 
- 통과 가능성: """ + ("**폐기 상태**" if is_expired else "**XX %**") + """
- 예상 일정: 
"""
        else:
            if is_expired:
                base_prompt += """
임기만료폐기 상태이므로 섹션 2, 5는 생략하고 나머지 섹션을 작성해주세요.

### Executive Summary
- 핵심 쟁점: 
- 통과 가능성: **폐기 상태**
- 예상 일정: 해당 없음

### 1. 법안 제출 배경 및 주요 내용
### 3. 주요 조항 및 쟁점 분석  
### 4. 이해관계자 맵핑 및 심층 분석
### 6. 시행 이후 예상 효과 및 파급력
### 7. 비교 사례 및 시사점 (선택)
"""
            else:
                base_prompt += """
현재 계속 심사 중이므로 모든 섹션을 작성해주세요.

### Executive Summary
- 핵심 쟁점: 
- 통과 가능성: **XX %**
- 예상 일정: 

### 1. 법안 제출 배경 및 주요 내용
### 2. 현재 절차상 위치 및 향후 일정
### 3. 주요 조항 및 쟁점 분석
### 4. 이해관계자 맵핑 및 심층 분석
### 5. 법률안 통과 가능성 예측
### 6. 시행 이후 예상 효과 및 파급력
### 7. 비교 사례 및 시사점 (선택)
"""
        
        return base_prompt
    
    def _execute_multi_agent_analysis(self, bill_text: str, bill_title: str, 
                                    bill_number: str, bill_date: str, 
                                    analysis_date: str, bill_status: str, 
                                    is_expired: bool, brief_mode: bool) -> Dict[str, Any]:
        """Multi-Agent 시스템을 사용한 분석"""
        
        try:
            # 파이프라인 입력 준비
            pipeline_inputs = {
                'bill_title': bill_title,
                'bill_number': bill_number, 
                'bill_date': bill_date,
                'analysis_date': analysis_date,
                'bill_status': bill_status,
                'is_expired': is_expired,
                'brief_mode': brief_mode,
                'bill_text': bill_text,
                'bill_info': {
                    'title': bill_title,
                    'number': bill_number,
                    'date': bill_date,
                    'analysis_date': analysis_date,
                    'status': bill_status,
                    'is_expired': is_expired,
                    'brief_mode': brief_mode
                }
            }
            
            # 파이프라인 실행
            pipeline_result = self.agent_pipeline.execute(pipeline_inputs)
            
            if pipeline_result.success:
                # 성공 시 결과 추출
                legal_analysis = pipeline_result.results.get('legal_analysis')
                structuring_result = pipeline_result.results.get('data_structuring')
                
                return {
                    'success': True,
                    'raw_analysis': legal_analysis.data.get('analysis_text', '') if legal_analysis else '',
                    'structured_analysis': pipeline_result.final_result,
                    'pipeline_metadata': {
                        'execution_time': pipeline_result.execution_time,
                        'stages_completed': pipeline_result.stages_completed,
                        'quality_scores': pipeline_result.quality_scores,
                        'agent_method': 'multi_agent'
                    }
                }
            else:
                # 파이프라인 실패
                return {
                    'success': False,
                    'error': pipeline_result.error,
                    'pipeline_metadata': {
                        'execution_time': pipeline_result.execution_time,
                        'stages_completed': pipeline_result.stages_completed,
                        'agent_method': 'multi_agent'
                    }
                }
                
        except Exception as e:
            logger.error(f"Multi-Agent 분석 오류: {str(e)}")
            return {
                'success': False,
                'error': f"Multi-Agent 분석 오류: {str(e)}"
            }
    
    def _execute_single_ai_analysis(self, bill_text: str, bill_title: str,
                                  bill_number: str, bill_date: str,
                                  analysis_date: str, bill_status: str,
                                  is_expired: bool, brief_mode: bool) -> Tuple[str, StructuredAnalysisResult]:
        """기존 단일 AI 방식 분석"""
        
        # 기존 프롬프트 생성 및 AI 호출
        analysis_prompt = self._create_analysis_prompt(
            bill_text, bill_title, bill_number, 
            analysis_date, bill_status, is_expired, brief_mode
        )
        
        raw_analysis_result = self._call_ai_api(analysis_prompt)
        
        # 구조화된 분석 결과 생성
        bill_info_for_parser = {
            'title': bill_title,
            'number': bill_number,
            'date': bill_date,
            'status': bill_status,
            'is_expired': is_expired,
            'analysis_date': analysis_date,
            'brief_mode': brief_mode
        }
        
        structured_analysis = parse_law_analysis_response(raw_analysis_result, bill_info_for_parser)
        
        return raw_analysis_result, structured_analysis
    
    def analyze_bill(self, pdf_file, analysis_date: str, 
                    brief_mode: bool = False) -> Dict[str, Any]:
        """법률안 종합 분석"""
        
        logger.info("법률안 분석 시작")
        
        try:
            # 1. PDF 파싱
            logger.info("PDF 파싱 중...")
            pdf_result = parse_pdf_file(pdf_file, method='auto')
            
            if not pdf_result['text_extraction']['success']:
                return {
                    'success': False,
                    'error': 'PDF 텍스트 추출 실패',
                    'details': pdf_result['text_extraction']['error']
                }
            
            bill_text = pdf_result['text_extraction']['text']
            
            # 2. 법안 정보 추출
            logger.info("법안 정보 추출 중...")
            bill_date = self._extract_bill_date(bill_text)
            bill_number = self._extract_bill_number(bill_text)
            bill_title = self._extract_bill_title(bill_text)
            
            if not bill_date:
                logger.warning("발의일을 찾을 수 없습니다")
                bill_date = "미상"
            
            if not bill_number:
                logger.warning("의안번호를 찾을 수 없습니다")
                bill_number = "미상"
            
            # 3. 법안 상태 판정
            if bill_date != "미상":
                bill_status, is_expired = self._determine_bill_status(bill_date, analysis_date)
            else:
                bill_status = "상태 판정 불가"
                is_expired = False
            
            logger.info(f"법안 상태: {bill_status}")
            
            # 4. AI 분석 프롬프트 생성
            analysis_prompt = self._create_analysis_prompt(
                bill_text, bill_title, bill_number, 
                analysis_date, bill_status, is_expired, brief_mode
            )
            
            # 5. AI 분석 실행 (Multi-Agent 또는 단일 AI)
            if self.use_multi_agent:
                logger.info("Multi-Agent 파이프라인 실행 중...")
                analysis_result = self._execute_multi_agent_analysis(
                    bill_text, bill_title, bill_number, bill_date, 
                    analysis_date, bill_status, is_expired, brief_mode
                )
                
                if analysis_result['success']:
                    raw_analysis_result = analysis_result.get('raw_analysis', '')
                    structured_analysis_dict = analysis_result.get('structured_analysis')
                    
                    # Multi-Agent 결과는 이미 dict 형태
                    if structured_analysis_dict:
                        logger.info("Multi-Agent 구조화된 결과 사용")
                        # dict를 직접 사용 (이미 구조화된 형태)
                        structured_dict = structured_analysis_dict
                        # 메타데이터를 위해 임시 객체 생성
                        temp_result = StructuredAnalysisResult.from_dict(structured_analysis_dict)
                        structured_analysis = temp_result  # 메타데이터 접근용
                    else:
                        logger.warning("Multi-Agent에서 구조화된 결과 없음")
                        raise Exception("Multi-Agent 구조화 실패")
                else:
                    logger.warning("Multi-Agent 분석 실패, 단일 AI 방식으로 fallback")
                    raw_analysis_result, structured_analysis = self._execute_single_ai_analysis(
                        bill_text, bill_title, bill_number, bill_date,
                        analysis_date, bill_status, is_expired, brief_mode
                    )
                    structured_dict = structured_analysis.to_dict()
            else:
                logger.info("단일 AI 분석 실행 중...")
                raw_analysis_result, structured_analysis = self._execute_single_ai_analysis(
                    bill_text, bill_title, bill_number, bill_date,
                    analysis_date, bill_status, is_expired, brief_mode
                )
                structured_dict = structured_analysis.to_dict()
            
            # 7. 결과 구성 (기존 형식 + 구조화된 결과)
            logger.info(f"구조화된 결과 변환: {list(structured_dict.keys())}")
            
            result = {
                'success': True,
                'bill_info': {
                    'title': bill_title,
                    'number': bill_number,
                    'date': bill_date,
                    'status': bill_status,
                    'is_expired': is_expired,
                    'analysis_date': analysis_date
                },
                'pdf_info': pdf_result['pdf_info'],
                'analysis': {
                    'content': raw_analysis_result,  # 원본 텍스트 (호환성)
                    'brief_mode': brief_mode,
                    'word_count': len(raw_analysis_result.split()),
                    'sections_included': self._count_sections(raw_analysis_result)
                },
                'structured_analysis': structured_dict,  # 구조화된 결과 추가
                'metadata': {
                    'processing_time': None,
                    'text_length': len(bill_text),
                    'model_used': self.ollama_model,
                    'structured_parsing_success': structured_analysis.processing_metadata.get('parsing_success', False),
                    'analysis_method': 'multi_agent' if self.use_multi_agent else 'single_ai'
                }
            }
            
            # Multi-Agent 추가 메타데이터
            if self.use_multi_agent and hasattr(self, 'agent_pipeline'):
                pipeline_stats = self.agent_pipeline.get_statistics()
                result['metadata'].update({
                    'pipeline_statistics': pipeline_stats,
                    'agent_quality_scores': analysis_result.get('pipeline_metadata', {}).get('quality_scores', {})
                })
            
            logger.info("법률안 분석 완료")
            return result
            
        except Exception as e:
            logger.error(f"법률안 분석 오류: {str(e)}")
            return {
                'success': False,
                'error': f'분석 중 오류 발생: {str(e)}',
                'details': None,
                'structured_analysis': None
            }
    
    def _count_sections(self, text: str) -> int:
        """분석 결과에서 섹션 개수 계산"""
        section_pattern = r'###\s*\d+\.'
        sections = re.findall(section_pattern, text)
        return len(sections)


def analyze_law_pdf(pdf_file, analysis_date: str, 
                   brief_mode: bool = False,
                   ollama_url: str = "http://localhost:11434/api/generate",
                   ollama_model: str = "gpt-oss:20b",
                   use_multi_agent: bool = True) -> Dict[str, Any]:
    """법률안 PDF 분석 편의 함수
    
    Args:
        pdf_file: PDF 파일 객체
        analysis_date: 분석 기준일 (YYYY-MM-DD)
        brief_mode: 간단 분석 모드 여부
        ollama_url: Ollama API URL
        ollama_model: 사용할 모델명
        use_multi_agent: Multi-Agent 시스템 사용 여부
    
    Returns:
        Dict containing:
        - success: bool
        - bill_info: Dict with basic bill information
        - pdf_info: Dict with PDF processing information
        - analysis: Dict with raw text analysis (compatibility)
        - structured_analysis: Dict with structured, parsed analysis results
        - metadata: Dict with processing metadata (includes analysis_method)
    """
    
    analyzer = LawAnalyzer(ollama_url, ollama_model, use_multi_agent)
    return analyzer.analyze_bill(pdf_file, analysis_date, brief_mode)


def get_structured_analysis(analysis_result: Dict[str, Any]) -> Optional[StructuredAnalysisResult]:
    """분석 결과에서 구조화된 데이터만 추출
    
    Args:
        analysis_result: analyze_law_pdf의 반환값
        
    Returns:
        StructuredAnalysisResult 객체 또는 None
    """
    if not analysis_result.get('success', False):
        return None
        
    structured_data = analysis_result.get('structured_analysis')
    if not structured_data:
        return None
        
    try:
        return StructuredAnalysisResult.from_dict(structured_data)
    except Exception as e:
        logger.error(f"구조화된 데이터 변환 오류: {str(e)}")
        return None


if __name__ == "__main__":
    print("법률안 분석 모듈이 준비되었습니다.")
    print("지원 기능:")
    print("- PDF 법률안 파싱")
    print("- 임기만료폐기 여부 판정")  
    print("- 7개 섹션 구조화된 분석")
    print("- Executive Summary 모드")
    print("- 구조적 데이터 반환")
    print("- JSON 형식 변환 지원")
    print("- Multi-Agent 시스템 (NEW)")
    
    # 시스템 상태 확인
    print("\n시스템 상태:")
    
    # 구조화 모듈 확인
    try:
        from law_schema import StructuredAnalysisResult
        from law_parser import parse_law_analysis_response
        print("✅ 구조화 모듈 로드 완료")
    except ImportError as e:
        print(f"⚠️ 구조화 모듈 로드 실패: {e}")
    
    # Multi-Agent 시스템 확인
    if MULTI_AGENT_AVAILABLE:
        print("✅ Multi-Agent 시스템 사용 가능")
        try:
            test_analyzer = LawAnalyzer(use_multi_agent=True)
            if test_analyzer.use_multi_agent:
                print(f"   - Agent Pipeline: {len(test_analyzer.agent_pipeline.stages)} 단계")
                print(f"   - Agent 목록: {[stage.agent.name for stage in test_analyzer.agent_pipeline.stages]}")
            else:
                print("   - Multi-Agent 초기화 실패, 단일 AI 방식으로 동작")
        except Exception as e:
            print(f"   - Multi-Agent 테스트 실패: {e}")
    else:
        print("⚠️ Multi-Agent 시스템 사용 불가, 단일 AI 방식으로 동작")
    
    print("\n사용법:")
    print("  analyzer = LawAnalyzer(use_multi_agent=True)  # Multi-Agent 사용")
    print("  analyzer = LawAnalyzer(use_multi_agent=False) # 단일 AI 사용")
    print("  result = analyzer.analyze_bill(pdf_file, '2025-04-21')")