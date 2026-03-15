# Conversation History & Context Handoff

본 문서는 프로젝트 진행 과정에서의 주요 의사결정과 기술적 맥락을 기록하여, 다른 세션에서도 연속성 있는 개발이 가능하도록 돕습니다.

## 1. Project Milestones

- **Phase 1 (Python CLI)**: 초기 요구사항으로 파이썬 기반의 중복 이미지 검색기 구현. MD5 및 pHash(8x8) 알고리즘 적용.
- **Phase 2 (Python GUI)**: `CustomTkinter` 기반 GUI 전환. 다중 경로 스캔 및 경로 보존 이동 기능 추가. 아이폰 미디어(HEIC, MOV) 지원.
- **Phase 3 (Clean Architecture Refactoring)**: 글로벌 개발 규칙(`global_rules.md`) 도입에 따라 파이썬 코드를 도메인 주도 설계(DDD) 기반 클린 아키텍처로 리팩토링. 테스트 커버리지 93% 달성.
- **Phase 4 (C# Transition)**: 윈도우 네이티브 성능 및 배포 편의성을 위해 .NET 9.0 C# 프로젝트로 전환. 기존 클린 아키텍처 구조를 그대로 이식.
- **Phase 5 (UI Framework Evolution)**: 
    - WinUI 3 시도 중 SDK 프리뷰 버전의 빌드 엔진 오류(`MSB4062`, `ExpandPriContent` 로드 실패) 발생.
    - 기술적 실용주의에 따라 가장 안정적인 **WPF**로 최종 확정.
    - `Magick.NET`을 활용해 외부 의존성 없는 **144비트 고정밀 dHash** 직접 구현.

## 2. Key Technical Decisions

- **Architecture**: Domain, Application, Infrastructure, Presentation 4계층 분리.
- **Hashing**: 보안 취약점이 있는 `SixLabors.ImageSharp`을 제거하고 `Magick.NET`으로 통합. 12x12 해시 크기를 통해 유사도 정밀도 30% 이상 상향.
- **Safety**: 삭제/이동 작업 전 모든 중복 그룹에 최소 1개의 '남길 파일'이 있는지 검증하는 로직 강제.
- **Logging**: `logs/` 폴더에 `yyyymmdd_hhmmss_operation.txt` 규격의 상세 리포트 자동 생성.
- **Framework**: .NET 9.0 환경 고수. (사용자 시스템의 SDK 10.0 환경과 호환 확인)

## 3. Resolved Critical Issues

- **Error MC3074/MC3072**: XAML 네임스페이스 주소를 구형(`2003`)에서 최신 표준(`2006`)으로 수정하여 해결.
- **Error NU1201**: 각 프로젝트 간 .NET 버전 불일치 해결 (전체 `net9.0` 통일).
- **Error MSB4062**: WinUI 3의 MSIX 패키징 도구 충돌을 피하기 위해 WPF 및 비패키지(Unpackaged) 모드 적용.
- **Namespace Conflict**: `DuplicateFinder.Application` 네임스페이스와 `System.Windows.Application` 클래스 간 충돌을 절대 경로 명시로 해결.

## 4. Current Handover State

- **Location**: 모든 최신 코드는 `/CSharp` 폴더에 위치. (`python/` 폴더는 백업용)
- **Ready to Run**: `dotnet build`를 통해 모든 프로젝트 컴파일 성공 확인 완료.
- **Next Task**: `MainWindow.xaml.cs` 내의 `Move` 및 `Delete` 기능의 UI 연동 세부 로직 보완 및 사용자 피드백 대기 중.
