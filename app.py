#!/usr/bin/env python3
"""
GPT-OSS 통합 웹 애플리케이션
- AI 챗봇 (Ollama)
- PDF 파싱 및 텍스트 추출
- 메인 라우터 및 애플리케이션 진입점
"""

from flask import Flask, request, jsonify, render_template
import requests
import json
import os
import logging
from pdf import parse_pdf_file
from law import analyze_law_pdf, get_structured_analysis

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Config:
    """애플리케이션 설정"""
    # Ollama 설정
    OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434/api/generate')
    OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'gpt-oss:20b')
    
    # Flask 설정
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    HOST = os.getenv('HOST', '127.0.0.1')
    PORT = int(os.getenv('PORT', 5000))
    
    # 파일 업로드 설정
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'uploads')

def create_app():
    """Flask 애플리케이션 팩토리"""
    app = Flask(__name__)
    
    # 설정 적용
    app.config.from_object(Config)
    
    # 업로드 폴더 생성
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    return app

# Flask 앱 인스턴스 생성
app = create_app()

# ==================== 라우트 정의 ====================

@app.route('/')
def index():
    """메인 페이지"""
    logger.info("메인 페이지 접속")
    return render_template('index.html')

@app.route('/health')
def health_check():
    """헬스 체크 엔드포인트"""
    return jsonify({
        'status': 'healthy',
        'ollama_url': app.config['OLLAMA_URL'],
        'ollama_model': app.config['OLLAMA_MODEL']
    })

@app.route('/api/info')
def api_info():
    """API 정보 엔드포인트"""
    return jsonify({
        'service': 'GPT-OSS 법률안 분석 시스템',
        'version': '2.0',
        'features': {
            'pdf_parsing': True,
            'text_analysis': True,
            'law_analysis': True,
            'structured_analysis': True,
            'json_export': True
        },
        'endpoints': {
            '/chat': 'AI 챗봇',
            '/parse-pdf': 'PDF 파싱',
            '/analyze-law': '법률안 분석 (원본 + 구조화된 결과)',
            '/analyze-law-structured': '법률안 분석 (구조화된 결과만)',
            '/test-ollama': 'Ollama 연결 테스트',
            '/health': '헬스 체크',
            '/api/info': 'API 정보'
        },
        'supported_formats': {
            'input': ['PDF'],
            'output': ['JSON', 'Text']
        },
        'analysis_sections': [
            'Executive Summary',
            '법안 제출 배경 및 주요 내용',
            '현재 절차상 위치 및 향후 일정',
            '주요 조항 및 쟁점 분석',
            '이해관계자 맵핑 및 심층 분석',
            '법률안 통과 가능성 예측',
            '시행 이후 예상 효과 및 파급력',
            '비교 사례 및 시사점 (선택적)'
        ]
    })

@app.route('/test-ollama', methods=['GET'])
def test_ollama():
    """Ollama 연결 테스트"""
    try:
        # 간단한 테스트 요청
        payload = {
            "model": app.config['OLLAMA_MODEL'],
            "prompt": "테스트",
            "stream": False,
            "options": {"num_predict": 5}
        }
        
        response = requests.post(
            app.config['OLLAMA_URL'], 
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            return jsonify({
                'status': 'success',
                'response': result.get('response', ''),
                'model': app.config['OLLAMA_MODEL']
            })
        else:
            return jsonify({
                'status': 'error',
                'error': f'HTTP {response.status_code}',
                'details': response.text[:200]
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500

# ==================== 채팅 기능 ====================

@app.route('/chat', methods=['POST'])
def chat():
    """AI 챗봇 엔드포인트"""
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        
        if not user_message.strip():
            return jsonify({'response': '메시지를 입력해주세요.'}), 400
        
        logger.info(f"사용자 메시지: {user_message[:50]}...")
        
        # Ollama API 요청
        payload = {
            "model": app.config['OLLAMA_MODEL'],
            "prompt": user_message,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_ctx": 4096,
                "num_predict": 512
            }
        }
        
        response = requests.post(
            app.config['OLLAMA_URL'], 
            json=payload,
            timeout=120  # 2분으로 증가
        )
        
        if response.status_code == 200:
            result = response.json()
            ai_response = result.get('response', '응답을 받을 수 없습니다.')
            logger.info(f"AI 응답 생성 완료 (길이: {len(ai_response)}자)")
        else:
            ai_response = f"Ollama 서버 오류: {response.status_code}\n응답: {response.text[:200]}"
            logger.error(f"Ollama API 오류: {response.status_code}, 응답: {response.text[:100]}")
            
    except requests.exceptions.ConnectionError:
        ai_response = "Ollama 서버에 연결할 수 없습니다. 서버가 실행 중인지 확인해주세요."
        logger.error("Ollama 서버 연결 실패")
    except requests.exceptions.Timeout:
        ai_response = "요청 시간이 초과되었습니다. 다시 시도해주세요."
        logger.error("Ollama API 요청 타임아웃")
    except Exception as e:
        ai_response = f"오류가 발생했습니다: {str(e)}"
        logger.error(f"채팅 처리 오류: {str(e)}")
    
    return jsonify({'response': ai_response})

# ==================== PDF 파싱 기능 ====================

@app.route('/parse-pdf', methods=['POST'])
def parse_pdf():
    """PDF 파일 파싱 엔드포인트"""
    try:
        # 파일 업로드 확인
        if 'pdf_file' not in request.files:
            return jsonify({'error': 'PDF 파일이 업로드되지 않았습니다.'}), 400
        
        file = request.files['pdf_file']
        
        if file.filename == '':
            return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
        
        # PDF 파일인지 확인
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'PDF 파일만 업로드할 수 있습니다.'}), 400
        
        # 파일 크기 확인
        file.seek(0, 2)  # 파일 끝으로 이동
        file_size = file.tell()
        file.seek(0)  # 파일 시작으로 돌아가기
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return jsonify({'error': '파일 크기가 너무 큽니다. (최대 16MB)'}), 400
        
        # 파싱 방법 가져오기
        method = request.form.get('method', 'auto')
        
        logger.info(f"PDF 파일 파싱 시작: {file.filename}, 방법: {method}")
        
        # PDF 파일 파싱
        result = parse_pdf_file(file, method)
        
        logger.info(f"PDF 파싱 완료: {result['text_extraction']['success']}")
        
        return jsonify(result)
        
    except ImportError as e:
        error_msg = "PDF 파싱에 필요한 라이브러리가 설치되지 않았습니다."
        missing_libs = []
        
        if "PyPDF2" in str(e):
            missing_libs.append("PyPDF2")
        if "pdfplumber" in str(e):
            missing_libs.append("pdfplumber")
        if "fitz" in str(e):
            missing_libs.append("PyMuPDF")
        
        if missing_libs:
            error_msg += f" 다음 라이브러리를 설치해주세요: {', '.join(missing_libs)}"
            error_msg += "\n\n설치 명령어:"
            for lib in missing_libs:
                error_msg += f"\npip install {lib}"
        
        logger.error(f"PDF 라이브러리 누락: {missing_libs}")
        
        return jsonify({
            'text_extraction': {
                'success': False,
                'text': '',
                'method': request.form.get('method', 'auto'),
                'error': error_msg
            },
            'pdf_info': {'error': 'PDF 정보를 가져올 수 없습니다.'},
            'total_characters': 0,
            'word_count': 0
        }), 500
        
    except Exception as e:
        logger.error(f"PDF 파싱 오류: {str(e)}")
        return jsonify({
            'text_extraction': {
                'success': False,
                'text': '',
                'method': request.form.get('method', 'auto'),
                'error': f'PDF 파싱 중 오류가 발생했습니다: {str(e)}'
            },
            'pdf_info': {'error': 'PDF 정보를 가져올 수 없습니다.'},
            'total_characters': 0,
            'word_count': 0
        }), 500

# ==================== 법률안 분석 기능 ====================

@app.route('/analyze-law', methods=['POST'])
def analyze_law():
    """법률안 분석 엔드포인트"""
    try:
        # 파일 업로드 확인
        if 'pdf_file' not in request.files:
            return jsonify({'error': 'PDF 파일이 업로드되지 않았습니다.'}), 400
        
        file = request.files['pdf_file']
        
        if file.filename == '':
            return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
        
        # PDF 파일인지 확인
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'PDF 파일만 업로드할 수 있습니다.'}), 400
        
        # 분석 기준일 확인
        analysis_date = request.form.get('analysis_date')
        if not analysis_date:
            return jsonify({'error': '분석 기준일을 입력해주세요.'}), 400
        
        # 날짜 형식 검증 (YYYY-MM-DD)
        try:
            from datetime import datetime
            datetime.strptime(analysis_date, "%Y-%m-%d")
        except ValueError:
            return jsonify({'error': '분석 기준일은 YYYY-MM-DD 형식이어야 합니다.'}), 400
        
        # brief 모드 확인
        brief_mode = request.form.get('brief_mode', 'false').lower() == 'true'
        
        # 파일 크기 확인
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return jsonify({'error': '파일 크기가 너무 큽니다. (최대 16MB)'}), 400
        
        logger.info(f"법률안 분석 시작: {file.filename}, 기준일: {analysis_date}, Brief: {brief_mode}")
        
        # 법률안 분석 실행
        result = analyze_law_pdf(
            file, 
            analysis_date, 
            brief_mode,
            app.config['OLLAMA_URL'],
            app.config['OLLAMA_MODEL']
        )
        
        if result['success']:
            logger.info(f"법률안 분석 완료: {result['bill_info']['title']}")
            
            # 구조화된 결과 추가 정보 로깅
            if result.get('structured_analysis'):
                structured_info = result['structured_analysis']
                logger.info(f"구조화된 분석: {structured_info.get('processing_metadata', {}).get('parsed_sections', 0)} 섹션 파싱됨")
                
                # 디버깅: 구조화된 데이터 샘플 출력
                logger.info(f"구조화된 데이터 키들: {list(structured_info.keys())}")
                if 'executive_summary' in structured_info:
                    exec_summary = structured_info['executive_summary']
                    logger.info(f"Executive Summary: {exec_summary}")
                    logger.info(f"Executive Summary 키들: {list(exec_summary.keys()) if isinstance(exec_summary, dict) else 'Not a dict'}")
                if 'processing_metadata' in structured_info:
                    metadata = structured_info['processing_metadata']
                    logger.info(f"Processing metadata: {metadata}")
        else:
            logger.error(f"법률안 분석 실패: {result.get('error', 'Unknown error')}")
        
        return jsonify(result)
        
    except ImportError as e:
        error_msg = "법률안 분석에 필요한 모듈을 로드할 수 없습니다."
        if "law" in str(e):
            error_msg += " law.py 모듈이 없거나 손상되었습니다."
        
        logger.error(f"모듈 로드 오류: {str(e)}")
        
        return jsonify({
            'success': False,
            'error': error_msg,
            'details': str(e)
        }), 500
        
    except Exception as e:
        logger.error(f"법률안 분석 오류: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'법률안 분석 중 오류가 발생했습니다: {str(e)}',
            'details': None
        }), 500

@app.route('/analyze-law-structured', methods=['POST'])
def analyze_law_structured():
    """법률안 분석 (구조화된 결과만) 엔드포인트"""
    try:
        # 파일 업로드 확인
        if 'pdf_file' not in request.files:
            return jsonify({'error': 'PDF 파일이 업로드되지 않았습니다.'}), 400
        
        file = request.files['pdf_file']
        
        if file.filename == '':
            return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
        
        # PDF 파일인지 확인
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'PDF 파일만 업로드할 수 있습니다.'}), 400
        
        # 분석 기준일 확인
        analysis_date = request.form.get('analysis_date')
        if not analysis_date:
            return jsonify({'error': '분석 기준일을 입력해주세요.'}), 400
        
        # 날짜 형식 검증 (YYYY-MM-DD)
        try:
            from datetime import datetime
            datetime.strptime(analysis_date, "%Y-%m-%d")
        except ValueError:
            return jsonify({'error': '분석 기준일은 YYYY-MM-DD 형식이어야 합니다.'}), 400
        
        # brief 모드 확인
        brief_mode = request.form.get('brief_mode', 'false').lower() == 'true'
        
        # 파일 크기 확인
        file.seek(0, 2)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > app.config['MAX_CONTENT_LENGTH']:
            return jsonify({'error': '파일 크기가 너무 큽니다. (최대 16MB)'}), 400
        
        logger.info(f"구조화된 법률안 분석 시작: {file.filename}, 기준일: {analysis_date}, Brief: {brief_mode}")
        
        # 법률안 분석 실행
        result = analyze_law_pdf(
            file, 
            analysis_date, 
            brief_mode,
            app.config['OLLAMA_URL'],
            app.config['OLLAMA_MODEL']
        )
        
        if not result['success']:
            logger.error(f"법률안 분석 실패: {result.get('error', 'Unknown error')}")
            return jsonify({
                'success': False,
                'error': result.get('error', 'Unknown error'),
                'structured_analysis': None
            }), 500
        
        # 구조화된 결과만 추출
        structured_analysis = get_structured_analysis(result)
        
        if structured_analysis is None:
            logger.error("구조화된 분석 결과 추출 실패")
            return jsonify({
                'success': False,
                'error': '구조화된 분석 결과를 생성할 수 없습니다.',
                'structured_analysis': None
            }), 500
        
        logger.info(f"구조화된 법률안 분석 완료: {structured_analysis.bill_title}")
        
        # 구조화된 결과만 반환 (원본 텍스트 제외)
        response = {
            'success': True,
            'bill_info': {
                'title': structured_analysis.bill_title,
                'number': structured_analysis.bill_number,
                'date': structured_analysis.bill_date,
                'status': structured_analysis.bill_status,
                'is_expired': structured_analysis.is_expired,
                'analysis_date': structured_analysis.analysis_date,
                'brief_mode': structured_analysis.brief_mode
            },
            'structured_analysis': structured_analysis.to_dict(),
            'metadata': {
                'parsing_success': structured_analysis.processing_metadata.get('parsing_success', False),
                'parsed_sections': structured_analysis.processing_metadata.get('parsed_sections', 0),
                'total_sections': structured_analysis.processing_metadata.get('total_sections', 0),
                'response_format': 'structured_only',
                'api_version': '2.0'
            }
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"구조화된 법률안 분석 오류: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'구조화된 분석 중 오류가 발생했습니다: {str(e)}',
            'structured_analysis': None
        }), 500

# ==================== 에러 핸들러 ====================

@app.errorhandler(413)
def too_large(e):
    """파일 크기 초과 에러 핸들러"""
    return jsonify({'error': '업로드된 파일이 너무 큽니다. (최대 16MB)'}), 413

@app.errorhandler(404)
def not_found(e):
    """404 에러 핸들러"""
    return jsonify({'error': '요청된 페이지를 찾을 수 없습니다.'}), 404

@app.errorhandler(500)
def internal_error(e):
    """500 에러 핸들러"""
    logger.error(f"내부 서버 오류: {str(e)}")
    return jsonify({'error': '내부 서버 오류가 발생했습니다.'}), 500

# ==================== 메인 실행부 ====================

def main():
    """메인 함수 - 애플리케이션 시작점"""
    logger.info("=" * 50)
    logger.info("GPT-OSS 통합 웹 애플리케이션 시작")
    logger.info("=" * 50)
    
    # 설정 정보 출력
    logger.info(f"Host: {app.config['HOST']}")
    logger.info(f"Port: {app.config['PORT']}")
    logger.info(f"Debug: {app.config['DEBUG']}")
    logger.info(f"Ollama URL: {app.config['OLLAMA_URL']}")
    logger.info(f"Ollama Model: {app.config['OLLAMA_MODEL']}")
    logger.info(f"Upload Folder: {app.config['UPLOAD_FOLDER']}")
    
    # Ollama 서버 상태 확인 및 모델 로드
    try:
        response = requests.get(f"http://localhost:11434/api/version", timeout=5)
        if response.status_code == 200:
            logger.info("✅ Ollama 서버 연결 확인됨")
            
            # 모델 미리 로드 (첫 번째 요청 속도 개선)
            logger.info("🔄 모델 로딩 중...")
            try:
                preload_response = requests.post(
                    app.config['OLLAMA_URL'],
                    json={
                        "model": app.config['OLLAMA_MODEL'],
                        "prompt": "안녕하세요",
                        "stream": False,
                        "options": {"num_predict": 1}
                    },
                    timeout=30
                )
                if preload_response.status_code == 200:
                    logger.info("✅ 모델 로딩 완료")
                else:
                    logger.warning("⚠️ 모델 로딩 실패, 첫 번째 요청이 느릴 수 있습니다")
            except:
                logger.warning("⚠️ 모델 미리 로딩 실패, 첫 번째 요청이 느릴 수 있습니다")
        else:
            logger.warning("⚠️ Ollama 서버 응답이 비정상적입니다")
    except:
        logger.warning("⚠️ Ollama 서버에 연결할 수 없습니다. 챗봇 기능이 제한될 수 있습니다.")
    
    # PDF 파싱 라이브러리 상태 확인
    try:
        import PyPDF2, pdfplumber, fitz
        logger.info("✅ PDF 파싱 라이브러리 확인됨")
    except ImportError as e:
        logger.warning(f"⚠️ 일부 PDF 파싱 라이브러리가 누락되었습니다: {e}")
    
    logger.info("🚀 서버 시작 중...")
    logger.info(f"🌐 브라우저에서 http://{app.config['HOST']}:{app.config['PORT']} 에 접속하세요")
    
    # Flask 앱 실행
    try:
        app.run(
            host=app.config['HOST'],
            port=app.config['PORT'],
            debug=app.config['DEBUG'],
            threaded=True
        )
    except KeyboardInterrupt:
        logger.info("📴 사용자에 의해 서버가 중단되었습니다")
    except Exception as e:
        logger.error(f"❌ 서버 실행 오류: {str(e)}")
    finally:
        logger.info("👋 서버 종료")

if __name__ == '__main__':
    main()