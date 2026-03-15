# Technical Design Document: Duplicate Image Finder

## 1. Architectural Overview
본 프로젝트는 **클린 아키텍처(Clean Architecture)** 및 **SOLID 원칙**을 기반으로 설계되었습니다. 모든 의존성은 외부에서 내부(Domain)로 향하며, 각 계층은 인터페이스를 통해 결합도를 낮춥니다.

### 1.1 Layers
- **Domain Layer**: 비즈니스의 핵심 규칙과 데이터 모델을 정의합니다. 외부 프레임워크나 라이브러리에 의존하지 않습니다.
- **Application Layer**: 사용자 인터페이스로부터 전달받은 명령을 조율하는 Use Case 계층입니다. 인프라 계층의 기능을 추상화된 인터페이스로 사용합니다.
- **Infrastructure Layer**: 파일 시스템 접근, 이미지 프로세싱(Magick.NET), 로깅 등 실제 운영체제 및 라이브러리와 연동되는 세부 구현을 담당합니다.
- **Presentation Layer (WPF)**: 사용자에게 정보를 표시하고 입력을 받는 UI 계층입니다. MVVM 패턴 지향적인 비하인드 코드를 통해 Use Case를 호출합니다.

## 2. Component Design

### 2.1 Domain Models
- `MediaFile`: 파일의 절대 경로, 루트 경로, 상대 경로 정보를 유지하는 불변(Immutable) 레코드입니다.
- `DuplicateGroup`: 동일한 해시를 공유하는 `MediaFile` 리스트를 관리하며, 경로 기반의 '원본 선정 우선순위' 로직을 내장합니다.

### 2.2 Use Case Pattern
- `ScanMediaUseCase`: 다중 경로에서 파일을 수집하고, 주입된 `IHashingStrategy`를 사용하여 중복 그룹을 생성합니다.
- `OrganizeMediaUseCase`: 중복된 파일을 안전하게 이동하거나 삭제하는 트랜잭션 성격의 로직을 담당합니다.

## 3. Technical Implementation Details

### 3.1 High-Precision Similarity Detection (dHash)
- **Algorithm**: Difference Hash (dHash) 방식을 직접 구현하였습니다.
- **Resolution**: 13x12 픽셀로 리사이징 후 인접 픽셀 간 밝기를 비교하여 **144비트(12x12)** 해시를 생성합니다.
- **Precision**: 표준 64비트 방식보다 약 2배 이상의 정밀도를 가지며, 미세하게 표정이 다른 연속 촬영 사진 등을 효과적으로 구분합니다.

### 3.2 Concurrency & Cancellation
- **Async/Await**: 대량의 이미지 파일 I/O 및 CPU 집중적인 해시 계산 작업 중 UI 프리징을 방지하기 위해 전체 계층에 비동기 프로그래밍 모델을 적용했습니다.
- **CancellationToken**: `CancellationTokenSource`를 통해 스캔 도중 사용자가 중단 요청을 할 경우, 하위 Use Case와 Hashing Strategy가 즉시 작업을 멈추고 리소스를 해제하도록 설계되었습니다.

## 4. Cross-Cutting Concerns

### 4.1 Logging System
- `ILoggerService` 인터페이스를 통해 구현을 추상화했습니다.
- `FileLoggerService`는 작업별로 타임스탬프 기반의 독립된 요약 리포트를 `logs/` 폴더에 생성합니다.

### 4.2 Error Handling Strategy
- 인프라 계층(파일 시스템, 이미지 로드)에서 발생하는 예외는 상위 계층으로 전파되거나 안전하게 캐치되어 `StatusTextBlock`을 통해 사용자에게 에러 메시지로 표시됩니다.
- 삭제/이동 전 **Validation** 단계를 거쳐 모든 중복 그룹에 최소 1개의 파일이 남는지 검증합니다.
