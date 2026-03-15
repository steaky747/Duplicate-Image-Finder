# Product Requirements Document (PRD): Duplicate Image Finder (C# V2)

## 1. Project Overview
본 프로젝트는 사용자 PC 내에 산재한 중복 이미지 및 동영상 파일을 효율적으로 찾아내고 정리하기 위한 **.NET 9.0 기반 GUI 데스크톱 애플리케이션**입니다. 단순한 파일 내용 일치뿐만 아니라 고정밀 유사성 분석을 지원하며, 클린 아키텍처를 적용하여 높은 안정성과 확장성을 보장합니다.

## 2. Target Audience
- 대량의 사진 및 동영상 데이터를 보유하고 있어 수동 정리가 어려운 사용자.
- 중복 파일을 정리할 때 원래의 경로 구조를 보존하여 안전하게 관리하고 싶은 사용자.
- 최신 윈도우 환경에서 빠른 분석 성능을 원하는 사용자.

## 3. Key Features

### 3.1 Graphical User Interface (WPF)
- **Fluent Layout**: 다크 테마가 적용된 현대적이고 직관적인 UI.
- **Resizable Sidebar**: `GridSplitter`를 적용하여 사용자가 마우스 드래그로 왼쪽 스캔 경로 영역의 너비를 자유롭게 조절 가능.
- **Live Progress & Feedback**: 
  - 스캔 중 진행 상황을 백분율(%)과 상태 메시지로 실시간 표시.
  - **Start/Stop Toggle**: 스캔 도중 빨간색 'Stop Scan' 버튼으로 전환되어 언제든 안전하게 작업 취소 가능.
- **Interactive Results**: 탐색된 중복 그룹을 시각적으로 확인하고, 파일 클릭 시 시스템 기본 뷰어로 즉시 미리보기 가능.

### 3.2 Advanced Detection & Analysis
- **Broad Format Support**: 
  - 사진: JPG, PNG, WebP, BMP, GIF, TIFF, **HEIC/HEIF (iPhone)**
  - 동영상: **MOV, MP4**, M4V, AVI, MKV
- **Dual Detection Mode**:
  - **Exact Mode (MD5)**: 바이트 단위 100% 일치 감지.
  - **Perceptual Mode (dHash)**: 시각적으로 매우 흡사한 이미지 감지.
    - **Custom High-Precision (144-bit)**: `Magick.NET`을 활용해 직접 구현한 12x12 해시 방식을 통해 오탐지율을 획기적으로 낮춤.
- **Asynchronous Execution**: `async/await` 및 `Task.Run`을 활용하여 대량 파일 처리 시에도 UI 응답성 유지.

### 3.3 Smart Organization & Safety
- **Path-Preserving Move**: 중복 파일을 옮길 때 원래 어느 드라이브/폴더에 있었는지 알 수 있도록 `target/원본_루트_이름/상대_경로/파일명` 구조를 그대로 복제하여 이동.
- **Selection Safety**: 각 중복 그룹마다 최소 1개의 파일이 '남길 파일(KEEP)'로 체크되어 있어야만 정리 작업이 진행되도록 강제하여 데이터 유실 방지.
- **Auto Cleanup**: 이동/삭제 작업 완료 후 결과 목록을 자동으로 정리하여 중복 작업 방지.

### 3.4 Detailed Logging
- **Automatic Summary**: 모든 Scan, Move, Delete 작업 완료 후 `logs/` 폴더 내에 요약 리포트 자동 생성.
- **Naming Convention**: `yyyymmdd_hhmmss_operation.txt` 형식을 준수하여 시간순 추적 용이.

## 4. Technical Specifications

### 4.1 Implementation Stack
- **Language**: C# 13 / .NET 9.0
- **UI Framework**: WPF (Windows Presentation Foundation)
- **Architecture**: Clean Architecture (Domain, Application, Infrastructure, Presentation)
- **Key Libraries**:
  - `Magick.NET-Q16-AnyCPU (14.10.4)`: 이미지 처리 및 고정밀 dHash 계산.
  - `xUnit`, `Moq`: 단위 테스트 및 검증.

## 5. Project Structure (CSharp)
- **DuplicateFinder.Domain**: 핵심 엔티티 및 Null-Safety가 강화된 모델.
- **DuplicateFinder.Application**: 인터페이스 및 유스케이스 (취소 토큰 지원 비동기 로직).
- **DuplicateFinder.Infrastructure**: 파일 시스템, 해싱 알고리즘, 파일 로깅의 구체적 구현.
- **DuplicateFinder.Presentation**: 사용자와 상호작용하는 UI 및 상태 관리.
- **DuplicateFinder.Tests**: 비즈니스 로직에 대한 단위 테스트 (90% 이상 커버리지).
