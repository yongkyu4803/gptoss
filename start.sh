#!/bin/bash

echo "🚀 GPT-OSS 통합 웹 애플리케이션 시작 스크립트"
echo "=================================================="

# 가상환경 확인 및 활성화
if [ -d "venv" ]; then
    echo "📦 가상환경 활성화 중..."
    source venv/bin/activate
    echo "✅ 가상환경 활성화됨"
else
    echo "⚠️  가상환경이 없습니다. 시스템 Python을 사용합니다."
fi

# 의존성 설치 확인
echo "📋 의존성 확인 중..."
if ! python3 -c "import flask, requests" 2>/dev/null; then
    echo "❌ Flask 또는 requests가 설치되지 않았습니다."
    echo "💡 pip install -r requirements.txt 를 실행하세요."
    exit 1
fi

# Ollama 서버 상태 확인
echo "🤖 Ollama 서버 상태 확인 중..."
if curl -s http://localhost:11434/api/version >/dev/null; then
    echo "✅ Ollama 서버 실행 중"
else
    echo "⚠️  Ollama 서버가 실행되지 않았습니다."
    echo "💡 다른 터미널에서 'ollama serve'를 실행하세요."
fi

# 애플리케이션 실행
echo ""
echo "🌐 웹 애플리케이션 실행 중..."
echo "🔗 브라우저에서 http://localhost:5000 에 접속하세요"
echo ""
echo "🛑 종료하려면 Ctrl+C를 누르세요"
echo ""

python3 app.py