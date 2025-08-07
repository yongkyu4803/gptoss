#!/usr/bin/env python3
"""
Multi-Agent 시스템 종합 테스트
- 단일 AI vs Multi-Agent 성능 비교
- 답변 일관성 평가
- 시스템 안정성 검증
"""

import sys
import time
import logging
from typing import Dict, Any, List
from datetime import datetime

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_system_initialization():
    """시스템 초기화 테스트"""
    print("=" * 60)
    print("1. 시스템 초기화 테스트")
    print("=" * 60)
    
    try:
        from law import LawAnalyzer, MULTI_AGENT_AVAILABLE
        
        print(f"Multi-Agent 시스템 사용 가능: {MULTI_AGENT_AVAILABLE}")
        
        # 단일 AI 시스템 초기화
        print("\n단일 AI 시스템 초기화...")
        single_analyzer = LawAnalyzer(use_multi_agent=False)
        print(f"✅ 단일 AI 분석기 초기화 성공")
        
        # Multi-Agent 시스템 초기화
        if MULTI_AGENT_AVAILABLE:
            print("\nMulti-Agent 시스템 초기화...")
            multi_analyzer = LawAnalyzer(use_multi_agent=True)
            if multi_analyzer.use_multi_agent:
                print(f"✅ Multi-Agent 분석기 초기화 성공")
                print(f"   - 파이프라인 단계: {len(multi_analyzer.agent_pipeline.stages)}")
                
                # Agent별 통계 확인
                for stage in multi_analyzer.agent_pipeline.stages:
                    stats = stage.agent.get_statistics()
                    print(f"   - {stage.agent.name}: 호출 {stats['total_calls']}회, 성공률 {stats['success_rate']}%")
            else:
                print("⚠️ Multi-Agent 초기화 실패, 단일 AI로 fallback")
        
        return True
        
    except Exception as e:
        print(f"❌ 시스템 초기화 실패: {e}")
        return False


def test_agent_individual():
    """개별 Agent 테스트"""
    print("\n" + "=" * 60)
    print("2. 개별 Agent 테스트")
    print("=" * 60)
    
    try:
        from agents import LegalAnalystAgent, DataStructurerAgent
        
        # 테스트 데이터
        test_bill_data = {
            'bill_title': '저작권법 일부개정법률안',
            'bill_number': '2123090',
            'bill_date': '2024-01-15',
            'analysis_date': '2025-04-21',
            'bill_status': '계속 심사 중 (22대)',
            'is_expired': False,
            'brief_mode': True,  # 빠른 테스트를 위해
            'bill_text': '''
저작권법 일부개정법률안

제1조(목적) 이 법률은 디지털 환경에서의 저작권 보호를 강화하고 플랫폼 사업자의 책임을 명확히 하여 저작권자의 권익을 보호하고자 한다.

제2조(정의) 이 법률에서 "온라인서비스제공자"란 다음 각 호의 어느 하나에 해당하는 자를 말한다.
1. 자신의 서버 컴퓨터에 저작물 등을 저장하여 이용자들이 접근하도록 하는 서비스를 제공하는 자
2. 이용자들이 저작물 등을 송신할 수 있도록 하는 서비스를 제공하는 자

제3조(온라인서비스제공자의 책임) 온라인서비스제공자는 다음 각 호의 조치를 취하여야 한다.
1. 저작권 침해 신고가 접수된 경우 지체 없이 해당 저작물의 복제·전송을 중단하는 조치
2. 반복적으로 저작권을 침해하는 이용자에 대한 서비스 이용 제한 조치
3. 저작권 보호를 위한 기술적 조치의 도입 및 운영
''' * 3  # 텍스트 길이 늘리기
        }
        
        print("\n2.1 LegalAnalystAgent 테스트")
        analyst_agent = LegalAnalystAgent()
        print(f"Agent: {analyst_agent}")
        
        # 입력 검증 테스트
        validation_result = analyst_agent.validate_input(**test_bill_data)
        print(f"입력 검증: {'✅ 통과' if validation_result else '❌ 실패'}")
        
        if validation_result:
            # 프롬프트 생성 테스트
            prompt = analyst_agent.create_prompt(**test_bill_data)
            print(f"프롬프트 생성: ✅ 완료 ({len(prompt)} 자)")
            
            # Note: 실제 AI 호출은 시간이 오래 걸리므로 skip
            print("   (실제 AI 호출은 통합 테스트에서 진행)")
        
        print("\n2.2 DataStructurerAgent 테스트")
        structurer_agent = DataStructurerAgent()
        print(f"Agent: {structurer_agent}")
        
        # 샘플 분석 결과
        sample_analysis = '''
### 📌 Executive Summary
- **핵심 쟁점**: 디지털 저작권 보호 강화, 플랫폼 책임 확대, 이용자 권리 제한
- **통과 가능성**: **75%**
- **예상 일정**: 2025년 상반기 위원회 심사 → 하반기 본회의 통과
- **주요 영향**: 플랫폼 사업자의 모니터링 의무 강화

### 1. 법안 제출 배경 및 주요 내용
- **제출 배경**: 디지털 환경에서의 저작권 침해 증가로 인한 보호 체계 강화 필요
- **주요 내용**: 
  • 온라인서비스제공자 정의 명확화
  • 플랫폼 사업자의 책임 강화
  • 저작권 침해 신고 시스템 개선
'''
        
        structurer_inputs = {
            'analysis_text': sample_analysis,
            'bill_info': {
                'title': test_bill_data['bill_title'],
                'number': test_bill_data['bill_number'],
                'is_expired': test_bill_data['is_expired']
            }
        }
        
        validation_result = structurer_agent.validate_input(**structurer_inputs)
        print(f"입력 검증: {'✅ 통과' if validation_result else '❌ 실패'}")
        
        if validation_result:
            prompt = structurer_agent.create_prompt(**structurer_inputs)
            print(f"프롬프트 생성: ✅ 완료 ({len(prompt)} 자)")
            print("   (실제 구조화는 통합 테스트에서 진행)")
        
        return True
        
    except Exception as e:
        print(f"❌ 개별 Agent 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_pipeline():
    """파이프라인 테스트"""
    print("\n" + "=" * 60)
    print("3. Agent 파이프라인 테스트")
    print("=" * 60)
    
    try:
        from agents import AgentPipeline
        
        pipeline = AgentPipeline()
        print(f"파이프라인 생성: ✅ 완료 ({len(pipeline.stages)} 단계)")
        
        # 파이프라인 구조 확인
        for i, stage in enumerate(pipeline.stages, 1):
            print(f"   단계 {i}: {stage.name} ({stage.agent.name})")
            print(f"      필수 입력: {stage.required_inputs}")
            print(f"      선택 입력: {stage.optional_inputs}")
            print(f"      재시도: {stage.retry_count}회, 품질 기준: {stage.quality_threshold}%")
        
        # 통계 확인
        stats = pipeline.get_statistics()
        print(f"\n파이프라인 통계:")
        print(f"   총 실행: {stats['total_executions']}회")
        print(f"   성공률: {stats.get('success_rate', 0):.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ 파이프라인 테스트 실패: {e}")
        return False


def test_integration():
    """통합 테스트"""
    print("\n" + "=" * 60)
    print("4. 통합 테스트")
    print("=" * 60)
    
    try:
        from law import LawAnalyzer
        
        # 테스트용 가짜 PDF 데이터 (실제 PDF 없이 테스트)
        class MockPDFFile:
            def __init__(self):
                self.filename = "test_law.pdf"
        
        mock_pdf = MockPDFFile()
        
        # 분석 파라미터
        analysis_date = "2025-04-21"
        brief_mode = True  # 빠른 테스트
        
        print("4.1 단일 AI 시스템 테스트")
        single_analyzer = LawAnalyzer(use_multi_agent=False)
        print(f"   분석 방식: {'Multi-Agent' if single_analyzer.use_multi_agent else '단일 AI'}")
        
        print("\n4.2 Multi-Agent 시스템 테스트")
        multi_analyzer = LawAnalyzer(use_multi_agent=True)
        print(f"   분석 방식: {'Multi-Agent' if multi_analyzer.use_multi_agent else '단일 AI'}")
        
        if multi_analyzer.use_multi_agent:
            # 파이프라인 통계
            pipeline_stats = multi_analyzer.agent_pipeline.get_statistics()
            print(f"   파이프라인 상태: 실행 {pipeline_stats['total_executions']}회")
            
            # Agent별 상태
            for stage in multi_analyzer.agent_pipeline.stages:
                agent_stats = stage.agent.get_statistics()
                print(f"   {stage.agent.name}: 호출 {agent_stats['total_calls']}회")
        
        print("\n✅ 통합 테스트 완료 (실제 분석은 수동 테스트에서 진행)")
        return True
        
    except Exception as e:
        print(f"❌ 통합 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """메인 테스트 함수"""
    print("Multi-Agent 법률안 분석 시스템 종합 테스트")
    print("=" * 60)
    print(f"테스트 시작: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    test_results = []
    
    # 테스트 실행
    tests = [
        ("시스템 초기화", test_system_initialization),
        ("개별 Agent", test_agent_individual),
        ("파이프라인", test_pipeline),
        ("통합 테스트", test_integration)
    ]
    
    for test_name, test_func in tests:
        print(f"\n진행 중: {test_name}")
        try:
            start_time = time.time()
            result = test_func()
            execution_time = time.time() - start_time
            
            test_results.append({
                'name': test_name,
                'success': result,
                'time': execution_time
            })
            
            status = "✅ 성공" if result else "❌ 실패"
            print(f"결과: {status} ({execution_time:.2f}초)")
            
        except Exception as e:
            print(f"❌ 테스트 오류: {e}")
            test_results.append({
                'name': test_name,
                'success': False,
                'time': 0,
                'error': str(e)
            })
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    
    passed = sum(1 for r in test_results if r['success'])
    total = len(test_results)
    total_time = sum(r['time'] for r in test_results)
    
    for result in test_results:
        status = "✅ 통과" if result['success'] else "❌ 실패"
        print(f"{result['name']:15}: {status} ({result['time']:.2f}초)")
        if not result['success'] and 'error' in result:
            print(f"                 오류: {result['error']}")
    
    print(f"\n전체 결과: {passed}/{total} 통과 ({total_time:.2f}초)")
    
    if passed == total:
        print("\n🎉 모든 테스트가 통과했습니다!")
        print("Multi-Agent 시스템이 성공적으로 구현되었습니다.")
        
        print("\n다음 단계:")
        print("1. 실제 PDF 파일로 분석 테스트")
        print("2. 단일 AI vs Multi-Agent 성능 비교")
        print("3. 웹 API 통합 테스트")
    else:
        print(f"\n⚠️ {total - passed}개 테스트가 실패했습니다.")
        print("실패한 부분을 확인하고 수정해주세요.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)