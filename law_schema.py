#!/usr/bin/env python3
"""
법률안 분석 결과 구조적 스키마 정의
- 일관된 데이터 구조 제공
- 검증 및 변환 기능
- 확장성 고려한 설계
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import json


@dataclass
class ExecutiveSummary:
    """Executive Summary 데이터 구조"""
    key_issues: List[str] = field(default_factory=list)
    passage_probability: str = ""
    expected_schedule: str = ""
    status: str = ""


@dataclass
class BillBackground:
    """법안 제출 배경 및 주요 내용"""
    background: str = ""
    main_content: List[str] = field(default_factory=list)
    purpose: str = ""
    necessity: str = ""


@dataclass
class ProcedureStatus:
    """현재 절차상 위치 및 향후 일정"""
    current_status: str = ""
    committee: str = ""
    next_steps: List[str] = field(default_factory=list)
    expected_timeline: str = ""
    procedural_notes: str = ""


@dataclass
class ProvisionAnalysis:
    """주요 조항 및 쟁점 분석"""
    key_provisions: List[Dict[str, str]] = field(default_factory=list)
    major_issues: List[str] = field(default_factory=list)
    legal_implications: str = ""
    controversial_points: List[str] = field(default_factory=list)


@dataclass
class StakeholderMapping:
    """이해관계자 맵핑 및 심층 분석"""
    supporters: List[Dict[str, str]] = field(default_factory=list)
    opponents: List[Dict[str, str]] = field(default_factory=list)
    neutral_parties: List[Dict[str, str]] = field(default_factory=list)
    public_opinion: str = ""
    industry_impact: str = ""


@dataclass
class PassagePrediction:
    """법률안 통과 가능성 예측"""
    probability_percentage: Optional[int] = None
    key_factors: List[str] = field(default_factory=list)
    political_dynamics: str = ""
    potential_obstacles: List[str] = field(default_factory=list)
    success_conditions: List[str] = field(default_factory=list)


@dataclass
class ExpectedEffects:
    """시행 이후 예상 효과 및 파급력"""
    immediate_effects: List[str] = field(default_factory=list)
    long_term_effects: List[str] = field(default_factory=list)
    economic_impact: str = ""
    social_impact: str = ""
    regulatory_changes: List[str] = field(default_factory=list)


@dataclass
class ComparativeCases:
    """비교 사례 및 시사점"""
    similar_cases: List[Dict[str, str]] = field(default_factory=list)
    international_examples: List[Dict[str, str]] = field(default_factory=list)
    lessons_learned: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class StructuredAnalysisResult:
    """구조화된 법률안 분석 결과"""
    
    # 메타데이터
    bill_title: str = ""
    bill_number: str = ""
    bill_date: str = ""
    analysis_date: str = ""
    bill_status: str = ""
    is_expired: bool = False
    brief_mode: bool = False
    
    # 분석 섹션
    executive_summary: ExecutiveSummary = field(default_factory=ExecutiveSummary)
    bill_background: BillBackground = field(default_factory=BillBackground)
    procedure_status: Optional[ProcedureStatus] = None  # 임기만료폐기시 None
    provision_analysis: ProvisionAnalysis = field(default_factory=ProvisionAnalysis)
    stakeholder_mapping: StakeholderMapping = field(default_factory=StakeholderMapping)
    passage_prediction: Optional[PassagePrediction] = None  # 임기만료폐기시 None
    expected_effects: ExpectedEffects = field(default_factory=ExpectedEffects)
    comparative_cases: Optional[ComparativeCases] = None  # 선택적
    
    # 원본 텍스트 (호환성 유지)
    raw_analysis_text: str = ""
    
    # 메타데이터
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환 (빈 값도 포함)"""
        def _serialize_dataclass(obj):
            if hasattr(obj, '__dataclass_fields__'):
                # v is not None 조건 제거하여 빈 문자열, 빈 리스트도 포함
                result = {}
                for k, v in obj.__dict__.items():
                    if v is None:
                        result[k] = None
                    else:
                        result[k] = _serialize_dataclass(v)
                return result
            elif isinstance(obj, list):
                return [_serialize_dataclass(item) for item in obj]
            elif isinstance(obj, dict):
                return {k: _serialize_dataclass(v) for k, v in obj.items()}
            else:
                return obj
        
        return _serialize_dataclass(self)
    
    def to_json(self, indent: int = 2) -> str:
        """JSON 문자열로 변환"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StructuredAnalysisResult':
        """딕셔너리에서 객체 생성"""
        def _deserialize_dataclass(target_class, data_dict):
            if data_dict is None:
                return None
            
            kwargs = {}
            for field_name, field_def in target_class.__dataclass_fields__.items():
                if field_name in data_dict:
                    field_type = field_def.type
                    field_value = data_dict[field_name]
                    
                    # Optional 타입 처리
                    if hasattr(field_type, '__origin__') and field_type.__origin__ is Union:
                        if field_value is None:
                            kwargs[field_name] = None
                            continue
                        # Optional[SomeClass] → SomeClass 추출
                        field_type = field_type.__args__[0]
                    
                    # 데이터클래스 타입인 경우 재귀적으로 변환
                    if hasattr(field_type, '__dataclass_fields__'):
                        kwargs[field_name] = _deserialize_dataclass(field_type, field_value)
                    else:
                        kwargs[field_name] = field_value
            
            return target_class(**kwargs)
        
        result = cls()
        
        # 기본 필드 설정
        for field_name in ['bill_title', 'bill_number', 'bill_date', 'analysis_date', 
                          'bill_status', 'is_expired', 'brief_mode', 'raw_analysis_text']:
            if field_name in data:
                setattr(result, field_name, data[field_name])
        
        # 구조화된 데이터 설정
        if 'executive_summary' in data:
            result.executive_summary = _deserialize_dataclass(ExecutiveSummary, data['executive_summary'])
        
        if 'bill_background' in data:
            result.bill_background = _deserialize_dataclass(BillBackground, data['bill_background'])
        
        if 'procedure_status' in data:
            result.procedure_status = _deserialize_dataclass(ProcedureStatus, data['procedure_status'])
        
        if 'provision_analysis' in data:
            result.provision_analysis = _deserialize_dataclass(ProvisionAnalysis, data['provision_analysis'])
        
        if 'stakeholder_mapping' in data:
            result.stakeholder_mapping = _deserialize_dataclass(StakeholderMapping, data['stakeholder_mapping'])
        
        if 'passage_prediction' in data:
            result.passage_prediction = _deserialize_dataclass(PassagePrediction, data['passage_prediction'])
        
        if 'expected_effects' in data:
            result.expected_effects = _deserialize_dataclass(ExpectedEffects, data['expected_effects'])
        
        if 'comparative_cases' in data:
            result.comparative_cases = _deserialize_dataclass(ComparativeCases, data['comparative_cases'])
        
        if 'processing_metadata' in data:
            result.processing_metadata = data['processing_metadata']
        
        return result


class ValidationError(Exception):
    """구조화된 데이터 검증 오류"""
    pass


class AnalysisValidator:
    """분석 결과 검증기"""
    
    @staticmethod
    def validate_executive_summary(summary: ExecutiveSummary) -> List[str]:
        """Executive Summary 검증"""
        errors = []
        
        if not summary.key_issues:
            errors.append("핵심 쟁점이 비어있습니다")
        
        if not summary.passage_probability:
            errors.append("통과 가능성이 비어있습니다")
        
        return errors
    
    @staticmethod
    def validate_structured_result(result: StructuredAnalysisResult) -> List[str]:
        """전체 구조화된 결과 검증"""
        errors = []
        
        # 기본 메타데이터 검증
        if not result.bill_title:
            errors.append("법안 제목이 비어있습니다")
        
        if not result.analysis_date:
            errors.append("분석 기준일이 비어있습니다")
        
        # Executive Summary 검증
        errors.extend(AnalysisValidator.validate_executive_summary(result.executive_summary))
        
        # 임기만료폐기 상태별 검증
        if result.is_expired:
            if result.procedure_status is not None:
                errors.append("임기만료폐기 상태에서는 절차상 위치 정보가 없어야 합니다")
            if result.passage_prediction is not None:
                errors.append("임기만료폐기 상태에서는 통과 가능성 예측이 없어야 합니다")
        else:
            if result.procedure_status is None:
                errors.append("계속 심사 중인 상태에서는 절차상 위치 정보가 있어야 합니다")
            if result.passage_prediction is None:
                errors.append("계속 심사 중인 상태에서는 통과 가능성 예측이 있어야 합니다")
        
        return errors
    
    @staticmethod
    def validate_and_fix(result: StructuredAnalysisResult) -> StructuredAnalysisResult:
        """검증 후 자동 수정 적용"""
        # 기본값 설정
        if not result.executive_summary.status:
            result.executive_summary.status = "폐기 상태" if result.is_expired else "심사 중"
        
        if result.is_expired and result.executive_summary.passage_probability == "":
            result.executive_summary.passage_probability = "폐기 상태"
        
        return result


def create_empty_structured_result(bill_title: str = "", bill_number: str = "", 
                                 analysis_date: str = "", is_expired: bool = False) -> StructuredAnalysisResult:
    """빈 구조화된 결과 객체 생성"""
    result = StructuredAnalysisResult(
        bill_title=bill_title,
        bill_number=bill_number,
        analysis_date=analysis_date,
        is_expired=is_expired
    )
    
    if is_expired:
        result.procedure_status = None
        result.passage_prediction = None
        result.executive_summary.passage_probability = "폐기 상태"
        result.executive_summary.expected_schedule = "해당 없음"
    
    return result


if __name__ == "__main__":
    # 테스트 코드
    print("법률안 분석 결과 구조적 스키마")
    
    # 샘플 데이터 생성
    sample_result = create_empty_structured_result(
        bill_title="저작권법 일부개정법률안",
        bill_number="2123090",
        analysis_date="2025-04-21",
        is_expired=True
    )
    
    sample_result.executive_summary.key_issues = ["디지털 저작권 보호", "플랫폼 책임 강화"]
    sample_result.bill_background.purpose = "디지털 환경에서의 저작권 보호 강화"
    
    # JSON 변환 테스트
    json_output = sample_result.to_json()
    print("JSON 변환 성공:", len(json_output), "자")
    
    # 검증 테스트
    errors = AnalysisValidator.validate_structured_result(sample_result)
    print("검증 결과:", "통과" if not errors else f"오류 {len(errors)}개")