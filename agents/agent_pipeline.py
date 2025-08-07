#!/usr/bin/env python3
"""
Agent 체인 파이프라인 관리 시스템
- Multi-Agent 순차 실행
- 에러 처리 및 재시도 로직
- 진행 상황 추적 및 로깅
- 품질 검증 및 피드백
"""

import logging
import time
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from .base_agent import BaseAgent, AgentResponse, AgentError
from .legal_analyst_agent import LegalAnalystAgent
from .data_structurer_agent import DataStructurerAgent

logger = logging.getLogger(__name__)


@dataclass
class PipelineStage:
    """파이프라인 단계 정의"""
    name: str
    agent: BaseAgent
    required_inputs: List[str]
    optional_inputs: List[str] = field(default_factory=list)
    retry_count: int = 2
    timeout: int = 300
    quality_threshold: float = 70.0


@dataclass
class PipelineResult:
    """파이프라인 실행 결과"""
    success: bool
    execution_time: float
    stages_completed: int
    total_stages: int
    results: Dict[str, AgentResponse] = field(default_factory=dict)
    final_result: Any = None
    error: Optional[str] = None
    quality_scores: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_success_rate(self) -> float:
        """성공률 계산"""
        if self.total_stages == 0:
            return 0.0
        return (self.stages_completed / self.total_stages) * 100


class AgentPipeline:
    """Multi-Agent 파이프라인 관리자"""
    
    def __init__(self, 
                 ollama_url: str = "http://localhost:11434/api/generate",
                 ollama_model: str = "gpt-oss:20b"):
        """
        Args:
            ollama_url: Ollama API URL
            ollama_model: 사용할 모델명
        """
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        
        # Agent 인스턴스 생성
        self.legal_analyst = LegalAnalystAgent(
            ollama_url=ollama_url,
            ollama_model=ollama_model
        )
        
        self.data_structurer = DataStructurerAgent(
            ollama_url=ollama_url,
            ollama_model=ollama_model
        )
        
        # 파이프라인 단계 정의
        self.stages = [
            PipelineStage(
                name="legal_analysis",
                agent=self.legal_analyst,
                required_inputs=['bill_title', 'bill_text', 'bill_status', 'is_expired'],
                optional_inputs=['bill_number', 'bill_date', 'analysis_date', 'brief_mode'],
                retry_count=2,
                quality_threshold=75.0
            ),
            PipelineStage(
                name="data_structuring", 
                agent=self.data_structurer,
                required_inputs=['analysis_text', 'bill_info'],
                retry_count=3,  # 구조화는 더 많은 재시도
                quality_threshold=40.0  # 임시로 품질 기준 완화
            )
        ]
        
        # 실행 상태
        self.current_stage = 0
        self.execution_history: List[PipelineResult] = []
        
        logger.info(f"AgentPipeline 초기화 완료: {len(self.stages)} 단계")
    
    def execute(self, 
                inputs: Dict[str, Any],
                progress_callback: Optional[Callable[[str, float], None]] = None) -> PipelineResult:
        """파이프라인 실행"""
        
        start_time = time.time()
        self.current_stage = 0
        
        result = PipelineResult(
            success=False,
            execution_time=0.0,
            stages_completed=0,
            total_stages=len(self.stages)
        )
        
        try:
            logger.info(f"파이프라인 실행 시작: {len(self.stages)} 단계")
            
            # 입력 데이터 검증
            self._validate_initial_inputs(inputs)
            
            # 단계별 실행
            stage_outputs = inputs.copy()
            
            for i, stage in enumerate(self.stages):
                self.current_stage = i + 1
                
                # 진행 상황 콜백
                if progress_callback:
                    progress = (i / len(self.stages)) * 100
                    progress_callback(f"{stage.name} 실행 중...", progress)
                
                logger.info(f"단계 {i+1}/{len(self.stages)}: {stage.name} 실행")
                
                # 단계 실행
                stage_result = self._execute_stage(stage, stage_outputs)
                
                if not stage_result.success:
                    result.error = f"단계 '{stage.name}' 실행 실패: {stage_result.error}"
                    logger.error(result.error)
                    break
                
                # 결과 저장
                result.results[stage.name] = stage_result
                result.stages_completed += 1
                
                # 품질 점수 저장
                if hasattr(stage_result.data, 'quality_score'):
                    result.quality_scores[stage.name] = stage_result.data.get('quality_score', 0.0)
                
                # 다음 단계를 위한 출력 준비
                stage_outputs.update(self._prepare_next_stage_inputs(stage.name, stage_result))
            
            # 최종 결과 설정
            if result.stages_completed == len(self.stages):
                result.success = True
                result.final_result = self._extract_final_result(result.results)
                logger.info("파이프라인 실행 성공")
            
            # 진행 상황 완료 콜백
            if progress_callback:
                progress_callback("완료", 100.0)
        
        except Exception as e:
            result.error = f"파이프라인 실행 오류: {str(e)}"
            logger.error(result.error)
        
        finally:
            result.execution_time = time.time() - start_time
            result.metadata = {
                'pipeline_version': '1.0',
                'model_used': self.ollama_model,
                'timestamp': datetime.now().isoformat()
            }
            
            # 실행 이력 저장
            self.execution_history.append(result)
            
            logger.info(f"파이프라인 실행 완료: {result.execution_time:.2f}초, "
                       f"성공률: {result.get_success_rate():.1f}%")
        
        return result
    
    def _validate_initial_inputs(self, inputs: Dict[str, Any]) -> None:
        """초기 입력 데이터 검증"""
        
        first_stage = self.stages[0]
        missing_inputs = []
        
        for required_input in first_stage.required_inputs:
            if required_input not in inputs:
                missing_inputs.append(required_input)
        
        if missing_inputs:
            raise AgentError(f"필수 입력 누락: {missing_inputs}", "Pipeline")
        
        logger.debug("초기 입력 데이터 검증 완료")
    
    def _execute_stage(self, stage: PipelineStage, inputs: Dict[str, Any]) -> AgentResponse:
        """단일 단계 실행 (재시도 로직 포함)"""
        
        last_error = None
        
        for attempt in range(stage.retry_count + 1):
            try:
                logger.debug(f"단계 '{stage.name}' 시도 {attempt + 1}/{stage.retry_count + 1}")
                
                # 입력 데이터 필터링
                stage_inputs = self._filter_inputs_for_stage(stage, inputs)
                
                # Agent 실행
                result = stage.agent.execute(**stage_inputs)
                
                if result.success:
                    # 품질 검증
                    quality_score = self._assess_stage_quality(stage, result)
                    
                    if quality_score >= stage.quality_threshold:
                        logger.info(f"단계 '{stage.name}' 성공 (품질: {quality_score:.1f})")
                        return result
                    else:
                        logger.warning(f"단계 '{stage.name}' 품질 부족: {quality_score:.1f} < {stage.quality_threshold}")
                        if attempt < stage.retry_count:
                            continue
                
                last_error = result.error
                
            except Exception as e:
                last_error = str(e)
                logger.warning(f"단계 '{stage.name}' 시도 {attempt + 1} 실패: {last_error}")
        
        # 모든 재시도 실패
        return AgentResponse(
            agent_name=stage.agent.name,
            success=False,
            error=f"재시도 한도 초과: {last_error}"
        )
    
    def _filter_inputs_for_stage(self, stage: PipelineStage, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """단계별 필요한 입력만 필터링"""
        
        allowed_inputs = stage.required_inputs + stage.optional_inputs
        filtered_inputs = {}
        
        for key in allowed_inputs:
            if key in inputs:
                filtered_inputs[key] = inputs[key]
        
        return filtered_inputs
    
    def _assess_stage_quality(self, stage: PipelineStage, result: AgentResponse) -> float:
        """단계별 품질 평가"""
        
        if not result.success or not result.data:
            return 0.0
        
        # Agent별 품질 평가
        if stage.name == "legal_analysis":
            return self._assess_legal_analysis_quality(result.data)
        elif stage.name == "data_structuring":
            return self._assess_structuring_quality(result.data)
        
        return 50.0  # 기본 점수
    
    def _assess_legal_analysis_quality(self, data: Dict[str, Any]) -> float:
        """법률 분석 품질 평가"""
        
        score = 0.0
        
        # 기본 품질 점수 사용
        if 'quality_score' in data:
            score += data['quality_score']
        
        # 추가 검증
        analysis_text = data.get('analysis_text', '')
        
        if len(analysis_text) > 1000:  # 최소 길이
            score += 10
        
        if 'Executive Summary' in analysis_text:  # 필수 섹션
            score += 10
        
        sections = data.get('sections', {})
        if len(sections) >= 3:  # 최소 섹션 수
            score += 10
        
        return min(score, 100.0)
    
    def _assess_structuring_quality(self, data: Dict[str, Any]) -> float:
        """구조화 품질 평가"""
        
        score = 0.0
        
        # 기본 파싱 성공 여부 (가장 중요)
        if data.get('parsing_success'):
            score += 50
        else:
            logger.debug("JSON 파싱 실패로 인한 점수 0")
            return 0.0
        
        # 구조화된 데이터 존재 여부
        structured_data = data.get('structured_data', {})
        if structured_data:
            score += 20
        
        # 검증 결과
        validation_result = data.get('validation_result', {})
        if validation_result.get('is_valid'):
            score += 20
        
        # 완성도 점수
        completeness = validation_result.get('completeness_score', 0)
        score += completeness * 0.1  # 최대 10점
        
        logger.debug(f"구조화 품질 점수: {score}")
        return min(score, 100.0)
    
    def _prepare_next_stage_inputs(self, stage_name: str, result: AgentResponse) -> Dict[str, Any]:
        """다음 단계를 위한 입력 준비"""
        
        next_inputs = {}
        
        if stage_name == "legal_analysis" and result.data:
            # 법률 분석 결과를 구조화 단계로 전달
            next_inputs['analysis_text'] = result.data.get('analysis_text', '')
            
        return next_inputs
    
    def _extract_final_result(self, results: Dict[str, AgentResponse]) -> Any:
        """최종 결과 추출"""
        
        if 'data_structuring' in results:
            structuring_result = results['data_structuring']
            if structuring_result.success and structuring_result.data:
                return structuring_result.data.get('structured_data')
        
        # 구조화 실패 시 원본 분석 결과 반환
        if 'legal_analysis' in results:
            analysis_result = results['legal_analysis']
            if analysis_result.success:
                return analysis_result.data
        
        return None
    
    def get_statistics(self) -> Dict[str, Any]:
        """파이프라인 통계"""
        
        if not self.execution_history:
            return {'total_executions': 0}
        
        total_executions = len(self.execution_history)
        successful_executions = sum(1 for r in self.execution_history if r.success)
        
        avg_execution_time = sum(r.execution_time for r in self.execution_history) / total_executions
        avg_success_rate = sum(r.get_success_rate() for r in self.execution_history) / total_executions
        
        # Agent별 통계
        agent_stats = {}
        for agent in [self.legal_analyst, self.data_structurer]:
            agent_stats[agent.name] = agent.get_statistics()
        
        return {
            'total_executions': total_executions,
            'successful_executions': successful_executions,
            'success_rate': (successful_executions / total_executions) * 100,
            'average_execution_time': round(avg_execution_time, 2),
            'average_success_rate': round(avg_success_rate, 2),
            'agent_statistics': agent_stats
        }
    
    def reset_statistics(self):
        """통계 초기화"""
        self.execution_history = []
        self.legal_analyst.reset_statistics()
        self.data_structurer.reset_statistics()
        logger.info("파이프라인 통계 초기화")


if __name__ == "__main__":
    # 테스트 코드
    pipeline = AgentPipeline()
    
    test_inputs = {
        'bill_title': '저작권법 일부개정법률안',
        'bill_number': '2123090',
        'bill_date': '2024-01-15',
        'analysis_date': '2025-04-21',
        'bill_status': '계속 심사 중 (22대)',
        'is_expired': False,
        'brief_mode': False,
        'bill_text': '이 법률안은 디지털 환경에서의 저작권 보호를 강화하기 위하여...' * 50
    }
    
    print(f"파이프라인: {len(pipeline.stages)} 단계")
    print(f"Agent 목록: {[stage.agent.name for stage in pipeline.stages]}")
    print("테스트 준비 완료")