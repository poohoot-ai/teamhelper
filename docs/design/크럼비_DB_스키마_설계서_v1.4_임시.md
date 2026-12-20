# 크럼비(Crumbie) 데이터베이스 스키마 설계서

## 1. 문서 정보

| 항목 | 내용 |
|---|---|
| 문서명 | 데이터베이스 스키마 설계서 |
| 프로젝트명 | 크럼비(Crumbie) — AI 기반 반려동물 성장·건강 기록 관리 서비스 |
| 팀 | AIO 2기 2팀 · 팀 헬퍼 |
| 작성일 | 2026.12.20 |
| 버전 | v1.4 (임시) |
| DBMS | PostgreSQL + pgvector |
| 기준 문서 | 프로젝트 기획서 및 요구사항 정의서 v3.0.6(팀 검토안, 2026.12.20), 알림 및 일정 관리 정책 v2.9. 두 문서가 다르면 기획서를 따른다 |
| 설계 범위 | P0(필수)와 P1(확장) 전체. P2는 나중에 기록을 옮기지 않도록 필요한 컬럼과 테이블을 미리 두고, P3은 12장에 확장 방법을 적는다. |

### 변경 이력

| 버전 | 날짜 | 작성자 | 변경 내용 |
|---|---|---|---|
| v1.4 (임시) | 2026.12.20 | 팀 헬퍼 | 기획서 v3.0.6 반영. 다이어리·공유 삭제, 사진 상황 분류와 그룹 확인, 글만 있는 게시물, 일회성 앨범(P1), 진료 기록 직접 입력. 자세한 내용은 아래 표 참조 |
| v1.3 (임시) | 2026.12.20 | 팀 헬퍼 | P2 대비. `pet_members`, `pet_invitations` 추가, 기록 테이블 8개에 `created_by`, `pets.status`, `knowledge_documents.life_stages`, P2 알림·안내 유형 추가. 다이어리 사진 수 제한을 서버로 옮김(DB는 10장까지). P0·P1 동작은 그대로 |
| v1.2 (임시) | 2026.12.20 | 팀 헬퍼 | 기획서 v2.9와 4회차 멘토링 내용 반영 |
| v1.1 | 2026.12.18 | 팀 헬퍼 | API 설계서에 맞춰 6.2절 JSONB 구조 보완(messages.result, temp_documents.draft, diaries.body). 테이블과 컬럼 변경 없음 |
| v1.0 | 2026.12.18 | 팀 헬퍼 | 최초 작성 |

### v1.4에서 바뀐 것

기획서 v3.0.6은 팀 검토안이다. '잠정'이라고 적힌 값은 확정되면 다시 맞춘다. 요구사항 번호도 v3.0.6 번호로 모두 바꿨다.

| 바뀐 내용 | 테이블 | 요구사항 |
|---|---|---|
| 다이어리와 외부 공유 삭제 | `diaries`, `diary_photos`, `share_links` 삭제 | 기획서 2.2 |
| 게시물을 사진 0~10장과 글로 확장. 날짜, 태그, 활동 연결을 사진에서 게시물로 옮김 | `photo_posts` → `feed_posts`, `photo_tags` → `feed_post_tags`, `activity_tags` 삭제 | FR-028, FR-029, FR-033, FR-046 |
| 사진을 2장씩 AI로 검수해 상황별 그룹을 제안하고 확인 후 저장 | `upload_batches` 추가, `photos.batch_id`·`batch_position`·`analysis` | FR-030, FR-035, FR-036 |
| 일회성 앨범과 24시간 보관(잠정) | `albums` 추가, `notifications.album_id` | FR-058~063(P1) |
| 외부 전송 동의, 전송을 보류했을 때 직접 입력 | `temp_documents.consented_at`, `medical_visits.entry_method` | FR-048, NFR-007 |
| 이메일에 병원·투약·접종·기타는 범용 문구만 사용 | 구조 변경 없음(`outbound_emails` 규칙) | 기획서 7.2, NFR-025 |

### 서비스 개요

보호자가 챗봇에 글·사진·음성을 보내면 활동, 건강, 일정 기록으로 정리해 저장한다. 저장된 기록으로 통합 피드, 캘린더, 통계, 건강관리를 보여준다. 사진 여러 장에 서로 다른 상황이 섞였으면 나눌지 확인한 뒤 저장한다. 앨범은 요청할 때 한 번 만들어 준다(P1). 위험 음식과 일반 질병 질문에는 검수한 자료를 근거로 답한다.

### 이 설계에서 반드시 지킬 것

구현할 때 아래 아홉 가지가 깨지면 서비스 정책을 어기게 된다. 대부분 DB 제약으로 막았으며, 막는 방법은 7장에 정리했다.

1. **통계는 `activities`만 센다.** 진료 문서는 승인할 때 같은 방문의 활동에 연결하거나 활동을 1건 만들어 방문당 1회로 센다. 문서 업로드, 일정 완료, 사진 수는 횟수를 늘리지 않는다.
2. **활동, 건강 메모, 진료 기록은 서로 다른 테이블이다.** "병원 다녀왔어"는 활동, "기침했어"는 건강 메모, 승인한 진단서는 진료 기록이다.
3. **글로 남긴 명확한 기록은 바로 저장하고, 진료 문서와 상황이 섞인 사진은 확인한 뒤 저장한다.**
4. **모르는 값은 비워 둔다.** NULL은 '미기록'이며 '없음'이나 0회와 다르다.
5. **진료 문서와 음성의 원본은 남기지 않는다.** 원본을 지우지 않으면 처리 완료 상태로 바꿀 수 없다.
6. **AI가 본 사진 내용은 추정이다.** 보호자가 확인하기 전에는 게시물과 활동을 만들지 않고, 저장한 뒤에는 추정값을 지운다.
7. **활동 1번은 횟수 1회이다.** 사진이 10장이어도, 게시물을 여러 개로 나눠도 `activities`는 1행이다.
8. **대화를 지워도 기록은 남고, 계정을 지우면 모두 사라진다.**
9. **개인 기록과 RAG 지식은 스키마를 나눈다.** 지식 자료에는 개인 정보를 넣지 않는다.

---

## 2. 공통 설계 규칙

| 항목 | 규칙 | 이유 |
|---|---|---|
| 이름 | 소문자 snake_case. 테이블은 복수형(`photos`), FK는 `대상_id`(`photo_id`) | API JSON 필드명 규칙과 같아 변환이 필요 없다 |
| 기본 키 | `uuid`. 앱에서 UUID v7로 만든다. 설정·프로필·태그처럼 부모에 딸린 테이블은 부모 ID를 기본 키로 쓴다 | 주소에 쓰여도 개수나 다음 번호를 추측할 수 없고, 만든 순서대로 정렬된다 |
| 시각 | `timestamptz`, UTC로 저장. 화면에서 한국 시각으로 바꾼다 | 서버 위치가 바뀌어도 시각이 어긋나지 않는다 |
| 날짜만 있는 값 | `date`. '오늘', '지난주'는 한국 시각(Asia/Seoul) 기준으로 계산한 뒤 저장한다 | UTC로 바꾸면 날짜가 하루 밀릴 수 있다 |
| 일정 시각 | `date`와 `time`으로 나눠 한국 시각 그대로 저장 | 시각을 정하지 않은 일정과 매월 반복을 정확히 표현한다 |
| 상태·유형 값 | `varchar` + `CHECK`. 영문 소문자로 저장하고 화면에서 한글로 바꾼다 | 값을 추가하기 쉽고 잘못된 값은 DB가 막는다 |
| NULL | '미기록' 또는 '해당 없음'이라는 뜻이 있을 때만 허용 | 미기록을 정상이나 0으로 오해하지 않게 한다(NFR-018) |
| 생성·수정 일시 | 모든 테이블에 `created_at`. 행을 고치는 테이블에는 `updated_at`을 두고 DB 트리거로 갱신 | 수정 시각 갱신을 코드에서 빠뜨리지 않는다 |
| 삭제 | 실제로 지운다(소프트 삭제 없음). 연결된 행의 처리는 8장을 따른다 | 탈퇴 시 전체 삭제 정책(FR-009)을 단순하게 지킨다 |
| JSONB | 항상 통째로 읽고 쓰는 값에만 사용. 구조는 6.2절에 고정한다 | 검색·집계할 값은 컬럼으로 둬야 한다 |

### 기록의 주인 표시 방법

- 기록 테이블은 `user_id`와 `pet_id`를 함께 가진다. 로그인한 회원의 기록인지 조인 없이 확인하기 위해서이다.
- 두 값은 `(pet_id, user_id) → pets(id, user_id)` 복합 FK로 묶는다. 다른 회원의 반려동물에 기록을 붙이는 일을 DB가 막는다(NFR-001).
- `user_id`는 항상 반려동물의 소유자이고, 실제로 기록한 사람은 `created_by`에 둔다. P2에서 가족이 기록해도 소유자 기준의 제약과 조회를 그대로 쓸 수 있다.
- 메시지, 태그, 일정 회차처럼 부모가 정해진 테이블은 부모를 통해 주인을 확인한다.
- 지금은 계정당 1마리지만 모든 기록에 `pet_id`를 두어 P3 다중 반려동물로 넓힐 수 있게 한다.

---

## 3. 테이블 목록

총 33개이다(P0 29개, P1 2개, P2 준비 2개). 우선순위는 테이블이 처음 필요해지는 단계이다. P2 테이블도 함께 만들되 비워 둔다.

| 번호 | 영역 | 테이블 | 논리명 | 저장하는 것 | 우선순위 |
|---|---|---|---|---|---|
| 1 | 계정·인증 | `users` | 회원 | 크럼비 계정이다. | P0 |
| 2 | 계정·인증 | `auth_identities` | 로그인 수단 | 회원이 가입할 때 쓴 카카오 또는 구글 계정이다. | P0 |
| 3 | 계정·인증 | `auth_sessions` | 로그인 세션 | 로그인 유지와 로그아웃을 관리한다. | P0 |
| 4 | 계정·인증 | `notification_settings` | 알림 설정 | 알림용 이메일과 알림 수신 설정이다. | P0 |
| 5 | 계정·인증 | `email_verifications` | 이메일 수신 확인 | 알림용 이메일로 보낸 확인 링크를 저장한다. | P0 |
| 6 | 계정·인증 | `pets` | 반려동물 | 반려동물 프로필이다. | P0 |
| 7 | 계정·인증 | `pet_members` | 가족 구성원 | 반려동물을 함께 관리하는 회원이다. | P2 |
| 8 | 계정·인증 | `pet_invitations` | 가족 초대 | 가족 초대 링크이다. | P2 |
| 9 | 계정·인증 | `idempotency_keys` | 중복 요청 방지 키 | 같은 저장 요청이 두 번 들어와도 기록이 한 번만 생기도록 요청과 응답을 잠시 보관한다. | P0 |
| 10 | 챗봇 | `conversations` | 대화 | 챗봇 대화 세션이다. | P0 |
| 11 | 챗봇 | `messages` | 메시지 | 대화에서 주고받은 말풍선이다. | P0 |
| 12 | 챗봇 | `message_attachments` | 메시지 첨부 | 메시지에 붙은 사진·임시 문서·음성을 가리킨다. | P0 |
| 13 | 챗봇 | `photo_search_states` | 피드 검색 상태 | 대화별 마지막 피드 검색 조건과 결과이다. | P1 |
| 14 | 통합 피드·활동 | `activities` | 활동 | 실제로 한 활동이다. | P0 |
| 15 | 통합 피드·활동 | `feed_posts` | 피드 게시물 | 통합 피드의 게시물이다. | P0 |
| 16 | 통합 피드·활동 | `upload_batches` | 사진 업로드 묶음 | 챗봇에서 한 번에 보낸 사진 1~10장의 처리 과정이다. | P0 |
| 17 | 통합 피드·활동 | `photos` | 사진 | 피드 사진의 정보이다. | P0 |
| 18 | 통합 피드·활동 | `feed_post_tags` | 피드 태그 | 피드 게시물에 붙은 주제 태그이다. | P0 |
| 19 | 건강관리 | `health_profiles` | 건강 프로필 | 중성화·알레르기·기존 질환 정보이다. | P0 |
| 20 | 건강관리 | `weight_measurements` | 몸무게 측정 | 몸무게 기록이다. | P0 |
| 21 | 건강관리 | `health_notes` | 건강 메모 | 보호자가 말한 증상·투약 사실이다. | P0 |
| 22 | 건강관리 | `medical_visits` | 진료 기록 | 보호자가 승인한 진료 기록이다. | P0 |
| 23 | 건강관리 | `temp_documents` | 임시 처리 문서 | 진료 문서와 음성의 처리 과정을 추적한다. | P0 |
| 24 | 앨범(P1) | `albums` | 앨범 | 통합 피드에서 요청한 일회성 앨범이다. | P1 |
| 25 | 일정·알림 | `schedules` | 일정 | 앞으로 할 일과 반복 규칙이다. | P0 |
| 26 | 일정·알림 | `schedule_occurrences` | 일정 회차 | 일정의 날짜별 실제 회차이다. | P0 |
| 27 | 일정·알림 | `notifications` | 받은 알림 | 상단 알림 아이콘에서 보는 앱 알림이다. | P0 |
| 28 | 일정·알림 | `outbound_emails` | 이메일 발송 | 알림 메일의 발송 대기열이자 발송 결과이다. | P0 |
| 29 | 지식(RAG)·운영 | `knowledge.knowledge_documents` | 지식 문서 | 위험 음식·일반 질병 자료의 출처와 검수 정보이다. | P0 |
| 30 | 지식(RAG)·운영 | `knowledge.knowledge_chunks` | 지식 조각 | 지식 문서를 검색 단위로 나눈 조각과 임베딩이다. | P0 |
| 31 | 지식(RAG)·운영 | `guidance_events` | 정보 안내 이력 | 위험 음식 경고와 음식·질병 답변을 제공한 이력이다. | P0 |
| 32 | 지식(RAG)·운영 | `jobs` | 백그라운드 작업 | 시간이 걸리거나 나중에 다시 시도해야 하는 작업의 대기열이다(사진 검수, 문서 처리, 앨범 만들기, 탈퇴 삭제 등). | P0 |
| 33 | 지식(RAG)·운영 | `ai_usage_logs` | AI 사용 기록 | AI 호출 1번의 사용량과 결과이다. | P0 |

---

## 4. ERD

### 4.1 전체 관계

테이블 사이의 관계만 그렸다. 컬럼은 4.2절의 영역별 ERD에 있다.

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
    pets ||--o{ weight_measurements : "몸무게를 잰다"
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
    albums |o--o{ notifications : "완성을 알린다"
    users ||--o{ outbound_emails : "이메일을 받는다"
    knowledge_documents ||--o{ knowledge_chunks : "조각으로 나뉜다"
    pets ||--o{ guidance_events : "안내 대상이 된다"
    messages |o--o{ guidance_events : "안내를 일으킨다"
    knowledge_documents |o--o{ guidance_events : "근거가 된다"
```

`jobs`와 `ai_usage_logs`는 다른 테이블과 FK로 연결하지 않으므로 그림에 없다.

### 4.2 영역별 ERD

컬럼은 `타입 컬럼명 키 "논리명"` 순서로 적었다. 모든 테이블에 있는 생성·수정 일시는 생략했다. 컬럼이 없는 상자는 다른 영역의 테이블이다.

#### 4.2.1 계정·인증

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

#### 4.2.2 챗봇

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

#### 4.2.3 통합 피드·활동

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

#### 4.2.4 건강관리

```mermaid
erDiagram
    pets ||--o| health_profiles : "건강 프로필을 가진다"
    pets ||--o{ weight_measurements : "몸무게를 잰다"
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

#### 4.2.5 앨범(P1)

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
        timestamptz expires_at "만료 일시"
        varchar error_code "실패 사유 코드"
    }
```

#### 4.2.6 일정·알림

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
    albums |o--o{ notifications : "완성을 알린다"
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
        uuid album_id FK "앨범 ID"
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

#### 4.2.7 지식(RAG)·운영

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

### 4.3 관계 정의표

| 부모 테이블 | 자식 테이블 | 관계 | 연결 컬럼(자식 → 부모) | 설명 |
|---|---|---|---|---|
| `users` | `auth_identities` | 1:1 | `user_id` → `id` | 회원 1명에 소셜 계정 1개. 계정 연결·병합 없음 |
| `users` | `auth_sessions` | 1:N | `user_id` → `id` | 여러 기기에서 동시에 로그인할 수 있음 |
| `users` | `notification_settings` | 1:1 | `user_id` → `id` | 회원당 설정 1개 |
| `users` | `email_verifications` | 1:N | `user_id` → `id` | 주소를 바꾸거나 메일을 다시 보낼 때마다 추가됨 |
| `users` | `pets` | 1:1 | `user_id` → `id` | 계정당 0~1마리. P3에서 UNIQUE를 풀어 1:N으로 확장 |
| `pets` | `pet_members` | 1:1 | `pet_id` → `id` | 소유자 외 최대 1명 |
| `users` | `pet_members` | 1:N | `user_id` → `id` | 탈퇴하면 접근 권한이 사라짐 |
| `pets` | `pet_invitations` | 1:N | `pet_id` → `id` | 다시 초대할 때마다 추가됨 |
| `users` | `idempotency_keys` | 1:N | `user_id` → `id` | 저장 요청마다 1행 |
| `pets` | `conversations` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 대화는 한 반려동물에 연결됨 |
| `users` | `conversations` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `conversations` | `messages` | 1:N | `conversation_id` → `id` | 대화 1개에 메시지 여러 개 |
| `messages` | `message_attachments` | 1:N | `message_id` → `id` | 메시지 1개에 사진 여러 장 |
| `photos` | `message_attachments` | 1:N | `photo_id` → `id` | 사진을 지워도 대화는 유지 |
| `temp_documents` | `message_attachments` | 1:N | `temp_document_id` → `id` | 임시 문서를 지워도 대화는 유지 |
| `conversations` | `photo_search_states` | 1:1 | `conversation_id` → `id` | 대화마다 마지막 조건 1개 |
| `pets` | `activities` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 활동 여러 건 |
| `messages` | `activities` | 1:N | `source_message_id` → `id` | 대화를 지워도 활동은 유지 |
| `users` | `activities` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `pets` | `feed_posts` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 게시물 여러 개 |
| `users` | `feed_posts` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `activities` | `feed_posts` | 1:N | `activity_id` → `id` | 활동 1건을 게시물 여러 개로 나눠도 횟수는 1회 |
| `messages` | `feed_posts` | 1:N | `source_message_id` → `id` | 대화를 지워도 게시물은 유지 |
| `pets` | `upload_batches` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 묶음 여러 개 |
| `messages` | `upload_batches` | 1:1 | `message_id` → `id` | 대화를 지워도 처리 이력은 유지 |
| `pets` | `photos` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 사진 여러 장 |
| `feed_posts` | `photos` | 1:N | `(post_id, pet_id)` → `(id, pet_id)` | 게시물 1개에 사진 1~10장 |
| `upload_batches` | `photos` | 1:N | `batch_id` → `id` | 한 번에 1~10장. 묶음 이력을 지워도 저장한 사진은 유지 |
| `feed_posts` | `feed_post_tags` | 1:N | `post_id` → `id` | 게시물 1개에 태그 여러 개 |
| `pets` | `health_profiles` | 1:1 | `(pet_id, user_id)` → `(id, user_id)` | 반려동물당 1개 |
| `pets` | `weight_measurements` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 측정 여러 건 |
| `medical_visits` | `weight_measurements` | 1:N | `medical_visit_id` → `id` | 진료 기록을 지워도 측정값은 유지 |
| `messages` | `weight_measurements` | 1:N | `source_message_id` → `id` | 대화를 지워도 측정값은 유지 |
| `users` | `weight_measurements` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `pets` | `health_notes` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 메모 여러 건 |
| `medical_visits` | `health_notes` | 1:N | `medical_visit_id` → `id` | 진료 기록을 지워도 메모는 유지 |
| `messages` | `health_notes` | 1:N | `source_message_id` → `id` | 대화를 지워도 메모는 유지 |
| `users` | `health_notes` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `pets` | `medical_visits` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 진료 여러 건 |
| `activities` | `medical_visits` | 1:N | `activity_id` → `id` | 한 번 방문에 진단서·처방전 등 문서 여러 장 |
| `users` | `medical_visits` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `pets` | `temp_documents` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 처리 여러 건 |
| `medical_visits` | `temp_documents` | 1:1 | `medical_visit_id` → `id` | 문서 1건이 진료 기록 1건이 됨 |
| `pets` | `albums` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 요청 여러 건 |
| `pets` | `schedules` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 일정 여러 개 |
| `messages` | `schedules` | 1:N | `source_message_id` → `id` | 대화를 지워도 일정은 유지 |
| `users` | `schedules` | 1:N | `created_by` → `id` | 가족이 남긴 기록도 작성자를 구분(P2) |
| `schedules` | `schedule_occurrences` | 1:N | `schedule_id` → `id` | 일정 1개에 날짜별 회차 여러 개 |
| `activities` | `schedule_occurrences` | 1:N | `activity_id` → `id` | 활동을 지워도 회차 상태는 유지 |
| `users` | `notifications` | 1:N | `user_id` → `id` | 회원 1명이 알림 여러 건 |
| `schedule_occurrences` | `notifications` | 1:N | `occurrence_id` → `id` | 일정을 지워도 받은 알림은 유지 |
| `pets` | `notifications` | 1:N | `pet_id` → `id` | 계정 단위 알림은 반려동물 없이 존재 |
| `outbound_emails` | `notifications` | 1:N | `email_id` → `id` | 같은 날 일정 알림 여러 건을 메일 한 통에 묶음 |
| `albums` | `notifications` | 1:N | `album_id` → `id` | 앨범이 만료돼도 받은 알림은 유지 |
| `users` | `outbound_emails` | 1:N | `user_id` → `id` | 회원 1명에게 날짜별로 여러 통 |
| `knowledge_documents` | `knowledge_chunks` | 1:N | `document_id` → `id` | 문서를 교체하면 조각도 교체 |
| `pets` | `guidance_events` | 1:N | `(pet_id, user_id)` → `(id, user_id)` | 반려동물 1마리에 안내 여러 건 |
| `messages` | `guidance_events` | 1:N | `message_id` → `id` | 대화를 지워도 이력은 유지 |
| `knowledge_documents` | `guidance_events` | 1:N | `knowledge_document_id` → `id` | 자료를 교체해도 이력은 유지 |

---

## 5. 테이블 정의서

- 키: PK(기본 키), FK(외래 키), UK(중복 불가). 여러 컬럼을 묶은 키는 해당 컬럼에 모두 표시하고 인덱스 표에 묶음을 적는다.
- 부모가 삭제될 때의 처리는 8장에 모았다.
- PostgreSQL은 FK에 인덱스를 자동으로 만들지 않으므로 필요한 것만 이유와 함께 추가했다.

### 5.1 계정·인증

#### 5.1.1 users (회원)

| 항목 | 내용 |
|---|---|
| 설명 | 크럼비 계정이다. 회원 1명이 1행이며 모든 개인 기록의 최상위 부모이다. |
| 관련 요구사항 | FR-001~003, FR-009, FR-072(P1), NFR-015 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 회원을 구분하는 ID이다. 이메일이 아니라 이 값으로 기록의 주인을 판단한다. |
| `status` | 계정 상태 | varchar(20) | N | `'active'` |  | active(사용 중), deleting(탈퇴 처리 중). deleting이면 로그인과 모든 API 접근을 막는다. |
| `pet_registered_at` | 반려동물 최초 등록 일시 | timestamptz | Y | - |  | 반려동물을 처음 등록한 시각이다. 값이 있으면 반려동물이 삭제된 뒤에도 재등록을 막는다. |
| `last_seen_at` | 마지막 접속 일시 | timestamptz | Y | - |  | 마지막으로 접속한 시각이다. 7일 미접속 알림(P1)에 쓴다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_users_status` | `status IN ('active', 'deleting')` | 정해진 상태값만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_users` | id | PK(자동) | ID로 1건 조회 |

> 회원은 이메일로 구분하지 않는다. 카카오와 구글의 이메일이 같아도 서로 다른 회원이다.

#### 5.1.2 auth_identities (로그인 수단)

| 항목 | 내용 |
|---|---|
| 설명 | 회원이 가입할 때 쓴 카카오 또는 구글 계정이다. 회원 1명이 1행만 가지며 다른 로그인 수단을 추가로 연결하지 않는다. |
| 관련 요구사항 | FR-001, FR-002, FR-005, FR-006, NFR-006 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 로그인 수단을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK, UK | 이 수단으로 로그인하는 회원의 ID(users.id)이다. |
| `provider` | 로그인 제공자 | varchar(20) | N | - | UK | kakao, google 중 하나이다. |
| `provider_user_id` | 제공자 회원 ID | varchar(255) | N | - | UK | 카카오·구글이 발급한 고유 회원 ID이다. 로그인할 때 회원을 찾는 유일한 기준이다. |
| `email` | 제공자 이메일 | varchar(254) | Y | - |  | 소셜 제공자가 알려준 이메일이다. 내 계정 화면에 보여주기만 하고 회원을 찾거나 합치는 데 쓰지 않는다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_auth_identities_provider` | `provider IN ('kakao', 'google')` | 지원하는 제공자만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_auth_identities` | id | PK(자동) | ID로 1건 조회 |
| `uq_auth_identities_provider_user` | provider, provider_user_id | UNIQUE(자동) | 소셜 로그인 시 회원 찾기. 소셜 계정 1개는 회원 1명에게만 속함 |
| `uq_auth_identities_user_id` | user_id | UNIQUE(자동) | 회원 1명에 로그인 수단 1개만 허용, 내 계정 조회 |

#### 5.1.3 auth_sessions (로그인 세션)

| 항목 | 내용 |
|---|---|
| 설명 | 로그인 유지와 로그아웃을 관리한다. 로그인 1번이 1행이다. |
| 관련 요구사항 | FR-002, FR-009, NFR-004 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 로그인 세션을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 로그인한 회원의 ID(users.id)이다. |
| `refresh_token_hash` | 리프레시 토큰 해시 | varchar(64) | N | - | UK | 현재 유효한 리프레시 토큰의 SHA-256 해시이다. 원문은 저장하지 않는다. |
| `previous_token_hash` | 직전 토큰 해시 | varchar(64) | Y | - |  | 교체되기 직전 토큰의 해시이다. 이 토큰이 다시 들어오면 탈취로 보고 세션을 폐기한다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 이 시각이 지나면 다시 로그인해야 한다. |
| `revoked_at` | 폐기 일시 | timestamptz | Y | - |  | 로그아웃·탈퇴로 세션을 끊은 시각이다. 비어 있으면 유효하다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_auth_sessions` | id | PK(자동) | ID로 1건 조회 |
| `uq_auth_sessions_refresh_token_hash` | refresh_token_hash | UNIQUE(자동) | 토큰 갱신 요청이 올 때 세션 조회 |
| `ix_auth_sessions_user_id` | user_id | 일반 | 탈퇴 시 회원의 모든 세션 폐기 |
| `ix_auth_sessions_previous_token_hash` | previous_token_hash | 일반 | 이미 교체된 토큰의 재사용 감지 |

#### 5.1.4 notification_settings (알림 설정)

| 항목 | 내용 |
|---|---|
| 설명 | 알림용 이메일과 알림 수신 설정이다. 회원 1명당 최대 1행이며, 행이 없으면 앱 알림만 보낸다. |
| 관련 요구사항 | FR-007, FR-070, NFR-025 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `user_id` | 회원 ID | uuid | N | - | PK, FK | 설정 주인인 회원의 ID(users.id)이다. |
| `email` | 알림용 이메일 | varchar(254) | Y | - |  | 일정 알림을 받을 주소이다. 소셜 계정의 이메일과 달라도 되며 자동으로 채우지 않는다. |
| `email_verified_at` | 수신 확인 일시 | timestamptz | Y | - |  | 확인 메일의 링크를 누른 시각이다. 주소를 바꾸면 비운다. |
| `email_enabled` | 이메일 알림 사용 | boolean | N | `false` |  | 이메일로도 알림을 받을지 여부이다. 수신 확인 전에는 켤 수 없다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_notification_settings_verified` | `NOT email_enabled OR (email IS NOT NULL AND email_verified_at IS NOT NULL)` | 확인하지 않은 주소로는 메일 알림을 켤 수 없음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_notification_settings` | user_id | PK(자동) | 회원 ID로 1건 조회 |

> 일정 알림 시각은 당일 오전 6시(한국 시각)로 고정이므로 시각 설정 컬럼을 두지 않는다(FR-065).

#### 5.1.5 email_verifications (이메일 수신 확인)

| 항목 | 내용 |
|---|---|
| 설명 | 알림용 이메일로 보낸 확인 링크를 저장한다. 확인 메일 1통이 1행이다. |
| 관련 요구사항 | FR-007, NFR-025 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 확인 요청을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 확인을 요청한 회원의 ID(users.id)이다. |
| `email` | 확인할 이메일 | varchar(254) | N | - |  | 확인 메일을 보낸 주소이다. 그 사이 주소가 바뀌었는지 비교한다. |
| `token_hash` | 확인 토큰 해시 | varchar(64) | N | - | UK | 링크에 담긴 토큰의 SHA-256 해시이다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 링크를 쓸 수 있는 마지막 시각이다. |
| `used_at` | 사용 일시 | timestamptz | Y | - |  | 링크를 누른 시각이다. 값이 있으면 다시 쓸 수 없다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_email_verifications` | id | PK(자동) | ID로 1건 조회 |
| `uq_email_verifications_token_hash` | token_hash | UNIQUE(자동) | 링크를 눌렀을 때 요청 조회 |
| `ix_email_verifications_user_id` | user_id, created_at DESC | 일반 | 재발송 횟수 제한 확인 |

#### 5.1.6 pets (반려동물)

| 항목 | 내용 |
|---|---|
| 설명 | 반려동물 프로필이다. P0~P2에서는 계정당 1마리만 등록한다. |
| 관련 요구사항 | FR-004, FR-010, NFR-015, FR-011~013(P2) |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 반려동물을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK, UK | 보호자인 회원의 ID(users.id)이다. |
| `name` | 이름 | varchar(20) | N | - |  | 반려동물 이름이다. 최대 20자이다. |
| `species` | 종류 | varchar(10) | N | - |  | dog(강아지), cat(고양이). |
| `age_value` | 입력 나이 | integer | N | - |  | 보호자가 입력한 나이 숫자이다. 단위는 age_unit을 따른다. |
| `age_unit` | 나이 단위 | varchar(10) | N | - |  | year(세), month(개월). |
| `age_reference_date` | 나이 기준일 | date | N | - |  | 나이를 입력한 날짜이다. 생년월일이 없으면 이 날짜부터 지난 기간을 더해 현재 나이를 계산한다. |
| `birth_date` | 생년월일 | date | Y | - |  | 선택 입력이다. 값이 있으면 나이 계산에 우선 사용한다. |
| `adopted_on` | 입양일 | date | Y | - |  | 선택 입력이다. 기념일 알림(P1)에만 쓰고 나이 계산에는 쓰지 않는다. |
| `status` | 상태 | varchar(15) | N | `'living'` |  | living(생활), transferred(양도), adopted_out(분양), deceased(사망). P2 전에는 living만 쓴다. |
| `status_changed_on` | 상태 변경일 | date | Y | - |  | 상태를 바꾼 날짜이다(P2). |
| `profile_photo_key` | 대표 사진 경로 | varchar(255) | Y | - |  | 홈 프로필 카드에 쓰는 사진의 파일 저장소 키이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_pets_name` | `char_length(btrim(name)) >= 1` | 빈 이름 방지 |
| `ck_pets_species` | `species IN ('dog', 'cat')` | 지원하는 종류만 허용 |
| `ck_pets_age_unit` | `age_unit IN ('year', 'month')` | 정해진 단위만 허용 |
| `ck_pets_age_value` | `age_value BETWEEN 0 AND 480` | 음수와 비정상 값 방지 |
| `ck_pets_status` | `status IN ('living', 'transferred', 'adopted_out', 'deceased')` | 정해진 상태값만 허용 |
| `ck_pets_status_changed` | `(status = 'living') OR (status_changed_on IS NOT NULL)` | 상태를 바꾸면 날짜도 반드시 기록 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_pets` | id | PK(자동) | ID로 1건 조회 |
| `uq_pets_user_id` | user_id | UNIQUE(자동) | 계정당 1마리 제한, 로그인한 회원의 반려동물 조회 |
| `uq_pets_id_user_id` | id, user_id | UNIQUE(자동) | 기록 테이블의 (pet_id, user_id) 복합 FK가 참조하는 대상 |

#### 5.1.7 pet_members (가족 구성원)

| 항목 | 내용 |
|---|---|
| 설명 | 반려동물을 함께 관리하는 회원이다. P2에서 쓰며 지금은 비워 둔다. |
| 관련 요구사항 | FR-079~081(P2), NFR-041(P2) |
| 접근 권한 | 소유자와 구성원 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `pet_id` | 반려동물 ID | uuid | N | - | PK, FK, UK | 함께 관리하는 반려동물의 ID(pets.id)이다. |
| `user_id` | 회원 ID | uuid | N | - | PK, FK | 초대를 수락한 회원의 ID(users.id)이다. 소유자는 넣지 않는다. |
| `joined_at` | 참여 일시 | timestamptz | N | `now()` |  | 초대를 수락한 시각이다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_pet_members` | pet_id, user_id | PK(자동) | 반려동물 ID, 회원 ID 묶음의 중복 방지와 조회 |
| `uq_pet_members_pet_id` | pet_id | UNIQUE(자동) | 소유자 외 1명 제한. 인원을 늘리면 이 제약만 제거 |
| `ix_pet_members_user_id` | user_id | 일반 | 로그인한 회원이 함께 관리하는 반려동물 조회 |

#### 5.1.8 pet_invitations (가족 초대)

| 항목 | 내용 |
|---|---|
| 설명 | 가족 초대 링크이다. P2에서 쓰며 지금은 비워 둔다. |
| 관련 요구사항 | FR-080(P2) |
| 접근 권한 | 소유자 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 초대를 구분하는 ID이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 함께 관리할 반려동물의 ID(pets.id)이다. |
| `token_hash` | 초대 토큰 해시 | varchar(64) | N | - | UK | 초대 링크에 담긴 값의 SHA-256 해시이다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 초대를 수락할 수 있는 마지막 시각이다. |
| `accepted_at` | 수락 일시 | timestamptz | Y | - |  | 수락한 시각이다. 값이 있으면 다시 쓸 수 없다. |
| `revoked_at` | 취소 일시 | timestamptz | Y | - |  | 소유자가 초대를 취소한 시각이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_pet_invitations` | id | PK(자동) | ID로 1건 조회 |
| `uq_pet_invitations_token_hash` | token_hash | UNIQUE(자동) | 초대 링크로 들어왔을 때 조회 |
| `ix_pet_invitations_pet_id` | pet_id, created_at DESC | 일반 | 보낸 초대 확인 |

#### 5.1.9 idempotency_keys (중복 요청 방지 키)

| 항목 | 내용 |
|---|---|
| 설명 | 같은 저장 요청이 두 번 들어와도 기록이 한 번만 생기도록 요청과 응답을 잠시 보관한다. |
| 관련 요구사항 | FR-043, NFR-013, NFR-029 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `user_id` | 회원 ID | uuid | N | - | PK, FK | 요청을 보낸 회원의 ID(users.id)이다. |
| `idempotency_key` | 요청 키 | varchar(100) | N | - | PK | 화면이 저장 요청마다 만드는 고유 값이다. 재시도할 때는 같은 값을 보낸다. |
| `request_hash` | 요청 해시 | varchar(64) | N | - |  | 요청 내용의 SHA-256 해시이다. 같은 키로 다른 내용이 오면 거절한다. |
| `status_code` | 응답 코드 | integer | Y | - |  | 처음 처리한 결과의 HTTP 상태 코드이다. 비어 있으면 처리 중이다. |
| `response_body` | 응답 본문 | jsonb | Y | - |  | 처음 처리한 응답이다. 재시도가 오면 저장 없이 이 값을 그대로 돌려준다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 보관이 끝나는 시각이다(생성 후 24시간). |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_idempotency_keys` | user_id, idempotency_key | PK(자동) | 회원 ID, 요청 키 묶음의 중복 방지와 조회 |
| `ix_idempotency_keys_expires_at` | expires_at | 일반 | 만료된 키 정리 작업 |

### 5.2 챗봇

#### 5.2.1 conversations (대화)

| 항목 | 내용 |
|---|---|
| 설명 | 챗봇 대화 세션이다. 대화를 삭제해도 저장된 기록은 남는다. |
| 관련 요구사항 | FR-018~020, FR-025(P1), FR-026(P1), NFR-005 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 대화를 구분하는 ID이다. 새 대화마다 만들어진다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `title` | 대화 제목 | varchar(60) | N | `'새 대화'` |  | 대화 목록(P1)에 보이는 제목이다. |
| `state` | 대화 상태 | varchar(30) | N | `'idle'` |  | idle(대기), awaiting_clarification(모호한 값을 되묻는 중). |
| `pending_payload` | 확인 대기 내용 | jsonb | Y | - |  | 되묻는 동안 아직 저장하지 않은 추출 값이다. 답을 받거나 취소하면 비운다. |
| `follow_up` | 이어서 묻는 내용 | jsonb | Y | - |  | 챗봇이 마지막으로 덧붙인 후속 질문과 대상 기록이다. 다음 답변이 어느 기록을 보충하는지 알아보는 데 쓴다. 답하거나 다른 이야기를 하면 비운다. |
| `last_message_at` | 마지막 메시지 일시 | timestamptz | Y | - |  | 대화 목록의 정렬 기준이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_conversations_state` | `state IN ('idle', 'awaiting_clarification')` | 정해진 상태값만 허용 |
| `ck_conversations_pending` | `(state = 'awaiting_clarification') = (pending_payload IS NOT NULL)` | 되묻는 중일 때만 대기 내용 존재 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_conversations` | id | PK(자동) | ID로 1건 조회 |
| `ix_conversations_pet_last` | pet_id, last_message_at DESC | 일반 | 과거 대화 목록을 최신순으로 조회(P1) |

> `pending_payload`는 아직 저장하지 못한 값을 되묻는 것이고, `follow_up`은 이미 저장한 기록에 덧붙여 묻는 것이다. 후속 질문에 답하지 않아도 기록은 그대로 남는다.

#### 5.2.2 messages (메시지)

| 항목 | 내용 |
|---|---|
| 설명 | 대화에서 주고받은 말풍선이다. 사용자 입력과 챗봇 답변이 각각 1행이다. |
| 관련 요구사항 | FR-019, FR-022, FR-045, FR-025(P1) |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 메시지를 구분하는 ID이다. |
| `conversation_id` | 대화 ID | uuid | N | - | FK | 메시지가 속한 대화의 ID(conversations.id)이다. |
| `role` | 작성 주체 | varchar(10) | N | - |  | user(보호자), assistant(챗봇). |
| `content` | 내용 | text | N | - |  | 메시지 본문이다. 진료 문서에서 읽은 원문은 넣지 않는다. |
| `input_source` | 입력 방식 | varchar(10) | Y | - |  | text(글), voice(확인 후 제출한 음성 전사문). 보호자 메시지에만 있다. |
| `intents` | 분류된 의도 | text[] | Y | - |  | 이 입력에서 찾은 의도 목록이다. 한 문장에 여러 기록이 있으면 여러 개가 들어간다. |
| `result` | 처리 결과 | jsonb | Y | - |  | 챗봇 답변에 붙는 결과 카드와 출처이다. 저장된 기록의 종류와 ID를 담는다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_messages_role` | `role IN ('user', 'assistant')` | 정해진 주체만 허용 |
| `ck_messages_input_source` | `(role = 'user') = (input_source IS NOT NULL) AND input_source IN ('text', 'voice')` | 입력 방식은 보호자 메시지에만 존재 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_messages` | id | PK(자동) | ID로 1건 조회 |
| `ix_messages_conversation_created` | conversation_id, created_at, id | 일반 | 대화 화면에서 메시지를 시간순으로 조회 |

#### 5.2.3 message_attachments (메시지 첨부)

| 항목 | 내용 |
|---|---|
| 설명 | 메시지에 붙은 사진·임시 문서·음성을 가리킨다. 파일 자체는 저장하지 않는다. |
| 관련 요구사항 | FR-023, FR-028 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 첨부를 구분하는 ID이다. |
| `message_id` | 메시지 ID | uuid | N | - | FK | 첨부가 붙은 메시지의 ID(messages.id)이다. |
| `kind` | 첨부 종류 | varchar(10) | N | - |  | photo(사진), document(진료 문서), audio(음성). |
| `photo_id` | 사진 ID | uuid | Y | - | FK | 첨부한 사진의 ID(photos.id)이다. 사진을 지우면 비워지고 화면에는 '삭제된 사진'으로 표시한다. |
| `temp_document_id` | 임시 문서 ID | uuid | Y | - | FK | 처리 중인 문서·음성의 ID(temp_documents.id)이다. 임시 행이 정리되면 비워진다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_message_attachments_kind` | `kind IN ('photo', 'document', 'audio')` | 정해진 종류만 허용 |
| `ck_message_attachments_target` | `CASE WHEN kind = 'photo' THEN temp_document_id IS NULL ELSE photo_id IS NULL END` | 종류와 다른 대상을 가리키지 못하게 함 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_message_attachments` | id | PK(자동) | ID로 1건 조회 |
| `ix_message_attachments_message_id` | message_id | 일반 | 대화 화면에서 메시지별 첨부 조회 |
| `ix_message_attachments_photo_id` | photo_id | 일반 | 사진 삭제 시 연결된 첨부 찾기 |
| `ix_message_attachments_temp_document_id` | temp_document_id | 일반 | 임시 문서 정리 시 연결된 첨부 찾기 |

#### 5.2.4 photo_search_states (피드 검색 상태)

| 항목 | 내용 |
|---|---|
| 설명 | 대화별 마지막 피드 검색 조건과 결과이다. 새 대화에는 행이 없으므로 빈 조건에서 시작한다. |
| 관련 요구사항 | FR-027, FR-041 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `conversation_id` | 대화 ID | uuid | N | - | PK, FK | 검색을 진행한 대화의 ID(conversations.id)이다. |
| `conditions` | 검색 조건 | jsonb | N | - |  | 기간·활동·태그 등 현재 적용 중인 조건이다. |
| `result_post_ids` | 결과 게시물 ID | uuid[] | N | `'{}'` |  | 마지막 검색 결과 게시물의 ID 목록이다. 조회할 때 삭제된 게시물은 뺀다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_photo_search_states` | conversation_id | PK(자동) | 대화 ID로 1건 조회 |

### 5.3 통합 피드·활동

#### 5.3.1 activities (활동)

| 항목 | 내용 |
|---|---|
| 설명 | 실제로 한 활동이다. 보호자가 글이나 음성으로 남기거나, 진료 문서를 승인할 때 만들어진다. 활동 1번이 1행이며 캘린더와 통계의 유일한 근거이다. |
| 관련 요구사항 | FR-020, FR-042~046, FR-057, FR-064, FR-068, FR-069, NFR-011 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 활동을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `activity_type` | 활동 유형 | varchar(20) | N | - |  | walk(산책), vet(병원), grooming(미용), other(그 밖의 활동). other는 통계에 넣지 않는다. |
| `title` | 제목 | varchar(60) | N | - |  | 캘린더와 홈에 보이는 짧은 제목이다. |
| `description` | 설명 | text | Y | - |  | 활동의 자세한 내용이다. 보호자가 말한 사실만 정리한다. |
| `raw_text` | 사용자 원문 | text | Y | - |  | 활동을 만든 보호자의 입력 원문이다. 대화를 삭제해도 앨범 문구의 근거로 쓸 수 있도록 따로 보관한다. 진료 기록으로 만든 활동은 비워 둔다. |
| `occurred_on` | 활동일 | date | N | - |  | 활동을 실제로 한 날짜이다. 말하지 않았으면 게시일을 넣는다. |
| `date_source` | 활동일 출처 | varchar(20) | N | - |  | user(직접 지정), posting_default(게시일 기본값), document(진료 문서의 진료일). |
| `time_of_day` | 시간대 | varchar(10) | Y | - |  | morning(아침), afternoon(오후), evening(저녁). 말하지 않았으면 비워 두고 추정하지 않는다. |
| `occurred_time` | 활동 시각 | time | Y | - |  | 보호자가 정확한 시각을 말한 경우에만 넣는다. |
| `posted_at` | 게시 일시 | timestamptz | N | - |  | 챗봇에 입력을 보낸 시각이다. 진료 문서로 만든 활동이면 승인한 시각이다. |
| `input_source` | 입력 방식 | varchar(10) | N | - |  | text(글), voice(음성 전사문), document(승인한 진료 문서나 직접 입력한 진료 기록). |
| `source_message_id` | 출처 메시지 ID | uuid | Y | - | FK, UK | 활동을 만든 메시지의 ID(messages.id)이다. 대화를 삭제하면 비워진다. |
| `item_index` | 메시지 내 순번 | smallint | N | `0` | UK | 한 메시지에서 활동이 여러 개 나왔을 때의 순서이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_activities_type` | `activity_type IN ('walk', 'vet', 'grooming', 'other')` | 정해진 유형만 허용 |
| `ck_activities_time_of_day` | `time_of_day IN ('morning', 'afternoon', 'evening')` | 정해진 시간대만 허용 |
| `ck_activities_date_source` | `date_source IN ('user', 'posting_default', 'document')` | 정해진 출처만 허용 |
| `ck_activities_input_source` | `input_source IN ('text', 'voice', 'document')` | 정해진 방식만 허용 |
| `ck_activities_raw_text` | `(input_source = 'document') = (raw_text IS NULL)` | 글·음성 활동에는 원문이 반드시 있고, 문서로 만든 활동에는 원문을 남기지 않음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_activities` | id | PK(자동) | ID로 1건 조회 |
| `uq_activities_source_item` | source_message_id, item_index | UNIQUE(자동) | 같은 메시지를 다시 처리해도 활동이 중복되지 않음 |
| `ix_activities_pet_occurred` | pet_id, occurred_on DESC | 일반 | 캘린더 월 조회, 주간·월간 통계, 홈 최근 활동, 앨범 기간 조회 |

> 통계는 `activity_type IN ('walk', 'vet', 'grooming')`인 행의 개수이다. 결과를 저장하는 통계 테이블은 두지 않는다.
>
> 진료 문서는 승인할 때만 병원 활동 1건에 연결하거나 1건을 새로 만든다. 문서 업로드, 일정 완료, 사진 추가만으로는 행을 만들지 않는다.
>
> 챗봇에서 말한 활동은 피드 게시물과 함께 저장한다. 게시물을 나누거나 사진 수를 바꿔도 활동은 1건이다(FR-046).

#### 5.3.2 feed_posts (피드 게시물)

| 항목 | 내용 |
|---|---|
| 설명 | 통합 피드의 게시물이다. 사진 0~10장과 글을 1행으로 묶는다. 사진 없이 글만 있는 기록도 게시물이 된다. |
| 관련 요구사항 | FR-028, FR-029, FR-031~034, FR-042, FR-043, FR-046 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK, UK | 게시물을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK, UK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `activity_id` | 연결 활동 ID | uuid | Y | - | FK | 이 게시물이 보여주는 실제 활동의 ID(activities.id)이다. 활동을 말하지 않았으면 비어 있다. |
| `content` | 기록 글 | text | Y | - |  | 보호자가 쓴 글이다. 사진만 올렸으면 비어 있다. 사진이 없으면 서버가 빈 글을 거절한다. |
| `activity_date` | 활동일 | date | N | - |  | 피드에서 정렬하고 월별로 묶는 날짜이다. 말하지 않았으면 게시일을 넣는다. |
| `activity_date_source` | 활동일 출처 | varchar(20) | N | - |  | user(직접 지정), posting_default(게시일 기본값). |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `posted_at` | 게시 일시 | timestamptz | N | - |  | 기록을 보낸 시각이다. |
| `source_message_id` | 출처 메시지 ID | uuid | Y | - | FK, UK | 게시물을 만든 메시지의 ID(messages.id)이다. 대화를 삭제하면 비워진다. |
| `item_index` | 메시지 내 순번 | smallint | N | `0` | UK | 한 메시지에서 게시물이 여러 개 나왔을 때의 순서이다. 상황을 나눠 저장하면 2개 이상이 된다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_feed_posts_date_source` | `activity_date_source IN ('user', 'posting_default')` | 정해진 출처만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_feed_posts` | id | PK(자동) | ID로 1건 조회 |
| `uq_feed_posts_id_pet_id` | id, pet_id | UNIQUE(자동) | 사진의 (post_id, pet_id) 복합 FK가 참조하는 대상 |
| `uq_feed_posts_source_item` | source_message_id, item_index | UNIQUE(자동) | 같은 메시지를 다시 처리해도 게시물이 중복되지 않음 |
| `ix_feed_posts_pet_date` | pet_id, activity_date DESC, id DESC | 일반 | 통합 피드 목록, 기간 이동, 홈 최근 게시물, 앨범 기간 조회 |
| `ix_feed_posts_activity_id` | activity_id | 일반 | 활동에 연결된 게시물 조회, 활동 삭제 시 연결 해제 |

> 사진이 없으면 글이 반드시 있어야 하고, 둘 다 없으면 저장하지 않는다(FR-028). 사진 수는 다른 테이블에 있어 DB 제약으로 막지 못하므로 서버가 검사한다.
>
> 게시물 날짜를 바꿀 때 연결된 활동의 날짜도 바꿀지 보호자에게 묻는다(FR-033). 그래서 `activities.occurred_on`과 따로 둔다.
>
> 마지막 사진을 지웠을 때 글이 있으면 글 게시물로 남기고, 글도 없으면 게시물을 함께 지운다.
>
> 진료 문서를 승인해 만든 병원 활동은 게시물을 만들지 않는다. 건강관리, 캘린더, 통계에서 보인다.

#### 5.3.3 upload_batches (사진 업로드 묶음)

| 항목 | 내용 |
|---|---|
| 설명 | 챗봇에서 한 번에 보낸 사진 1~10장의 처리 과정이다. 2장씩 검수한 결과를 모아 상황별 그룹을 제안하고, 보호자가 확인하면 게시물로 저장한다. |
| 관련 요구사항 | FR-024, FR-030, FR-035, FR-036, FR-043, NFR-016, NFR-026, NFR-043, NFR-044 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 업로드 묶음을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `message_id` | 메시지 ID | uuid | Y | - | FK, UK | 사진과 함께 보낸 메시지의 ID(messages.id)이다. 파일을 먼저 올리므로 처음에는 비어 있다. |
| `status` | 처리 상태 | varchar(25) | N | `'reviewing'` |  | reviewing(검수 중), awaiting_confirmation(그룹 확인 대기), completed(게시물 저장됨), cancelled(취소). |
| `proposal` | 그룹 제안 | jsonb | Y | - |  | 제안한 그룹과 그룹별 글·활동 후보이다. 저장하거나 취소하면 비운다. |
| `proposed_group_count` | 제안한 그룹 수 | smallint | Y | - |  | AI가 제안한 그룹의 수이다. |
| `was_corrected` | 그룹 수정 여부 | boolean | Y | - |  | 보호자가 제안한 그룹을 고쳤는지 나타낸다. 분류 품질(사용자 정정 비율)을 재는 데 쓴다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 확인하지 않은 묶음을 지우는 시각이다(올린 뒤 7일). |
| `completed_at` | 완료 일시 | timestamptz | Y | - |  | 게시물로 저장한 시각이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_upload_batches_status` | `status IN ('reviewing', 'awaiting_confirmation', 'completed', 'cancelled')` | 정해진 상태값만 허용 |
| `ck_upload_batches_completed` | `(status = 'completed') = (completed_at IS NOT NULL)` | 저장 상태에는 저장 시각이 반드시 존재 |
| `ck_upload_batches_proposal` | `status NOT IN ('completed', 'cancelled') OR proposal IS NULL` | 끝난 묶음에 추정한 내용을 남기지 않음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_upload_batches` | id | PK(자동) | ID로 1건 조회 |
| `uq_upload_batches_message_id` | message_id | UNIQUE(자동) | 메시지 1개에 묶음 1개 |
| `ix_upload_batches_pet_created` | pet_id, created_at DESC | 일반 | 확인하지 않은 묶음 조회 |
| `ix_upload_batches_expires_at` | expires_at (조건: `status IN ('reviewing', 'awaiting_confirmation')`) | 부분 | 확인하지 않은 묶음 정리 작업 |

> 상황이 하나로 분명하면 묻지 않고 바로 저장한다. 서로 다른 상황으로 보이거나 확실하지 않으면 전체 사진의 그룹 미리보기를 보여주고 확인을 받는다.
>
> 확인받기 전에는 게시물과 활동을 만들지 않는다(FR-036).
>
> 검수가 끝까지 실패해도 사진을 버리지 않는다. 전체를 한 그룹으로 제안하고 보호자가 직접 나누게 한다.

#### 5.3.4 photos (사진)

| 항목 | 내용 |
|---|---|
| 설명 | 피드 사진의 정보이다. 사진 1장이 1행이며 이미지 파일은 파일 저장소에 둔다. 날짜, 태그, 활동 연결은 게시물에 둔다. |
| 관련 요구사항 | FR-028, FR-030, FR-032, FR-034, FR-035, FR-037, FR-039(P1), NFR-009, NFR-044 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 사진을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `batch_id` | 업로드 묶음 ID | uuid | Y | - | FK, UK | 사진을 올린 묶음의 ID(upload_batches.id)이다. 묶음 이력을 정리하면 비워진다. |
| `batch_position` | 올린 순서 | smallint | N | - | UK | 1~10이다. 1·2번, 3·4번처럼 2장씩 나눠 검수한다. |
| `post_id` | 게시물 ID | uuid | Y | - | FK, UK | 사진이 속한 게시물의 ID(feed_posts.id)이다. 그룹을 확인하기 전에는 비어 있다. |
| `position` | 게시물 내 순서 | smallint | Y | - | UK | 1~10이다. 피드에서 좌우로 넘기는 순서이다. 게시물에 들어갈 때 정한다. |
| `storage_key` | 원본 파일 경로 | varchar(255) | N | - |  | 파일 저장소의 키이다. 위치·기기 정보를 지운 뒤 저장한 파일을 가리킨다. |
| `thumbnail_key` | 썸네일 경로 | varchar(255) | N | - |  | 목록 화면에 쓰는 작은 이미지의 키이다. |
| `mime_type` | 파일 형식 | varchar(50) | N | - |  | `image/jpeg` 같은 파일 형식이다. |
| `width` | 가로 크기 | integer | N | - |  | 이미지 가로 픽셀 수이다. |
| `height` | 세로 크기 | integer | N | - |  | 이미지 세로 픽셀 수이다. |
| `size_bytes` | 파일 크기 | integer | N | - |  | 저장된 원본 파일의 바이트 수이다. |
| `review_status` | 검수 상태 | varchar(15) | N | `'pending'` |  | pending(검수 전), passed(통과), needs_check(보호자 확인 필요), failed(검수 장애). |
| `review_reason` | 검수 사유 코드 | varchar(50) | Y | - |  | needs_check, failed일 때의 사유이다. |
| `analysis` | 분류 요약 | jsonb | Y | - |  | AI가 만든 짧은 요약이다(상황 후보, 신뢰도, 앞 사진과의 관계). 추정값이므로 게시물로 저장하면 비운다. |
| `reviewed_at` | 검수 일시 | timestamptz | Y | - |  | 검수를 마친 시각이다. |
| `comment` | 한 줄 설명 | varchar(200) | Y | - |  | 보호자가 적은 설명이다. 비어 있으면 설명 없이 올린 사진이다. |
| `taken_on` | 촬영일 | date | Y | - |  | 사진을 찍은 날짜이며 참고값이다. 모르면 비워 둔다. |
| `taken_source` | 촬영일 출처 | varchar(10) | Y | - |  | user(직접 입력), exif(사진 정보에서 읽음, P1). |
| `posted_at` | 게시 일시 | timestamptz | N | - |  | 사진을 올린 시각이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_photos_taken` | `(taken_on IS NULL) = (taken_source IS NULL)` | 촬영일이 있으면 출처도 반드시 기록 |
| `ck_photos_taken_source` | `taken_source IN ('user', 'exif')` | 정해진 출처만 허용 |
| `ck_photos_size` | `width > 0 AND height > 0 AND size_bytes > 0` | 비정상 파일 정보 방지 |
| `ck_photos_position` | `position BETWEEN 1 AND 10` | 게시물당 최대 10장 제한 |
| `ck_photos_review_status` | `review_status IN ('pending', 'passed', 'needs_check', 'failed')` | 정해진 상태값만 허용 |
| `ck_photos_reviewed` | `(review_status = 'pending') = (reviewed_at IS NULL)` | 검수 결과에는 검수 시각이 반드시 존재 |
| `ck_photos_review_reason` | `(review_status IN ('needs_check', 'failed')) = (review_reason IS NOT NULL)` | 확인이 필요하거나 실패했을 때만 사유가 존재 |
| `ck_photos_batch_position` | `batch_position BETWEEN 1 AND 10` | 한 번에 최대 10장 제한 |
| `ck_photos_post_position` | `(post_id IS NULL) = (position IS NULL)` | 게시물에 들어간 사진에만 순서가 존재 |
| `ck_photos_analysis` | `post_id IS NULL OR analysis IS NULL` | 저장한 사진에 AI 추정값을 남기지 않음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_photos` | id | PK(자동) | ID로 1건 조회 |
| `uq_photos_post_position` | post_id, position | UNIQUE(자동) | 순서 중복 방지, 게시물의 사진을 순서대로 조회 |
| `uq_photos_batch_position` | batch_id, batch_position | UNIQUE(자동) | 올린 순서 중복 방지, 묶음의 사진 조회 |
| `ix_photos_pet_posted` | pet_id, posted_at DESC, id DESC | 일반 | 사진만 모아 보기 |

> 사진에서 알아낸 상황은 추정값이다. 보호자가 확인한 그룹과 글로 말한 사실만 게시물과 활동에 쓰고, 위치 정보가 없는 사진의 장소를 추측해 채우지 않는다(FR-030).
>
> 2장씩 나온 요약끼리만 비교해 전체 그룹을 정한다. 원본 10장을 AI에 다시 보내지 않는다.

#### 5.3.5 feed_post_tags (피드 태그)

| 항목 | 내용 |
|---|---|
| 설명 | 피드 게시물에 붙은 주제 태그이다. 태그를 바꿔도 활동 횟수는 변하지 않는다. |
| 관련 요구사항 | FR-029, FR-030, FR-041(P1) |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `post_id` | 게시물 ID | uuid | N | - | PK, FK | 태그가 붙은 게시물의 ID(feed_posts.id)이다. |
| `tag` | 태그 | varchar(20) | N | - | PK | `첫눈`, `바다` 같은 주제어이다. `#` 없이 저장한다. |
| `origin` | 태그 출처 | varchar(10) | N | - |  | auto(글에서 자동 추출), ai(사진 분류 제안을 보호자가 확인), manual(보호자가 추가). |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_feed_post_tags_origin` | `origin IN ('auto', 'ai', 'manual')` | 정해진 출처만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_feed_post_tags` | post_id, tag | PK(자동) | 게시물 ID, 태그 묶음의 중복 방지와 조회 |

### 5.4 건강관리

#### 5.4.1 health_profiles (건강 프로필)

| 항목 | 내용 |
|---|---|
| 설명 | 중성화·알레르기·기존 질환 정보이다. '미기록'과 '없음'을 구분해서 저장한다. |
| 관련 요구사항 | FR-049, NFR-018 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `pet_id` | 반려동물 ID | uuid | N | - | PK, FK | 프로필 대상 반려동물의 ID(pets.id)이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `is_neutered` | 중성화 여부 | boolean | Y | - |  | true(완료), false(안 함). 비어 있으면 미기록이다. |
| `allergy_status` | 알레르기 상태 | varchar(10) | Y | - |  | none(확인 후 없음), exists(있음). 비어 있으면 미기록이다. |
| `allergy_note` | 알레르기 내용 | varchar(200) | Y | - |  | 알레르기가 있을 때의 내용이다. |
| `condition_status` | 기존 질환 상태 | varchar(10) | Y | - |  | none(확인 후 없음), exists(있음). 비어 있으면 미기록이다. |
| `condition_note` | 기존 질환 내용 | varchar(200) | Y | - |  | 기존 질환이 있을 때의 내용이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_health_profiles_allergy` | `allergy_status IN ('none', 'exists') AND (allergy_status IS NOT DISTINCT FROM 'exists') = (allergy_note IS NOT NULL)` | '있음'일 때만 내용이 존재 |
| `ck_health_profiles_condition` | `condition_status IN ('none', 'exists') AND (condition_status IS NOT DISTINCT FROM 'exists') = (condition_note IS NOT NULL)` | '있음'일 때만 내용이 존재 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_health_profiles` | pet_id | PK(자동) | 반려동물 ID로 1건 조회 |

#### 5.4.2 weight_measurements (몸무게 측정)

| 항목 | 내용 |
|---|---|
| 설명 | 몸무게 기록이다. 하루에 1건만 저장하고 같은 날 다시 입력하면 그날 값을 바꾼다. |
| 관련 요구사항 | FR-047, FR-050, FR-051, NFR-014 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 측정 기록을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK, UK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `measured_on` | 측정일 | date | N | - | UK | 몸무게를 잰 날짜이며 그래프의 가로축이다. |
| `weight_kg` | 몸무게(kg) | numeric(5,2) | N | - |  | kg 단위 값이다. g으로 말하면 kg으로 바꿔 저장한다. |
| `source` | 입력 출처 | varchar(10) | N | - |  | chat(챗봇 입력), document(진료 기록에서 나온 값). |
| `raw_text` | 원래 표현 | varchar(200) | Y | - |  | `4.2킬로`처럼 보호자가 말한 표현이다. |
| `medical_visit_id` | 진료 기록 ID | uuid | Y | - | FK | 진료 문서에서 나온 값일 때 그 진료 기록의 ID(medical_visits.id)이다. |
| `source_message_id` | 출처 메시지 ID | uuid | Y | - | FK | 값을 입력한 메시지의 ID(messages.id)이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_weight_measurements_weight` | `weight_kg > 0 AND weight_kg <= 150` | 비정상 값 방지 |
| `ck_weight_measurements_source` | `source IN ('chat', 'document')` | 정해진 출처만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_weight_measurements` | id | PK(자동) | ID로 1건 조회 |
| `uq_weight_measurements_pet_day` | pet_id, measured_on | UNIQUE(자동) | 하루 1건 제한, 몸무게 표와 그래프의 날짜순 조회 |
| `ix_weight_measurements_medical_visit_id` | medical_visit_id | 일반 | 진료 기록에 딸린 측정값 조회, 진료 삭제 시 연결 해제 |
| `ix_weight_measurements_source_message_id` | source_message_id | 일반 | 대화 삭제 시 연결 해제 |

#### 5.4.3 health_notes (건강 메모)

| 항목 | 내용 |
|---|---|
| 설명 | 보호자가 말한 증상·투약 사실이다. 활동이나 진료 기록이 아니므로 통계에 넣지 않는다. |
| 관련 요구사항 | FR-020, FR-047, FR-053, FR-074 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 건강 메모를 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `noted_on` | 기록일 | date | N | - |  | 증상이나 투약이 있었던 날짜이다. |
| `note_type` | 메모 유형 | varchar(15) | N | - |  | symptom(증상), medication(투약), other(음식 섭취 등 그 밖의 사실). |
| `content` | 내용 | text | N | - |  | 보호자가 말한 사실이다. 의료적 해석이나 추측한 약 이름·용량은 넣지 않는다. |
| `medical_visit_id` | 연결 진료 ID | uuid | Y | - | FK | 관련 진료 기록의 ID(medical_visits.id)이다. 선택 연결이다. |
| `source_message_id` | 출처 메시지 ID | uuid | Y | - | FK, UK | 메모를 만든 메시지의 ID(messages.id)이다. |
| `item_index` | 메시지 내 순번 | smallint | N | `0` | UK | 한 메시지에서 메모가 여러 개 나왔을 때의 순서이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_health_notes_type` | `note_type IN ('symptom', 'medication', 'other')` | 정해진 유형만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_health_notes` | id | PK(자동) | ID로 1건 조회 |
| `uq_health_notes_source_item` | source_message_id, item_index | UNIQUE(자동) | 같은 메시지를 다시 처리해도 메모가 중복되지 않음 |
| `ix_health_notes_pet_noted` | pet_id, noted_on DESC | 일반 | 건강관리 메모 탭, 건강기록 PDF의 기간 조회 |
| `ix_health_notes_medical_visit_id` | medical_visit_id | 일반 | 진료에 연결된 메모 조회, 진료 삭제 시 연결 해제 |

#### 5.4.4 medical_visits (진료 기록)

| 항목 | 내용 |
|---|---|
| 설명 | 보호자가 승인한 진료 기록이다. 문서에서 읽은 값을 승인하거나, 문서를 보낼 수 없을 때 직접 입력해 만든다. 같은 방문의 병원 활동 1건에 연결한다. |
| 관련 요구사항 | FR-048, FR-052, FR-054, FR-055, FR-057, NFR-007, NFR-014 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 진료 기록을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `activity_id` | 병원 활동 ID | uuid | Y | - | FK | 같은 실제 방문을 나타내는 활동의 ID(activities.id)이다. 승인할 때 반드시 채우며, 나중에 활동을 지우면 비워진다. |
| `visited_on` | 진료일 | date | N | - |  | 문서에 적힌 진료 날짜이다. |
| `hospital_name` | 병원 이름 | varchar(100) | Y | - |  | 문서에 적힌 병원 이름이다. 읽지 못했으면 비워 두고 '미기록'으로 표시한다. |
| `visit_type` | 진료 구분 | varchar(20) | N | - |  | consultation(진료), test(검사), prescription(처방), vaccination(접종). |
| `summary` | 진료 요약 | varchar(500) | N | - |  | 문서 내용을 정리한 한 줄이다. 문서에 없는 판단은 넣지 않는다. |
| `items` | 세부 항목 | jsonb | N | `'[]'` |  | 검사·처방·소견 항목 목록이다. 승인한 항목만 담는다. |
| `document_type` | 원본 문서 종류 | varchar(20) | N | - |  | diagnosis(진단서), test_result(검사결과지), prescription(처방전), other(기타). 기록이 만들어진 경로를 나타낸다. |
| `entry_method` | 입력 방법 | varchar(10) | N | `'extracted'` |  | extracted(문서에서 읽음), manual(보호자가 직접 입력). |
| `approved_at` | 승인 일시 | timestamptz | N | - |  | 보호자가 저장을 누른 시각이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_medical_visits_type` | `visit_type IN ('consultation', 'test', 'prescription', 'vaccination')` | 정해진 구분만 허용 |
| `ck_medical_visits_document_type` | `document_type IN ('diagnosis', 'test_result', 'prescription', 'other')` | 정해진 종류만 허용 |
| `ck_medical_visits_items` | `jsonb_typeof(items) = 'array'` | 항목은 목록 형태로만 저장 |
| `ck_medical_visits_entry_method` | `entry_method IN ('extracted', 'manual')` | 정해진 방법만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_medical_visits` | id | PK(자동) | ID로 1건 조회 |
| `ix_medical_visits_pet_visited` | pet_id, visited_on DESC, hospital_name | 일반 | 진료 이력 탭, PDF 기간 조회, 같은 날·같은 병원 중복 확인 |
| `ix_medical_visits_activity_id` | activity_id | 일반 | 활동에 연결된 진료 기록 조회, 활동 삭제 시 연결 해제 |

> 같은 날 같은 병원에서 문서를 여러 장 받거나 두 번 방문할 수 있으므로 DB가 합치지 않는다. 같은 방문인지 저장 전에 보호자에게 확인한다(FR-054).
>
> 원본 이미지, 원본 전체 문구, 보호자 연락처·주소는 저장하지 않는다.
>
> 통계는 이 테이블이 아니라 연결된 활동을 센다. 문서가 여러 장이어도 방문은 1회이다.

#### 5.4.5 temp_documents (임시 처리 문서)

| 항목 | 내용 |
|---|---|
| 설명 | 진료 문서와 음성의 처리 과정을 추적한다. 처리가 끝나면 원본 파일과 초안을 지우고 상태만 잠시 남긴다. |
| 관련 요구사항 | FR-021~023, FR-048, FR-054, NFR-005, NFR-007, NFR-008 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 처리 건을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `kind` | 처리 종류 | varchar(20) | N | - |  | medical_document(진료 문서), audio(음성). |
| `status` | 처리 상태 | varchar(20) | N | `'uploaded'` |  | uploaded, processing, needs_confirmation(개인정보가 남아 전송 보류), review(검토 대기), completed, cancelled, failed, expired. |
| `storage_key` | 임시 파일 경로 | varchar(255) | Y | - |  | 임시 저장소의 키이다. 파일을 지우면 비운다. |
| `masked_storage_key` | 가린 이미지 경로 | varchar(255) | Y | - |  | 개인정보를 가린 이미지의 임시 저장소 키이다. 외부 AI에는 이 파일만 보낸다. 파일을 지우면 비운다. |
| `mime_type` | 파일 형식 | varchar(50) | N | - |  | 올린 파일의 형식이다. |
| `draft` | 추출 초안 | jsonb | Y | - |  | 가린 이미지에서 추출한 값이다. 승인·취소 시 지운다. |
| `masked_count` | 가린 개인정보 수 | integer | N | `0` |  | 화면에 보여줄 개수이다. 가린 내용 자체는 저장하지 않는다. |
| `consented_at` | 전송 동의 일시 | timestamptz | Y | - |  | 가린 이미지를 외부 AI로 보내는 데 동의한 시각이다. 비어 있으면 외부로 보내지 않는다. 음성은 비워 둔다. |
| `error_code` | 실패 사유 코드 | varchar(50) | Y | - |  | ocr_failed, unsupported_image, privacy_risk 등이다. 문서 내용은 넣지 않는다. |
| `medical_visit_id` | 승인 결과 ID | uuid | Y | - | FK | 승인해서 만들어진 진료 기록의 ID(medical_visits.id)이다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 처리를 끝내지 않아도 원본을 지우는 시각이다(생성 후 1시간). |
| `disposed_at` | 원본 폐기 일시 | timestamptz | Y | - |  | 원본 파일을 실제로 지운 시각이다. 폐기 여부를 점검할 때 쓴다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_temp_documents_kind` | `kind IN ('medical_document', 'audio')` | 정해진 종류만 허용 |
| `ck_temp_documents_status` | `status IN ('uploaded', 'processing', 'needs_confirmation', 'review', 'completed', 'cancelled', 'failed', 'expired')` | 정해진 상태값만 허용 |
| `ck_temp_documents_disposed` | `status NOT IN ('completed', 'cancelled', 'failed', 'expired') OR (storage_key IS NULL AND masked_storage_key IS NULL AND draft IS NULL AND disposed_at IS NOT NULL)` | 원본, 가린 이미지, 초안을 지우지 않으면 처리 완료 상태로 바꿀 수 없음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_temp_documents` | id | PK(자동) | ID로 1건 조회 |
| `ix_temp_documents_expires_at` | expires_at (조건: `disposed_at IS NULL`) | 부분 | 만료된 원본을 찾아 지우는 정리 작업 |
| `ix_temp_documents_pet_id` | pet_id | 일반 | 계정 탈퇴 시 처리 건 삭제 |

### 5.5 앨범(P1)

#### 5.5.1 albums (앨범)

| 항목 | 내용 |
|---|---|
| 설명 | 통합 피드에서 요청한 일회성 앨범이다. 사진 배열과 문구를 제안하고, 보호자가 확인하면 PDF를 만들어 24시간만 보관한다. |
| 관련 요구사항 | FR-058~063(P1) |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 앨범 요청을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `status` | 처리 상태 | varchar(15) | N | `'preparing'` |  | preparing(구성 중), review(확인 대기), rendering(파일 만드는 중), completed(완료), failed(실패), expired(만료). |
| `title` | 제목 | varchar(50) | N | - |  | 앨범 제목이다. 말하지 않으면 기간으로 정한다. |
| `topic` | 주제 | varchar(50) | Y | - |  | 보호자가 고른 주제이다. 없으면 비운다. |
| `period_start` | 기간 시작일 | date | N | - |  | 앨범에 담을 첫 날짜이다. |
| `period_end` | 기간 종료일 | date | N | - |  | 앨범에 담을 마지막 날짜이다. |
| `pages` | 쪽 구성 | jsonb | N | `'[]'` |  | 쪽마다 넣을 사진 ID와 문구이다. 만료되면 비운다. |
| `storage_key` | 결과 파일 경로 | varchar(255) | Y | - |  | 만든 PDF의 저장소 키이다. 파일을 지우면 비운다. |
| `completed_at` | 완료 일시 | timestamptz | Y | - |  | PDF를 다 만든 시각이다. |
| `expires_at` | 만료 일시 | timestamptz | N | - |  | 요청이나 결과를 지우는 시각이다. 완료하면 완료 시각부터 24시간으로 다시 정한다(잠정). |
| `error_code` | 실패 사유 코드 | varchar(50) | Y | - |  | 실패 사유이다. 기록 내용은 넣지 않는다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_albums_status` | `status IN ('preparing', 'review', 'rendering', 'completed', 'failed', 'expired')` | 정해진 상태값만 허용 |
| `ck_albums_completed` | `(status = 'completed') = (storage_key IS NOT NULL) AND (status <> 'completed' OR completed_at IS NOT NULL)` | 완료일 때만 결과 파일이 존재 |
| `ck_albums_period` | `period_start <= period_end` | 시작일이 종료일보다 늦을 수 없음 |
| `ck_albums_pages` | `jsonb_typeof(pages) = 'array'` | 구성은 목록 형태로만 저장 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_albums` | id | PK(자동) | ID로 1건 조회 |
| `ix_albums_pet_id` | pet_id, created_at DESC | 일반 | 진행 중인 요청 확인, 중복 요청 억제 |
| `ix_albums_expires_at` | expires_at (조건: `status <> 'expired'`) | 부분 | 만료된 결과 정리 작업 |

> 영구 앨범 목록과 사진 사본은 두지 않는다. 원본 기록이 바뀌어도 이미 만든 파일은 바뀌지 않는다.
>
> 문구는 저장한 게시물과 활동에 있는 사실로만 쓴다(FR-059).
>
> 24시간 보관은 기획서의 잠정값이며 설정값으로 둔다.

### 5.6 일정·알림

#### 5.6.1 schedules (일정)

| 항목 | 내용 |
|---|---|
| 설명 | 앞으로 할 일과 반복 규칙이다. 실제 날짜별 상태는 schedule_occurrences에 둔다. |
| 관련 요구사항 | FR-065, FR-066 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 일정을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `created_by` | 작성자 ID | uuid | Y | - | FK | 실제로 기록을 남긴 회원의 ID(users.id)이다. P0·P1에서는 user_id와 같다. 작성자가 탈퇴하면 비워지고 기록은 남는다. |
| `title` | 제목 | varchar(60) | N | - |  | `심장사상충 예방약` 같은 일정 이름이다. |
| `schedule_type` | 일정 카테고리 | varchar(15) | N | - |  | vet(병원), medication(투약), vaccination(접종), grooming(미용), hygiene(위생), walk(산책), exercise(운동), care(돌봄), training(교육), outing(외출), other(기타). |
| `starts_on` | 시작일 | date | N | - |  | 첫 회차의 날짜이다. |
| `start_time` | 시작 시각 | time | Y | - |  | 일정 시각이다(한국 시각). 비어 있으면 종일 일정이다. |
| `rrule` | 반복 규칙 | varchar(200) | Y | - |  | 국제 표준 RFC 5545의 반복 규칙 문자열이다(예: FREQ=MONTHLY;BYMONTHDAY=10). 비어 있으면 1회 일정이다. |
| `ends_on` | 반복 종료일 | date | Y | - |  | 반복을 끝내는 마지막 날짜이다. 비어 있으면 계속 반복한다. 반복 종료를 누르면 이 값을 채운다. |
| `generated_until` | 회차 생성 기한 | date | N | - |  | 회차를 미리 만들어 둔 마지막 날짜이다. 매일 작업이 이 날짜를 늘려 간다. |
| `source_message_id` | 출처 메시지 ID | uuid | Y | - | FK | 일정을 만든 메시지의 ID(messages.id)이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_schedules_generated` | `generated_until >= starts_on` | 첫 회차는 반드시 생성 |
| `ck_schedules_type` | `schedule_type IN ('vet', 'medication', 'vaccination', 'grooming', 'hygiene', 'walk', 'exercise', 'care', 'training', 'outing', 'other')` | 알림 정책의 11개 카테고리만 허용 |
| `ck_schedules_ends_on` | `ends_on IS NULL OR (rrule IS NOT NULL AND ends_on >= starts_on)` | 종료일은 반복 일정에만, 시작일 이후로만 지정 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_schedules` | id | PK(자동) | ID로 1건 조회 |
| `ix_schedules_pet_id` | pet_id | 일반 | 캘린더에서 반려동물의 일정 조회 |
| `ix_schedules_generated_until` | generated_until (조건: `rrule IS NOT NULL`) | 부분 | 반복 일정의 다음 회차를 만드는 작업 |
| `ix_schedules_source_message_id` | source_message_id | 일반 | 대화 삭제 시 연결 해제 |

> 화면에서 카테고리를 몇 개로 묶어 간결하게 보여주더라도 저장 값은 11개를 유지한다. 산책 알림 제외와 이메일 문구가 카테고리마다 다르기 때문이다.
>
> 월간 반복의 지정일이 없는 달은 말일에 회차를 만들고, 다음 달에는 원래 지정일로 돌아간다(FR-066).

#### 5.6.2 schedule_occurrences (일정 회차)

| 항목 | 내용 |
|---|---|
| 설명 | 일정의 날짜별 실제 회차이다. 1회 일정도 1행을 만든다. 완료해도 활동이나 통계가 늘지 않는다. |
| 관련 요구사항 | FR-017, FR-065~067, FR-070 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 회차를 구분하는 ID이다. |
| `schedule_id` | 일정 ID | uuid | N | - | FK, UK | 회차가 속한 일정의 ID(schedules.id)이다. |
| `original_date` | 원래 날짜 | date | N | - | UK | 반복 규칙으로 정해진 날짜이다. 회차 날짜를 옮겨도 바뀌지 않는다. |
| `occurs_on` | 실제 날짜 | date | N | - |  | 캘린더에 표시할 날짜이다. |
| `start_time` | 시각 | time | Y | - |  | 이 회차의 시각이다. 비어 있으면 종일이다. |
| `title_override` | 회차별 제목 | varchar(60) | Y | - |  | 이 회차만 제목을 바꿨을 때의 값이다. 비어 있으면 일정 제목을 쓴다. |
| `status` | 회차 상태 | varchar(10) | N | `'planned'` |  | planned(예정), done(완료), skipped(건너뜀). |
| `activity_id` | 연결 활동 ID | uuid | Y | - | FK | 완료한 회차에 연결한 기존 활동의 ID(activities.id)이다. 선택 사항이다. |
| `remind_at` | 알림 예정 일시 | timestamptz | Y | - |  | 알림을 보낼 시각이며 실제 날짜의 오전 6시(한국 시각)이다. 산책 일정이거나 당일 오전 6시가 지난 뒤 등록했으면 비워 둔다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_schedule_occurrences_status` | `status IN ('planned', 'done', 'skipped')` | 정해진 상태값만 허용 |
| `ck_schedule_occurrences_activity` | `activity_id IS NULL OR status = 'done'` | 완료한 회차에만 활동 연결 가능 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_schedule_occurrences` | id | PK(자동) | ID로 1건 조회 |
| `uq_schedule_occurrences_original` | schedule_id, original_date | UNIQUE(자동) | 같은 회차 중복 생성 방지 |
| `ix_schedule_occurrences_schedule_occurs` | schedule_id, occurs_on | 일반 | 캘린더 월 조회, 홈 다가오는 일정 |
| `ix_schedule_occurrences_remind_at` | remind_at (조건: `status = 'planned'`) | 부분 | 보낼 때가 된 알림 찾기 |
| `ix_schedule_occurrences_activity_id` | activity_id | 일반 | 활동 삭제 시 연결 해제 |

#### 5.6.3 notifications (받은 알림)

| 항목 | 내용 |
|---|---|
| 설명 | 상단 알림 아이콘에서 보는 앱 알림이다. 알림 1건이 1행이며 30일 뒤 지운다. |
| 관련 요구사항 | FR-070, FR-071, FR-072(P1·P2), NFR-025 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 알림을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK, UK | 알림을 받은 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | Y | - | FK | 알림과 관련된 반려동물의 ID(pets.id)이다. 미접속처럼 계정에 보내는 알림은 비워 둔다. |
| `notification_type` | 알림 유형 | varchar(20) | N | - |  | schedule(일정), anniversary(기념일, P1), album_ready(앨범 완성, P1), inactive(미접속, P1), memory_recall(추억 회고, P2 보류), stats_report(통계 리포트, P2). |
| `occurrence_id` | 일정 회차 ID | uuid | Y | - | FK | 알림 대상 회차의 ID(schedule_occurrences.id)이다. 일정을 지우면 비워진다. |
| `album_id` | 앨범 ID | uuid | Y | - | FK | 완성한 앨범의 ID(albums.id)이다. 앨범을 지우면 비워진다. |
| `email_id` | 이메일 ID | uuid | Y | - | FK | 이 알림이 담긴 이메일의 ID(outbound_emails.id)이다. 비어 있으면 앱 알림만 보낸 것이다. |
| `dedupe_key` | 중복 방지 키 | varchar(100) | N | - | UK | 같은 알림을 알아보는 값이다(예: occurrence:<회차 ID>). |
| `remind_at` | 알림 기준 일시 | timestamptz | N | - |  | 알림을 보내기로 한 시각이다. 일정과 기념일은 당일 오전 6시(한국 시각)이다. |
| `title` | 제목 | varchar(160) | N | - |  | 알림 제목이다. |
| `body` | 내용 | varchar(500) | N | - |  | 알림 설명이다. |
| `target_date` | 이동할 날짜 | date | Y | - |  | 누르면 열리는 날짜이다. 일정 알림은 캘린더 날짜, 통계 리포트(P2)는 집계 시작일이며 다른 유형은 비워 둔다. |
| `read_at` | 확인 일시 | timestamptz | Y | - |  | 보호자가 알림을 확인한 시각이다. 비어 있으면 새 알림이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_notifications_schedule` | `notification_type <> 'schedule' OR target_date IS NOT NULL` | 일정 알림에는 이동할 날짜가 반드시 존재 |
| `ck_notifications_type` | `notification_type IN ('schedule', 'anniversary', 'album_ready', 'inactive', 'memory_recall', 'stats_report')` | 정해진 유형만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_notifications` | id | PK(자동) | ID로 1건 조회 |
| `uq_notifications_dedupe` | user_id, dedupe_key | UNIQUE(자동) | 같은 회차·기념일 알림의 중복 생성 방지 |
| `ix_notifications_user_created` | user_id, created_at DESC | 일반 | 받은 알림 목록 |
| `ix_notifications_user_unread` | user_id (조건: `read_at IS NULL`) | 부분 | 상단 아이콘의 읽지 않은 수 |
| `ix_notifications_occurrence_id` | occurrence_id | 일반 | 일정 삭제 시 연결 해제 |
| `ix_notifications_pet_id` | pet_id | 일반 | 반려동물 삭제 시 알림 삭제 |
| `ix_notifications_email_id` | email_id | 일반 | 메일에 묶인 알림 조회 |
| `ix_notifications_created_at` | created_at | 일반 | 30일 지난 알림 정리 |
| `ix_notifications_album_id` | album_id | 일반 | 앨범 삭제 시 연결 해제 |

#### 5.6.4 outbound_emails (이메일 발송)

| 항목 | 내용 |
|---|---|
| 설명 | 알림 메일의 발송 대기열이자 발송 결과이다. 메일 1통이 1행이며, 같은 날의 일정 알림은 한 통으로 묶는다. 보낼 수 있는 주소가 없으면 행을 만들지 않는다. |
| 관련 요구사항 | FR-070, NFR-025, NFR-030 |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 발송 건을 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK, UK | 메일을 받을 회원의 ID(users.id)이다. |
| `bundle_key` | 묶음 키 | varchar(100) | N | - | UK | 한 통으로 묶는 기준이다(예: schedule:2026-12-21). 일정 외 알림은 알림마다 따로 보낸다. |
| `status` | 발송 상태 | varchar(10) | N | `'pending'` |  | pending(대기), sent(발송됨), failed(실패), cancelled(취소). |
| `attempts` | 시도 횟수 | smallint | N | `0` |  | 발송을 시도한 횟수이다. 처음 1회와 재시도 1회를 합쳐 최대 2이다. |
| `next_attempt_at` | 다음 시도 일시 | timestamptz | N | `now()` |  | 이 시각 이후에 발송한다. 처음 실패하면 15분 뒤로 바꾼다. |
| `sent_at` | 발송 일시 | timestamptz | Y | - |  | 발송에 성공한 시각이다. |
| `operator_notified_at` | 운영 통보 일시 | timestamptz | Y | - |  | 최종 실패를 운영 담당자에게 알린 시각이다. 실패했는데 비어 있으면 통보가 안 된 것이다. |
| `error_code` | 실패 사유 코드 | varchar(50) | Y | - |  | 마지막 실패 사유이다. 메일 주소나 본문은 넣지 않는다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_outbound_emails_status` | `status IN ('pending', 'sent', 'failed', 'cancelled')` | 정해진 상태값만 허용 |
| `ck_outbound_emails_sent` | `(status = 'sent') = (sent_at IS NOT NULL)` | 발송됨 상태에는 발송 시각이 반드시 존재 |
| `ck_outbound_emails_attempts` | `attempts BETWEEN 0 AND 2` | 재시도 1회 제한 |
| `ck_outbound_emails_operator` | `operator_notified_at IS NULL OR status = 'failed'` | 최종 실패한 메일만 운영 담당자에게 통보 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_outbound_emails` | id | PK(자동) | ID로 1건 조회 |
| `uq_outbound_emails_bundle` | user_id, bundle_key | UNIQUE(자동) | 같은 묶음의 메일 중복 발송 방지 |
| `ix_outbound_emails_next_attempt` | next_attempt_at (조건: `status = 'pending'`) | 부분 | 발송 작업이 보낼 메일 찾기 |

> 받는 주소는 저장하지 않는다. 보내기 직전에 `notification_settings`를 다시 읽어 확인된 주소일 때만 보내고, 아니면 cancelled로 바꾼다.
>
> 병원, 투약, 접종, 기타 일정은 '오늘 예정된 일정이 있어요! 잊지 않으셨죠?'로만 보낸다. 미용, 위생, 운동, 돌봄, 교육, 외출은 유형 이름을 쓸 수 있다. 건강 정보가 의심되면 이 유형도 범용 문구로 보내며, 보호자가 쓴 일정 제목은 넣지 않는다.

### 5.7 지식(RAG)·운영

#### 5.7.1 knowledge.knowledge_documents (지식 문서)

| 항목 | 내용 |
|---|---|
| 설명 | 위험 음식·일반 질병 자료의 출처와 검수 정보이다. 개인 정보를 넣지 않는다. |
| 관련 요구사항 | FR-073~075, NFR-021, FR-076(P2) |
| 접근 권한 | 회원은 챗봇 답변으로만 확인. 등록·수정은 팀의 적재 스크립트만 가능 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 지식 문서를 구분하는 ID이다. |
| `doc_key` | 문서 식별 이름 | varchar(200) | N | - | UK | 적재 스크립트가 같은 자료를 다시 넣을 때 쓰는 고유 이름이다. |
| `category` | 자료 분류 | varchar(10) | N | - |  | food(위험 음식), disease(일반 질병). |
| `species` | 대상 종 | varchar(5) | N | - |  | dog, cat, both(공통). 다른 종의 자료가 답변에 섞이지 않게 한다. |
| `subject` | 대상 이름 | varchar(100) | N | - |  | 음식명 또는 질병명이다(예: 포도, 슬개골 탈구). |
| `aliases` | 다른 이름 | text[] | N | `'{}'` |  | `건포도`처럼 같은 대상을 부르는 다른 표현이다. |
| `life_stages` | 대상 생애주기 | text[] | Y | - |  | 자료가 맞는 생애주기 목록이다(P2). 비어 있으면 나이와 관계없는 자료이다. 구분 기준은 P2 구현 전에 정한다. |
| `title` | 자료 제목 | varchar(200) | N | - |  | 답변의 출처에 표시하는 제목이다. |
| `source_org` | 출처 기관 | varchar(200) | N | - |  | 자료를 발행한 기관이다. |
| `source_url` | 출처 주소 | varchar(500) | N | - |  | 원문 링크이다. |
| `license_note` | 이용 허락 | varchar(300) | N | - |  | 저작권과 이용 조건을 확인한 내용이다. |
| `source_updated_on` | 자료 기준일 | date | N | - |  | 원문의 발행일 또는 갱신일이다. 답변에 함께 표시한다. |
| `review_status` | 검수 상태 | varchar(10) | N | `'pending'` |  | pending(검수 전), reviewed(검수 완료). reviewed만 답변에 쓴다. |
| `reviewed_by` | 검수자 | varchar(100) | Y | - |  | 자료를 검수한 사람이다. |
| `reviewed_on` | 검수일 | date | Y | - |  | 검수를 마친 날짜이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_knowledge_documents_category` | `category IN ('food', 'disease')` | 정해진 분류만 허용 |
| `ck_knowledge_documents_species` | `species IN ('dog', 'cat', 'both')` | 정해진 종만 허용 |
| `ck_knowledge_documents_review` | `review_status = 'pending' OR (review_status = 'reviewed' AND reviewed_by IS NOT NULL AND reviewed_on IS NOT NULL)` | 검수자와 검수일 없이 검수 완료가 될 수 없음 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_knowledge_documents` | id | PK(자동) | ID로 1건 조회 |
| `uq_knowledge_documents_doc_key` | doc_key | UNIQUE(자동) | 자료 재적재 시 기존 문서 찾기 |
| `ix_knowledge_documents_lookup` | category, subject (조건: `review_status = 'reviewed'`) | 부분 | 검수된 자료를 음식명·질병명으로 조회 |

#### 5.7.2 knowledge.knowledge_chunks (지식 조각)

| 항목 | 내용 |
|---|---|
| 설명 | 지식 문서를 검색 단위로 나눈 조각과 임베딩이다. |
| 관련 요구사항 | FR-073~075, NFR-022 |
| 접근 권한 | 회원은 챗봇 답변으로만 확인. 등록·수정은 팀의 적재 스크립트만 가능 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 지식 조각을 구분하는 ID이다. |
| `document_id` | 지식 문서 ID | uuid | N | - | FK, UK | 조각이 속한 문서의 ID(knowledge_documents.id)이다. |
| `chunk_index` | 조각 순서 | integer | N | - | UK | 문서 안에서의 순서이며 0부터 시작한다. |
| `content` | 조각 내용 | text | N | - |  | 검색과 답변에 쓰는 본문이다. |
| `embedding` | 임베딩 | vector(1536) | N | - |  | 본문을 숫자로 바꾼 벡터이다. 질문과 뜻이 가까운 조각을 찾는 데 쓴다. |
| `embedding_model` | 임베딩 모델 | varchar(100) | N | - |  | 벡터를 만든 모델 이름이다. 모델을 바꾸면 전체를 다시 만들어야 한다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_knowledge_chunks` | id | PK(자동) | ID로 1건 조회 |
| `uq_knowledge_chunks_document_index` | document_id, chunk_index | UNIQUE(자동) | 조각 중복 방지, 문서별 조각 조회 |

> 벡터 인덱스(HNSW)는 만들지 않는다. 검수 자료가 수천 조각 이하이면 전체 비교가 더 정확하고 충분히 빠르다. 자료가 크게 늘면 그때 추가한다.

#### 5.7.3 guidance_events (정보 안내 이력)

| 항목 | 내용 |
|---|---|
| 설명 | 위험 음식 경고와 음식·질병 답변을 제공한 이력이다. 같은 섭취 사건의 경고가 두 번 나가지 않게 한다. |
| 관련 요구사항 | FR-074, FR-075, NFR-021, NFR-024, FR-076(P2) |
| 접근 권한 | 본인 계정만 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 안내를 구분하는 ID이다. |
| `user_id` | 회원 ID | uuid | N | - | FK | 기록 주인인 회원의 ID(users.id)이다. |
| `pet_id` | 반려동물 ID | uuid | N | - | FK, UK | 기록 대상 반려동물의 ID(pets.id)이다. |
| `event_type` | 안내 종류 | varchar(20) | N | - |  | food_warning(섭취 경고), food_answer(음식 답변), disease_answer(질병 답변), life_stage_card(생애주기 안내, P2). |
| `evidence_status` | 근거 상태 | varchar(10) | N | - |  | found(근거 있음), not_found(근거 없음), error(검색 장애). |
| `message_id` | 관련 메시지 ID | uuid | Y | - | FK | 안내를 일으킨 메시지의 ID(messages.id)이다. |
| `knowledge_document_id` | 근거 문서 ID | uuid | Y | - | FK | 가장 관련 있는 근거 문서의 ID(knowledge_documents.id)이다. 화면에 보여준 전체 출처는 messages.result에 남긴다. |
| `dedupe_key` | 중복 방지 키 | varchar(200) | Y | - | UK | 같은 안내를 알아보는 값이다(예: 날짜와 음식명). 섭취 경고와 생애주기 안내(P2)에는 반드시 있다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_guidance_events_evidence` | `evidence_status IN ('found', 'not_found', 'error')` | 정해진 상태값만 허용 |
| `ck_guidance_events_type` | `event_type IN ('food_warning', 'food_answer', 'disease_answer', 'life_stage_card')` | 정해진 종류만 허용 |
| `ck_guidance_events_dedupe` | `event_type NOT IN ('food_warning', 'life_stage_card') OR dedupe_key IS NOT NULL` | 경고와 생애주기 안내에는 중복 방지 키가 반드시 존재 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_guidance_events` | id | PK(자동) | ID로 1건 조회 |
| `uq_guidance_events_dedupe` | pet_id, dedupe_key | UNIQUE(자동) | 같은 섭취 사건의 경고 중복 방지 |
| `ix_guidance_events_message_id` | message_id | 일반 | 대화 삭제 시 연결 해제 |
| `ix_guidance_events_knowledge_document_id` | knowledge_document_id | 일반 | 자료 교체 시 연결 해제 |

#### 5.7.4 jobs (백그라운드 작업)

| 항목 | 내용 |
|---|---|
| 설명 | 시간이 걸리거나 나중에 다시 시도해야 하는 작업의 대기열이다(사진 검수, 문서 처리, 앨범 만들기, 탈퇴 삭제 등). |
| 관련 요구사항 | FR-009(P1), FR-035, FR-063(P1), NFR-010, NFR-026, NFR-030, NFR-044 |
| 접근 권한 | 서버 내부만 사용. 회원은 관련 API의 처리 상태로만 확인 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | 작업을 구분하는 ID이다. |
| `job_type` | 작업 종류 | varchar(50) | N | - |  | photo_review(사진 2장 검수), photo_group(그룹 제안), document_extract, album_compose, album_render, account_delete, file_delete 등이다. |
| `payload` | 작업 정보 | jsonb | N | `'{}'` |  | 처리할 대상의 ID만 넣는다. 이름·이메일·기록 내용은 넣지 않는다. |
| `subject_user_id` | 대상 회원 ID | uuid | Y | - |  | 작업 대상 회원의 ID이다. 탈퇴로 회원이 지워진 뒤에도 삭제 결과를 확인해야 하므로 FK를 걸지 않는다. |
| `status` | 작업 상태 | varchar(10) | N | `'queued'` |  | queued(대기), running(실행 중), succeeded(성공), failed(최종 실패). |
| `attempts` | 시도 횟수 | smallint | N | `0` |  | 실행을 시도한 횟수이다. |
| `max_attempts` | 최대 시도 횟수 | smallint | N | `3` |  | 이 횟수를 넘으면 failed로 끝낸다. |
| `run_after` | 실행 가능 일시 | timestamptz | N | `now()` |  | 이 시각 이후에 실행한다. |
| `locked_until` | 작업 잠금 기한 | timestamptz | Y | - |  | 실행 중인 작업을 다른 작업자가 가져가지 못하게 하는 기한이다. 지나면 중단된 것으로 보고 다시 실행한다. |
| `error_code` | 실패 사유 코드 | varchar(50) | Y | - |  | 마지막 실패 사유이다. 개인정보를 넣지 않는다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |
| `updated_at` | 수정 일시 | timestamptz | N | `now()` |  | 행을 마지막으로 고친 시각이다. DB 트리거가 자동으로 갱신한다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_jobs_status` | `status IN ('queued', 'running', 'succeeded', 'failed')` | 정해진 상태값만 허용 |
| `ck_jobs_attempts` | `attempts BETWEEN 0 AND max_attempts` | 무제한 재시도 방지 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_jobs` | id | PK(자동) | ID로 1건 조회 |
| `ix_jobs_run_after` | run_after (조건: `status IN ('queued', 'running')`) | 부분 | 작업자가 다음 작업을 가져올 때 |

> 사진 검수는 올린 순서대로 2장씩 나눠 작업 1개로 넣는다. 10장이면 작업 5개이며 실패한 묶음만 다시 시도한다. 5개가 모두 끝나면 photo_group 작업이 요약만 비교해 그룹을 제안한다.

#### 5.7.5 ai_usage_logs (AI 사용 기록)

| 항목 | 내용 |
|---|---|
| 설명 | AI 호출 1번의 사용량과 결과이다. 비용 한도 관리와 장애 확인에 쓰며 입력·답변 내용은 저장하지 않는다. |
| 관련 요구사항 | NFR-026, NFR-030, NFR-031 |
| 접근 권한 | 서버 내부만 사용 |

**컬럼**

| 컬럼명 | 논리명 | 타입 | NULL | 기본값 | 키 | 설명 |
|---|---|---|---|---|---|---|
| `id` | ID | uuid | N | 앱 생성(UUID v7) | PK | AI 호출을 구분하는 ID이다. |
| `purpose` | 사용 목적 | varchar(50) | N | - |  | intent_classify, record_extract, photo_review, photo_group, document_extract, album_compose, rag_answer 등이다. |
| `provider` | AI 제공자 | varchar(30) | N | - |  | 호출한 AI 서비스 이름이다. |
| `model` | 모델 이름 | varchar(100) | N | - |  | 호출한 모델이다. |
| `status` | 호출 결과 | varchar(10) | N | - |  | success(성공), failed(실패), timeout(시간 초과). |
| `input_tokens` | 입력 토큰 수 | integer | N | `0` |  | 보낸 글의 토큰 수이다. |
| `output_tokens` | 출력 토큰 수 | integer | N | `0` |  | 받은 글의 토큰 수이다. |
| `latency_ms` | 처리 시간(ms) | integer | N | - |  | 호출에 걸린 시간이다. |
| `estimated_cost_usd` | 예상 비용(USD) | numeric(12,6) | Y | - |  | 모델 단가로 계산한 비용이다. |
| `request_id` | 요청 ID | varchar(100) | Y | - |  | API 요청부터 저장까지 로그를 이어 보는 값이다. |
| `created_at` | 생성 일시 | timestamptz | N | `now()` |  | 행이 만들어진 시각이다. |

**제약 조건**

| 제약명 | 조건 | 막는 것 |
|---|---|---|
| `ck_ai_usage_logs_status` | `status IN ('success', 'failed', 'timeout')` | 정해진 결과만 허용 |

**인덱스**

| 인덱스명 | 컬럼 | 종류 | 이유 |
|---|---|---|---|
| `pk_ai_usage_logs` | id | PK(자동) | ID로 1건 조회 |
| `ix_ai_usage_logs_created_at` | created_at | 일반 | 기간별 AI 비용 합계 |
| `ix_ai_usage_logs_request_id` | request_id | 일반 | 요청 ID로 오류 단계 추적 |

---

## 6. 값과 구조 정의

### 6.1 상태 변화

| 대상 | 흐름 | 규칙 |
|---|---|---|
| `temp_documents.status` (진료 문서) | uploaded → processing → (needs_confirmation) → review → completed | 전송에 동의하고 개인정보 검사를 통과한 가린 이미지만 외부 AI로 보낸다. 위험이 남으면 동의했더라도 needs_confirmation에서 멈추고, 더 가리거나 다시 찍거나 직접 입력하게 한다 |
| `upload_batches.status` | reviewing → (awaiting_confirmation) → completed, cancelled | 모든 사진의 검수가 끝나야 다음으로 넘어간다. 상황이 하나로 분명하면 바로 completed, 아니면 awaiting_confirmation에서 확인을 기다린다. 취소하면 사진 파일도 지운다 |
| `photos.review_status` | pending → passed, needs_check, failed | failed는 다시 시도하면 pending으로 돌아간다. 보호자가 그룹을 확인하고 저장하면 needs_check와 failed도 passed로 바꾼다 |
| `temp_documents.status` (음성) | uploaded → processing → completed | 전사문은 화면 입력란에만 돌려주고 DB에 저장하지 않는다. 보호자가 제출해야 메시지가 된다 |
| `temp_documents.status` (중단) | 처리 중 어느 단계 → cancelled, failed, expired | 세 경우 모두 원본과 초안을 지운 뒤 상태를 바꾼다 |
| `albums.status` (P1) | preparing → review → rendering → completed → expired | 실패하면 failed. 완료한 뒤 24시간이 지나면 파일과 쪽 구성을 지우고 expired로 바꾼다. 만료된 결과는 되살리지 않는다 |
| `schedule_occurrences.status` | planned ↔ done, planned ↔ skipped | 예정으로 되돌릴 때 연결한 활동도 해제한다 |
| `outbound_emails.status` | pending → sent, failed, cancelled | 처음 실패하면 15분 뒤 1번만 다시 보내고, 또 실패하면 failed로 끝내고 운영 담당자에게 알린다. 이미 보낸 메일은 정정하지 않는다. 보내기 전의 일정 삭제, 알림 끄기, 탈퇴 때는 cancelled 처리하거나 행을 지운다 |
| `conversations.state` | idle ↔ awaiting_clarification | 답을 받거나 다른 이야기를 하면 idle로 돌아간다 |

### 6.2 JSONB 구조

아래 구조와 다른 값은 저장하기 전에 API 서버의 Pydantic 모델이 거절한다.

**`messages.result`** — 결과 카드와 출처. 출처는 답변 당시 값을 그대로 남긴다.

```json
{
  "cards": [{"kind": "saved", "title": "산책 기록을 저장했어요", "target": {"type": "activity", "id": "0193..."}}],
  "sources": [{"document_id": "0193...", "title": "자료 제목", "source_org": "기관명", "source_url": "https://...", "source_updated_on": "2026-01-01"}]
}
```

**`conversations.pending_payload`** — 되묻는 중인 값. 예: "초코 4.5"

```json
{"type": "weight", "fields": {"value": 4.5}, "missing": ["unit"], "source_message_id": "0193..."}
```

**`conversations.follow_up`** — 이미 저장한 기록에 이어서 묻는 내용. 예: "산책은 얼마나 했어요?"

```json
{"target": {"type": "activity", "id": "0193..."}, "field": "description", "question": "산책은 얼마나 했어요?"}
```

**`photo_search_states.conditions`** — 적용 중인 검색 조건

```json
{"date_from": "2025-06-01", "date_to": "2025-08-31", "activity_types": ["walk"], "tags": [], "keywords": ["바다"]}
```

**`medical_visits.items`** — 승인한 세부 항목

```json
[{"category": "vaccination", "name": "DHPPL 2차", "value": null, "unit": null, "note": null}]
```

**`temp_documents.draft`** — 개인정보를 가린 추출 초안. 읽지 못한 항목은 uncertain, 개인정보 확인이 필요한 항목 이름은 unresolved_labels에 적는다.

```json
{"visited_on": "2026-11-15", "hospital_name": null, "visit_type": "vaccination", "summary": "종합백신 2차 접종", "items": [], "document_type": "diagnosis", "weight_kg": 4.1, "uncertain": ["hospital_name"], "unresolved_labels": []}
```

**`upload_batches.proposal`** — 그룹 제안. 보호자가 확인하기 전의 값이며 저장하면 비운다.

```json
{"groups": [{"group_no": 1, "label": "공원 산책", "photo_ids": ["0193..."], "content": "공원에서 산책했어", "activity": {"activity_type": "walk", "occurred_on": "2026-12-18"}, "uncertain": false}]}
```

**`photos.analysis`** — 사진 1장의 분류 요약. 확실하지 않은 장소나 행동은 적지 않는다.

```json
{"situation": "야외 산책", "confidence": 0.82, "time_hint": null, "same_as_previous": true}
```

**`albums.pages`** — 쪽 구성. 사진을 지우면 만들기 전에 쪽에서 뺀다.

```json
[{"photo_ids": ["0193..."], "text": "첫눈이 온 날 공원을 뛰어다녔다.", "layout": "single"}]
```

**`jobs.payload`** — 처리 대상 ID. 사진 검수는 업로드 묶음 ID와 검수 번호(1~5)를 넣는다. 검수 번호는 올린 순서를 2로 나눠 올림한 값이다.

```json
{"upload_batch_id": "0193...", "review_no": 1}
```

---

## 7. 업무 규칙과 보장 방법

DB가 막는 규칙과 API 서버가 지켜야 하는 규칙을 나눴다. 서버 담당 규칙은 테스트로 확인한다.

| 규칙 | 보장하는 곳 | 방법 | 요구사항 |
|---|---|---|---|
| 계정당 반려동물 1마리 | DB | `uq_pets_user_id` | FR-004 |
| 반려동물 삭제 후 재등록 차단 | 서버 | `users.pet_registered_at`에 값이 있으면 거절 | NFR-015 |
| 같은 이메일이라도 카카오와 구글은 별도 회원 | DB + 서버 | 제공자 회원 ID로만 로그인하고 이메일로 회원을 찾지 않음. `uq_auth_identities_user_id`로 추가 연결 차단 | FR-001, FR-005, FR-006 |
| 소셜 계정 1개는 한 회원에게만 속함 | DB | `uq_auth_identities_provider_user` | FR-001, FR-002 |
| 사진은 한 번에 최대 10장 | DB | `ck_photos_batch_position`, `ck_photos_position` | FR-035 |
| 빈 게시물 금지 | 서버 | 사진이 0장이면 글이 있어야 저장. 사진을 지울 때도 같은 규칙 적용 | FR-028, NFR-019 |
| 사진 검수는 2장씩, 원본은 한 번만 전송 | 서버 | 올린 순서대로 2장씩 `jobs`에 나눠 넣음. 전체 비교에는 `photos.analysis` 요약만 사용 | FR-030, FR-035, NFR-044 |
| 확인 전에는 게시물과 활동을 만들지 않음 | DB + 서버 | `photos.post_id`를 비워 두고 확인 API에서만 채움. `ck_photos_analysis`로 저장한 사진의 추정값 제거 | FR-036, NFR-016 |
| 앨범은 완료 후 24시간만 보관(P1, 잠정) | DB + 서버 | `albums.expires_at`, `ck_albums_completed`. 정리 작업이 파일을 지움 | FR-060, FR-063 |
| 다른 회원의 기록 접근 차단 | DB + 서버 | 복합 FK로 잘못된 연결을 막고, 조회·수정은 서버가 `user_id`를 검사 | NFR-001, NFR-004 |
| 재전송해도 기록은 1건 | DB | `idempotency_keys` PK, `uq_activities_source_item`, `uq_health_notes_source_item` | FR-043, NFR-013 |
| 게시물을 나눠도 활동은 1건 | DB | 여러 `feed_posts.activity_id`가 활동 1건을 가리킴. 통계는 `activities`만 셈 | FR-043, FR-046 |
| 게시물 날짜와 활동 날짜는 따로 바꿈 | 서버 | 연결된 활동이 있으면 함께 바꿀지 확인하고, 고르지 않으면 거절 | FR-033 |
| 같은 방문은 글과 문서가 함께 있어도 1회 | DB + 서버 | 통계는 `activities`만 조회. 승인할 때 `medical_visits.activity_id`를 채우고, 후보가 있으면 보호자가 같은 방문인지 고름 | FR-052, FR-069, FR-057 |
| 승인 전 문서·일정 완료로 횟수가 늘지 않음 | 설계 | 승인 API에서만 문서 활동을 만들고, 일정 완료는 활동을 만들지 않음 | FR-067, FR-069 |
| 미기록과 0회 구분 | 서버 | 기간 안에 활동이 한 건도 없으면 '기록 없음', 다른 활동만 있으면 해당 유형은 0회 | FR-069 |
| 몸무게는 하루 1건 | DB | `uq_weight_measurements_pet_day`. 같은 날 입력하면 값을 교체 | FR-050 |
| 승인하지 않은 진료 내용은 기록이 아님 | DB + 서버 | 초안은 `temp_documents`에만 존재. `medical_visits`는 승인 API와 직접 입력 API에서만 생성 | FR-052, NFR-017 |
| 동의와 검사 없이 문서를 외부로 보내지 않음 | 서버 | `consented_at`이 있고 남은 개인정보 위험이 없을 때만 가린 이미지를 전송 | FR-048, NFR-007, NFR-008 |
| 진료 문서(가린 이미지 포함)·음성 원본 폐기 | DB | `ck_temp_documents_disposed` | FR-023, NFR-007 |
| 확인되지 않은 주소로 메일을 보내지 않음 | DB + 서버 | `ck_notification_settings_verified`, 발송 직전 재확인 | FR-070, NFR-025 |
| 같은 알림·메일 중복 금지 | DB | `uq_notifications_dedupe`, `uq_outbound_emails_bundle` | NFR-025 |
| 메일 재시도는 1회 | DB | `ck_outbound_emails_attempts`. 최종 실패는 `operator_notified_at`으로 통보 여부 확인 | FR-070, NFR-025 |
| 산책 일정은 알림을 보내지 않음 | 서버 | `schedule_type`이 walk이면 `remind_at`을 비움 | 알림 정책 1장 |
| 같은 섭취 사건의 경고는 1번 | DB | `uq_guidance_events_dedupe` | NFR-024 |
| 검수된 자료만 답변에 사용 | DB + 서버 | `ck_knowledge_documents_review`, 검색할 때 `reviewed`와 종 조건 적용 | NFR-021 |
| 경고 실패가 기록 저장을 막지 않음 | 서버 | 기록 저장과 RAG 검색을 별도 트랜잭션으로 처리 | NFR-023, NFR-024 |

---

## 8. 삭제 규칙

### 8.1 부모가 삭제될 때

- **CASCADE**: 부모가 지워지면 함께 지운다.
- **SET NULL**: 행은 남기고 연결만 비운다.

| 삭제하는 것 | 함께 지워지는 것(CASCADE) | 남고 연결만 풀리는 것(SET NULL) |
|---|---|---|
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
| 앨범 요청 정리 | 없음 | `notifications` |
| 일정 삭제 | `schedule_occurrences` | 없음 |
| 회차 삭제(일정 삭제에 따름) | 없음 | `notifications` |
| 이메일 발송 기록 정리 | 없음 | `notifications` |
| 지식 자료 교체 | `knowledge_chunks` | `guidance_events` |

회원을 삭제하면 `pets`를 거쳐 모든 개인 기록이 함께 지워진다. `jobs`에는 삭제 결과 확인용 작업 행만 남으며 개인정보는 들어 있지 않다.

병원 활동과 연결된 진료 기록은 한쪽을 지워도 다른 쪽이 남는다. 진료 기록을 지울 때 활동도 지울지는 서버가 보호자에게 확인한다(기획서 4.4, FR-034). 피드 게시물을 지울 때도 연결된 활동을 지울지 확인한다.

### 8.2 파일 삭제

DB에서 행을 지워도 파일 저장소의 파일은 지워지지 않는다. 두 경우로 나눠 처리한다.

- **사진·앨범**: 행을 지우는 트랜잭션에서 `jobs`에 `file_delete` 작업을 넣고, 작업자가 파일을 지운다. 실패하면 다시 시도한다.
- **진료 문서·음성**: 원본과 가린 이미지를 먼저 지우고, 성공한 뒤에 경로와 초안을 비우며 처리 상태를 끝낸다. 파일 삭제에 실패하면 상태가 끝나지 않으므로 정리 작업이 다시 시도한다.

### 8.3 회원 탈퇴 순서 (P1)

1. `users.status`를 deleting으로 바꾸고 모든 `auth_sessions`를 폐기한다. 이 순간부터 로그인과 API 접근이 막힌다.
2. 대기 중인 `outbound_emails`를 cancelled로 바꾸고, 진행 중인 앨범 작업을 멈춘다.
3. 1~2와 같은 트랜잭션에서 `jobs`에 `account_delete` 작업을 넣는다.
4. 작업자가 파일 저장소에서 이 회원의 파일을 모두 지운다.
5. `users` 행을 지운다. 연결된 개인 기록과 반려동물 등록 이력이 함께 지워진다. 백업은 저장 서비스의 보관 기간이 지나면 사라지며, 백업을 복원하면 탈퇴 이력을 다시 적용한다. DB를 되돌리면 `jobs`도 함께 되돌아가므로, 탈퇴한 회원 ID와 시각은 파일 저장소에도 남겨 이것을 기준으로 적용한다.
6. 중간에 실패하면 4부터 다시 실행한다. 이미 지운 파일은 건너뛴다.

---

## 9. 저장소 설계

### 9.1 저장소 역할 분담

| 저장소 | 저장하는 것 | 이유 |
|---|---|---|
| PostgreSQL `public` 스키마 | 회원, 기록, 일정, 앨범 요청, 알림, 작업 | 관계와 제약 조건이 필요한 영구 데이터 |
| PostgreSQL `knowledge` 스키마 | 검수한 지식 문서와 임베딩 | 개인 기록과 분리해 접근 권한을 따로 관리하고, pgvector로 별도 벡터 DB 없이 검색 |
| 파일 저장소 | 사진 원본·썸네일, 앨범 PDF(24시간), 임시 문서·음성 | 크기가 큰 파일은 DB에 넣지 않고 경로만 저장 |

Redis는 사용하지 않는다. 로그인 세션, 중복 요청 방지, 작업 대기열을 PostgreSQL로 처리할 수 있고, 관리할 서버를 하나 줄일 수 있다. NFR-039 성능 측정에서 조회가 2초를 넘으면 캐시 도입을 다시 검토한다.

### 9.2 파일 저장소 경로

| 경로 | 내용 | 지우는 때 |
|---|---|---|
| `photos/{user_id}/{uuid}` | 사진 원본과 썸네일 | 사진 삭제, 업로드 취소·만료, 탈퇴 |
| `albums/{user_id}/{uuid}` | 앨범 PDF(P1) | 완료 후 24시간(잠정), 탈퇴 |
| `temp/{user_id}/{uuid}` | 진료 문서 원본과 가린 이미지, 음성 원본 | 처리 완료·취소·실패 즉시, 늦어도 1시간 안 |

- 파일은 모두 비공개로 두고 API가 주인을 확인한 뒤 내려준다. 로그인하지 않은 사람에게 보여주는 주소는 만들지 않는다.
- 사진은 위치(GPS)와 기기 정보를 지운 뒤 저장한다(NFR-009).
- 건강기록 PDF는 요청할 때 만들어 바로 내려주고 저장하지 않는다.

### 9.3 보관 기간

| 데이터 | 보관 기간 | 정리 방법 |
|---|---|---|
| 확정 기록, 사진 | 보호자가 지울 때까지 | 보호자가 삭제하거나 탈퇴 |
| 임시 문서 원본·초안 | 처리 즉시 삭제, 최대 1시간 | 정리 작업이 `expires_at` 확인 |
| 임시 문서 처리 상태 행 | 7일 | 정리 작업이 삭제 |
| 확인하지 않은 사진 묶음 | 7일 | 정리 작업이 사진 파일과 행을 삭제 |
| 끝난 사진 묶음의 처리 이력 | 90일 | 정리 작업이 삭제. 사진은 남음 |
| 앨범 결과 파일 | 완료 후 24시간(잠정) | 정리 작업이 `expires_at` 확인 |
| 만료된 앨범 요청 | 30일 | 정리 작업이 삭제 |
| 받은 알림, 이메일 발송 기록 | 30일 | 정리 작업이 `created_at` 확인 |
| 중복 요청 방지 키 | 24시간 | 정리 작업이 `expires_at` 확인 |
| 만료된 로그인 세션·이메일 확인 | 만료 후 30일 | 정리 작업이 삭제 |
| 완료된 작업, AI 사용 기록 | 90일(탈퇴 작업은 백업 보관 기간이 끝날 때까지) | 정리 작업이 삭제 |

---

## 10. 접근 통제와 개인정보 보호

### 10.1 접근 통제

- 화면은 DB에 직접 접근하지 않고 FastAPI 서버만 접근한다. 기록의 주인 확인은 서버의 공용 인증 모듈에서 처리한다.
- 서버가 쓰는 DB 계정에는 필요한 권한만 준다. `knowledge` 스키마는 조회만 허용하고, 자료 등록은 적재 스크립트 전용 계정으로 한다.
- DB를 Supabase에 올리면 모든 테이블에 RLS를 켜고 공개 정책을 만들지 않는다. 화면에 노출되는 키로 테이블을 직접 읽지 못하게 하기 위해서이다.

### 10.2 개인정보가 있는 컬럼

| 구분 | 컬럼 | 보호 방법 |
|---|---|---|
| 로그인 정보 | `auth_identities.provider_user_id`, `auth_identities.email` | 비밀번호와 소셜 제공자의 토큰은 저장하지 않음. 응답에는 본인 이메일만 포함 |
| 연락처 | `notification_settings.email`, `email_verifications.email` | 로그에 남기지 않음. 발송 내역에는 주소를 저장하지 않음 |
| 토큰 | `auth_sessions`, `email_verifications`, `pet_invitations`의 `*_hash` | 원문 없이 SHA-256 해시만 저장 |
| 대화·기록 원문 | `messages.content`, `feed_posts.content`, `albums.pages`, `activities.raw_text`, `weight_measurements.raw_text`, `health_notes.content` | 본인만 조회. 로그와 AI 사용 기록에 남기지 않음 |
| 진료 정보 | `medical_visits`, `temp_documents.draft`, `health_profiles` | 동의와 검사를 거친 가린 이미지로만 추출. 원본과 가린 이미지는 폐기 |
| 사진 | `photos.storage_key`, `photos.analysis`, `albums.storage_key` | 비공개 저장. 위치·기기 정보 제거. 분류 요약은 저장하면 삭제 |

---

## 11. 요구사항 추적표

P0·P1 기능 요구사항 71개가 어느 테이블에 반영됐는지 정리했다.

| 요구사항 ID | 요구사항명 | 우선순위 | 관련 테이블 |
|---|---|---|---|
| FR-001 | 구글·카카오 간편로그인 회원가입 | P0 | `users`, `auth_identities` |
| FR-002 | 소셜 로그인·로그아웃·세션 관리 | P0 | `users`, `auth_identities`, `auth_sessions` |
| FR-003 | 프로필을 통한 계정 정보 관리 | P0 | `users` |
| FR-004 | 계정당 반려동물 한 번 등록 | P0 | `pets` |
| FR-005 | 카카오 간편로그인 | P0 | `auth_identities` |
| FR-006 | 구글 간편로그인 | P0 | `auth_identities` |
| FR-007 | 알림용 이메일 등록·수신 확인 | P0 | `notification_settings`, `email_verifications` |
| FR-008 | 내 계정의 관리 메뉴 구성 | P0 | `pets`, `notification_settings` |
| FR-009 | 즉시 회원 탈퇴·복구 없음 | P1 | `users`, `auth_sessions`, `jobs` |
| FR-010 | 단일 반려동물 프로필 등록·수정 | P0 | `pets` |
| FR-017 | 홈 최근 기록·일정 연결 | P0 | `schedule_occurrences`, `feed_posts`, `activities`, `health_notes`, `medical_visits` |
| FR-018 | 챗봇 시작 안내·허용 질문 | P0 | `conversations` |
| FR-019 | 챗봇 의도 분류 | P0 | `conversations`, `messages` |
| FR-020 | 일반 기록 자동 저장·불확실성 확인 | P0 | `conversations`, `activities`, `health_notes` |
| FR-021 | 문서 유형·실패 대응 | P0 | `temp_documents` |
| FR-022 | 음성 인식 입력 | P0 | `messages`, `temp_documents` |
| FR-023 | 채팅 첨부파일 보존 구분 | P0 | `message_attachments`, `temp_documents` |
| FR-024 | 후속 질문형 대화와 확인 | P0 | `upload_batches`, `conversations` |
| FR-025 | 과거 대화 목록·재열람 | P1 | `conversations`, `messages` |
| FR-026 | 대화 생성·개별 삭제 | P1 | `conversations` |
| FR-027 | 연속 대화 사진 검색 | P1 | `photo_search_states` |
| FR-028 | 통합 피드 사진 업로드 | P0 | `message_attachments`, `feed_posts`, `photos` |
| FR-029 | 피드 기록·코멘트·태그 편집 | P0 | `feed_posts`, `feed_post_tags` |
| FR-030 | 이미지·텍스트 AI 분류와 확인 | P0 | `upload_batches`, `photos`, `feed_post_tags`, `jobs` |
| FR-031 | 통합 피드 목록·상세 | P0 | `feed_posts` |
| FR-032 | 촬영일·활동일·게시일 분리 | P0 | `feed_posts`, `photos` |
| FR-033 | 사진 변경과 활동 기록 연동 | P0 | `feed_posts`, `activities` |
| FR-034 | 피드 사진·게시물 삭제 | P0 | `feed_posts`, `photos`, `activities` |
| FR-035 | 사진 10장 제한·2장 단위 검수 작업 | P0 | `upload_batches`, `photos`, `jobs` |
| FR-036 | 다중 상황 구분·그룹 수정 | P0 | `upload_batches` |
| FR-037 | 피드 멀티 사진 좌우 넘김 | P0 | `photos` |
| FR-038 | 기록량 증가 시 탐색 | P0 | `feed_posts` |
| FR-039 | 사진 촬영일 메타데이터 추출 | P1 | `photos` |
| FR-040 | 기존 활동에 사진 사후 연결 | P1 | `feed_posts` |
| FR-041 | 통합 피드 자연어 복합 검색 | P1 | `photo_search_states`, `feed_post_tags`, `feed_posts`, `activities` |
| FR-042 | 챗봇 활동 등록·수정 | P0 | `activities`, `feed_posts` |
| FR-043 | 동일 활동의 중복 생성 방지 | P0 | `idempotency_keys`, `activities`, `feed_posts`, `upload_batches` |
| FR-044 | 활동 시간대 | P0 | `activities` |
| FR-045 | 자동 저장 결과·수정 접근 | P0 | `messages`, `activities` |
| FR-046 | 게시물과 활동의 다대일 연결·집계 | P0 | `activities`, `feed_posts` |
| FR-047 | 수기 건강 사실·몸무게 입력 | P0 | `weight_measurements`, `health_notes` |
| FR-048 | 챗봇 진단서 추출·원본 폐기 | P0 | `medical_visits`, `temp_documents` |
| FR-049 | 건강 프로필 | P0 | `health_profiles` |
| FR-050 | 몸무게 측정 이력 | P0 | `weight_measurements` |
| FR-051 | 몸무게 변화 그래프 | P0 | `weight_measurements` |
| FR-052 | 진료 이력 구조화 | P0 | `medical_visits` |
| FR-053 | 건강 메모 조회·수정·삭제 | P0 | `health_notes` |
| FR-054 | 추출값 검토와 중복 확인 | P0 | `medical_visits`, `temp_documents` |
| FR-055 | 문서 정보 최소 저장 | P0 | `medical_visits` |
| FR-056 | 건강관리 기록 PDF 내보내기 | P0 | `pets`, `medical_visits`, `weight_measurements`, `health_notes` |
| FR-057 | 건강기록과 실제 병원 방문 연계 | P0 | `activities`, `medical_visits` |
| FR-058 | 일회성 앨범 만들기 요청 | P1 | `albums` |
| FR-059 | 확정 기록 기반 앨범 구성 | P1 | `albums`, `feed_posts`, `activities`, `photos` |
| FR-060 | 앨범 미리보기·일회성 결과 생성 | P1 | `albums` |
| FR-061 | 앨범 결과물 PDF 내보내기 | P1 | `albums` |
| FR-062 | 앨범 사진 배열·페이지 레이아웃 | P1 | `albums` |
| FR-063 | 앨범 결과물 처리 상태·재시도 | P1 | `albums`, `jobs` |
| FR-064 | 과거 활동 표시 | P0 | `activities` |
| FR-065 | 미래 일정 등록 | P0 | `schedules`, `schedule_occurrences` |
| FR-066 | 반복 일정 | P0 | `schedules`, `schedule_occurrences` |
| FR-067 | 일정 완료 처리 | P0 | `schedule_occurrences` |
| FR-068 | 공통 활동 기록의 날짜 동기화 | P0 | `activities` |
| FR-069 | 산책·병원·미용 주간·월간 통계 | P0 | `activities` |
| FR-070 | 인앱·이메일 일정 알림 | P0 | `notification_settings`, `schedule_occurrences`, `notifications`, `outbound_emails` |
| FR-071 | 받은 알림 목록 | P0 | `notifications` |
| FR-072 | 확장 알림 유형(P1·P2) | P1 | `users`, `notifications` |
| FR-073 | 위험 음식 질문·섭취 여부 판별 | P0 | `knowledge_documents`, `knowledge_chunks` |
| FR-074 | 위험 음식 자동 경고 및 근거 제공 | P0 | `health_notes`, `knowledge_documents`, `knowledge_chunks`, `guidance_events` |
| FR-075 | 일반 질병 정보 RAG 질의응답 | P0 | `knowledge_documents`, `knowledge_chunks`, `guidance_events` |
| FR-077 | 상단 알림 아이콘 위치 | P0 | 화면 구성 요구사항으로 저장할 데이터 없음(읽지 않은 수는 `notifications`) |
| FR-078 | 아이콘 사이드바·호버 펼침 | P0 | 화면 동작 요구사항으로 저장할 데이터 없음 |

---

## 12. 확장 계획과 확정할 사항

### 12.1 P2·P3 확장 방법

P2는 기존 기록을 고치거나 옮기지 않고 기능만 붙일 수 있게 준비했다.

| 기능 | 미리 넣어 둔 것 | 그때 할 일 |
|---|---|---|
| 반려동물 상태 관리(P2, FR-011~012) | `pets.status`, `status_changed_on` | 상태 변경 API. living이 아니면 예정 회차의 `remind_at`을 비움 |
| 반려동물 영구 삭제(P2, FR-013) | CASCADE 삭제 규칙, `users.pet_registered_at` | 삭제 API. 파일은 `jobs`로 삭제 |
| 가족 공동 관리(P2, FR-079~081) | `pet_members`, `pet_invitations`, `created_by` | 권한 검사를 '소유자 또는 `pet_members`에 있는 회원'으로 변경. `created_by`에 인덱스 추가 |
| 생애주기 안내(P2, FR-076) | `knowledge_documents.life_stages`, `guidance_events`의 life_stage_card | 생애주기 구분 기준 확정, 자료 적재 |
| 추억 회고·통계 리포트(P2, FR-072) | `notifications`의 유형 값, `target_date` | 알림 생성 작업 추가 |
| 다중 반려동물(P3, FR-014~016) | 모든 기록의 `pet_id` | `uq_pets_user_id` 제거. 여러 마리가 함께한 활동·사진·일정은 연결 테이블 추가 |

### 12.2 검토 중인 기능 (기획서 반영 전)

아래 기능은 기획서 v3.0.6의 구현 범위가 아니어서(13절) 5장의 테이블에 넣지 않았다. 기획서에 반영되면 이렇게 추가하며, 기존 컬럼은 바꾸지 않아도 된다.

| 기능 | 추가할 것 |
|---|---|
| 외부 캘린더 연동 | `calendar_connections`(연동 계정)와 회차별 외부 일정 ID 컬럼 |
| 텔레그램 알림 | `notification_channels`(채널 종류, 수신 확인) 추가, `outbound_emails`를 채널 공용 발송 테이블로 확장 |

### 12.3 팀에서 확정할 사항

**기획서 담당자와 먼저 정할 것**

| 항목 | 이 문서에 적용한 값 | 확인할 내용 |
|---|---|---|
| 사진 검수를 확인하지 않고 나갔을 때 | 7일 뒤 사진까지 삭제 | 보관 기간. 기획서에 기준이 없음 |
| 사진 AI 검수의 확신 기준 | 상황이 하나로 분명할 때만 바로 저장. 기준값은 설정으로 둠 | 프로토타입으로 신뢰도 기준과 정확도 목표(잠정 85%) 확정 |
| 앨범 보관 | 완료 후 24시간(잠정) | P1 출시 전 보관 기간과 재다운로드 방식 확정 |
| 직접 입력한 진료 기록 | 승인한 문서와 같은 테이블에 저장하고 병원 방문 1회로 집계 | 집계에 넣을지. 기획서 12.1 그림에 따라 같은 승인 절차로 처리함 |
| 일정 카테고리 | 11개로 저장(기획서 7.2) | 간결하게 묶을지. 화면에서만 묶으면 테이블은 그대로이다 |

**그 밖에 정할 것**

| 항목 | 이 문서에 적용한 값 | 바뀌면 고칠 곳 |
|---|---|---|
| 인증 구현 | FastAPI에서 직접 구현. 같은 이메일을 합치지 않는 정책(FR-001)을 지키기 위함 | 외부 인증 서비스를 쓰면 `auth_identities`, `auth_sessions` 대체 |
| DB 운영 위치 | Supabase와 일반 PostgreSQL 모두 가능하게 설계 | 접속 설정, 10.1절 RLS |
| 같은 날 몸무게를 여러 번 입력 | 마지막 값 1건만 유지 | `uq_weight_measurements_pet_day` |
| 산책·병원·미용이 아닌 활동 | other로 저장하고 통계에서 제외 | `ck_activities_type` |
| 2월 29일 기념일(P1) | 평년에는 2월 28일 | 알림 생성 작업 |
| 운영 담당자 통보 방법 | 배포 설정으로 지정 | 발송 작업 |
| 임베딩 모델 | 1536차원 모델 | `knowledge_chunks.embedding` 차원과 전체 재적재 |
| 반려동물 품종 | 받지 않음(FR-010에 없음) | `pets`에 컬럼 추가 |
