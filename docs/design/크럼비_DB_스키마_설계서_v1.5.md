# 크럼비 DB 스키마 설계서

작성일 2026.12.21 · AIO 2기 2팀 팀 헬퍼

## 1. 문서 정보

이 문서는 크럼비의 **테이블 관계, 무결성 제약, 저장과 삭제 기준**을 정의한다. 컬럼별 기본값, 인덱스와 제약식은 **테이블 정의서**에서 확인한다.

| 항목 | 내용 |
| --- | --- |
| 프로젝트 | 크럼비(Crumbie) — AI 기반 반려동물 성장·건강 기록 관리 서비스 |
| 팀 | AIO 2기 2팀 · 팀 헬퍼 |
| 버전 | v1.5 (임시) · 4차 교정. v1.4.1의 앨범 즉시 내려받기와 실시간 음성 인식 변경을 유지하고 물리 관계와 삭제 책임을 보완 |
| DBMS | PostgreSQL 16 + pgvector |
| 기준 문서 | [프로젝트 기획서 v3.0.6](../planning/크럼비_팀헬퍼_프로젝트기획서_요구사항포함.md), [알림 및 일정 관리 정책 v3.0.6](../planning/알림%20및%20일정%20관리%20정책.md). 정책이 다르면 기획서를 따른다 |
| 설계 범위 | P0·P1 전체, P2는 컬럼과 테이블만 미리 준비, P3은 확장 방법만 기술 |
| 테이블 수 | 33개 (P0 29, P1 2, P2 준비 2) |

**함께 보는 문서**

| 문서 | 이 문서와의 관계 |
| --- | --- |
| [테이블 정의서(스프레드시트)](크럼비_테이블_정의서.xlsx) | 테이블 목록, 컬럼, 제약·인덱스, 관계, JSONB 구조, 요구사항 추적 |
| [API 설계서](크럼비_API_설계서_v1.4.md) | 설계한 API 81개의 등록 현황과 호출 흐름 |
| [시스템 아키텍처](시스템_아키텍처.md) | 서버 구성, 배포, 자동 복구 |
| [설계 SQL](crumbie_schema_v1.4.sql) · [마이그레이션 0002](../../backend/migrations/versions/0002_db_design_v1_5.py) | 파일명 v1.4는 기존 참조용이다. SQL 본문은 설계 v1.5의 최종 구조이며 [초기 스키마](../../backend/migrations/versions/0001_initial_schema.sql)에 0002를 적용한 결과와 대조한다 |

**대조 기준** · 2026.12.21 `25d3716`의 설계 SQL 기준으로 테이블 33개, 컬럼 349개, 외래 키 58개를 정리했다. 배포 DB의 적용 여부는 별도 확인이 필요하다. 기획서 11장의 P0·P1 기능 71개는 테이블 정의서 ‘요구사항 추적’에서 FR 번호로 찾고, 데이터 보호와 중복 방지 등의 NFR은 8~11장에서 확인한다. [API 명세서](크럼비_API_명세서.xlsx)의 ‘비기능 검증 기준’은 NFR 44개를 API·DB 및 화면·운영 검토 위치와 연결한다.

## 2. 한눈에 보기

보호자가 보낸 글·사진·확인한 음성 전사문과 진료 정보에서 **활동, 건강, 일정 기록**을 만들고, 이를 통합 피드·캘린더·통계·건강관리 화면에 보여준다. 위험 음식과 일반 질병 질문에는 개인 기록과 분리된 **검수한 지식 자료(RAG)**로 답한다.

### 반드시 지킬 원칙 9가지

8장에서는 DB 제약이 보장하는 조건과 API 서버·백그라운드 작업자가 확인할 조건을 구분한다.

1. **활동 통계는 `activities`만 센다.** 진료 승인·직접 입력 시 같은 방문의 활동에 연결하거나 활동을 한 건 만들어 방문당 1회로 센다. 문서 업로드, 일정 완료, 사진 수는 횟수를 늘리지 않는다.
2. **활동, 건강 메모, 진료 기록은 서로 다른 테이블이다.** "병원 다녀왔어"는 활동, "기침했어"는 건강 메모, 승인한 진단서는 진료 기록이다.
3. **글로 남긴 명확한 기록은 바로 저장하고, 진료 문서와 상황이 섞인 사진은 확인한 뒤 저장한다.**
4. **모르는 값은 비워 둔다.** NULL은 '미기록'이며 '없음'이나 0회와 다르다.
5. **진료 이미지는 처리 후 폐기하며 음성 원본은 서버를 거치지 않는다.** 종료 행의 경로·초안·시각은 DB가 검사한다. 실제 파일의 삭제 여부는 9.2절에 따라 확인한다.
6. **사진만으로 활동을 만들지 않는다.** 혼합·불확실한 묶음은 그룹 확인 전까지 게시물과 활동의 연결을 보류한다. 확정 후에는 사진의 추정값을 지운다. 명확한 단일 그룹은 확인 없이 저장한다.
7. **활동 1번은 횟수 1회이다.** 사진이 10장이어도, 게시물을 여러 개로 나눠도 `activities`는 1행이다.
8. **대화를 지워도 기록은 남고, 계정을 지우면 모두 사라진다.**
9. **개인 기록과 RAG 지식은 스키마를 나눈다.** 지식 자료에는 개인 정보를 넣지 않는다.

## 3. 데이터 접근 경로

```mermaid
flowchart TD
    U["보호자 브라우저"] -->|HTTPS| F["Next.js"]
    F -->|"/api/v1"| A["FastAPI · 소유자 확인"]
    A -->|조회·저장| P[("PostgreSQL 16")]
    A -->|작업 등록| J["jobs"]
    J -->|작업 조회| W["백그라운드 작업자"]
    W -->|결과 기록| P
```

`jobs`는 같은 DB의 작업 테이블이다. API 서버는 요청을 처리하고 작업자는 사진 검수, 진료 문서 처리, 앨범 생성과 메일 발송을 맡는다.

| 저장 위치 | 저장 대상 | 접근 방식 |
| --- | --- | --- |
| `public` · 31개 | 계정, 개인 기록, 작업 상태 | 서버 계정으로 조회·변경 |
| `knowledge` · 2개 | RAG 자료와 pgvector 임베딩 | 서버는 조회만 가능. 전용 계정으로 적재 |
| 파일 저장소 | 사진·썸네일, 임시 앨범 PDF와 진료 이미지 | API 서버와 작업자가 접근. 로컬 볼륨 사용, 운영 S3 예정 |

외부 서비스(OpenAI, 카카오·구글 로그인, Gmail SMTP)와 배포 구성은 [시스템 아키텍처](시스템_아키텍처.md)를 참조한다.

## 4. 데이터 흐름

명확한 글은 메시지 처리 시 저장한다. 사진 묶음은 검수와 메시지 연결 후 처리하며, 문서에서 추출한 초안은 승인 시 진료 기록이 된다. 직접 입력은 초안 승인 없이 끝난다.

| 입력 | 처리 경로 | 저장·조회 대상 |
| --- | --- | --- |
| 글·음성으로 기록 | API-025에서 의도와 사실 추출 | `messages`, `activities`, `health_notes`, `weight_measurements` |
| 사진 1~10장과 선택한 글 | API-032 업로드 → API-025 연결 → 2장씩 검수 → 필요 시 API-093 확인 | `upload_batches`, `photos`, `feed_posts`. 글로 확인된 활동만 집계 |
| 진료 문서 | 가림·동의 후 API-052 → 위험 해소 후 추출 → API-055 승인 | `temp_documents`에서 `medical_visits`로 확정. 같은 방문은 기존 활동에 연결 |
| 진료 직접 입력 | 처음부터 또는 전송 보류 후 API-095로 저장. 추가 외부 전송 없음 | `medical_visits`, `activities`. 같은 방문은 한 번만 집계 |
| 반복 일정 | API-025로 반복 규칙을 회차로 변환 | `schedules`, `schedule_occurrences`. 알림은 `notifications`, `outbound_emails` |
| 음식·질병 질문 | API-025와 RAG로 동일 종의 검수 자료만 검색 | `knowledge_chunks` 조회, `guidance_events`에 안내 이력 저장 |

사진 수·문서 업로드·일정 완료는 활동 횟수를 늘리지 않는다. 캘린더는 `schedule_occurrences`에서, 활동 통계는 `activities`에서 읽는다. 호출 순서는 API 설계서 7장에 있다.

## 5. 영역 구성

테이블 33개를 아래 7개 영역으로 나눴다. 영역 번호는 부록 A와 같다. 반려동물별 기록은 `pets`에 연결하고, 인증·알림 설정 등은 회원 단위로 관리한다.

| 부록 · 영역 | 테이블명 |
| --- | --- |
| A.1 · 계정·인증 | `users` · `auth_identities` · `auth_sessions` · `notification_settings` · `email_verifications` · `pets` · `pet_members` · `pet_invitations` · `idempotency_keys` |
| A.2 · 챗봇 | `conversations` · `messages` · `message_attachments` · `photo_search_states` |
| A.3 · 통합 피드·활동 | `activities` · `feed_posts` · `upload_batches` · `photos` · `feed_post_tags` |
| A.4 · 건강관리 | `health_profiles` · `weight_measurements` · `health_notes` · `medical_visits` · `temp_documents` |
| A.5 · 앨범(P1) | `albums` |
| A.6 · 일정·알림 | `schedules` · `schedule_occurrences` · `notifications` · `outbound_emails` |
| A.7 · 지식(RAG)·운영 | `knowledge_documents` · `knowledge_chunks` · `guidance_events` · `jobs` · `ai_usage_logs` |

| 영역 | 테이블 | 핵심 관계 |
| --- | --- | --- |
| 계정·인증 | 9개 (P2 준비 2개 포함) | 회원 1명에 로그인 수단 1개, 반려동물 1마리(`uq_pets_user_id`) |
| 챗봇 | 4개 | 메시지가 활동·건강 메모·몸무게·일정을 만들고, 대화를 지워도 기록은 남는다 |
| 통합 피드·활동 | 5개 | 게시물 여러 개가 활동 1건을 가리킬 수 있다. 통계는 `activities`만 센다 |
| 건강관리 | 5개 | 승인한 진료 기록(`medical_visits`)은 같은 방문의 병원 활동에 연결된다 |
| 일정·알림 | 4개 | 일정은 회차로 펼쳐지고, 완료한 회차는 활동에 연결만 하며 횟수를 늘리지 않는다 |
| 앨범(P1) | 1개 | 저장된 게시물로 쪽을 구성하고, 확정하면 PDF를 바로 내려받게 한 뒤 지운다 |
| 지식(RAG)·운영 | 5개 | 지식 문서·조각은 `knowledge` 스키마, 안내 이력·작업·AI 사용 기록은 `public` |

### 5.1 주요 관계

회원이 등록한 반려동물을 기준으로 기록을 찾는다. 활동과 게시물을 분리해 하나의 산책에 여러 게시물을 연결할 수 있다.

```mermaid
erDiagram
    users ||--o| pets : "등록"
    pets ||--o{ conversations : "대화"
    pets ||--o{ activities : "활동"
    conversations ||--o{ messages : "메시지"
    activities |o--o{ feed_posts : "관련 게시물"
    activities |o--o{ medical_visits : "병원 방문"
```

부록 A에서 영역별 그림과 58개 외래 키의 연결 컬럼을 확인할 수 있다. `jobs`와 `ai_usage_logs`는 외래 키가 없다.

- 게시물 1건에는 사진 **0~10장**이 연결된다. 글만 있는 게시물도 가능하고, 검수 중인 사진은 아직 게시물이 없다. 최대 장수는 8장의 순번 제약으로 보장한다.
- 임시 문서 1건은 진료 기록을 최대 1건 참조한다. `temp_documents.medical_visit_id`가 NULL을 허용하고 UNIQUE 제약은 없으므로 진료 기록에서 보면 임시 문서 0~여러 건을 허용한다. 한 번의 승인으로 한 건만 만드는 동작은 서버에서 제어한다.

## 6. 공통 설계 규칙

모든 테이블은 아래 규칙을 따른다. 시트의 컬럼 정의도 이 규칙을 전제로 읽는다.

| 항목 | 규칙 | 이유 |
| --- | --- | --- |
| 이름 | 소문자 snake\_case. 테이블은 복수형(`photos`), FK는 `대상_id`(`photo_id`) | API JSON 필드명과 같아 변환이 필요 없다 |
| 기본 키 | 단일 `id`는 앱이 UUID v7로 생성한다. 알림 설정·건강 프로필·사진 검색 상태는 부모 ID를 쓴다. `pet_members`, `idempotency_keys`, `feed_post_tags`는 복합 기본 키를 쓴다 | 생성 시각 순 정렬과 부모별 중복 제한 |
| 시각 | `timestamptz`, UTC로 저장하고 화면에서 한국 시각으로 바꾼다 | 서버 위치가 바뀌어도 어긋나지 않는다 |
| 날짜만 있는 값 | `date`. '오늘', '지난주'는 Asia/Seoul 기준으로 계산해 저장 | UTC로 바꾸면 하루 밀릴 수 있다 |
| 일정 시각 | `date`와 `time`으로 나눠 한국 시각 그대로 저장 | 시각 없는 일정과 매월 반복을 정확히 표현 |
| 상태·유형 값 | `varchar` + `CHECK`, 영문 소문자 | 값 추가가 쉽고 잘못된 값은 DB가 막는다 |
| NULL | '미기록' 또는 '해당 없음'일 때만 허용 | 미기록을 0으로 오해하지 않게 한다(NFR-018) |
| 생성·수정 일시 | 생성 시각은 `created_at`, `pet_members`는 `joined_at`을 사용한다. `updated_at`이 있는 테이블은 DB 트리거가 수정 시각을 갱신한다 | 갱신 누락 방지 |
| 삭제 | 실제로 지운다(소프트 삭제 없음). 연결된 행은 9장을 따른다 | 탈퇴 시 전체 삭제(FR-009)를 단순하게 지킨다 |
| JSONB | 한꺼번에 읽고 쓰는 값에 사용한다. 11개 컬럼의 용도와 예시는 테이블 정의서 ‘JSONB 구조’에 있다. 작업 종류와 API별로 형태가 달라질 수 있다 | 검색·집계하는 값은 별도 컬럼으로 구분 |

### 기록의 주인 표시

- 기록 테이블은 `user_id`와 `pet_id`를 함께 가진다. 조인 없이 주인을 확인하기 위해서이다.
- 두 값은 `(pet_id, user_id) → pets(id, user_id)` 복합 FK로 묶는다. 다른 회원의 반려동물에 기록을 붙이는 일을 DB가 막는다(NFR-001).
- 반려동물별 기록에 있는 `user_id`는 소유자를 가리키고, 실제로 기록한 사람은 `created_by`에 둔다. P2에서 가족이 기록해도 같은 제약을 쓴다.
- 메시지, 태그, 일정 회차처럼 부모가 정해진 테이블은 부모를 통해 주인을 확인한다.
- 계정당 한 마리인 현재도 직접 또는 부모를 통해 `pet_id`를 찾을 수 있다. P3의 다중 반려동물 연결은 12.1절에서 다룬다.

## 7. 상태 변화

처리 단계는 아래 상태 컬럼에 기록한다. 화살표는 주요 전이 방향이며 대괄호 안 단계는 필요할 때만 거친다. 허용 상태값은 DB 제약, 전이 조건과 처리 순서는 서버가 검사한다.

| 대상 | 흐름 | 규칙 |
| --- | --- | --- |
| `upload_batches.status` | `reviewing` → [`awaiting_confirmation`] → `completed`. 처리 중 취소 시 `cancelled` | 검수 완료와 메시지 연결이 모두 필요하다. 현 구현은 모든 사진이 통과하고 그룹 하나가 명확하면 바로 저장한다. 그 외에는 확인을 기다린다. 취소 시 사진을 삭제한다 |
| `photos.review_status` | `pending` → `passed`, `needs_check` 또는 `failed` | 검수 실패도 사진을 유지한다. 보호자가 그룹을 확인하면 `needs_check`·`failed`인 사진도 `passed`로 저장한다 |
| `temp_documents.status` (추출) | `uploaded` → `needs_confirmation` 또는 `review`. 재검사 시 `processing`을 거쳐 재판정 | 동의가 유효하고 위험이 해소된 가린 이미지만 외부로 보낸다. 위험이 남으면 추가 가림·재촬영·직접 입력을 선택한다 |
| `temp_documents.status` (저장) | `review` → `completed` 또는 열린 문서에서 직접 입력 후 `completed` | 추출 승인(API-055)은 `extracted`, 직접 입력(API-095)은 `manual`이다. 처음부터 문서 없이 직접 입력하면 임시 문서 행이 없다 |
| `temp_documents.status` (중단) | 처리 중 → `cancelled`, `failed` 또는 `expired` | 종료 시 경로와 초안을 비운다. 추출 최종 실패의 파일 삭제 작업은 별도로 완료 여부를 확인한다(9.2절) |
| `albums.status` (P1) | preparing → review → rendering → completed | 실패하면 failed이고 만들던 파일을 지운다. PDF 만들기에 실패했으면 다시 rendering으로 갈 수 있다. 내려받거나 취소하면 파일과 행을 지우며 되살리지 않는다 |
| `schedule_occurrences.status` | planned ↔ done, planned ↔ skipped | 예정으로 되돌리면 연결한 활동도 해제 |
| `outbound_emails.status` | pending → sent, failed, cancelled | 처음 실패하면 15분 뒤 1번만 재시도, 또 실패하면 failed로 끝내고 운영 담당자에게 알림 |
| `conversations.state` | idle ↔ awaiting\_clarification | 답을 받거나 다른 이야기를 하면 idle로 돌아간다 |

## 8. 업무 규칙과 보장 방법

아래 표는 **DB 제약으로 제한하는 값**과 **서버에서 확인해야 할 동작**을 구분한다. 설계 단계의 규칙도 포함하므로 구현 범위는 API 명세서의 등록 여부와 함께 본다. 제약 이름은 테이블 정의서 ‘제약·인덱스’에서 찾을 수 있다.

| 영역 | 규칙 | 보장 | 방법 | 요구사항 |
| --- | --- | --- | --- | --- |
| 계정 | 계정당 반려동물 1마리 | DB | `uq_pets_user_id` | FR-004 |
| 계정 | 반려동물 삭제 후 재등록 차단 | 서버 | `users.pet_registered_at`에 값이 있으면 거절 | NFR-015 |
| 계정 | 이메일이 같아도 카카오와 구글은 별도 회원 | DB + 서버 | 검증한 제공자와 `provider_user_id`로 식별한다. 이메일은 없어도 된다. `uq_auth_identities_user_id`로 추가 연결을 제한한다 | FR-001, FR-005, FR-006 |
| 계정 | 소셜 계정 1개는 한 회원에게만 | DB | `uq_auth_identities_provider_user` | FR-001, FR-002 |
| 계정 | 다른 회원의 기록 접근 차단 | DB + 서버 | 복합 FK로 잘못된 연결을 막고, 조회·수정은 서버가 `user_id` 검사 | NFR-001, NFR-004 |
| 공통 | 같은 저장 요청을 재전송해도 기록은 1건 | DB + 서버 | `idempotency_keys` PK와 요청 내용 비교, 최초 성공 응답 재사용. `uq_activities_source_item`, `uq_health_notes_source_item`으로 원본별 중복도 제한 | FR-043, NFR-013 |
| 피드 | 묶음·게시물마다 사진 최대 10장 | DB + 서버 | `ck_photos_batch_position`·`ck_photos_position`은 1~10, `uq_photos_batch_position`·`uq_photos_post_position`은 순번 중복을 제한한다. `ck_photos_post_position`은 게시물과 순번을 함께 채우게 한다. 서버는 업로드 수량을 검사한다 | FR-035 |
| 피드 | 빈 게시물 금지 | 서버 | 사진이 0장이면 글이 있어야 저장. 사진을 지울 때도 같은 규칙 | FR-028, NFR-019 |
| 피드 | 사진 검수는 2장씩, 원본은 한 번만 전송 | 서버 | 올린 순서대로 2장씩 `jobs`에 넣고, 전체 비교는 `photos.analysis` 요약만 사용 | FR-030, FR-035, NFR-044 |
| 피드 | 확인이 필요한 사진은 확정 연결 0건 | DB + 서버 | 확인 대기 중에는 `photos.post_id`가 NULL이다. API-093으로 확정할 때 요약을 비운다. `ck_photos_analysis`는 게시물에 연결된 사진의 `analysis`를 NULL로 제한한다. 명확한 단일 그룹 자동 저장은 NFR-017 예외다 | FR-036, NFR-016, NFR-017 |
| 피드 | 같은 활동을 여러 게시물로 나눠도 1회 | DB + 서버 | 같은 `activity_key`별로 활동을 한 번 만들고 여러 `feed_posts.activity_id`가 참조한다. 통계는 `activities`만 센다 | FR-043, FR-046 |
| 피드 | 게시물 날짜와 활동 날짜는 따로 바꿈 | 서버 | 연결된 활동이 있으면 함께 바꿀지 확인, 고르지 않으면 거절 | FR-033 |
| 앨범 | 앨범 결과물을 보관하지 않음(P1) | DB + 서버 | `ck_albums_completed`는 상태와 경로·완료 시각을 검사한다. 전송 완료·실패·취소에 따른 실제 삭제는 서버와 `file_delete` 작업이 맡는다 | FR-060, FR-063 |
| 건강 | 같은 방문은 글과 문서가 함께 있어도 1회 | DB + 서버 | 승인·직접 입력 시 `medical_visits.activity_id`를 채우고, 후보가 있으면 보호자가 같은 방문인지 고름 | FR-052, FR-057, FR-069 |
| 건강 | 승인 전 문서·일정 완료로 횟수가 늘지 않음 | 서버 | 추출은 승인 시에만 반영한다. 직접 입력은 별도 저장 경로다. 일정 완료로 활동을 만들지 않는다 | FR-067, FR-069 |
| 건강 | 미기록과 0회 구분 | 서버 | 기간에 활동이 하나도 없으면 '기록 없음', 다른 활동만 있으면 해당 유형은 0회 | FR-069 |
| 건강 | 몸무게는 하루 1건 | DB + 서버 | `uq_weight_measurements_pet_day`. 같은 날 입력하면 값을 교체 | FR-050 |
| 건강 | 승인하지 않은 진료 내용은 기록이 아님 | DB + 서버 | 초안은 `temp_documents`에만. `medical_visits`는 승인·직접 입력 API에서만 생성 | FR-052, NFR-017 |
| 건강 | 동의와 검사 없이 문서를 외부로 보내지 않음 | 서버 | `consented_at`이 있고 남은 개인정보 위험이 없을 때만 가린 이미지 전송 | FR-048, NFR-007, NFR-008 |
| 건강 | 진료 원본과 가린 이미지 폐기 | DB + 서버 | `ck_temp_documents_disposed`는 종료 행의 경로·초안·시각을 검사한다. 파일 삭제와 재시도 결과는 저장소와 작업 이력으로 확인한다(9.2절) | FR-023, NFR-007 |
| 알림 | 확인되지 않은 주소로 메일을 보내지 않음 | DB + 서버 | `ck_notification_settings_verified`, 발송 직전 재확인 | FR-070, NFR-025 |
| 알림 | 같은 알림·메일 중복 금지 | DB + 서버 | 서버가 중복 판단 값을 정하고 `uq_notifications_dedupe`, `uq_outbound_emails_bundle`로 중복을 막는다 | NFR-025 |
| 알림 | 메일 재시도 1회 | DB + 서버 | `ck_outbound_emails_attempts`는 횟수를 0~2로 제한한다. 최초 발송·재시도 간격·최종 실패 통보는 작업자가 처리하고 `operator_notified_at`으로 확인한다 | FR-070, NFR-025 |
| 알림 | 산책 일정은 알림을 보내지 않음 | 서버 | `schedule_type`이 walk이면 `remind_at`을 비움 | 알림 정책 1장 |
| RAG | 같은 섭취 사건의 경고는 1번 | DB + 서버 | 서버가 사건을 구분하고 `uq_guidance_events_dedupe`로 중복을 제한한다 | NFR-024 |
| RAG | 검수된 자료만 답변에 사용 | DB + 서버 | `ck_knowledge_documents_review`, 검색할 때 `reviewed`와 종 조건 적용 | NFR-021 |
| RAG | 지식 검색 실패가 기록 저장을 막지 않음 | 서버 | 기록 저장과 RAG 검색을 별도 트랜잭션으로 처리하는 설계다. 명확한 기록과 섭취 위험 안내를 유지한다 | NFR-023, NFR-024 |

## 9. 삭제 규칙

회원이 소유한 기록은 `users` → `pets` → 각 기록으로 이어지는 CASCADE로 삭제된다. `created_by`의 SET NULL은 작성자 참조에만 적용한다. 대화를 삭제하면 그 메시지와 첨부 연결은 지우고, 별도 저장한 기록은 유지한다. 외래 키별 삭제 동작은 테이블 정의서 ‘관계’의 `ON DELETE` 열과 설계 SQL을 참조한다.

### 9.1 부모가 삭제될 때

- **함께 삭제(CASCADE)**: 부모가 지워지면 같이 지운다.
- **연결만 해제(SET NULL)**: 행은 남기고 연결만 비운다.

| 삭제하는 것 | 함께 삭제 | 연결만 해제 |
| --- | --- | --- |
| 회원 탈퇴(직접 FK) | `auth_identities`, `auth_sessions`, `notification_settings`, `email_verifications`, `pets`, `pet_members`, `idempotency_keys`, `notifications`, `outbound_emails` | 작성자(`created_by`)만 해제하는 대상은 `conversations`, `activities`, `feed_posts`, `weight_measurements`, `health_notes`, `medical_visits`, `schedules` |
| 반려동물 삭제 | `pet_members`, `pet_invitations`, `conversations`, `activities`, `feed_posts`, `upload_batches`, `photos`, `health_profiles`, `weight_measurements`, `health_notes`, `medical_visits`, `temp_documents`, `albums`, `schedules`, `notifications`, `guidance_events` | 없음 |
| 대화 삭제 | `messages`, `photo_search_states` | 없음 |
| 메시지 삭제(대화 삭제에 따름) | `message_attachments` | `activities`, `feed_posts`, `upload_batches`, `weight_measurements`, `health_notes`, `schedules`, `guidance_events` |
| 활동 삭제 | 없음 | `feed_posts`, `medical_visits`, `schedule_occurrences` |
| 피드 게시물 삭제 | `photos`, `feed_post_tags` | 없음 |
| 업로드 묶음 정리 | 없음 | `photos` |
| 사진 삭제 | 없음 | `message_attachments` |
| 진료 기록 삭제 | 없음 | `weight_measurements`, `health_notes`, `temp_documents` |
| 임시 문서 정리 | 없음 | `message_attachments` |
| 일정 삭제 | `schedule_occurrences` | 없음 |
| 회차 삭제(일정 삭제에 따름) | 없음 | `notifications` |
| 이메일 발송 기록 정리 | 없음 | `notifications` |
| 지식 자료 교체 | `knowledge_chunks` | `guidance_events` |

- 병원 활동과 연결된 진료 기록은 한쪽을 지워도 다른 쪽이 남는다. 진료 기록을 지울 때 활동도 지울지는 서버가 보호자에게 확인한다(FR-034).
- 피드 게시물을 지울 때도 연결된 활동을 지울지 확인한다.
- `jobs`는 회원 FK와 별도로 관리한다. 작업에 따라 회원 식별자·파일 경로·가림 대상 항목이 남을 수 있어 삭제 및 보관 범위를 확인해야 한다.

### 9.2 파일 삭제

DB 행을 지워도 파일 저장소의 파일은 남으므로 따로 지운다.

- **사진·앨범**은 행을 지우는 트랜잭션에서 `file_delete` 작업을 등록한다. 작업자가 파일을 지우고 실패하면 다시 시도한다.
- **진료 이미지**는 처리 경로마다 삭제 순서가 다르다. `disposed_at`은 임시 문서 행의 정리 시각이다. DB 제약은 종료 상태에서 `storage_key`·`masked_storage_key`·`draft`가 NULL이고 `disposed_at`에 값이 있는지 확인한다.

| 진료 문서 처리 경로 | 파일과 DB에서 일어나는 일 | 확인할 결과 |
| --- | --- | --- |
| 추출 성공 | 초안을 만들 때 두 이미지를 지우고 `review`로 전환한다. 승인 시 초안을 비우고 종료 시각을 기록한다 | 검토 중에는 초안만 남고 승인 후에는 초안도 사라진다 |
| 직접 입력 전환·취소·만료 | 연결된 문서의 남은 파일을 지운 후 경로와 초안을 비우고 종료한다 | 보류 문서에서 전환한 경우 추가 외부 전송 없이 정리한다 |
| 추출 최종 실패 | `file_delete` 등록 후 경로와 초안을 비우고 `failed`와 `disposed_at`을 기록한다. 작업자가 이후에 파일을 삭제한다 | 삭제 작업의 성공·재시도 결과와 원본·가린 이미지의 실제 부재를 확인한다 |

**원본·파생물 폐기(NFR-007)** · 처리 종료 시 원본과 파생물이 남아 있지 않아야 한다. 중단된 문서의 최대 보관 시간은 이 설계에서 1시간으로 잡았다. 현 구현의 만료 시각은 업로드 50분 후이고 정리 작업 주기는 10분이다. 작업 지연이나 최종 실패가 생겨도 기한을 지켰는지는 행 상태만으로 판정할 수 없다. 삭제 완료 여부는 저장소에 파일이 남아 있는지 확인해 판정한다.

### 9.3 회원 탈퇴 순서 (P1)

1. `users.status`를 deleting으로 바꾸고 모든 `auth_sessions`를 폐기한다. 이때부터 로그인과 API 접근이 막힌다.
2. 대기 중인 `outbound_emails`를 cancelled로 바꾸고 진행 중인 앨범 작업을 멈춘다.
3. 1\~2와 같은 트랜잭션에서 `jobs`에 `account_delete` 작업을 넣는다.
4. 작업자가 파일 저장소에서 이 회원의 파일을 모두 지운다.
5. `users` 행을 지운다. 연결된 개인 기록과 반려동물 등록 이력이 함께 지워진다.
6. 중간에 실패하면 4부터 다시 실행한다. 이미 지운 파일은 건너뛴다.

백업을 복원하면 탈퇴 이력을 다시 적용한다. DB를 되돌리면 `jobs`도 되돌아가므로, 탈퇴한 회원 ID와 시각은 파일 저장소에도 남겨 기준으로 쓴다.

## 10. 저장소와 보관 기간

관계와 제약이 필요한 데이터는 PostgreSQL에, 큰 파일은 파일 저장소에 두고 DB에는 경로만 저장한다. Redis는 쓰지 않는다. 세션, 중복 요청 방지, 작업 대기열을 PostgreSQL로 처리해 관리할 서버를 하나 줄인다. 조회가 2초를 넘으면(NFR-039) 캐시를 다시 검토한다.

### 10.1 저장소 역할

| 저장소 | 저장하는 것 | 이유 |
| --- | --- | --- |
| PostgreSQL `public` 스키마 | 회원, 기록, 일정, 앨범 요청, 알림, 작업 | 관계와 제약 조건이 필요한 영구 데이터 |
| PostgreSQL `knowledge` 스키마 | 검수한 지식 문서와 임베딩 | 개인 기록과 분리해 권한을 따로 관리하고, pgvector로 별도 벡터 DB 없이 검색 |
| 파일 저장소 | 사진 원본·썸네일, 앨범 PDF. 로컬은 Docker 볼륨, 운영 설계는 S3 비공개 버킷이다. 진료 이미지는 현 구현에서 로컬 저장소의 `temp/` 경로를 쓴다 | 큰 파일은 경로만 DB에 저장한다. 진료 임시 경로는 운영 백업에서 제외해야 한다 |

### 10.2 파일 경로

| 경로 | 내용 | 지우는 때 |
| --- | --- | --- |
| `photos/{user_id}/{uuid}` | 사진 원본과 썸네일 | 사진 삭제, 업로드 취소·만료, 탈퇴 |
| `albums/{user_id}/{uuid}` | 앨범 PDF(P1) | 내려받은 뒤, 실패, 취소, 탈퇴 |
| `temp/{user_id}/{uuid}.jpg`, `temp/{user_id}/{uuid}-masked.jpg` | 진료 원본과 가린 이미지 | 초안 생성 또는 종료 시 삭제한다. 최종 실패는 9.2절에 따라 1시간 이내 폐기 여부를 확인한다 |

- 파일은 모두 비공개이며 API가 주인을 확인한 뒤 내려준다. 로그인하지 않은 사람에게 보여주는 주소는 만들지 않는다.
- 사진은 위치(GPS)와 기기 정보를 지운 뒤 저장한다(NFR-009).
- 건강기록 PDF는 요청할 때 만들어 바로 내려주고 저장하지 않는다.

### 10.3 보관 기간

| 데이터 | 보관 기간 | 정리 방법 |
| --- | --- | --- |
| 확정 기록, 사진 | 보호자가 지울 때까지 | 보호자 삭제 또는 탈퇴 |
| 임시 문서 원본·가린 이미지·초안 | 이미지는 초안 생성 시, 초안은 처리 종료 시 폐기. 중단 시 최대 1시간 | `expires_at`에 따른 만료 정리 및 파일 삭제 작업 결과 확인(9.2절) |
| 임시 문서 처리 상태 행 | 7일 | 정리 작업이 삭제 |
| 확인하지 않은 사진 묶음 | 7일 | 사진 파일과 행 삭제 |
| 끝난 사진 묶음의 처리 이력 | 90일 | 이력만 삭제, 사진은 남음 |
| 앨범 결과 파일과 요청 | 내려받거나 취소할 때까지 | 내려받기·취소 시 삭제한다. 미수령 파일은 새 앨범 생성 시 삭제한다. 그 외 정리 기한은 미정이다 |
| 받은 알림, 이메일 발송 기록 | 30일 | 정리 작업이 `created_at` 확인 |
| 중복 요청 방지 키·성공 응답 사본 | 처리 중 점유 5분, 성공 후 재사용 24시간 | `expires_at`은 재사용 기한이다. 만료 시 물리 삭제를 보장하지 않는다(11.2절) |
| 만료된 로그인 세션·이메일 확인 | 만료 후 30일 | 정리 작업이 삭제 |
| 완료된 작업, AI 사용 기록 | 90일(탈퇴 작업은 백업 보관 기간이 끝날 때까지) | 정리 작업이 삭제 |

## 11. 접근 통제, 개인정보, 운영 환경

화면은 DB에 직접 접근하지 않고 FastAPI 서버만 접근한다. 개발은 각자 PC의 로컬 DB에서 하고, 공용 DB에는 가상 데이터만 둔다.

### 11.1 접근 통제

- 기록의 주인 확인은 서버의 공용 인증 모듈에서 처리한다.
- 서버가 쓰는 DB 계정에는 필요한 권한만 준다. `knowledge` 스키마는 조회만 허용하고, 자료 등록은 적재 스크립트 전용 계정으로 한다.
- 운영용 데이터(`jobs`, `ai_usage_logs`)에는 대화·진료 내용 원문을 넣지 않는다. `ai_usage_logs`에는 회원 ID도 없어 개인 데이터가 아니다.

### 11.2 개인정보가 있는 컬럼

| 구분 | 컬럼 | 보호 방법 |
| --- | --- | --- |
| 로그인 정보 | `auth_identities.provider_user_id`, `auth_identities.email` | 비밀번호와 소셜 제공자 토큰은 저장하지 않음. 응답에는 본인 이메일만 |
| 연락처 | `notification_settings.email`, `email_verifications.email` | 로그에 남기지 않음. 발송 내역에는 주소를 저장하지 않음 |
| 토큰 | `auth_sessions`, `email_verifications`, `pet_invitations`의 `*_hash` | 원문 없이 SHA-256 해시만 저장 |
| 대화·기록 원문 | `messages.content`, `feed_posts.content`, `albums.pages`, `activities.raw_text`, `weight_measurements.raw_text`, `health_notes.content` | 본인만 조회. 로그와 AI 사용 기록에 남기지 않음 |
| 진료 정보 | `medical_visits`, `temp_documents.draft`, `health_profiles` | 동의와 검사를 거친 가린 이미지로만 추출. 원본과 가린 이미지는 폐기 |
| 사진 | `photos.storage_key`, `photos.analysis`, `albums.storage_key` | 비공개 저장. 위치·기기 정보 제거. 분류 요약은 저장하면 삭제 |
| 저장 응답 사본 | `idempotency_keys.response_body` | API-055·095의 진료 기록 등 원기록과 같은 보호 기준을 적용하고 로그에 남기지 않는다 |
| 작업 정보 | `jobs.subject_user_id`, `jobs.payload` | 회원·대상 ID, 파일 삭제용 키와 가림 대상 항목에 대한 접근을 제한한다. 원본 파일·진료 본문·인증 비밀값을 넣지 않는다 |

**응답 사본의 수명** · 성공 후 24시간 안에 원기록을 삭제해도 같은 키와 내용으로 재요청하면 삭제 전 정보가 반환될 수 있다. 만료 후 같은 키로 새 요청을 처리할 수 있다. 만료된 행의 일괄 삭제 시점은 현재 구현에서 보장하지 않는다.

### 11.3 DB 환경과 호환성

개발·테스트 DB와 공용 DB를 분리한다. 공용 환경에는 가상 데이터만 사용한다. PostgreSQL 16과 pgvector가 필요하며, `knowledge_chunks.embedding`은 1536차원이다. 차원을 변경하면 기존 임베딩을 다시 생성해야 한다.

공용 DB는 배포 서버의 PostgreSQL을 사용한다. 브라우저는 FastAPI를 통해 개인 기록에 접근한다. 카카오·구글 로그인은 FastAPI가 처리하고, 제공자별 계정과 세션은 각각 `auth_identities`와 `auth_sessions`에 저장한다.

## 12. 확장 계획

P2에 대비해 기존 기록의 식별자와 소유 관계를 유지하면서 확장할 수 있도록 설계했다.

### 12.1 P2·P3 확장 방법

| 기능 | 미리 넣어 둔 것 | 그때 할 일 |
| --- | --- | --- |
| 반려동물 상태 관리(P2, FR-011\~012) | `pets.status`, `status_changed_on` | 상태 변경 API. living이 아니면 예정 회차의 `remind_at`을 비움 |
| 반려동물 영구 삭제(P2, FR-013) | CASCADE 삭제 규칙, `users.pet_registered_at` | 삭제 API. 파일은 `jobs`로 삭제 |
| 가족 공동 관리(P2, FR-079\~081) | `pet_members`, `pet_invitations`, `created_by` | 권한 검사를 '소유자 또는 `pet_members` 회원'으로 변경, `created_by` 인덱스 추가 |
| 생애주기 안내(P2, FR-076) | `knowledge_documents.life_stages`, `guidance_events`의 life\_stage\_card | 생애주기 구분 기준 확정, 자료 적재 |
| 추억 회고·통계 리포트(P2, FR-072) | `notifications`의 유형 값, `target_date` | 알림 생성 작업 추가 |
| 다중 반려동물(P3, FR-014\~016) | 모든 기록의 `pet_id` | `uq_pets_user_id` 제거, 여러 마리가 함께한 기록은 연결 테이블 추가 |

기획서 범위 밖이라 넣지 않은 기능: 외부 캘린더 연동(`calendar_connections` 추가), 텔레그램 알림(`notification_channels` 추가, `outbound_emails`를 채널 공용으로 확장). 반영돼도 기존 컬럼은 바꾸지 않는다.

## 부록 A. 영역별 ERD와 컬럼

각 영역의 첫 그림은 주요 관계를 보여준다. **상세 ERD**를 펼치면 해당 영역의 테이블이 참조하는 모든 부모와 외래 키 컬럼을 볼 수 있다. 선이 많아지는 곳은 자식 테이블별로 나눴다. 관계표에는 삭제 동작을, 컬럼 표에는 타입과 키를 표시했다.

- **부모당 자식**은 최대 연결 수를 나타낸다. 1:1은 자식이 0~1건, 1:N은 0건 이상이다. 자식 쪽 외래 키가 기본 키나 고유 키를 포함하면 1:1이다.
- **부모 참조**가 필수이면 자식마다 부모가 정확히 하나다. 선택이면 부모가 없는 행도 허용한다. 그림에서 원은 0건 허용, 막대는 하나, 갈래는 여러 건을 뜻한다.
- **복합 키**는 같은 순서로 대응한다. 예를 들어 사진의 `(post_id, pet_id)`는 같은 반려동물의 게시물만 참조한다. `post_id`가 비어 있으면 사진을 게시물에 연결하기 전이다.

### A.1 계정·인증

회원에 소셜 계정과 세션을 연결한다. 가족 관리 테이블은 P2 준비용이다.

```mermaid
erDiagram
    users ||--o| pets : "등록한다"
    users ||--o| auth_identities : "가입에 사용한다"
    users ||--o{ auth_sessions : "로그인한다"
    pets ||--o| pet_members : "함께 관리된다"
    pets ||--o{ pet_invitations : "초대를 보낸다"
```

<details>
<summary>상세 ERD · 외래 키 9개</summary>

**로그인 수단 · 로그인 세션 · 알림 설정**

```mermaid
erDiagram
    users ||--o| auth_identities : "user_id"
    users ||--o{ auth_sessions : "user_id"
    users ||--o| notification_settings : "user_id"
```

**이메일 수신 확인 · 반려동물**

```mermaid
erDiagram
    users ||--o{ email_verifications : "user_id"
    users ||--o| pets : "user_id"
```

**가족 구성원**

```mermaid
erDiagram
    pets ||--o| pet_members : "pet_id"
    users ||--o{ pet_members : "user_id"
```

**가족 초대**

```mermaid
erDiagram
    pets ||--o{ pet_invitations : "pet_id"
```

**중복 요청 방지 키**

```mermaid
erDiagram
    users ||--o{ idempotency_keys : "user_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 9건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `auth_identities` | `users` | 1:1 | 필수 | user_id → id | CASCADE |
| `auth_sessions` | `users` | 1:N | 필수 | user_id → id | CASCADE |
| `notification_settings` | `users` | 1:1 | 필수 | user_id → id | CASCADE |
| `email_verifications` | `users` | 1:N | 필수 | user_id → id | CASCADE |
| `pets` | `users` | 1:1 | 필수 | user_id → id | CASCADE |
| `pet_members` | `pets` | 1:1 | 필수 | pet_id → id | CASCADE |
| `pet_members` | `users` | 1:N | 필수 | user_id → id | CASCADE |
| `pet_invitations` | `pets` | 1:N | 필수 | pet_id → id | CASCADE |
| `idempotency_keys` | `users` | 1:N | 필수 | user_id → id | CASCADE |

</details>

<details>
<summary>회원 · users (6개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `status` | 계정 상태 | `varchar(20)` | N | — |
| `pet_registered_at` | 반려동물 최초 등록 일시 | `timestamptz` | Y | — |
| `last_seen_at` | 마지막 접속 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>로그인 수단 · auth_identities (7개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK, UK |
| `provider` | 로그인 제공자 | `varchar(20)` | N | UK |
| `provider_user_id` | 제공자 회원 ID | `varchar(255)` | N | UK |
| `email` | 제공자 이메일 | `varchar(254)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>로그인 세션 · auth_sessions (8개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `refresh_token_hash` | 리프레시 토큰 해시 | `varchar(64)` | N | UK |
| `previous_token_hash` | 직전 토큰 해시 | `varchar(64)` | Y | — |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `revoked_at` | 폐기 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>알림 설정 · notification_settings (6개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `user_id` | 회원 ID | `uuid` | N | PK, FK |
| `email` | 알림용 이메일 | `varchar(254)` | Y | — |
| `email_verified_at` | 수신 확인 일시 | `timestamptz` | Y | — |
| `email_enabled` | 이메일 알림 사용 | `boolean` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>이메일 수신 확인 · email_verifications (7개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `email` | 확인할 이메일 | `varchar(254)` | N | — |
| `token_hash` | 확인 토큰 해시 | `varchar(64)` | N | UK |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `used_at` | 사용 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>반려동물 · pets (14개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK, UK |
| `name` | 이름 | `varchar(20)` | N | — |
| `species` | 종류 | `varchar(10)` | N | — |
| `age_value` | 입력 나이 | `integer` | N | — |
| `age_unit` | 나이 단위 | `varchar(10)` | N | — |
| `age_reference_date` | 나이 기준일 | `date` | N | — |
| `birth_date` | 생년월일 | `date` | Y | — |
| `adopted_on` | 입양일 | `date` | Y | — |
| `status` | 상태 | `varchar(15)` | N | — |
| `status_changed_on` | 상태 변경일 | `date` | Y | — |
| `profile_photo_key` | 대표 사진 경로 | `varchar(255)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>가족 구성원 · pet_members (3개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `pet_id` | 반려동물 ID | `uuid` | N | PK, FK, UK |
| `user_id` | 회원 ID | `uuid` | N | PK, FK |
| `joined_at` | 참여 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>가족 초대 · pet_invitations (7개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `token_hash` | 초대 토큰 해시 | `varchar(64)` | N | UK |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `accepted_at` | 수락 일시 | `timestamptz` | Y | — |
| `revoked_at` | 취소 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>중복 요청 방지 키 · idempotency_keys (7개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `user_id` | 회원 ID | `uuid` | N | PK, FK |
| `idempotency_key` | 요청 키 | `varchar(100)` | N | PK |
| `request_hash` | 요청 해시 | `varchar(64)` | N | — |
| `status_code` | 응답 코드 | `integer` | Y | — |
| `response_body` | 응답 본문 | `jsonb` | Y | — |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

### A.2 챗봇

대화별로 메시지와 사진 검색 상태를 관리한다. 첨부 파일은 메시지에 연결한다.

```mermaid
erDiagram
    pets ||--o{ conversations : "대화에 연결된다"
    conversations ||--o{ messages : "메시지를 담는다"
    conversations ||--o| photo_search_states : "검색 조건을 기억한다"
    messages ||--o{ message_attachments : "첨부를 가진다"
```

<details>
<summary>상세 ERD · 외래 키 7개</summary>

**대화**

```mermaid
erDiagram
    pets ||--o{ conversations : "pet_id, user_id"
    users |o--o{ conversations : "created_by"
```

**메시지**

```mermaid
erDiagram
    conversations ||--o{ messages : "conversation_id"
```

**메시지 첨부**

```mermaid
erDiagram
    messages ||--o{ message_attachments : "message_id"
    photos |o--o{ message_attachments : "photo_id"
    temp_documents |o--o{ message_attachments : "temp_document_id"
```

**피드 검색 상태**

```mermaid
erDiagram
    conversations ||--o| photo_search_states : "conversation_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 7건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `conversations` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `conversations` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `messages` | `conversations` | 1:N | 필수 | conversation_id → id | CASCADE |
| `message_attachments` | `messages` | 1:N | 필수 | message_id → id | CASCADE |
| `message_attachments` | `photos` | 1:N | 선택 | photo_id → id | SET NULL |
| `message_attachments` | `temp_documents` | 1:N | 선택 | temp_document_id → id | SET NULL |
| `photo_search_states` | `conversations` | 1:1 | 필수 | conversation_id → id | CASCADE |

</details>

<details>
<summary>대화 · conversations (11개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `title` | 대화 제목 | `varchar(60)` | N | — |
| `state` | 대화 상태 | `varchar(30)` | N | — |
| `pending_payload` | 확인 대기 내용 | `jsonb` | Y | — |
| `follow_up` | 이어서 묻는 내용 | `jsonb` | Y | — |
| `last_message_at` | 마지막 메시지 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>메시지 · messages (8개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `conversation_id` | 대화 ID | `uuid` | N | FK |
| `role` | 작성 주체 | `varchar(10)` | N | — |
| `content` | 내용 | `text` | N | — |
| `input_source` | 입력 방식 | `varchar(10)` | Y | — |
| `intents` | 분류된 의도 | `text[]` | Y | — |
| `result` | 처리 결과 | `jsonb` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>메시지 첨부 · message_attachments (6개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `message_id` | 메시지 ID | `uuid` | N | FK |
| `kind` | 첨부 종류 | `varchar(10)` | N | — |
| `photo_id` | 사진 ID | `uuid` | Y | FK |
| `temp_document_id` | 임시 문서 ID | `uuid` | Y | FK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>피드 검색 상태 · photo_search_states (5개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `conversation_id` | 대화 ID | `uuid` | N | PK, FK |
| `conditions` | 검색 조건 | `jsonb` | N | — |
| `result_post_ids` | 결과 게시물 ID | `uuid[]` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

### A.3 통합 피드·활동

검수 중인 사진은 업로드 묶음에 속한다. 게시물에 연결된 뒤에도 활동 연결은 선택이다.

```mermaid
erDiagram
    activities |o--o{ feed_posts : "피드에 보인다"
    feed_posts |o--o{ photos : "게시물당 0~10장"
    feed_posts ||--o{ feed_post_tags : "태그를 가진다"
    upload_batches |o--o{ photos : "사진을 담는다"
```

<details>
<summary>상세 ERD · 외래 키 13개</summary>

**활동**

```mermaid
erDiagram
    pets ||--o{ activities : "pet_id, user_id"
    messages |o--o{ activities : "source_message_id"
    users |o--o{ activities : "created_by"
```

**피드 게시물**

```mermaid
erDiagram
    pets ||--o{ feed_posts : "pet_id, user_id"
    users |o--o{ feed_posts : "created_by"
    activities |o--o{ feed_posts : "activity_id"
    messages |o--o{ feed_posts : "source_message_id"
```

**사진 업로드 묶음**

```mermaid
erDiagram
    pets ||--o{ upload_batches : "pet_id, user_id"
    messages |o--o| upload_batches : "message_id"
```

**사진**

```mermaid
erDiagram
    pets ||--o{ photos : "pet_id, user_id"
    feed_posts |o--o{ photos : "post_id, pet_id"
    upload_batches |o--o{ photos : "batch_id"
```

**피드 태그**

```mermaid
erDiagram
    feed_posts ||--o{ feed_post_tags : "post_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 13건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `activities` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `activities` | `messages` | 1:N | 선택 | source_message_id → id | SET NULL |
| `activities` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `feed_posts` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `feed_posts` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `feed_posts` | `activities` | 1:N | 선택 | activity_id → id | SET NULL |
| `feed_posts` | `messages` | 1:N | 선택 | source_message_id → id | SET NULL |
| `upload_batches` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `upload_batches` | `messages` | 1:1 | 선택 | message_id → id | SET NULL |
| `photos` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `photos` | `feed_posts` | 1:N | 선택 | (post_id, pet_id) → (id, pet_id) | CASCADE |
| `photos` | `upload_batches` | 1:N | 선택 | batch_id → id | SET NULL |
| `feed_post_tags` | `feed_posts` | 1:N | 필수 | post_id → id | CASCADE |

</details>

<details>
<summary>활동 · activities (18개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `activity_type` | 활동 유형 | `varchar(20)` | N | — |
| `title` | 제목 | `varchar(60)` | N | — |
| `description` | 설명 | `text` | Y | — |
| `raw_text` | 사용자 원문 | `text` | Y | — |
| `occurred_on` | 활동일 | `date` | N | — |
| `date_source` | 활동일 출처 | `varchar(20)` | N | — |
| `time_of_day` | 시간대 | `varchar(10)` | Y | — |
| `occurred_time` | 활동 시각 | `time` | Y | — |
| `posted_at` | 게시 일시 | `timestamptz` | N | — |
| `input_source` | 입력 방식 | `varchar(10)` | N | — |
| `source_message_id` | 출처 메시지 ID | `uuid` | Y | FK, UK |
| `item_index` | 메시지 내 순번 | `smallint` | N | UK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>피드 게시물 · feed_posts (13개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK, UK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK, UK |
| `activity_id` | 연결 활동 ID | `uuid` | Y | FK |
| `content` | 기록 글 | `text` | Y | — |
| `activity_date` | 활동일 | `date` | N | — |
| `activity_date_source` | 활동일 출처 | `varchar(20)` | N | — |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `posted_at` | 게시 일시 | `timestamptz` | N | — |
| `source_message_id` | 출처 메시지 ID | `uuid` | Y | FK, UK |
| `item_index` | 메시지 내 순번 | `smallint` | N | UK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>사진 업로드 묶음 · upload_batches (12개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `message_id` | 메시지 ID | `uuid` | Y | FK, UK |
| `status` | 처리 상태 | `varchar(25)` | N | — |
| `proposal` | 그룹 제안 | `jsonb` | Y | — |
| `proposed_group_count` | 제안한 그룹 수 | `smallint` | Y | — |
| `was_corrected` | 그룹 수정 여부 | `boolean` | Y | — |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `completed_at` | 완료 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>사진 · photos (23개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `batch_id` | 업로드 묶음 ID | `uuid` | Y | FK, UK |
| `batch_position` | 올린 순서 | `smallint` | N | UK |
| `post_id` | 게시물 ID | `uuid` | Y | FK, UK |
| `position` | 게시물 내 순서 | `smallint` | Y | UK |
| `storage_key` | 원본 파일 경로 | `varchar(255)` | N | — |
| `thumbnail_key` | 썸네일 경로 | `varchar(255)` | N | — |
| `mime_type` | 파일 형식 | `varchar(50)` | N | — |
| `width` | 가로 크기 | `integer` | N | — |
| `height` | 세로 크기 | `integer` | N | — |
| `size_bytes` | 파일 크기 | `integer` | N | — |
| `review_status` | 검수 상태 | `varchar(15)` | N | — |
| `review_reason` | 검수 사유 코드 | `varchar(50)` | Y | — |
| `analysis` | 분류 요약 | `jsonb` | Y | — |
| `reviewed_at` | 검수 일시 | `timestamptz` | Y | — |
| `comment` | 한 줄 설명 | `varchar(200)` | Y | — |
| `taken_on` | 촬영일 | `date` | Y | — |
| `taken_source` | 촬영일 출처 | `varchar(10)` | Y | — |
| `posted_at` | 게시 일시 | `timestamptz` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>피드 태그 · feed_post_tags (4개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `post_id` | 게시물 ID | `uuid` | N | PK, FK |
| `tag` | 태그 | `varchar(20)` | N | PK |
| `origin` | 태그 출처 | `varchar(10)` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

### A.4 건강관리

방문 한 건에 여러 건강 메모와 몸무게 기록을 연결할 수 있다. 임시 문서와 방문의 연결은 선택이다.

```mermaid
erDiagram
    activities |o--o{ medical_visits : "같은 방문으로 연결된다"
    medical_visits |o--o{ temp_documents : "처리 결과를 참조한다"
    medical_visits |o--o{ health_notes : "메모와 연결된다"
    medical_visits |o--o{ weight_measurements : "몸무게의 출처가 된다"
```

<details>
<summary>상세 ERD · 외래 키 14개</summary>

**건강 프로필**

```mermaid
erDiagram
    pets ||--o| health_profiles : "pet_id, user_id"
```

**몸무게 측정**

```mermaid
erDiagram
    pets ||--o{ weight_measurements : "pet_id, user_id"
    medical_visits |o--o{ weight_measurements : "medical_visit_id"
    messages |o--o{ weight_measurements : "source_message_id"
    users |o--o{ weight_measurements : "created_by"
```

**건강 메모**

```mermaid
erDiagram
    pets ||--o{ health_notes : "pet_id, user_id"
    medical_visits |o--o{ health_notes : "medical_visit_id"
    messages |o--o{ health_notes : "source_message_id"
    users |o--o{ health_notes : "created_by"
```

**진료 기록**

```mermaid
erDiagram
    pets ||--o{ medical_visits : "pet_id, user_id"
    activities |o--o{ medical_visits : "activity_id"
    users |o--o{ medical_visits : "created_by"
```

**임시 처리 문서**

```mermaid
erDiagram
    pets ||--o{ temp_documents : "pet_id, user_id"
    medical_visits |o--o{ temp_documents : "medical_visit_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 14건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `health_profiles` | `pets` | 1:1 | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `weight_measurements` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `weight_measurements` | `medical_visits` | 1:N | 선택 | medical_visit_id → id | SET NULL |
| `weight_measurements` | `messages` | 1:N | 선택 | source_message_id → id | SET NULL |
| `weight_measurements` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `health_notes` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `health_notes` | `medical_visits` | 1:N | 선택 | medical_visit_id → id | SET NULL |
| `health_notes` | `messages` | 1:N | 선택 | source_message_id → id | SET NULL |
| `health_notes` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `medical_visits` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `medical_visits` | `activities` | 1:N | 선택 | activity_id → id | SET NULL |
| `medical_visits` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `temp_documents` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `temp_documents` | `medical_visits` | 1:N | 선택 | medical_visit_id → id | SET NULL |

</details>

<details>
<summary>건강 프로필 · health_profiles (9개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `pet_id` | 반려동물 ID | `uuid` | N | PK, FK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `is_neutered` | 중성화 여부 | `boolean` | Y | — |
| `allergy_status` | 알레르기 상태 | `varchar(10)` | Y | — |
| `allergy_note` | 알레르기 내용 | `varchar(200)` | Y | — |
| `condition_status` | 기존 질환 상태 | `varchar(10)` | Y | — |
| `condition_note` | 기존 질환 내용 | `varchar(200)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>몸무게 측정 · weight_measurements (12개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK, UK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `measured_on` | 측정일 | `date` | N | UK |
| `weight_kg` | 몸무게(kg) | `numeric(5,2)` | N | — |
| `source` | 입력 출처 | `varchar(10)` | N | — |
| `raw_text` | 원래 표현 | `varchar(200)` | Y | — |
| `medical_visit_id` | 진료 기록 ID | `uuid` | Y | FK |
| `source_message_id` | 출처 메시지 ID | `uuid` | Y | FK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>건강 메모 · health_notes (12개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `noted_on` | 기록일 | `date` | N | — |
| `note_type` | 메모 유형 | `varchar(15)` | N | — |
| `content` | 내용 | `text` | N | — |
| `medical_visit_id` | 연결 진료 ID | `uuid` | Y | FK |
| `source_message_id` | 출처 메시지 ID | `uuid` | Y | FK, UK |
| `item_index` | 메시지 내 순번 | `smallint` | N | UK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>진료 기록 · medical_visits (15개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `activity_id` | 병원 활동 ID | `uuid` | Y | FK |
| `visited_on` | 진료일 | `date` | N | — |
| `hospital_name` | 병원 이름 | `varchar(100)` | Y | — |
| `visit_type` | 진료 구분 | `varchar(20)` | N | — |
| `summary` | 진료 요약 | `varchar(500)` | N | — |
| `items` | 세부 항목 | `jsonb` | N | — |
| `document_type` | 원본 문서 종류 | `varchar(20)` | N | — |
| `entry_method` | 입력 방법 | `varchar(10)` | N | — |
| `approved_at` | 승인 일시 | `timestamptz` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>임시 처리 문서 · temp_documents (17개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `kind` | 처리 종류 | `varchar(20)` | N | — |
| `status` | 처리 상태 | `varchar(20)` | N | — |
| `storage_key` | 임시 파일 경로 | `varchar(255)` | Y | — |
| `masked_storage_key` | 가린 이미지 경로 | `varchar(255)` | Y | — |
| `mime_type` | 파일 형식 | `varchar(50)` | N | — |
| `draft` | 추출 초안 | `jsonb` | Y | — |
| `masked_count` | 가린 개인정보 수 | `integer` | N | — |
| `consented_at` | 전송 동의 일시 | `timestamptz` | Y | — |
| `error_code` | 실패 사유 코드 | `varchar(50)` | Y | — |
| `medical_visit_id` | 연결 진료 기록 ID | `uuid` | Y | FK |
| `expires_at` | 만료 일시 | `timestamptz` | N | — |
| `disposed_at` | 문서 정리 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

### A.5 앨범(P1)

앨범은 반려동물 단위로 만든다.

```mermaid
erDiagram
    pets ||--o{ albums : "앨범의 주인공이 된다"
```

<details>
<summary>상세 ERD · 외래 키 1개</summary>

**앨범**

```mermaid
erDiagram
    pets ||--o{ albums : "pet_id, user_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 1건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `albums` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |

</details>

<details>
<summary>앨범 · albums (14개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `status` | 처리 상태 | `varchar(15)` | N | — |
| `title` | 제목 | `varchar(50)` | N | — |
| `topic` | 주제 | `varchar(50)` | Y | — |
| `period_start` | 기간 시작일 | `date` | N | — |
| `period_end` | 기간 종료일 | `date` | N | — |
| `pages` | 쪽 구성 | `jsonb` | N | — |
| `storage_key` | 결과 파일 경로 | `varchar(255)` | Y | — |
| `completed_at` | 완료 일시 | `timestamptz` | Y | — |
| `error_code` | 실패 사유 코드 | `varchar(50)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

### A.6 일정·알림

반복 일정의 개별 회차와 발송 메일을 알림에서 참조한다.

```mermaid
erDiagram
    schedules ||--o{ schedule_occurrences : "회차를 가진다"
    schedule_occurrences |o--o{ notifications : "알림을 보낸다"
    outbound_emails |o--o{ notifications : "알림을 묶어 보낸다"
```

<details>
<summary>상세 ERD · 외래 키 10개</summary>

**일정**

```mermaid
erDiagram
    pets ||--o{ schedules : "pet_id, user_id"
    messages |o--o{ schedules : "source_message_id"
    users |o--o{ schedules : "created_by"
```

**일정 회차**

```mermaid
erDiagram
    schedules ||--o{ schedule_occurrences : "schedule_id"
    activities |o--o{ schedule_occurrences : "activity_id"
```

**받은 알림**

```mermaid
erDiagram
    users ||--o{ notifications : "user_id"
    schedule_occurrences |o--o{ notifications : "occurrence_id"
    pets |o--o{ notifications : "pet_id"
    outbound_emails |o--o{ notifications : "email_id"
```

**이메일 발송**

```mermaid
erDiagram
    users ||--o{ outbound_emails : "user_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 10건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `schedules` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `schedules` | `messages` | 1:N | 선택 | source_message_id → id | SET NULL |
| `schedules` | `users` | 1:N | 선택 | created_by → id | SET NULL |
| `schedule_occurrences` | `schedules` | 1:N | 필수 | schedule_id → id | CASCADE |
| `schedule_occurrences` | `activities` | 1:N | 선택 | activity_id → id | SET NULL |
| `notifications` | `users` | 1:N | 필수 | user_id → id | CASCADE |
| `notifications` | `schedule_occurrences` | 1:N | 선택 | occurrence_id → id | SET NULL |
| `notifications` | `pets` | 1:N | 선택 | pet_id → id | CASCADE |
| `notifications` | `outbound_emails` | 1:N | 선택 | email_id → id | SET NULL |
| `outbound_emails` | `users` | 1:N | 필수 | user_id → id | CASCADE |

</details>

<details>
<summary>일정 · schedules (14개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK |
| `created_by` | 작성자 ID | `uuid` | Y | FK |
| `title` | 제목 | `varchar(60)` | N | — |
| `schedule_type` | 일정 카테고리 | `varchar(15)` | N | — |
| `starts_on` | 시작일 | `date` | N | — |
| `start_time` | 시작 시각 | `time` | Y | — |
| `rrule` | 반복 규칙 | `varchar(200)` | Y | — |
| `ends_on` | 반복 종료일 | `date` | Y | — |
| `generated_until` | 회차 생성 기한 | `date` | N | — |
| `source_message_id` | 출처 메시지 ID | `uuid` | Y | FK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>일정 회차 · schedule_occurrences (11개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `schedule_id` | 일정 ID | `uuid` | N | FK, UK |
| `original_date` | 원래 날짜 | `date` | N | UK |
| `occurs_on` | 실제 날짜 | `date` | N | — |
| `start_time` | 시각 | `time` | Y | — |
| `title_override` | 회차별 제목 | `varchar(60)` | Y | — |
| `status` | 회차 상태 | `varchar(10)` | N | — |
| `activity_id` | 연결 활동 ID | `uuid` | Y | FK |
| `remind_at` | 알림 예정 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>받은 알림 · notifications (13개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK, UK |
| `pet_id` | 반려동물 ID | `uuid` | Y | FK |
| `notification_type` | 알림 유형 | `varchar(20)` | N | — |
| `occurrence_id` | 일정 회차 ID | `uuid` | Y | FK |
| `email_id` | 이메일 ID | `uuid` | Y | FK |
| `dedupe_key` | 중복 방지 키 | `varchar(100)` | N | UK |
| `remind_at` | 알림 기준 일시 | `timestamptz` | N | — |
| `title` | 제목 | `varchar(160)` | N | — |
| `body` | 내용 | `varchar(500)` | N | — |
| `target_date` | 이동할 날짜 | `date` | Y | — |
| `read_at` | 확인 일시 | `timestamptz` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>이메일 발송 · outbound_emails (11개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK, UK |
| `bundle_key` | 묶음 키 | `varchar(100)` | N | UK |
| `status` | 발송 상태 | `varchar(10)` | N | — |
| `attempts` | 시도 횟수 | `smallint` | N | — |
| `next_attempt_at` | 다음 시도 일시 | `timestamptz` | N | — |
| `sent_at` | 발송 일시 | `timestamptz` | Y | — |
| `operator_notified_at` | 운영 통보 일시 | `timestamptz` | Y | — |
| `error_code` | 실패 사유 코드 | `varchar(50)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

### A.7 지식(RAG)·운영

검색 조각은 지식 문서에 속한다. 안내 이력은 근거 문서와 메시지를 참조할 수 있다.

```mermaid
erDiagram
    knowledge_documents ||--o{ knowledge_chunks : "조각으로 나뉜다"
    knowledge_documents |o--o{ guidance_events : "근거가 된다"
    messages |o--o{ guidance_events : "안내를 일으킨다"
```

<details>
<summary>상세 ERD · 외래 키 4개</summary>

**지식 조각**

```mermaid
erDiagram
    knowledge_documents ||--o{ knowledge_chunks : "document_id"
```

**정보 안내 이력**

```mermaid
erDiagram
    pets ||--o{ guidance_events : "pet_id, user_id"
    messages |o--o{ guidance_events : "message_id"
    knowledge_documents |o--o{ guidance_events : "knowledge_document_id"
```

</details>

<details>
<summary>관계 유형·필수 여부·삭제 동작 4건</summary>

| 자식 | 부모 | 부모당 자식 | 부모 참조 | 자식 → 부모 컬럼 | ON DELETE |
| --- | --- | --- | --- | --- | --- |
| `knowledge_chunks` | `knowledge_documents` | 1:N | 필수 | document_id → id | CASCADE |
| `guidance_events` | `pets` | 1:N | 필수 | (pet_id, user_id) → (id, user_id) | CASCADE |
| `guidance_events` | `messages` | 1:N | 선택 | message_id → id | SET NULL |
| `guidance_events` | `knowledge_documents` | 1:N | 선택 | knowledge_document_id → id | SET NULL |

</details>

<details>
<summary>지식 문서 · knowledge_documents (17개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `doc_key` | 문서 식별 이름 | `varchar(200)` | N | UK |
| `category` | 자료 분류 | `varchar(10)` | N | — |
| `species` | 대상 종 | `varchar(5)` | N | — |
| `subject` | 대상 이름 | `varchar(100)` | N | — |
| `aliases` | 다른 이름 | `text[]` | N | — |
| `life_stages` | 대상 생애주기 | `text[]` | Y | — |
| `title` | 자료 제목 | `varchar(200)` | N | — |
| `source_org` | 출처 기관 | `varchar(200)` | N | — |
| `source_url` | 출처 주소 | `varchar(500)` | N | — |
| `license_note` | 이용 허락 | `varchar(300)` | N | — |
| `source_updated_on` | 자료 기준일 | `date` | N | — |
| `review_status` | 검수 상태 | `varchar(10)` | N | — |
| `reviewed_by` | 검수자 | `varchar(100)` | Y | — |
| `reviewed_on` | 검수일 | `date` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>지식 조각 · knowledge_chunks (7개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `document_id` | 지식 문서 ID | `uuid` | N | FK, UK |
| `chunk_index` | 조각 순서 | `integer` | N | UK |
| `content` | 조각 내용 | `text` | N | — |
| `embedding` | 임베딩 | `vector(1536)` | N | — |
| `embedding_model` | 임베딩 모델 | `varchar(100)` | N | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>정보 안내 이력 · guidance_events (9개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `user_id` | 회원 ID | `uuid` | N | FK |
| `pet_id` | 반려동물 ID | `uuid` | N | FK, UK |
| `event_type` | 안내 종류 | `varchar(20)` | N | — |
| `evidence_status` | 근거 상태 | `varchar(10)` | N | — |
| `message_id` | 관련 메시지 ID | `uuid` | Y | FK |
| `knowledge_document_id` | 근거 문서 ID | `uuid` | Y | FK |
| `dedupe_key` | 중복 방지 키 | `varchar(200)` | Y | UK |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>백그라운드 작업 · jobs (12개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `job_type` | 작업 종류 | `varchar(50)` | N | — |
| `payload` | 작업 정보 | `jsonb` | N | — |
| `subject_user_id` | 대상 회원 ID | `uuid` | Y | — |
| `status` | 작업 상태 | `varchar(10)` | N | — |
| `attempts` | 시도 횟수 | `smallint` | N | — |
| `max_attempts` | 최대 시도 횟수 | `smallint` | N | — |
| `run_after` | 실행 가능 일시 | `timestamptz` | N | — |
| `locked_until` | 작업 잠금 기한 | `timestamptz` | Y | — |
| `error_code` | 실패 사유 코드 | `varchar(50)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |
| `updated_at` | 수정 일시 | `timestamptz` | N | — |

</details>

<details>
<summary>AI 사용 기록 · ai_usage_logs (11개 컬럼)</summary>

| 컬럼 | 논리명 | 타입 | NULL 허용 | 키 |
| --- | --- | --- | --- | --- |
| `id` | ID | `uuid` | N | PK |
| `purpose` | 사용 목적 | `varchar(50)` | N | — |
| `provider` | AI 제공자 | `varchar(30)` | N | — |
| `model` | 모델 이름 | `varchar(100)` | N | — |
| `status` | 호출 결과 | `varchar(10)` | N | — |
| `input_tokens` | 입력 토큰 수 | `integer` | N | — |
| `output_tokens` | 출력 토큰 수 | `integer` | N | — |
| `latency_ms` | 처리 시간(ms) | `integer` | N | — |
| `estimated_cost_usd` | 예상 비용(USD) | `numeric(12,6)` | Y | — |
| `request_id` | 요청 ID | `varchar(100)` | Y | — |
| `created_at` | 생성 일시 | `timestamptz` | N | — |

</details>

## 부록 B. 변경 이력

| 버전 | 날짜 | 변경 내용 |
| --- | --- | --- |
| v1.5 · 4차 교정 | 2026.12.22 | 상세 ERD 58개 관계에 외래 키 컬럼, 연결 수와 필수 여부 표시. SQL 본문 변경 없음 |
| v1.5 · 3차 교정 | 2026.12.22 | 데이터 접근 경로와 영역별 ERD 재구성, 만료와 삭제 구분. 스키마 변경 없음 |
| v1.5 · 2차 교정 | 2026.12.21 | 명확한 단일 그룹의 자동 저장 조건 명시. 스키마 변경 없음 |
| v1.5 · 1차 교정 | 2026.12.21 | 현행 SQL에 맞춰 사진·임시 문서 관계와 상태 흐름을 정리했다. 파일 삭제, 중복 방지 응답의 보관, DB 제약과 서버 처리의 범위를 구분했다. 스키마 변경 없음 |
| v1.5 (임시) | 2026.12.21 | 문서 구조 재구성(구성도·흐름도 추가, 상세 정의는 테이블 정의서로 분리), DB 운영 환경(로컬·공용) 추가. 팀 v1.4.1의 앨범 변경(albums.expires\_at, notifications.album\_id, album\_ready, expired 삭제) 반영. 시스템 아키텍처 v1.1에 따라 temp\_documents·message\_attachments의 audio 삭제(SQL과 마이그레이션 0002에 반영, 배포 적용 별도 확인) |
| v1.4 (임시) | 2026.12.20 | 기획서 v3.0.6 반영. 다이어리·공유 삭제, 사진 그룹 확인, 글만 있는 게시물, 일회성 앨범(P1), 진료 기록 직접 입력 |
| v1.3 (임시) | 2026.12.20 | P2 대비. `pet_members`, `pet_invitations`, `created_by`, `pets.status` 등 추가 |
| v1.2 (임시) | 2026.12.20 | 기획서 v2.9 반영 |
| v1.1 | 2026.12.18 | JSONB 구조 보완 |
| v1.0 | 2026.12.18 | 최초 작성 |
