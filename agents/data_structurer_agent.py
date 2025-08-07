#!/usr/bin/env python3
"""
데이터 구조화 전담 에이전트 (DataStructurerAgent)
- 법률안 분석 텍스트를 JSON 구조로 변환
- 스키마 검증 및 데이터 품질 보장
- 일관된 구조화 결과 제공
"""

import os
import re
import json
import logging
from typing import Dict, Any, Optional, List, Union
from .base_agent import BaseAgent, AgentError
from law_schema import StructuredAnalysisResult, create_empty_structured_result

logger = logging.getLogger(__name__)


class DataStructurerAgent(BaseAgent):
    """데이터 구조화 전담 에이전트"""
    
    def __init__(self, **kwargs):
        super().__init__(
            name="DataStructurer",
            temperature=0.1,  # 매우 낮은 temperature로 일관성 극대화
            **kwargs
        )
        
        self.prompt_template = self._load_prompt_template()
        
        # JSON 스키마 검증용
        self.required_fields = [
            'bill_title', 'executive_summary', 'bill_background',
            'provision_analysis', 'stakeholder_mapping', 'expected_effects'
        ]
    
    def _load_prompt_template(self) -> str:
        """프롬프트 템플릿 로드"""
        try:
            template_path = os.path.join(
                os.path.dirname(__file__), 
                '..', 'prompts', 'data_structurer_template.md'
            )
            with open(template_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("프롬프트 템플릿 파일을 찾을 수 없습니다. 기본 템플릿을 사용합니다.")
            return self._get_default_template()
    
    def _get_default_template(self) -> str:
        """기본 프롬프트 템플릿"""
        return """
다음 법률안 분석 텍스트를 JSON으로 변환하세요.

분석 텍스트:
{analysis_text}

법안 정보:
{bill_info}

아래와 같은 JSON 형식으로 반환하세요:

{{
  "bill_title": "법안명",
  "executive_summary": {{
    "key_issues": ["주요쟁점1", "주요쟁점2"],
    "passage_probability": "통과가능성",
    "expected_schedule": "예상일정"
  }},
  "bill_background": {{
    "background": "제출배경",
    "main_content": ["내용1", "내용2"]
  }},
  "provision_analysis": {{
    "major_issues": ["쟁점1", "쟁점2"],
    "legal_implications": "법적영향"
  }},
  "stakeholder_mapping": {{
    "supporters": [{{"name": "찬성측", "position": "입장"}}],
    "opponents": [{{"name": "반대측", "position": "입장"}}]
  }},
  "expected_effects": {{
    "immediate_effects": ["효과1", "효과2"],
    "long_term_effects": ["장기효과1", "장기효과2"]
  }},
  "processing_metadata": {{
    "parsing_success": true,
    "structurer_version": "1.0"
  }}
}}
"""
    
    def validate_input(self, **kwargs) -> bool:
        """입력 데이터 검증"""
        
        # 필수 필드 검증
        if 'analysis_text' not in kwargs:
            logger.error("분석 텍스트가 제공되지 않았습니다")
            return False
        
        if 'bill_info' not in kwargs:
            logger.error("법안 기본 정보가 제공되지 않았습니다")
            return False
        
        analysis_text = kwargs.get('analysis_text', '')
        if len(analysis_text.strip()) < 100:
            logger.error("분석 텍스트가 너무 짧습니다")
            return False
        
        # Executive Summary 존재 확인
        if 'Executive Summary' not in analysis_text and '📌' not in analysis_text:
            logger.warning("Executive Summary가 감지되지 않습니다")
        
        return True
    
    def create_prompt(self, **kwargs) -> str:
        """구조화용 프롬프트 생성"""
        
        analysis_text = kwargs.get('analysis_text', '')
        bill_info = kwargs.get('bill_info', {})
        
        # 텍스트 길이 제한 (JSON 생성 시 토큰 제한 고려)
        if len(analysis_text) > 6000:
            analysis_text = analysis_text[:6000] + "\n\n[텍스트가 길어 일부만 표시됨]"
        
        # 법안 정보를 문자열로 변환
        bill_info_str = json.dumps(bill_info, ensure_ascii=False, indent=2)
        
        # 프롬프트 생성
        prompt = self.prompt_template.format(
            analysis_text=analysis_text,
            bill_info=bill_info_str
        )
        
        return prompt
    
    def parse_response(self, raw_response: str) -> Dict[str, Any]:
        """AI 응답을 JSON으로 파싱"""
        
        try:
            # JSON 영역 추출
            json_text = self._extract_json_from_response(raw_response)
            
            if not json_text:
                raise AgentError("응답에서 JSON을 찾을 수 없습니다", self.name)
            
            # JSON 파싱
            parsed_json = json.loads(json_text)
            
            # 스키마 검증
            validation_result = self._validate_json_schema(parsed_json)
            
            # StructuredAnalysisResult 객체로 변환
            structured_result = self._convert_to_structured_result(parsed_json)
            
            return {
                'structured_data': structured_result.to_dict(),
                'raw_json': parsed_json,
                'validation_result': validation_result,
                'parsing_success': True,
                'json_text': json_text
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON 파싱 오류: {str(e)}")
            return self._create_fallback_result(raw_response, f"JSON 파싱 오류: {str(e)}")
            
        except Exception as e:
            logger.error(f"구조화 오류: {str(e)}")
            return self._create_fallback_result(raw_response, f"구조화 오류: {str(e)}")
    
    def _extract_json_from_response(self, response: str) -> Optional[str]:
        """응답에서 JSON 텍스트 추출"""
        
        logger.info(f"JSON 추출 시도, 응답 길이: {len(response)}")
        logger.info(f"응답 시작 부분 (500자): {response[:500]}")
        
        # 방법 1: ```json 블록에서 추출 (가장 신뢰성 높음)
        json_patterns = [
            r'```json\s*\n(.*?)\n```',  # 표준 형식
            r'```json\s*(.*?)```',      # 줄바꿈 없는 형식
            r'```\s*\n(.*?)\n```',      # json 키워드 없는 블록
        ]
        
        for i, pattern in enumerate(json_patterns):
            match = re.search(pattern, response, re.DOTALL)
            if match:
                json_text = match.group(1).strip()
                logger.info(f"JSON 블록에서 추출 성공 (패턴 {i+1}): {len(json_text)}자")
                logger.info(f"추출된 JSON 시작: {json_text[:200]}...")
                logger.info(f"추출된 JSON 끝: ...{json_text[-100:]}")
                
                # JSON 유효성 검사
                try:
                    parsed = json.loads(json_text)
                    logger.info(f"JSON 유효성 검증 성공, 최상위 키: {list(parsed.keys())}")
                    
                    # Executive Summary 존재 확인
                    if 'executive_summary' in parsed:
                        exec_summary = parsed['executive_summary']
                        logger.info(f"JSON에서 executive_summary 발견: {exec_summary}")
                        if isinstance(exec_summary, dict):
                            logger.info(f"executive_summary 키들: {list(exec_summary.keys())}")
                            for key, value in exec_summary.items():
                                logger.info(f"  - {key}: {value} (타입: {type(value)})")
                    else:
                        logger.warning("JSON에 executive_summary 키가 없습니다!")
                    
                    return json_text
                except json.JSONDecodeError as e:
                    logger.warning(f"추출된 JSON이 유효하지 않음: {e}")
                    # 계속해서 다른 패턴 시도
                    continue
            else:
                logger.debug(f"패턴 {i+1} 매칭 실패: {pattern}")
        
        # 방법 2: 중괄호로 감싸진 부분 추출 (개선된 패턴)
        logger.info("중괄호 패턴으로 JSON 추출 시도")
        
        # 더 강력한 JSON 추출 패턴
        brace_patterns = [
            r'\{(?:[^{}]*\{[^{}]*\}[^{}]*)*\}',  # 더 복잡한 중첩 지원
            r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}',  # 중간 복잡도
            r'\{(?:[^{}]|{[^{}]*})*\}',          # 단일 레벨 중첩 지원
            r'\{.*?\}',                          # 기본 패턴 (non-greedy)
            r'\{.*\}',                           # 기본 패턴 (greedy)
        ]
        
        for i, pattern in enumerate(brace_patterns):
            matches = re.findall(pattern, response, re.DOTALL)
            if matches:
                logger.info(f"중괄호 패턴 {i+1}에서 {len(matches)}개 매치 발견")
                # 가장 긴 JSON을 선택 (더 완성도가 높을 확률)
                longest_match = max(matches, key=len)
                logger.info(f"가장 긴 매치 선택: {len(longest_match)}자")
                logger.info(f"매치 시작: {longest_match[:100]}...")
                
                try:
                    # 유효성 검증
                    json.loads(longest_match)
                    logger.info(f"중괄호 패턴에서 추출 성공: {len(longest_match)}자")
                    return longest_match.strip()
                except json.JSONDecodeError as e:
                    logger.warning(f"패턴 {i+1} JSON 파싱 실패: {e}")
                    continue
        
        # 방법 3: 전체 응답이 JSON인 경우
        try:
            json.loads(response.strip())
            logger.debug("전체 응답이 유효한 JSON")
            return response.strip()
        except json.JSONDecodeError:
            pass
        
        # 방법 4: 부분 JSON 복구 시도
        json_candidate = self._attempt_json_repair(response)
        if json_candidate:
            logger.debug(f"JSON 복구 성공: {len(json_candidate)}자")
            return json_candidate
        
        logger.warning("응답에서 유효한 JSON을 찾을 수 없음")
        return None
    
    def _attempt_json_repair(self, response: str) -> Optional[str]:
        """부분적으로 손상된 JSON 복구 시도"""
        
        # 일반적인 JSON 시작/끝 패턴 찾기
        start_pattern = r'\{\s*"'
        end_pattern = r'\}\s*$'
        
        start_match = re.search(start_pattern, response)
        if not start_match:
            return None
        
        start_pos = start_match.start()
        
        # 중괄호 매칭으로 끝 위치 찾기
        bracket_count = 0
        end_pos = None
        
        for i in range(start_pos, len(response)):
            char = response[i]
            if char == '{':
                bracket_count += 1
            elif char == '}':
                bracket_count -= 1
                if bracket_count == 0:
                    end_pos = i + 1
                    break
        
        if end_pos is None:
            return None
        
        candidate = response[start_pos:end_pos].strip()
        
        # 간단한 복구 시도
        repairs = [
            candidate,  # 원본
            candidate.rstrip(','),  # 마지막 콤마 제거
            candidate + '}',  # 닫는 중괄호 추가
        ]
        
        for repair in repairs:
            try:
                json.loads(repair)
                return repair
            except json.JSONDecodeError:
                continue
        
        return None
    
    def _validate_json_schema(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """JSON 스키마 검증"""
        
        result = {
            'is_valid': True,
            'missing_fields': [],
            'type_errors': [],
            'completeness_score': 0.0
        }
        
        total_fields = len(self.required_fields)
        present_fields = 0
        
        # 필수 필드 존재 확인
        for field in self.required_fields:
            if field not in data:
                result['missing_fields'].append(field)
                result['is_valid'] = False
            else:
                present_fields += 1
        
        # 타입 검증
        if 'executive_summary' in data:
            exec_summary = data['executive_summary']
            if not isinstance(exec_summary.get('key_issues', []), list):
                result['type_errors'].append('executive_summary.key_issues must be array')
        
        # 완성도 점수 계산
        result['completeness_score'] = (present_fields / total_fields) * 100
        
        return result
    
    def _convert_to_structured_result(self, data: Dict[str, Any]) -> StructuredAnalysisResult:
        """JSON을 StructuredAnalysisResult 객체로 변환"""
        
        logger.info(f"구조화된 결과 변환 시작, 입력 데이터 키: {list(data.keys())}")
        
        # 기본 구조 생성
        result = create_empty_structured_result()
        
        # 기본 메타데이터 설정
        result.bill_title = data.get('bill_title', '')
        result.bill_number = data.get('bill_number', '')
        result.bill_date = data.get('bill_date', '')
        result.analysis_date = data.get('analysis_date', '')
        result.bill_status = data.get('bill_status', '')
        result.is_expired = data.get('is_expired', False)
        result.brief_mode = data.get('brief_mode', False)
        
        # Executive Summary 변환
        exec_data = data.get('executive_summary', {})
        logger.info(f"Executive Summary 원본 데이터: {exec_data}")
        logger.info(f"Executive Summary 데이터 타입: {type(exec_data)}")
        
        # 빈 executive_summary 객체 감지 및 복구
        if isinstance(exec_data, dict) and len(exec_data) == 0:
            logger.warning("🚨 AI가 빈 executive_summary 객체를 생성했습니다! 원본 텍스트에서 복구 시도")
            exec_data = self._extract_executive_summary_from_text(data)
            logger.info(f"복구된 Executive Summary: {exec_data}")
        
        if exec_data and isinstance(exec_data, dict):
            # 각 필드별 로깅 강화
            key_issues = exec_data.get('key_issues', [])
            passage_prob = exec_data.get('passage_probability', '')
            expected_sched = exec_data.get('expected_schedule', '')
            status = exec_data.get('status', '')
            
            logger.info(f"Executive Summary 개별 필드 확인:")
            logger.info(f"  - key_issues: {key_issues} (타입: {type(key_issues)})")
            logger.info(f"  - passage_probability: '{passage_prob}' (길이: {len(str(passage_prob))})")
            logger.info(f"  - expected_schedule: '{expected_sched}' (길이: {len(str(expected_sched))})")
            logger.info(f"  - status: '{status}' (길이: {len(str(status))})")
            
            result.executive_summary.key_issues = key_issues
            result.executive_summary.passage_probability = passage_prob
            result.executive_summary.expected_schedule = expected_sched
            result.executive_summary.status = status
            
            logger.info(f"변환된 Executive Summary - key_issues: {len(result.executive_summary.key_issues)}개")
            logger.info(f"변환된 Executive Summary - passage_probability: '{result.executive_summary.passage_probability}'")
        else:
            logger.warning(f"Executive Summary 데이터가 유효하지 않음: {exec_data}")
        
        # Bill Background 변환
        bg_data = data.get('bill_background', {})
        if bg_data and isinstance(bg_data, dict):
            result.bill_background.background = bg_data.get('background', '')
            result.bill_background.main_content = bg_data.get('main_content', [])
        
        # Provision Analysis 변환
        prov_data = data.get('provision_analysis', {})
        if prov_data and isinstance(prov_data, dict):
            result.provision_analysis.major_issues = prov_data.get('major_issues', [])
            result.provision_analysis.legal_implications = prov_data.get('legal_implications', '')
        
        # Stakeholder Mapping 변환
        stake_data = data.get('stakeholder_mapping', {})
        if stake_data and isinstance(stake_data, dict):
            result.stakeholder_mapping.supporters = stake_data.get('supporters', [])
            result.stakeholder_mapping.opponents = stake_data.get('opponents', [])
            result.stakeholder_mapping.neutral_parties = stake_data.get('neutral_parties', [])
        
        # Expected Effects 변환
        effect_data = data.get('expected_effects', {})
        if effect_data and isinstance(effect_data, dict):
            result.expected_effects.immediate_effects = effect_data.get('immediate_effects', [])
            result.expected_effects.long_term_effects = effect_data.get('long_term_effects', [])
            result.expected_effects.economic_impact = effect_data.get('economic_impact', '')
            result.expected_effects.social_impact = effect_data.get('social_impact', '')
        
        # Raw Analysis Text 추가 (디버깅용)
        result.raw_analysis_text = data.get('raw_analysis_text', '')
        
        # 메타데이터 설정
        result.processing_metadata = {
            'parsing_success': True,
            'structurer_version': '1.0',
            'parsed_sections': len([k for k in data.keys() if k not in ['bill_title', 'bill_number', 'bill_date']]),
            'total_sections': 8
        }
        
        logger.info(f"구조화된 결과 변환 완료, 처리된 섹션 수: {result.processing_metadata['parsed_sections']}")
        
        # 최종 Executive Summary 상태 확인
        final_exec = result.executive_summary
        logger.info(f"최종 Executive Summary 상태:")
        logger.info(f"  - key_issues: {final_exec.key_issues} ({len(final_exec.key_issues)}개)")
        logger.info(f"  - passage_probability: '{final_exec.passage_probability}' ({len(final_exec.passage_probability)}자)")
        logger.info(f"  - expected_schedule: '{final_exec.expected_schedule}' ({len(final_exec.expected_schedule)}자)")
        logger.info(f"  - status: '{final_exec.status}' ({len(final_exec.status)}자)")
        
        # 긴급 패치: Executive Summary가 모두 빈 값인 경우 기본값 설정
        if (not final_exec.key_issues and 
            not final_exec.passage_probability.strip() and 
            not final_exec.expected_schedule.strip() and 
            not final_exec.status.strip()):
            
            logger.warning("🚨 Executive Summary가 모두 빈 값! 기본값으로 복구 시도")
            
            # 원본 JSON에서 직접 추출 시도
            raw_json = data.get('raw_analysis_text', '')
            if 'Executive Summary' in raw_json or '📌' in raw_json:
                result.executive_summary.key_issues = ["분석 결과에서 추출 필요"]
                result.executive_summary.passage_probability = "분석 필요"
                result.executive_summary.expected_schedule = "정보 부족"
                result.executive_summary.status = "데이터 복구됨"
                logger.info("✅ Executive Summary 기본값 복구 완료")
        
        return result
    
    def _extract_executive_summary_from_text(self, data: Dict[str, Any]) -> Dict[str, str]:
        """원본 텍스트에서 Executive Summary 직접 추출"""
        
        # raw_analysis_text나 다른 텍스트 필드에서 추출 시도
        raw_text = data.get('raw_analysis_text', '')
        if not raw_text:
            # 다른 텍스트 필드들에서 찾아보기
            for value in data.values():
                if isinstance(value, str) and 'Executive Summary' in value:
                    raw_text = value
                    break
        
        logger.info(f"Executive Summary 복구용 텍스트 길이: {len(raw_text)}")
        
        extracted = {
            'key_issues': [],
            'passage_probability': '',
            'expected_schedule': '',
            'status': '복구됨'
        }
        
        if raw_text:
            lines = raw_text.split('\n')
            for line in lines:
                line = line.strip()
                
                # 핵심 쟁점 추출
                if '핵심' in line and ('쟁점' in line or '이슈' in line):
                    # "- **핵심 쟁점**: 내용1, 내용2" 패턴
                    if ':' in line:
                        content = line.split(':', 1)[1].strip()
                        # 마크다운 제거
                        content = content.replace('**', '').replace('*', '')
                        # 콤마로 분리
                        if ',' in content:
                            extracted['key_issues'] = [item.strip() for item in content.split(',')]
                        else:
                            extracted['key_issues'] = [content]
                
                # 통과 가능성 추출
                elif '통과' in line and ('가능성' in line or '확률' in line):
                    if ':' in line:
                        content = line.split(':', 1)[1].strip()
                        extracted['passage_probability'] = content.replace('**', '').replace('*', '')
                
                # 예상 일정 추출
                elif '예상' in line and '일정' in line:
                    if ':' in line:
                        content = line.split(':', 1)[1].strip()
                        extracted['expected_schedule'] = content.replace('**', '').replace('*', '')
        
        # 기본값 설정
        if not extracted['key_issues']:
            extracted['key_issues'] = ['텍스트에서 추출 필요']
        if not extracted['passage_probability']:
            extracted['passage_probability'] = '분석 필요'
        if not extracted['expected_schedule']:
            extracted['expected_schedule'] = '정보 부족'
            
        logger.info(f"Executive Summary 복구 완료: {extracted}")
        return extracted
    
    def _create_fallback_result(self, raw_response: str, error_msg: str) -> Dict[str, Any]:
        """파싱 실패 시 대체 결과 생성"""
        
        # 기본 구조 생성 시도
        fallback_result = create_empty_structured_result()
        
        # 원본 응답에서 최소한의 정보라도 추출 시도
        try:
            if 'executive summary' in raw_response.lower():
                logger.info("Fallback: Executive Summary 수동 추출 시도")
                # 간단한 텍스트 파싱으로 최소 정보 추출
                fallback_result.executive_summary.key_issues = self._extract_basic_info(raw_response, "핵심")
                fallback_result.executive_summary.passage_probability = self._extract_basic_info(raw_response, "통과") or "정보 부족"
                fallback_result.executive_summary.expected_schedule = self._extract_basic_info(raw_response, "일정") or "정보 부족"
        except Exception as e:
            logger.warning(f"Fallback 정보 추출 실패: {e}")
        
        return {
            'structured_data': fallback_result.to_dict(),
            'raw_json': {},
            'validation_result': {
                'is_valid': False,
                'error': error_msg,
                'fallback_extraction': True
            },
            'parsing_success': False,
            'raw_response': raw_response[:1000]  # 처음 1000자만
        }
    
    def _extract_basic_info(self, text: str, keyword: str) -> str:
        """텍스트에서 기본 정보 추출"""
        try:
            lines = text.split('\n')
            for line in lines:
                if keyword in line and ':' in line:
                    return line.split(':', 1)[1].strip()
            return ""
        except:
            return ""
    
    def post_process(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """후처리 및 품질 향상"""
        
        if not result.get('parsing_success'):
            return result
        
        structured_data = result.get('structured_data', {})
        
        # Executive Summary 품질 검증
        self._validate_executive_summary(structured_data)
        
        # 데이터 정제
        structured_data = self._clean_data(structured_data)
        
        # 일관성 검증
        structured_data = self._ensure_consistency(structured_data)
        
        result['structured_data'] = structured_data
        
        return result
    
    def _validate_executive_summary(self, data: Dict[str, Any]) -> None:
        """Executive Summary 품질 검증"""
        exec_summary = data.get('executive_summary', {})
        
        if not exec_summary:
            logger.error("Executive Summary가 완전히 누락됨!")
            return
            
        # 필수 필드 검증
        required_fields = ['key_issues', 'passage_probability', 'expected_schedule', 'status']
        for field in required_fields:
            value = exec_summary.get(field)
            if not value:
                logger.warning(f"Executive Summary의 '{field}' 필드가 비어있음: {value}")
            elif field == 'key_issues' and isinstance(value, list) and len(value) == 0:
                logger.warning(f"Executive Summary의 '{field}' 리스트가 비어있음")
            elif field != 'key_issues' and isinstance(value, str) and len(value.strip()) == 0:
                logger.warning(f"Executive Summary의 '{field}' 문자열이 비어있음")
        
        logger.info(f"Executive Summary 검증 완료: {exec_summary}")
    
    def _clean_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """데이터 정제"""
        
        def clean_string(text: str) -> str:
            if not isinstance(text, str):
                return str(text)
            
            # 마크다운 제거
            text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)  # **bold**
            text = re.sub(r'\*(.*?)\*', r'\1', text)      # *italic*
            text = re.sub(r'#{1,6}\s*', '', text)         # headers
            
            # 불필요한 공백 정리
            text = re.sub(r'\s+', ' ', text.strip())
            
            return text
        
        def clean_recursively(obj):
            if isinstance(obj, dict):
                return {k: clean_recursively(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [clean_recursively(item) for item in obj]
            elif isinstance(obj, str):
                return clean_string(obj)
            else:
                return obj
        
        return clean_recursively(data)
    
    def _ensure_consistency(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """일관성 보장"""
        
        # 임기만료폐기 상태 일관성 확인
        is_expired = data.get('is_expired', False)
        if is_expired:
            # procedure_status와 passage_prediction 제거
            data['procedure_status'] = None
            data['passage_prediction'] = None
            
            # Executive Summary 수정
            exec_summary = data.get('executive_summary', {})
            exec_summary['passage_probability'] = '폐기 상태'
            exec_summary['expected_schedule'] = '해당 없음'
        
        return data


if __name__ == "__main__":
    # 테스트 코드
    agent = DataStructurerAgent()
    
    test_input = {
        'analysis_text': '''
### 📌 Executive Summary
- **핵심 쟁점**: 디지털 저작권 보호, 플랫폼 책임 강화
- **통과 가능성**: **75%**
- **예상 일정**: 2025년 상반기 위원회 심사

### 1. 법안 제출 배경 및 주요 내용
디지털 환경에서의 저작권 침해 증가로 인해 보호 체계 강화가 필요함.
''',
        'bill_info': {
            'title': '저작권법 일부개정법률안',
            'number': '2123090',
            'is_expired': False
        }
    }
    
    print(f"Agent: {agent}")
    print(f"입력 검증: {agent.validate_input(**test_input)}")