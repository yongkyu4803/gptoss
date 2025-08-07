#!/usr/bin/env python3
"""
Base Agent 클래스
- 모든 AI Agent의 공통 기능 제공
- 일관된 인터페이스 및 오류 처리
- 로깅 및 메트릭 수집
"""

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from datetime import datetime
import requests

logger = logging.getLogger(__name__)


@dataclass
class AgentResponse:
    """Agent 응답 표준 형식"""
    
    # 기본 정보
    agent_name: str
    success: bool
    
    # 결과 데이터
    data: Any = None
    error: Optional[str] = None
    
    # 메타데이터
    execution_time: float = 0.0
    token_usage: Dict[str, int] = field(default_factory=dict)
    model_used: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # 디버그 정보
    input_hash: Optional[str] = None
    raw_output: Optional[str] = None
    prompt_length: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """딕셔너리로 변환"""
        return {
            'agent_name': self.agent_name,
            'success': self.success,
            'data': self.data,
            'error': self.error,
            'execution_time': self.execution_time,
            'token_usage': self.token_usage,
            'model_used': self.model_used,
            'timestamp': self.timestamp,
            'input_hash': self.input_hash,
            'prompt_length': self.prompt_length
        }


class AgentError(Exception):
    """Agent 특화 예외 클래스"""
    
    def __init__(self, message: str, agent_name: str = "", details: Any = None):
        super().__init__(message)
        self.agent_name = agent_name
        self.details = details


class BaseAgent(ABC):
    """모든 AI Agent의 기본 클래스"""
    
    def __init__(self, 
                 name: str,
                 ollama_url: str = "http://localhost:11434/api/generate",
                 ollama_model: str = "gpt-oss:20b",
                 temperature: float = 0.3,
                 timeout: int = 180):
        """
        Args:
            name: Agent 이름
            ollama_url: Ollama API URL
            ollama_model: 사용할 모델명
            temperature: 창의성 수준 (0.0-1.0)
            timeout: 타임아웃 (초)
        """
        self.name = name
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.temperature = temperature
        self.timeout = timeout
        
        # 성능 메트릭
        self.total_calls = 0
        self.success_calls = 0
        self.total_time = 0.0
        
        logger.info(f"Agent '{name}' 초기화 완료")
    
    @abstractmethod
    def create_prompt(self, **kwargs) -> str:
        """Agent별 프롬프트 생성 (구현 필수)"""
        pass
    
    @abstractmethod
    def parse_response(self, raw_response: str) -> Any:
        """AI 응답 파싱 (구현 필수)"""
        pass
    
    @abstractmethod
    def validate_input(self, **kwargs) -> bool:
        """입력 데이터 검증 (구현 필수)"""
        pass
    
    def execute(self, **kwargs) -> AgentResponse:
        """Agent 실행 메인 메서드"""
        
        start_time = time.time()
        self.total_calls += 1
        
        try:
            # 1. 입력 검증
            if not self.validate_input(**kwargs):
                raise AgentError("입력 데이터 검증 실패", self.name)
            
            # 2. 프롬프트 생성
            prompt = self.create_prompt(**kwargs)
            
            # 3. AI API 호출
            raw_response = self._call_ollama_api(prompt)
            
            # 4. 응답 파싱
            parsed_data = self.parse_response(raw_response)
            
            # 5. 성공 응답 생성
            execution_time = time.time() - start_time
            self.success_calls += 1
            self.total_time += execution_time
            
            response = AgentResponse(
                agent_name=self.name,
                success=True,
                data=parsed_data,
                execution_time=execution_time,
                model_used=self.ollama_model,
                raw_output=raw_response,
                prompt_length=len(prompt)
            )
            
            logger.info(f"Agent '{self.name}' 실행 성공 ({execution_time:.2f}s)")
            return response
            
        except Exception as e:
            # 오류 응답 생성
            execution_time = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"Agent '{self.name}' 실행 실패: {error_msg}")
            
            return AgentResponse(
                agent_name=self.name,
                success=False,
                error=error_msg,
                execution_time=execution_time,
                model_used=self.ollama_model
            )
    
    def _call_ollama_api(self, prompt: str) -> str:
        """Ollama API 호출"""
        
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_ctx": 8192,
                "num_predict": 2048
            }
        }
        
        try:
            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('response', '')
            else:
                raise AgentError(f"Ollama API 오류: HTTP {response.status_code}", self.name)
                
        except requests.exceptions.Timeout:
            raise AgentError("API 호출 타임아웃", self.name)
        except requests.exceptions.ConnectionError:
            raise AgentError("Ollama 서버 연결 실패", self.name)
        except Exception as e:
            raise AgentError(f"API 호출 오류: {str(e)}", self.name)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Agent 성능 통계"""
        
        success_rate = (self.success_calls / self.total_calls * 100) if self.total_calls > 0 else 0
        avg_time = (self.total_time / self.success_calls) if self.success_calls > 0 else 0
        
        return {
            'agent_name': self.name,
            'total_calls': self.total_calls,
            'success_calls': self.success_calls,
            'success_rate': round(success_rate, 2),
            'total_time': round(self.total_time, 2),
            'average_time': round(avg_time, 2)
        }
    
    def reset_statistics(self):
        """통계 초기화"""
        self.total_calls = 0
        self.success_calls = 0
        self.total_time = 0.0
        logger.info(f"Agent '{self.name}' 통계 초기화")
    
    def __str__(self) -> str:
        return f"Agent(name='{self.name}', model='{self.ollama_model}')"
    
    def __repr__(self) -> str:
        return self.__str__()


if __name__ == "__main__":
    # 테스트용 구현
    class TestAgent(BaseAgent):
        def create_prompt(self, **kwargs) -> str:
            return "테스트 프롬프트입니다."
        
        def parse_response(self, raw_response: str) -> str:
            return raw_response.strip()
        
        def validate_input(self, **kwargs) -> bool:
            return True
    
    # 테스트
    agent = TestAgent("test-agent")
    print(f"Agent 생성: {agent}")
    print(f"초기 통계: {agent.get_statistics()}")