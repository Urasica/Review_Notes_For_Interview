import os

# 앱 기본 설정
APP_NAME = "InterviewPrep"
DATA_FILE = "interview_data.json"
NOISE_THRESHOLD = 80

# 색상 팔레트
COLORS = {
    'bg': '#FDFCF0',          # 메인 배경
    'card_bg': '#FFFFFF',     # 카드 배경
    'btn_primary': '#B5EAD7', # 민트 (주요 버튼)
    'btn_secondary': '#C7CEEA', # 연한 보라
    'btn_accent': '#FFB7B2',  # 연한 빨강 (삭제/중지)
    'btn_reset': '#FFE5B4',   # 살구색 (초기화)
    'btn_record': '#FFDAC1',  # 연한 주황 (녹음 대기)
    'btn_recording': '#FF9AA2', # 진한 빨강 (녹음 중)
    'text': '#555555',
    'highlight': '#E2F0CB'
}