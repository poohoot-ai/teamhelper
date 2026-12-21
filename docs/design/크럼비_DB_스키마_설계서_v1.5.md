# 크럼비 DB 스키마 설계서

작성일 2026.12.21 · AIO 2기 2팀 팀 헬퍼

## 1. 문서 정보

이 문서는 크럼비 DB가 **왜 이렇게 생겼는지**를 위에서 아래로 따라가며 설명한다. 테이블별 컬럼, 인덱스, 제약 조건 같은 상세 정의는 별도의 **테이블 정의서(스프레드시트)**에 있다.

| 항목 | 내용 |
| --- | --- |
| 프로젝트 | 크럼비(Crumbie) — AI 기반 반려동물 성장·건강 기록 관리 서비스 |
| 팀 | AIO 2기 2팀 · 팀 헬퍼 |
| 버전 | v1.5 (임시) — v1.4 내용을 설계서 형식으로 재구성하고, 11장에 DB 운영 환경을 추가. 팀 v1.4.1(앨범 즉시 내려받기)과 실시간 음성 인식(audio 삭제) 반영 |
| DBMS | PostgreSQL 16 + pgvector |
| 기준 문서 | 프로젝트 기획서 v3.0.6(팀 검토안), 알림 및 일정 관리 정책 v3.0.6. 다르면 기획서를 따른다 |
| 설계 범위 | P0·P1 전체, P2는 컬럼과 테이블만 미리 준비, P3은 확장 방법만 기술 |
| 테이블 수 | 33개 (P0 29, P1 2, P2 준비 2) |

**함께 보는 문서**

| 문서 | 이 문서와의 관계 |
| --- | --- |
| [테이블 정의서(스프레드시트)](크럼비_테이블_정의서.xlsx) | 테이블 목록, 컬럼, 제약·인덱스, 관계, JSONB 구조, 요구사항 추적 |
| [API 설계서](크럼비_API_설계서_v1.4.md) | 이 DB를 쓰는 API 81개와 호출 흐름 |
| 시스템 아키텍처 (`docs/design/시스템_아키텍처.md`) | 서버 구성, 배포, 자동 복구 |
| `crumbie_schema_v1.4.sql` | 이 설계를 그대로 만든 SQL. 첫 Alembic 마이그레이션의 기준 |

## 2. 한눈에 보기

보호자가 챗봇에 보낸 글·사진·음성·진료 문서를 **활동, 건강, 일정 기록**으로 나눠 저장하고, 그 기록으로 통합 피드, 캘린더, 통계, 건강관리 화면을 만든다. 위험 음식과 일반 질병 질문에는 개인 기록과 분리된 **검수한 지식 자료(RAG)**로 답한다.

### 반드시 지킬 원칙 9가지

아래가 깨지면 서비스 정책을 어기게 된다. 대부분 DB 제약으로 막았고, 막는 방법은 8장에 있다.

1. **통계는 `activities`만 센다.** 진료 문서는 승인할 때 같은 방문의 활동에 연결하거나 활동을 1건 만들어 방문당 1회로 센다. 문서 업로드, 일정 완료, 사진 수는 횟수를 늘리지 않는다.
2. **활동, 건강 메모, 진료 기록은 서로 다른 테이블이다.** "병원 다녀왔어"는 활동, "기침했어"는 건강 메모, 승인한 진단서는 진료 기록이다.
3. **글로 남긴 명확한 기록은 바로 저장하고, 진료 문서와 상황이 섞인 사진은 확인한 뒤 저장한다.**
4. **모르는 값은 비워 둔다.** NULL은 '미기록'이며 '없음'이나 0회와 다르다.
5. **진료 문서의 원본은 남기지 않고, 음성은 서버를 거치지 않는다.** 원본을 지우지 않으면 처리 완료 상태로 바꿀 수 없다.
6. **AI가 본 사진 내용은 추정이다.** 보호자가 확인하기 전에는 게시물과 활동을 만들지 않고, 저장한 뒤에는 추정값을 지운다.
7. **활동 1번은 횟수 1회이다.** 사진이 10장이어도, 게시물을 여러 개로 나눠도 `activities`는 1행이다.
8. **대화를 지워도 기록은 남고, 계정을 지우면 모두 사라진다.**
9. **개인 기록과 RAG 지식은 스키마를 나눈다.** 지식 자료에는 개인 정보를 넣지 않는다.

## 3. 시스템 구성

DB는 FastAPI 서버만 읽고 쓴다. 화면은 Next.js를 거쳐 API를 부르고, 오래 걸리는 일(사진 검수, 진료 문서, 앨범, 메일)은 `jobs` 테이블에 넣어 백그라운드 작업자가 처리한다. 서버 배포와 자동 복구는 시스템 아키텍처 문서에 있다.

```mermaid
```mermaid
flowchart LR
    U["보호자 브라우저<br/>챗봇·피드·건강관리 화면"] -->|HTTPS| FE["프론트엔드 · Next.js<br/>/api 요청을 백엔드로 전달"]
    FE -->|"/api/v1 요청"| API["백엔드 API · FastAPI<br/>API 81개, 기록의 주인 확인<br/>DB에 접근하는 유일한 통로"]
    API -->|"작업 등록(jobs)"| W["백그라운드 작업자<br/>사진 검수·문서·앨범·메일"]
    subgraph PG["PostgreSQL 16 + pgvector"]
        PUB["public 스키마 · 테이블 31개<br/>서버 계정: 읽기·쓰기"]
        KN["knowledge 스키마 · 테이블 2개 (RAG)<br/>서버 계정: 조회만 · 등록은 적재 스크립트 계정"]
    end
    API -->|읽기·쓰기| PG
    API --> FILE["파일 저장소 · 로컬 볼륨 / S3<br/>사진·썸네일, 앨범 PDF(내려받을 때까지)<br/>진료 문서 임시 파일은 서버 디스크"]
    API --> EXT["외부 서비스<br/>OpenAI, 카카오·구글 로그인, Gmail SMTP"]
    W --> EXT
```
```

개인 기록(`public`)과 RAG 자료(`knowledge`)는 같은 DB의 다른 스키마라서, 두 스키마에 서로 다른 권한을 줄 수 있다.

## 4. 데이터 흐름

새 기록은 모두 챗봇에서 시작한다. 명확한 글은 바로 저장하고, 사진 묶음과 진료 문서는 임시 테이블에 머물렀다가 보호자가 확인해야 기록 테이블로 옮겨진다.

```mermaid
```mermaid
flowchart LR
    I1["글·음성으로 기록<br/>산책했어, 4.5kg, 기침해"] --> A1["메시지 API-025<br/>의도·사실 추출 후 바로 저장"] --> T1["activities · health_notes<br/>weight_measurements, 대화는 messages"]
    I2["사진 1~10장<br/>글과 함께 보낼 수 있음"] --> A2["사진 올리기 API-032<br/>2장씩 검수 → 그룹 확인 093"] --> T2["upload_batches → photos<br/>확인 후 feed_posts · activities"]
    I3["진료 문서 사진<br/>가리기·외부 전송 동의"] --> A3["문서 처리 API-052<br/>승인 055 · 직접 입력 095"] --> T3["temp_documents(임시)<br/>승인 후 medical_visits · activities"]
    I4["일정 말하기<br/>매달 1일 심장사상충 약"] --> A4["메시지 API-025<br/>반복 규칙을 회차로 펼침"] --> T4["schedules → schedule_occurrences<br/>알림 시각에 notifications · outbound_emails"]
    I5["음식·질병 질문<br/>초콜릿 먹었어"] --> A5["메시지 API-025 + RAG<br/>검수한 자료만, 같은 종만"] --> T5["knowledge_chunks 조회<br/>안내 이력은 guidance_events"]
    classDef act stroke-width:3px
    class T1,T2,T3 act
```
```

강조한 3개 경로는 `activities`를 만든다. 통계와 캘린더는 `activities`만 세므로, 사진 수·문서 업로드·일정 완료는 횟수를 늘리지 않는다. 각 경로의 API 호출 순서는 API 설계서 4장에 있다.

## 5. 영역 구성

테이블 33개를 7개 영역으로 나눴다. 모든 기록은 반려동물(`pets`)에 묶이고, 챗봇 메시지에서 활동·건강·일정 기록이 만들어진다.

```mermaid
```mermaid
flowchart TB
    ACC["계정·인증 · 9개<br/>users · auth_identities · auth_sessions · notification_settings · email_verifications<br/>pets · pet_members(P2) · pet_invitations(P2) · idempotency_keys"]
    CHAT["챗봇 · 4개 · 모든 새 기록의 입구<br/>conversations · messages · message_attachments · photo_search_states(P1)"]
    FEED["통합 피드·활동 · 5개<br/>activities · feed_posts · feed_post_tags<br/>upload_batches · photos"]
    HL["건강관리 · 5개<br/>health_profiles · weight_measurements<br/>health_notes · medical_visits · temp_documents"]
    SC["일정·알림 · 4개<br/>schedules · schedule_occurrences<br/>notifications · outbound_emails"]
    KN["지식(RAG) · 3개<br/>knowledge_documents · knowledge_chunks<br/>guidance_events"]
    AL["앨범 · 1개 · P1<br/>albums"]
    OPS["운영 · 2개<br/>jobs · ai_usage_logs"]
    ACC -->|"모든 기록은 (pet_id, user_id)로 pets에 묶임"| CHAT
    CHAT --> FEED & HL & SC & KN
    FEED -->|게시물로 구성| AL
    HL & SC -->|오래 걸리는 작업| OPS
```
```

| 영역 | 테이블 | 핵심 관계 |
| --- | --- | --- |
| 계정·인증 | 9개 (P2 준비 2개 포함) | 회원 1명에 로그인 수단 1개, 반려동물 1마리(`uq_pets_user_id`) |
| 챗봇 | 4개 | 메시지가 활동·건강 메모·몸무게·일정을 만들고, 대화를 지워도 기록은 남는다 |
| 통합 피드·활동 | 5개 | 게시물 여러 개가 활동 1건을 가리킬 수 있다. 통계는 `activities`만 센다 |
| 건강관리 | 5개 | 승인한 진료 기록(`medical_visits`)은 같은 방문의 병원 활동에 연결된다 |
| 일정·알림 | 4개 | 일정은 회차로 펼쳐지고, 완료한 회차는 활동에 연결만 하며 횟수를 늘리지 않는다 |
| 앨범(P1) | 1개 | 저장된 게시물로 쪽을 구성하고, 확정하면 PDF를 바로 내려받게 한 뒤 지운다 |
| 지식(RAG)·운영 | 5개 | 지식 문서·조각은 `knowledge` 스키마, 안내 이력·작업·AI 사용 기록은 `public` |

### 5.1 전체 관계 (ERD)

테이블 사이의 관계만 그렸다. 컬럼까지 그린 영역별 ERD는 부록 A에, 관계별 연결 컬럼은 테이블 정의서의 '관계' 탭에 있다. `jobs`와 `ai_usage_logs`는 다른 테이블과 FK로 연결하지 않아 그림에 없다.

```mermaid
erDiagram
    users ||--o| auth_identities : "가입에 사용한다"
    users ||--o{ auth_sessions : "로그인한다"
    users ||--o| notification_settings : "알림을 설정한다"
    users ||--o{ email_verifications : "수신을 확인한다"
    users ||--o| pets : "등록한다"
    pets ||--o| pet_members : "함께 관리된다"
    users ||--o{ pet_members : "가족으로 참여한다"
    pets ||--o{ pet_invitations : "초대를 보낸다"
    users ||--o{ idempotency_keys : "저장을 요청한다"
    pets ||--o{ conversations : "대화에 연결된다"
    users |o--o{ conversations : "작성한다"
    conversations ||--o{ messages : "메시지를 담는다"
    messages ||--o{ message_attachments : "첨부를 가진다"
    photos |o--o{ message_attachments : "첨부된다"
    temp_documents |o--o{ message_attachments : "첨부된다"
    conversations ||--o| photo_search_states : "검색 조건을 기억한다"
    pets ||--o{ activities : "활동한다"
    messages |o--o{ activities : "활동을 만든다"
    users |o--o{ activities : "작성한다"
    pets ||--o{ feed_posts : "게시물을 가진다"
    users |o--o{ feed_posts : "작성한다"
    activities |o--o{ feed_posts : "피드에 보인다"
    messages |o--o{ feed_posts : "게시물을 만든다"
    pets ||--o{ upload_batches : "사진을 올린다"
    messages |o--o| upload_batches : "사진을 함께 보낸다"
    pets ||--o{ photos : "사진에 담긴다"
    feed_posts ||--o{ photos : "사진을 담는다"
    upload_batches |o--o{ photos : "사진을 담는다"
    feed_posts ||--o{ feed_post_tags : "태그를 가진다"
    pets ||--o| health_profiles : "건강 프로필을 가진다"
    pets ||--o{ weight_measurements : "몸무게를 잔다"
    medical_visits |o--o{ weight_measurements : "몸무게의 출처가 된다"
    messages |o--o{ weight_measurements : "몸무게를 남긴다"
    users |o--o{ weight_measurements : "작성한다"
    pets ||--o{ health_notes : "건강 메모를 가진다"
    medical_visits |o--o{ health_notes : "메모와 연결된다"
    messages |o--o{ health_notes : "메모를 만든다"
    users |o--o{ health_notes : "작성한다"
    pets ||--o{ medical_visits : "진료받는다"
    activities |o--o{ medical_visits : "같은 방문으로 연결된다"
    users |o--o{ medical_visits : "작성한다"
    pets ||--o{ temp_documents : "문서를 처리한다"
    medical_visits |o--o| temp_documents : "승인 결과로 만들어진다"
    pets ||--o{ albums : "앨범의 주인공이 된다"
    pets ||--o{ schedules : "일정을 가진다"
    messages |o--o{ schedules : "일정을 만든다"
    users |o--o{ schedules : "작성한다"
    schedules ||--o{ schedule_occurrences : "회차를 가진다"
    activities |o--o{ schedule_occurrences : "완료 회차와 연결된다"
    users ||--o{ notifications : "알림을 받는다"
    schedule_occurrences |o--o{ notifications : "알림을 보낸다"
    pets |o--o{ notifications : "알림의 대상이 된다"
    outbound_emails |o--o{ notifications : "알림을 묶어 보낸다"
    users ||--o{ outbound_emails : "이메일을 받는다"
    knowledge_documents ||--o{ knowledge_chunks : "조각으로 나뉜다"
    pets ||--o{ guidance_events : "안내 대상이 된다"
    messages |o--o{ guidance_events : "안내를 일으킨다"
    knowledge_documents |o--o{ guidance_events : "근거가 된다"
```

이 설계를 그대로 만든 SQL은 `crumbie_schema_v1.4.sql`이며, DB 도구(DBeaver, pgAdmin)에 열면 컬럼 단위 ERD도 자동으로 그려진다.

## 6. 공통 설계 규칙

모든 테이블은 아래 규칙을 따른다. 시트의 컬럼 정의도 이 규칙을 전제로 읽는다.

| 항목 | 규칙 | 이유 |
| --- | --- | --- |
| 이름 | 소문자 snake\_case. 테이블은 복수형(`photos`), FK는 `대상_id`(`photo_id`) | API JSON 필드명과 같아 변환이 필요 없다 |
| 기본 키 | `uuid`, 앱에서 UUID v7로 생성. 부모에 딸린 테이블(설정·프로필·태그)은 부모 ID를 기본 키로 쓴다 | 다음 번호를 추측할 수 없고, 만든 순서대로 정렬된다 |
| 시각 | `timestamptz`, UTC로 저장하고 화면에서 한국 시각으로 바꾼다 | 서버 위치가 바뀌어도 어긋나지 않는다 |
| 날짜만 있는 값 | `date`. '오늘', '지난주'는 Asia/Seoul 기준으로 계산해 저장 | UTC로 바꾸면 하루 밀릴 수 있다 |
| 일정 시각 | `date`와 `time`으로 나눠 한국 시각 그대로 저장 | 시각 없는 일정과 매월 반복을 정확히 표현 |
| 상태·유형 값 | `varchar` + `CHECK`, 영문 소문자 | 값 추가가 쉽고 잘못된 값은 DB가 막는다 |
| NULL | '미기록' 또는 '해당 없음'일 때만 허용 | 미기록을 0으로 오해하지 않게 한다(NFR-018) |
| 생성·수정 일시 | 모든 테이블에 `created_at`, 고치는 테이블에는 `updated_at`(DB 트리거가 갱신) | 갱신 누락 방지 |
| 삭제 | 실제로 지운다(소프트 삭제 없음). 연결된 행은 9장을 따른다 | 탈퇴 시 전체 삭제(FR-009)를 단순하게 지킨다 |
| JSONB | 통째로 읽고 쓰는 값에만 사용. 구조는 테이블 정의서의 ‘JSONB 구조’ 탭에 고정 | 검색·집계할 값은 컬럼이어야 한다 |

### 기록의 주인 표시

- 기록 테이블은 `user_id`와 `pet_id`를 함께 가진다. 조인 없이 주인을 확인하기 위해서이다.
- 두 값은 `(pet_id, user_id) → pets(id, user_id)` 복합 FK로 묶는다. 다른 회원의 반려동물에 기록을 붙이는 일을 DB가 막는다(NFR-001).
- `user_id`는 항상 반려동물의 소유자이고, 실제로 기록한 사람은 `created_by`에 둔다. P2에서 가족이 기록해도 같은 제약을 쓴다.
- 메시지, 태그, 일정 회차처럼 부모가 정해진 테이블은 부모를 통해 주인을 확인한다.
- 지금은 계정당 1마리지만 모든 기록에 `pet_id`를 두어 P3 다중 반려동물로 넓힐 수 있다.

## 7. 상태 변화

처리 단계가 있는 테이블은 `status` 컬럼으로 진행을 추적한다. 화살표 방향으로만 바뀌며, 괄호 안 단계는 필요할 때만 거친다.

| 대상 | 흐름 | 규칙 |
| --- | --- | --- |
| `upload_batches.status` | reviewing → (awaiting\_confirmation) → completed, cancelled | 모든 사진 검수가 끝나야 넘어간다. 상황이 하나로 분명하면 바로 completed, 아니면 확인을 기다린다. 취소하면 사진 파일도 지운다 |
| `photos.review_status` | pending → passed, needs\_check, failed | failed는 다시 시도하면 pending. 보호자가 그룹을 확인하고 저장하면 needs\_check와 failed도 passed |
| `temp_documents.status` (진료 문서) | uploaded → processing → (needs\_confirmation) → review → completed | 동의하고 개인정보 검사를 통과한 가린 이미지만 외부 AI로 보낸다. 위험이 남으면 needs\_confirmation에서 멈추고 더 가리기·다시 찍기·직접 입력을 고르게 한다 |
| `temp_documents.status` (중단) | 어느 단계에서든 → cancelled, failed, expired | 원본과 초안을 지운 뒤 상태를 바꾼다 |
| `albums.status` (P1) | preparing → review → rendering → completed | 실패하면 failed이고 만들던 파일을 지운다. PDF 만들기에 실패했으면 다시 rendering으로 갈 수 있다. 내려받거나 취소하면 파일과 행을 지우며 되살리지 않는다 |
| `schedule_occurrences.status` | planned ↔ done, planned ↔ skipped | 예정으로 되돌리면 연결한 활동도 해제 |
| `outbound_emails.status` | pending → sent, failed, cancelled | 처음 실패하면 15분 뒤 1번만 재시도, 또 실패하면 failed로 끝내고 운영 담당자에게 알림 |
| `conversations.state` | idle ↔ awaiting\_clarification | 답을 받거나 다른 이야기를 하면 idle로 돌아간다 |

## 8. 업무 규칙과 보장 방법

규칙마다 **DB가 막는지, API 서버가 지키는지**를 정했다. 서버 담당 규칙은 테스트로 확인한다. 제약 이름은 테이블 정의서의 '제약·인덱스' 탭에서 찾을 수 있다.

| 영역 | 규칙 | 보장 | 방법 | 요구사항 |
| --- | --- | --- | --- | --- |
| 계정 | 계정당 반려동물 1마리 | DB | `uq_pets_user_id` | FR-004 |
| 계정 | 반려동물 삭제 후 재등록 차단 | 서버 | `users.pet_registered_at`에 값이 있으면 거절 | NFR-015 |
| 계정 | 같은 이메일이라도 카카오와 구글은 별도 회원 | DB + 서버 | 제공자 회원 ID로만 로그인, `uq_auth_identities_user_id`로 추가 연결 차단 | FR-001, FR-005, FR-006 |
| 계정 | 소셜 계정 1개는 한 회원에게만 | DB | `uq_auth_identities_provider_user` | FR-001, FR-002 |
| 계정 | 다른 회원의 기록 접근 차단 | DB + 서버 | 복합 FK로 잘못된 연결을 막고, 조회·수정은 서버가 `user_id` 검사 | NFR-001, NFR-004 |
| 공통 | 재전송해도 기록은 1건 | DB | `idempotency_keys` PK, `uq_activities_source_item`, `uq_health_notes_source_item` | FR-043, NFR-013 |
| 피드 | 사진은 한 번에 최대 10장 | DB | `ck_photos_batch_position`, `ck_photos_position` | FR-035 |
| 피드 | 빈 게시물 금지 | 서버 | 사진이 0장이면 글이 있어야 저장. 사진을 지울 때도 같은 규칙 | FR-028, NFR-019 |
| 피드 | 사진 검수는 2장씩, 원본은 한 번만 전송 | 서버 | 올린 순서대로 2장씩 `jobs`에 넣고, 전체 비교는 `photos.analysis` 요약만 사용 | FR-030, FR-035, NFR-044 |
| 피드 | 확인 전에는 게시물과 활동을 만들지 않음 | DB + 서버 | `photos.post_id`를 비워 두고 확인 API에서만 채움. `ck_photos_analysis`로 추정값 제거 | FR-036, NFR-016 |
| 피드 | 게시물을 나눠도 활동은 1건 | DB | 여러 `feed_posts.activity_id`가 활동 1건을 가리킴. 통계는 `activities`만 | FR-043, FR-046 |
| 피드 | 게시물 날짜와 활동 날짜는 따로 바꿈 | 서버 | 연결된 활동이 있으면 함께 바꿀지 확인, 고르지 않으면 거절 | FR-033 |
| 앨범 | 앨범 결과물을 보관하지 않음(P1) | DB + 서버 | `ck_albums_completed`. 내려받기·실패·취소 때 file\_delete 작업으로 파일 삭제 | FR-060, FR-063 |
| 건강 | 같은 방문은 글과 문서가 함께 있어도 1회 | DB + 서버 | 승인할 때 `medical_visits.activity_id`를 채우고, 후보가 있으면 보호자가 같은 방문인지 고름 | FR-052, FR-057, FR-069 |
| 건강 | 승인 전 문서·일정 완료로 횟수가 늘지 않음 | 설계 | 승인 API에서만 문서 활동을 만들고, 일정 완료는 활동을 만들지 않음 | FR-067, FR-069 |
| 건강 | 미기록과 0회 구분 | 서버 | 기간에 활동이 하나도 없으면 '기록 없음', 다른 활동만 있으면 해당 유형은 0회 | FR-069 |
| 건강 | 몸무게는 하루 1건 | DB | `uq_weight_measurements_pet_day`. 같은 날 입력하면 값을 교체 | FR-050 |
| 건강 | 승인하지 않은 진료 내용은 기록이 아님 | DB + 서버 | 초안은 `temp_documents`에만. `medical_visits`는 승인·직접 입력 API에서만 생성 | FR-052, NFR-017 |
| 건강 | 동의와 검사 없이 문서를 외부로 보내지 않음 | 서버 | `consented_at`이 있고 남은 개인정보 위험이 없을 때만 가린 이미지 전송 | FR-048, NFR-007, NFR-008 |
| 건강 | 진료 문서(가린 이미지 포함) 원본 폐기 | DB | `ck_temp_documents_disposed` | FR-023, NFR-007 |
| 알림 | 확인되지 않은 주소로 메일을 보내지 않음 | DB + 서버 | `ck_notification_settings_verified`, 발송 직전 재확인 | FR-070, NFR-025 |
| 알림 | 같은 알림·메일 중복 금지 | DB | `uq_notifications_dedupe`, `uq_outbound_emails_bundle` | NFR-025 |
| 알림 | 메일 재시도는 1회 | DB | `ck_outbound_emails_attempts`. 최종 실패는 `operator_notified_at`으로 통보 여부 확인 | FR-070, NFR-025 |
| 알림 | 산책 일정은 알림을 보내지 않음 | 서버 | `schedule_type`이 walk이면 `remind_at`을 비움 | 알림 정책 1장 |
| RAG | 같은 섭취 사건의 경고는 1번 | DB | `uq_guidance_events_dedupe` | NFR-024 |
| RAG | 검수된 자료만 답변에 사용 | DB + 서버 | `ck_knowledge_documents_review`, 검색할 때 `reviewed`와 종 조건 적용 | NFR-021 |
| RAG | 경고 실패가 기록 저장을 막지 않음 | 서버 | 기록 저장과 RAG 검색을 별도 트랜잭션으로 처리 | NFR-023, NFR-024 |

## 9. 삭제 규칙

회원을 지우면 `pets`를 거쳐 모든 개인 기록이 함께 지워진다. 대화를 지우면 메시지만 지워지고 그 대화로 만든 기록은 남는다. 테이블별 FK 삭제 동작은 테이블 정의서의 '관계' 탭에 있다.

### 9.1 부모가 삭제될 때

- **함께 삭제(CASCADE)**: 부모가 지워지면 같이 지운다.
- **연결만 해제(SET NULL)**: 행은 남기고 연결만 비운다.

| 삭제하는 것 | 함께 삭제 | 연결만 해제 |
| --- | --- | --- |
| 회원 탈퇴 | `auth_identities`, `auth_sessions`, `notification_settings`, `email_verifications`, `pets`, `pet_members`, `idempotency_keys`, `notifications`, `outbound_emails` | `conversations`, `activities`, `feed_posts`, `weight_measurements`, `health_notes`, `medical_visits`, `schedules` |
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
- `jobs`에는 삭제 결과 확인용 작업 행만 남고 개인정보는 없다.

### 9.2 파일 삭제

DB 행을 지워도 파일 저장소의 파일은 남으므로 따로 지운다.

- **사진·앨범**: 행을 지우는 트랜잭션에서 `jobs`에 `file_delete` 작업을 넣고 작업자가 파일을 지운다. 실패하면 다시 시도한다.
- **진료 문서**: 파일을 먼저 지우고, 성공한 뒤 경로와 초안을 비우며 상태를 끝낸다. 실패하면 상태가 끝나지 않아 정리 작업이 다시 시도한다.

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
| 파일 저장소 | 사진 원본·썸네일, 앨범 PDF. 로컬은 Docker 볼륨, 운영은 S3 비공개 버킷. 진료 문서 임시 파일은 파일 저장소가 아니라 서버 디스크의 임시 폴더(백업 제외) | 큰 파일은 DB에 넣지 않고 경로만 저장 |

### 10.2 파일 경로

| 경로 | 내용 | 지우는 때 |
| --- | --- | --- |
| `photos/{user_id}/{uuid}` | 사진 원본과 썸네일 | 사진 삭제, 업로드 취소·만료, 탈퇴 |
| `albums/{user_id}/{uuid}` | 앨범 PDF(P1) | 내려받은 뒤, 실패, 취소, 탈퇴 |
| `temp/{user_id}/{uuid}` | 진료 문서 원본과 가린 이미지 (서버 임시 폴더) | 처리 완료·취소·실패 즉시, 늦어도 1시간 안 |

- 파일은 모두 비공개이며 API가 주인을 확인한 뒤 내려준다. 로그인하지 않은 사람에게 보여주는 주소는 만들지 않는다.
- 사진은 위치(GPS)와 기기 정보를 지운 뒤 저장한다(NFR-009).
- 건강기록 PDF는 요청할 때 만들어 바로 내려주고 저장하지 않는다.

### 10.3 보관 기간

| 데이터 | 보관 기간 | 정리 방법 |
| --- | --- | --- |
| 확정 기록, 사진 | 보호자가 지울 때까지 | 보호자 삭제 또는 탈퇴 |
| 임시 문서 원본·초안 | 처리 즉시 삭제, 최대 1시간 | 정리 작업이 `expires_at` 확인 |
| 임시 문서 처리 상태 행 | 7일 | 정리 작업이 삭제 |
| 확인하지 않은 사진 묶음 | 7일 | 사진 파일과 행 삭제 |
| 끝난 사진 묶음의 처리 이력 | 90일 | 이력만 삭제, 사진은 남음 |
| 앨범 결과 파일과 요청 | 내려받거나 취소할 때까지 | 바로 삭제. 끝내지 않은 앨범은 새 앨범을 만들 때 삭제(그 밖의 때는 12장) |
| 받은 알림, 이메일 발송 기록 | 30일 | 정리 작업이 `created_at` 확인 |
| 중복 요청 방지 키 | 24시간 | 정리 작업이 `expires_at` 확인 |
| 만료된 로그인 세션·이메일 확인 | 만료 후 30일 | 정리 작업이 삭제 |
| 완료된 작업, AI 사용 기록 | 90일(탈퇴 작업은 백업 보관 기간이 끝날 때까지) | 정리 작업이 삭제 |

## 11. 접근 통제, 개인정보, 운영 환경

화면은 DB에 직접 접근하지 않고 FastAPI 서버만 접근한다. 개발은 각자 PC의 로컬 DB에서 하고, 공용 DB에는 시연용 데이터만 둔다.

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

### 11.3 DB 운영 환경

| 환경 | 위치 | 쓰는 사람 | 데이터 |
| --- | --- | --- | --- |
| 로컬 DB | 각자 PC의 Docker(`pgvector/pgvector:pg16`, `localhost:5432`) | 팀원 각자 | 개발·테스트용. 마음대로 초기화해도 됨 |
| 공용 DB | 배포 서버의 PostgreSQL(시스템 아키텍처 기준) 또는 Supabase 프로젝트 1개 | 통합 확인·시연 | 시연용 가짜 데이터만. 실제 개인정보는 넣지 않음 |

**팀 규칙**

1. 개발과 pytest는 로컬 DB에서만 한다. 공용 DB에서 테스트하면 다른 사람의 데이터가 지워진다.
2. 공용 DB 마이그레이션(`alembic upgrade head`)은 dev에 병합된 뒤 백엔드 담당 1명만 실행한다.
3. RAG 자료는 담당자가 공용 DB에 한 번 적재하고, 로컬용으로는 `knowledge` 스키마 덤프를 나눌 준다. 각자 임베딩하면 API 비용이 사람 수만큼 든다.
4. 임베딩 차원(현재 1536)은 자료를 넣기 전에 확정한다. 넣은 뒤에 바꾸면 전부 다시 임베딩해야 한다.

**공용 DB를 Supabase에 둘 때**

| 항목 | 설정 | 이유 |
| --- | --- | --- |
| 자동 생성 API | Data API를 끈다. 시스템 아키텍처는 RLS를 쓰지 않는 구성이라, Data API가 켜져 있으면 테이블이 그대로 노출된다 | 화면에 노출되는 키로 테이블을 직접 읽지 못하게 한다 |
| Supabase Auth | 쓰지 않음 | 카카오·구글 로그인은 FastAPI가 직접 처리한다(FR-001) |
| pgvector | 대시보드에서 켜면 `extensions` 스키마에 설치됨 | 서버 전용 DB 계정을 만들면 그 계정의 search\_path에 `extensions`를 넣는다 |
| 마이그레이션 접속 | 직접 연결(5432) | 풀러를 거치면 DDL과 prepared statement가 실패할 수 있다 |
| 서버 접속 | 직접 연결 또는 풀러(6543). 풀러면 psycopg에 `prepare_threshold=None` | 트랜잭션 모드 풀러는 prepared statement를 지원하지 않는다 |
| 무료 플랜 | DB 500MB, 파일 1GB, 1주일 미사용 시 일시 중지 | 시연 전날 켜져 있는지 확인한다 |

## 12. 확장 계획과 확정할 사항

P2는 기존 기록을 고치거나 옮기지 않고 기능만 붙일 수 있게 준비했다. 아래 '확정할 사항'이 바뀌면 오른쪽 열의 위치만 고치면 된다.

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

### 12.2 기획서 담당자와 정할 것

| 항목 | 지금 적용한 값 | 확인할 내용 |
| --- | --- | --- |
| 확인하지 않은 사진 묶음 | 7일 뒤 사진까지 삭제 | 보관 기간. 기획서에 기준 없음 |
| 사진 AI 검수의 확신 기준 | 상황이 하나로 분명할 때만 바로 저장. 기준값은 설정 | 신뢰도 기준과 정확도 목표(잠정 85%) |
| 내려받지 않은 앨범 | 새 앨범을 만들 때 지움 | 새로 만들지 않거나 내려받기가 끊겼을 때 임시 파일을 지우는 때. 기획서에 기준이 없음 |
| 직접 입력한 진료 기록 | 승인한 문서와 같은 테이블, 병원 방문 1회로 집계 | 집계에 넣을지 |
| 일정 카테고리 | 11개로 저장(기획서 7.2) | 간결하게 묶을지. 화면에서만 묶으면 테이블은 그대로 |
| 알림 메일 재시도 | 1회(기획서, `ck_outbound_emails_attempts`) | 팀 논의에서는 0회로 정한 적이 있음. 0회로 확정되면 제약과 발송 작업만 고침 |
| 음성 키 발급 제한 | 서버 메모리로 셈. 회원별 1분 3회, 하루 30회(잠정). 음성은 서버를 거치지 않아 DB에 남지 않음 | 백엔드를 두 벌 이상 두거나 재시작 초기화가 문제가 되면 DB에 발급 기록을 남길지 |

### 12.3 그 밖에 정할 것

| 항목 | 지금 적용한 값 | 바뀌면 고칠 곳 |
| --- | --- | --- |
| 인증 구현 | FastAPI에서 직접 구현(같은 이메일을 합치지 않는 FR-001 때문) | 외부 인증을 쓰면 `auth_identities`, `auth_sessions` 대체 |
| 공용 DB 위치 | 일반 PostgreSQL과 Supabase 모두 가능 | 접속 설정, 11.3절 |
| 같은 날 몸무게 여러 번 입력 | 마지막 값 1건만 유지 | `uq_weight_measurements_pet_day` |
| 산책·병원·미용이 아닌 활동 | other로 저장, 통계 제외 | `ck_activities_type` |
| 2월 29일 기념일(P1) | 평년에는 2월 28일 | 알림 생성 작업 |
| 운영 담당자 통보 방법 | 배포 설정으로 지정 | 발송 작업 |
| 임베딩 모델 | 1536차원 | `knowledge_chunks.embedding` 차원, 전체 재적재 |
| 반려동물 품종 | 받지 않음(FR-010에 없음) | `pets`에 컬럼 추가 |

## 부록 A. 영역별 ERD (컬럼 포함)

컬럼은 `타입 컬럼명 키 "논리명"` 순서로 적었다. 모든 테이블에 있는 생성·수정 일시는 생략했다. 컬럼이 없는 상자는 다른 영역의 테이블이다. 컬럼의 타입 길이, NULL, 기본값, 설명은 테이블 정의서의 '컬럼' 탭에 있다.

### A.1 계정·인증

```mermaid
erDiagram
    users ||--o| auth_identities : "가입에 사용한다"
    users ||--o{ auth_sessions : "로그인한다"
    users ||--o| notification_settings : "알림을 설정한다"
    users ||--o{ email_verifications : "수신을 확인한다"
    users ||--o| pets : "등록한다"
    pets ||--o| pet_members : "함께 관리된다"
    users ||--o{ pet_members : "가족으로 참여한다"
    pets ||--o{ pet_invitations : "초대를 보낸다"
    users ||--o{ idempotency_keys : "저장을 요청한다"
    users {
        uuid id PK "ID"
        varchar status "계정 상태"
        timestamptz pet_registered_at "반려동물 최초 등록 일시"
        timestamptz last_seen_at "마지막 접속 일시"
    }
    auth_identities {
        uuid id PK "ID"
        uuid user_id FK, UK "회원 ID"
        varchar provider UK "로그인 제공자"
        varchar provider_user_id UK "제공자 회원 ID"
        varchar email "제공자 이메일"
    }
    auth_sessions {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        varchar refresh_token_hash UK "리프레시 토큰 해시"
        varchar previous_token_hash "직전 토큰 해시"
        timestamptz expires_at "만료 일시"
        timestamptz revoked_at "폐기 일시"
    }
    notification_settings {
        uuid user_id PK, FK "회원 ID"
        varchar email "알림용 이메일"
        timestamptz email_verified_at "수신 확인 일시"
        boolean email_enabled "이메일 알림 사용"
    }
    email_verifications {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        varchar email "확인할 이메일"
        varchar token_hash UK "확인 토큰 해시"
        timestamptz expires_at "만료 일시"
        timestamptz used_at "사용 일시"
    }
    pets {
        uuid id PK "ID"
        uuid user_id FK, UK "회원 ID"
        varchar name "이름"
        varchar species "종류"
        integer age_value "입력 나이"
        varchar age_unit "나이 단위"
        date age_reference_date "나이 기준일"
        date birth_date "생년월일"
        date adopted_on "입양일"
        varchar status "상태"
        date status_changed_on "상태 변경일"
        varchar profile_photo_key "대표 사진 경로"
    }
    pet_members {
        uuid pet_id PK, FK, UK "반려동물 ID"
        uuid user_id PK, FK "회원 ID"
        timestamptz joined_at "참여 일시"
    }
    pet_invitations {
        uuid id PK "ID"
        uuid pet_id FK "반려동물 ID"
        varchar token_hash UK "초대 토큰 해시"
        timestamptz expires_at "만료 일시"
        timestamptz accepted_at "수락 일시"
        timestamptz revoked_at "취소 일시"
    }
    idempotency_keys {
        uuid user_id PK, FK "회원 ID"
        varchar idempotency_key PK "요청 키"
        varchar request_hash "요청 해시"
        integer status_code "응답 코드"
        jsonb response_body "응답 본문"
        timestamptz expires_at "만료 일시"
    }
```

### A.2 챗봇

```mermaid
erDiagram
    pets ||--o{ conversations : "대화에 연결된다"
    users |o--o{ conversations : "작성한다"
    conversations ||--o{ messages : "메시지를 담는다"
    messages ||--o{ message_attachments : "첨부를 가진다"
    photos |o--o{ message_attachments : "첨부된다"
    temp_documents |o--o{ message_attachments : "첨부된다"
    conversations ||--o| photo_search_states : "검색 조건을 기억한다"
    conversations {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        varchar title "대화 제목"
        varchar state "대화 상태"
        jsonb pending_payload "확인 대기 내용"
        jsonb follow_up "이어서 묻는 내용"
        timestamptz last_message_at "마지막 메시지 일시"
    }
    messages {
        uuid id PK "ID"
        uuid conversation_id FK "대화 ID"
        varchar role "작성 주체"
        text content "내용"
        varchar input_source "입력 방식"
        text_array intents "분류된 의도"
        jsonb result "처리 결과"
    }
    message_attachments {
        uuid id PK "ID"
        uuid message_id FK "메시지 ID"
        varchar kind "첨부 종류"
        uuid photo_id FK "사진 ID"
        uuid temp_document_id FK "임시 문서 ID"
    }
    photo_search_states {
        uuid conversation_id PK, FK "대화 ID"
        jsonb conditions "검색 조건"
        uuid_array result_post_ids "결과 게시물 ID"
    }
```

### A.3 통합 피드·활동

```mermaid
erDiagram
    pets ||--o{ activities : "활동한다"
    messages |o--o{ activities : "활동을 만든다"
    users |o--o{ activities : "작성한다"
    pets ||--o{ feed_posts : "게시물을 가진다"
    users |o--o{ feed_posts : "작성한다"
    activities |o--o{ feed_posts : "피드에 보인다"
    messages |o--o{ feed_posts : "게시물을 만든다"
    pets ||--o{ upload_batches : "사진을 올린다"
    messages |o--o| upload_batches : "사진을 함께 보낸다"
    pets ||--o{ photos : "사진에 담긴다"
    feed_posts ||--o{ photos : "사진을 담는다"
    upload_batches |o--o{ photos : "사진을 담는다"
    feed_posts ||--o{ feed_post_tags : "태그를 가진다"
    activities {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        varchar activity_type "활동 유형"
        varchar title "제목"
        text description "설명"
        text raw_text "사용자 원문"
        date occurred_on "활동일"
        varchar date_source "활동일 출처"
        varchar time_of_day "시간대"
        time occurred_time "활동 시각"
        timestamptz posted_at "게시 일시"
        varchar input_source "입력 방식"
        uuid source_message_id FK, UK "출처 메시지 ID"
        smallint item_index UK "메시지 내 순번"
    }
    feed_posts {
        uuid id PK, UK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK, UK "반려동물 ID"
        uuid activity_id FK "연결 활동 ID"
        text content "기록 글"
        date activity_date "활동일"
        varchar activity_date_source "활동일 출처"
        uuid created_by FK "작성자 ID"
        timestamptz posted_at "게시 일시"
        uuid source_message_id FK, UK "출처 메시지 ID"
        smallint item_index UK "메시지 내 순번"
    }
    upload_batches {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid message_id FK, UK "메시지 ID"
        varchar status "처리 상태"
        jsonb proposal "그룹 제안"
        smallint proposed_group_count "제안한 그룹 수"
        boolean was_corrected "그룹 수정 여부"
        timestamptz expires_at "만료 일시"
        timestamptz completed_at "완료 일시"
    }
    photos {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid batch_id FK, UK "업로드 묶음 ID"
        smallint batch_position UK "올린 순서"
        uuid post_id FK, UK "게시물 ID"
        smallint position UK "게시물 내 순서"
        varchar storage_key "원본 파일 경로"
        varchar thumbnail_key "썸네일 경로"
        varchar mime_type "파일 형식"
        integer width "가로 크기"
        integer height "세로 크기"
        integer size_bytes "파일 크기"
        varchar review_status "검수 상태"
        varchar review_reason "검수 사유 코드"
        jsonb analysis "분류 요약"
        timestamptz reviewed_at "검수 일시"
        varchar comment "한 줄 설명"
        date taken_on "촬영일"
        varchar taken_source "촬영일 출처"
        timestamptz posted_at "게시 일시"
    }
    feed_post_tags {
        uuid post_id PK, FK "게시물 ID"
        varchar tag PK "태그"
        varchar origin "태그 출처"
    }
```

### A.4 건강관리

```mermaid
erDiagram
    pets ||--o| health_profiles : "건강 프로필을 가진다"
    pets ||--o{ weight_measurements : "몸무게를 잔다"
    medical_visits |o--o{ weight_measurements : "몸무게의 출처가 된다"
    messages |o--o{ weight_measurements : "몸무게를 남긴다"
    users |o--o{ weight_measurements : "작성한다"
    pets ||--o{ health_notes : "건강 메모를 가진다"
    medical_visits |o--o{ health_notes : "메모와 연결된다"
    messages |o--o{ health_notes : "메모를 만든다"
    users |o--o{ health_notes : "작성한다"
    pets ||--o{ medical_visits : "진료받는다"
    activities |o--o{ medical_visits : "같은 방문으로 연결된다"
    users |o--o{ medical_visits : "작성한다"
    pets ||--o{ temp_documents : "문서를 처리한다"
    medical_visits |o--o| temp_documents : "승인 결과로 만들어진다"
    health_profiles {
        uuid pet_id PK, FK "반려동물 ID"
        uuid user_id FK "회원 ID"
        boolean is_neutered "중성화 여부"
        varchar allergy_status "알레르기 상태"
        varchar allergy_note "알레르기 내용"
        varchar condition_status "기존 질환 상태"
        varchar condition_note "기존 질환 내용"
    }
    weight_measurements {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK, UK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        date measured_on UK "측정일"
        numeric weight_kg "몸무게(kg)"
        varchar source "입력 출처"
        varchar raw_text "원래 표현"
        uuid medical_visit_id FK "진료 기록 ID"
        uuid source_message_id FK "출처 메시지 ID"
    }
    health_notes {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        date noted_on "기록일"
        varchar note_type "메모 유형"
        text content "내용"
        uuid medical_visit_id FK "연결 진료 ID"
        uuid source_message_id FK, UK "출처 메시지 ID"
        smallint item_index UK "메시지 내 순번"
    }
    medical_visits {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        uuid activity_id FK "병원 활동 ID"
        date visited_on "진료일"
        varchar hospital_name "병원 이름"
        varchar visit_type "진료 구분"
        varchar summary "진료 요약"
        jsonb items "세부 항목"
        varchar document_type "원본 문서 종류"
        varchar entry_method "입력 방법"
        timestamptz approved_at "승인 일시"
    }
    temp_documents {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        varchar kind "처리 종류"
        varchar status "처리 상태"
        varchar storage_key "임시 파일 경로"
        varchar masked_storage_key "가린 이미지 경로"
        varchar mime_type "파일 형식"
        jsonb draft "추출 초안"
        integer masked_count "가린 개인정보 수"
        timestamptz consented_at "전송 동의 일시"
        varchar error_code "실패 사유 코드"
        uuid medical_visit_id FK "승인 결과 ID"
        timestamptz expires_at "만료 일시"
        timestamptz disposed_at "원본 폐기 일시"
    }
```

### A.5 앨범(P1)

```mermaid
erDiagram
    pets ||--o{ albums : "앨범의 주인공이 된다"
    albums {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        varchar status "처리 상태"
        varchar title "제목"
        varchar topic "주제"
        date period_start "기간 시작일"
        date period_end "기간 종료일"
        jsonb pages "쪽 구성"
        varchar storage_key "결과 파일 경로"
        timestamptz completed_at "완료 일시"
        varchar error_code "실패 사유 코드"
    }
```

### A.6 일정·알림

```mermaid
erDiagram
    pets ||--o{ schedules : "일정을 가진다"
    messages |o--o{ schedules : "일정을 만든다"
    users |o--o{ schedules : "작성한다"
    schedules ||--o{ schedule_occurrences : "회차를 가진다"
    activities |o--o{ schedule_occurrences : "완료 회차와 연결된다"
    users ||--o{ notifications : "알림을 받는다"
    schedule_occurrences |o--o{ notifications : "알림을 보낸다"
    pets |o--o{ notifications : "알림의 대상이 된다"
    outbound_emails |o--o{ notifications : "알림을 묶어 보낸다"
    users ||--o{ outbound_emails : "이메일을 받는다"
    schedules {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        uuid created_by FK "작성자 ID"
        varchar title "제목"
        varchar schedule_type "일정 카테고리"
        date starts_on "시작일"
        time start_time "시작 시각"
        varchar rrule "반복 규칙"
        date ends_on "반복 종료일"
        date generated_until "회차 생성 기한"
        uuid source_message_id FK "출처 메시지 ID"
    }
    schedule_occurrences {
        uuid id PK "ID"
        uuid schedule_id FK, UK "일정 ID"
        date original_date UK "원래 날짜"
        date occurs_on "실제 날짜"
        time start_time "시각"
        varchar title_override "회차별 제목"
        varchar status "회차 상태"
        uuid activity_id FK "연결 활동 ID"
        timestamptz remind_at "알림 예정 일시"
    }
    notifications {
        uuid id PK "ID"
        uuid user_id FK, UK "회원 ID"
        uuid pet_id FK "반려동물 ID"
        varchar notification_type "알림 유형"
        uuid occurrence_id FK "일정 회차 ID"
        uuid email_id FK "이메일 ID"
        varchar dedupe_key UK "중복 방지 키"
        timestamptz remind_at "알림 기준 일시"
        varchar title "제목"
        varchar body "내용"
        date target_date "이동할 날짜"
        timestamptz read_at "확인 일시"
    }
    outbound_emails {
        uuid id PK "ID"
        uuid user_id FK, UK "회원 ID"
        varchar bundle_key UK "묶음 키"
        varchar status "발송 상태"
        smallint attempts "시도 횟수"
        timestamptz next_attempt_at "다음 시도 일시"
        timestamptz sent_at "발송 일시"
        timestamptz operator_notified_at "운영 통보 일시"
        varchar error_code "실패 사유 코드"
    }
```

### A.7 지식(RAG)·운영

```mermaid
erDiagram
    knowledge_documents ||--o{ knowledge_chunks : "조각으로 나뉜다"
    pets ||--o{ guidance_events : "안내 대상이 된다"
    messages |o--o{ guidance_events : "안내를 일으킨다"
    knowledge_documents |o--o{ guidance_events : "근거가 된다"
    knowledge_documents {
        uuid id PK "ID"
        varchar doc_key UK "문서 식별 이름"
        varchar category "자료 분류"
        varchar species "대상 종"
        varchar subject "대상 이름"
        text_array aliases "다른 이름"
        text_array life_stages "대상 생애주기"
        varchar title "자료 제목"
        varchar source_org "출처 기관"
        varchar source_url "출처 주소"
        varchar license_note "이용 허락"
        date source_updated_on "자료 기준일"
        varchar review_status "검수 상태"
        varchar reviewed_by "검수자"
        date reviewed_on "검수일"
    }
    knowledge_chunks {
        uuid id PK "ID"
        uuid document_id FK, UK "지식 문서 ID"
        integer chunk_index UK "조각 순서"
        text content "조각 내용"
        vector embedding "임베딩"
        varchar embedding_model "임베딩 모델"
    }
    guidance_events {
        uuid id PK "ID"
        uuid user_id FK "회원 ID"
        uuid pet_id FK, UK "반려동물 ID"
        varchar event_type "안내 종류"
        varchar evidence_status "근거 상태"
        uuid message_id FK "관련 메시지 ID"
        uuid knowledge_document_id FK "근거 문서 ID"
        varchar dedupe_key UK "중복 방지 키"
    }
    jobs {
        uuid id PK "ID"
        varchar job_type "작업 종류"
        jsonb payload "작업 정보"
        uuid subject_user_id "대상 회원 ID"
        varchar status "작업 상태"
        smallint attempts "시도 횟수"
        smallint max_attempts "최대 시도 횟수"
        timestamptz run_after "실행 가능 일시"
        timestamptz locked_until "작업 잠금 기한"
        varchar error_code "실패 사유 코드"
    }
    ai_usage_logs {
        uuid id PK "ID"
        varchar purpose "사용 목적"
        varchar provider "AI 제공자"
        varchar model "모델 이름"
        varchar status "호출 결과"
        integer input_tokens "입력 토큰 수"
        integer output_tokens "출력 토큰 수"
        integer latency_ms "처리 시간(ms)"
        numeric estimated_cost_usd "예상 비용(USD)"
        varchar request_id "요청 ID"
    }
```

## 부록 B. 변경 이력

| 버전 | 날짜 | 변경 내용 |
| --- | --- | --- |
| v1.5 (임시) | 2026.12.21 | 문서 구조 재구성(구성도·흐름도 추가, 상세 정의는 테이블 정의서로 분리), DB 운영 환경(로컬·공용·Supabase) 추가. 팀 v1.4.1의 앨범 변경(albums.expires\_at, notifications.album\_id, album\_ready, expired 삭제) 반영. 시스템 아키텍처 v1.1에 따라 temp\_documents·message\_attachments의 audio 삭제(SQL과 마이그레이션 0002에 반영 필요) |
| v1.4 (임시) | 2026.12.20 | 기획서 v3.0.6 반영. 다이어리·공유 삭제, 사진 그룹 확인, 글만 있는 게시물, 일회성 앨범(P1), 진료 기록 직접 입력 |
| v1.3 (임시) | 2026.12.20 | P2 대비. `pet_members`, `pet_invitations`, `created_by`, `pets.status` 등 추가 |
| v1.2 (임시) | 2026.12.20 | 기획서 v2.9와 4회차 멘토링 반영 |
| v1.1 | 2026.12.18 | JSONB 구조 보완 |
| v1.0 | 2026.12.18 | 최초 작성 |
