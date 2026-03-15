# Duplicate Image Finder (Clean V2)

사용자 PC 내 중복된 이미지 및 동영상 파일을 찾아 정리하는 고성능 데스크톱 애플리케이션입니다. 144비트 고정밀 시각적 유사도 분석을 지원합니다.

## 🚀 주요 특징
- **다중 경로 스캔**: 여러 드라이브/폴더를 동시에 분석.
- **고정밀 감지**: 100% 일치(MD5) 및 144비트 dHash 기반 유사 이미지 감지.
- **아이폰 미디어 지원**: HEIC 사진 및 MOV 동영상 완벽 지원.
- **경로 보존 정리**: 중복 파일을 옮길 때 원래의 폴더 구조를 유지.
- **안전한 설계**: 클린 아키텍처 적용 및 원본 유실 방지 검증 로직 내장.

## 📁 프로젝트 구조
- **/CSharp**: .NET 9.0 기반 메인 애플리케이션 (WPF + Magick.NET)
- **/python**: 파이썬 기반 레거시 프로토타입 및 라이브러리 로직
- **/docs**: 요구사항 명세(PRD), 기술 설계서(Design), 개발 이력(Chats)

## 🛠 설치 및 실행

### C# 버전 (권장)
1. `.NET 9.0 SDK`를 설치합니다.
2. `CSharp/DuplicateFinder.sln`을 Visual Studio에서 엽니다.
3. 빌드 후 실행합니다.

### Python 버전
1. `python/requirements.txt` 의존성을 설치합니다.
2. `python -m src.presentation.gui` 명령어로 실행합니다.

## 📄 문서
상세한 내용은 [docs/](./docs/) 폴더의 문서를 참조하세요.
- [제품 요구사항 (PRD)](./docs/prd.md)
- [기술 설계서 (Design)](./docs/design.md)
- [개발 과정 기록 (Chats)](./docs/chats.md)

## ⚖️ License
[MIT License](LICENSE)
