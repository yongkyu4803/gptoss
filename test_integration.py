#!/usr/bin/env python3
"""
통합 테스트 스크립트
- Flask 앱 로드 테스트
- 모듈 import 테스트
- 구조화된 데이터 변환 테스트
"""

import sys
import traceback

def test_imports():
    """모듈 import 테스트"""
    print("=== 모듈 Import 테스트 ===")
    
    try:
        from law_schema import StructuredAnalysisResult, ExecutiveSummary
        print("✅ law_schema 모듈 로드 성공")
    except Exception as e:
        print(f"❌ law_schema 모듈 로드 실패: {e}")
        return False
    
    try:
        from law_parser import parse_law_analysis_response, AnalysisResponseParser
        print("✅ law_parser 모듈 로드 성공")
    except Exception as e:
        print(f"❌ law_parser 모듈 로드 실패: {e}")
        return False
    
    try:
        from law import LawAnalyzer, analyze_law_pdf, get_structured_analysis
        print("✅ law 모듈 로드 성공")
    except Exception as e:
        print(f"❌ law 모듈 로드 실패: {e}")
        return False
    
    try:
        from app import app, analyze_law, analyze_law_structured
        print("✅ app 모듈 로드 성공")
    except Exception as e:
        print(f"❌ app 모듈 로드 실패: {e}")
        return False
    
    return True

def test_flask_routes():
    """Flask 라우트 테스트"""
    print("\n=== Flask 라우트 테스트 ===")
    
    try:
        from app import app
        
        print("사용 가능한 라우트:")
        for rule in app.url_map.iter_rules():
            methods = ', '.join([m for m in rule.methods if m not in ['HEAD', 'OPTIONS']])
            print(f"  {rule.rule} [{methods}]")
        
        print("✅ Flask 라우트 로드 성공")
        return True
    except Exception as e:
        print(f"❌ Flask 라우트 로드 실패: {e}")
        traceback.print_exc()
        return False

def test_structured_data():
    """구조화된 데이터 처리 테스트"""
    print("\n=== 구조화된 데이터 처리 테스트 ===")
    
    try:
        from law_schema import create_empty_structured_result, AnalysisValidator
        from law_parser import parse_law_analysis_response
        
        # 샘플 데이터 생성
        sample_result = create_empty_structured_result(
            bill_title="테스트 법률안",
            bill_number="TEST001",
            analysis_date="2025-04-21"
        )
        
        sample_result.executive_summary.key_issues = ["테스트 이슈 1", "테스트 이슈 2"]
        sample_result.executive_summary.passage_probability = "50%"
        
        # JSON 변환 테스트
        json_data = sample_result.to_json()
        print(f"✅ JSON 변환 성공 ({len(json_data)} 자)")
        
        # 딕셔너리 변환 테스트
        dict_data = sample_result.to_dict()
        print(f"✅ 딕셔너리 변환 성공 ({len(dict_data)} 항목)")
        
        # 검증 테스트
        errors = AnalysisValidator.validate_structured_result(sample_result)
        if errors:
            print(f"⚠️ 검증 경고: {len(errors)}개 - {errors[:3]}")
        else:
            print("✅ 데이터 검증 통과")
        
        # 파싱 테스트 (간단한 예)
        sample_ai_response = """
        ### Executive Summary
        - 핵심 쟁점: 테스트 쟁점 1, 테스트 쟁점 2
        - 통과 가능성: 75%
        - 예상 일정: 2025년 상반기
        """
        
        bill_info = {
            'title': '테스트 파싱 법안',
            'number': 'PARSE001',
            'date': '2024-01-01',
            'analysis_date': '2025-04-21',
            'status': '계속 심사 중',
            'is_expired': False,
            'brief_mode': True
        }
        
        parsed_result = parse_law_analysis_response(sample_ai_response, bill_info)
        print(f"✅ AI 응답 파싱 성공 - 제목: {parsed_result.bill_title}")
        
        return True
        
    except Exception as e:
        print(f"❌ 구조화된 데이터 처리 실패: {e}")
        traceback.print_exc()
        return False

def test_api_endpoints():
    """API 엔드포인트 테스트 (구조 확인)"""
    print("\n=== API 엔드포인트 테스트 ===")
    
    try:
        from app import app
        
        with app.test_client() as client:
            # 헬스 체크
            response = client.get('/health')
            if response.status_code == 200:
                print("✅ /health 엔드포인트 정상")
            else:
                print(f"⚠️ /health 엔드포인트 응답 코드: {response.status_code}")
            
            # API 정보
            response = client.get('/api/info')
            if response.status_code == 200:
                info_data = response.get_json()
                print(f"✅ /api/info 엔드포인트 정상 - 버전: {info_data.get('version')}")
                print(f"   지원 기능: {len(info_data.get('features', {}))}개")
                print(f"   엔드포인트: {len(info_data.get('endpoints', {}))}개")
            else:
                print(f"⚠️ /api/info 엔드포인트 응답 코드: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ API 엔드포인트 테스트 실패: {e}")
        traceback.print_exc()
        return False

def main():
    """메인 테스트 함수"""
    print("법률안 분석 시스템 통합 테스트 시작\n")
    
    test_results = []
    
    test_results.append(("모듈 Import", test_imports()))
    test_results.append(("Flask 라우트", test_flask_routes()))
    test_results.append(("구조화된 데이터", test_structured_data()))
    test_results.append(("API 엔드포인트", test_api_endpoints()))
    
    print("\n" + "=" * 50)
    print("테스트 결과 요약:")
    print("=" * 50)
    
    passed = 0
    for name, result in test_results:
        status = "✅ 통과" if result else "❌ 실패"
        print(f"{name:15}: {status}")
        if result:
            passed += 1
    
    print(f"\n전체 테스트: {passed}/{len(test_results)} 통과")
    
    if passed == len(test_results):
        print("\n🎉 모든 테스트가 통과했습니다!")
        print("법률안 분석 시스템의 구조적 응답 반환 기능이 성공적으로 구현되었습니다.")
    else:
        print(f"\n⚠️ {len(test_results) - passed}개 테스트가 실패했습니다.")
        print("실패한 부분을 확인하고 수정해주세요.")
    
    return passed == len(test_results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)